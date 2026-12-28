from pathlib import Path

import psycopg

# Step 1: Project paths
# parents[3] = main project folder
project_folder = Path(__file__).resolve().parents[3]
env_file = project_folder / ".env"
data_folder = project_folder / "data" / "raw"

# Step 2: Read settings from .env
settings = {}

for line in env_file.read_text(encoding="utf-8").splitlines():
    if "=" in line:
        key, value = line.split("=", 1)
        settings[key] = value

# Step 3: CSV file -> table mapping
csv_files = {
    "stores.csv": "stores",
    "employees.csv": "employees",
    "customers.csv": "customers",
    "products.csv": "products",
    "orders.csv": "orders",
    "order_items.csv": "order_items",
}

# Start with empty connection and cursor
connection = None
cursor = None

try:
    # Step 4: Connect to Postgres
    connection = psycopg.connect(
        host=settings["POSTGRES_HOST"],
        port=settings["POSTGRES_PORT"],
        dbname=settings["POSTGRES_DB"],
        user=settings["POSTGRES_USER"],
        password=settings["POSTGRES_PASSWORD"],
    )

    cursor = connection.cursor()

    # Step 5: Load CSV files one by one
    for csv_file, table_name in csv_files.items():
        csv_path = data_folder / csv_file

        print("Loading", csv_file, "into", table_name, "...")

        file = open(csv_path, "rb")

        # COPY = fast bulk load, HEADER true = skip header row
        copy_sql = "COPY " + table_name + " FROM STDIN WITH (FORMAT CSV, HEADER true)"

        with cursor.copy(copy_sql) as copy:
            copy.write(file.read())

        file.close()

        # Save data permanently
        connection.commit()

        # Verify row count
        cursor.execute("SELECT COUNT(*) FROM " + table_name)
        row_count = cursor.fetchone()[0]

        print("Loaded", table_name, ":", row_count, "rows")

    print("All data loaded successfully")

except Exception as error:
    # Runs only if any error happens in try block
    print("Error:", error)

    if connection:
        connection.rollback()

finally:
    # Runs always, success or error
    if cursor:
        cursor.close()

    if connection:
        connection.close()
