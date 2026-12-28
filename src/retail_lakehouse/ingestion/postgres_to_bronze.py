from pathlib import Path

import psycopg
import pyarrow as pa
from deltalake import DeltaTable, write_deltalake

# Step 1: Project paths
# parents[3] = main project folder
project_folder = Path(__file__).resolve().parents[3]
env_file = project_folder / ".env"

# Step 2: Read settings from .env
settings = {}

for line in env_file.read_text(encoding="utf-8").splitlines():
    if "=" in line:
        key, value = line.split("=", 1)
        settings[key] = value

# Step 3: Bronze tables config
# Format: table name, primary key
tables = [
    ("stores", "store_id"),
    ("products", "product_id"),
    ("employees", "employee_id"),
    ("customers", "customer_id"),
    ("orders", "order_id"),
    ("order_items", "order_item_id"),
]


# Step 4: RustFS storage settings for Delta
storage_options = {
    "AWS_ACCESS_KEY_ID": settings["RUSTFS_ACCESS_KEY"],
    "AWS_SECRET_ACCESS_KEY": settings["RUSTFS_SECRET_KEY"],
    "AWS_ENDPOINT_URL": settings["RUSTFS_ENDPOINT"],
    "AWS_REGION": "us-east-1",
    "AWS_ALLOW_HTTP": "true",
    "aws_conditional_put": "etag",
}

connection = None
cursor = None

try:
    # Step 5: Connect to Postgres
    connection = psycopg.connect(
        host=settings["POSTGRES_HOST"],
        port=settings["POSTGRES_PORT"],
        dbname=settings["POSTGRES_DB"],
        user=settings["POSTGRES_USER"],
        password=settings["POSTGRES_PASSWORD"],
    )

    cursor = connection.cursor()

    # Step 6: Loop all Bronze tables
    for table_name, primary_key in tables:
        bronze_path = "s3://" + settings["RUSTFS_BUCKET"] + "/bronze/" + table_name

        bronze_table = None
        watermark = None

        # Step 7: Get watermark from Bronze
        if DeltaTable.is_deltatable(bronze_path, storage_options):
            bronze_table = DeltaTable(
                bronze_path,
                storage_options=storage_options,
            )

            watermark_table = bronze_table.to_pyarrow_table(
                columns=["updated_timestamp"],
                engine="datafusion",
            )

            watermark_values = [
                value
                for value in watermark_table.column("updated_timestamp").to_pylist()
                if value is not None
            ]

            if watermark_values:
                watermark = max(watermark_values)

        print(table_name, "watermark:", watermark)

        # Step 8: Read changed rows from Postgres
        if watermark is None:
            cursor.execute("SELECT * FROM " + table_name + " ORDER BY " + primary_key)
        else:
            cursor.execute(
                "SELECT * FROM "
                + table_name
                + " WHERE updated_timestamp > %s"
                + " ORDER BY "
                + primary_key,
                (watermark,),
            )

        rows = cursor.fetchall()
        column_names = [column.name for column in cursor.description]

        print("Read", table_name, ":", len(rows), "changed rows")

        if not rows:
            print("No changes for", table_name)
            continue

        # Step 9: Convert rows to PyArrow table
        # zip(*rows) converts rows into columns
        columns = list(zip(*rows))
        arrow_table = pa.table(columns, names=column_names)

        # Step 10: Write snapshot or merge changes
        if bronze_table is None:
            write_deltalake(
                bronze_path,
                arrow_table,
                mode="overwrite",
                storage_options=storage_options,
            )

            print("Bronze snapshot written:", bronze_path)

        else:
            # Match Bronze schema before merge

            arrow_table = arrow_table.cast(pa.schema(bronze_table.schema().to_arrow()))
            merge_result = (
                bronze_table.merge(
                    source=arrow_table,
                    predicate=("source." + primary_key + " = target." + primary_key),
                    source_alias="source",
                    target_alias="target",
                )
                .when_matched_update_all()
                .when_not_matched_insert_all()
                .execute()
            )

            print("Bronze merged:", bronze_path)
            print("Inserted:", merge_result["num_target_rows_inserted"])
            print("Updated:", merge_result["num_target_rows_updated"])

except Exception as error:
    print("Error:", error)

    if connection:
        connection.rollback()

finally:
    if cursor:
        cursor.close()

    if connection:
        connection.close()
