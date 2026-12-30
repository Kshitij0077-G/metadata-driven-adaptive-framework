from airflow.sdk import dag, task
from airflow.providers.standard.operators.bash import BashOperator


@dag
def orchestrate():
    @task
    def ingest_cdc():
        return "CDC data ingested"

    clean_target = BashOperator(
        task_id="clean_target",
        bash_command="cd /opt/airflow/retail_lakehouse && dbt clean --profiles-dir /opt/airflow/config",
    )

    source_freshness = BashOperator(
        task_id="source_freshness",
        bash_command="cd /opt/airflow/retail_lakehouse && dbt source freshness --profiles-dir /opt/airflow/config",
    )

    silver_technical = BashOperator(
        task_id="silver_technical",
        bash_command="cd /opt/airflow/retail_lakehouse && dbt run --select path:models/silver_t --profiles-dir /opt/airflow/config",
    )

    silver_technical_tests = BashOperator(
        task_id="silver_technical_tests",
        bash_command="cd /opt/airflow/retail_lakehouse && dbt test --select path:models/silver_t --profiles-dir /opt/airflow/config",
    )

    silver_business = BashOperator(
        task_id="silver_business",
        bash_command="cd /opt/airflow/retail_lakehouse && dbt run --select path:models/silver_b --profiles-dir /opt/airflow/config",
    )

    silver_business_tests = BashOperator(
        task_id="silver_business_tests",
        bash_command="cd /opt/airflow/retail_lakehouse && dbt test --select obt_b --profiles-dir /opt/airflow/config",
    )

    gold_ephemeral = BashOperator(
        task_id="gold_ephemeral",
        bash_command="cd /opt/airflow/retail_lakehouse && dbt run --select path:models/gold/ephemeral --profiles-dir /opt/airflow/config",
    )

    gold_dimensions = BashOperator(
        task_id="gold_dimensions",
        bash_command="cd /opt/airflow/retail_lakehouse && dbt snapshot --profiles-dir /opt/airflow/config",
    )

    gold_facts = BashOperator(
        task_id="gold_facts",
        bash_command="cd /opt/airflow/retail_lakehouse && dbt run --select fact_orders --profiles-dir /opt/airflow/config",
    )

    gold_fact_tests = BashOperator(
        task_id="gold_fact_tests",
        bash_command="cd /opt/airflow/retail_lakehouse && dbt test --select fact_orders --profiles-dir /opt/airflow/config",
    )

    (
        ingest_cdc()
        >> clean_target
        >> source_freshness
        >> silver_technical
        >> silver_technical_tests
        >> silver_business
        >> silver_business_tests
        >> gold_ephemeral
        >> gold_dimensions
        >> gold_facts
        >> gold_fact_tests
    )


orchestrate()
