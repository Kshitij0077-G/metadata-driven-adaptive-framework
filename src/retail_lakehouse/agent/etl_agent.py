from langchain.agents import create_agent

from .config import get_llm
from .database import get_gold_schema
from .sql_agent import extract_text
from .tools import TOOLS

PIPELINE_CONTEXT = """
Project: Retail Lakehouse AI Agent

Architecture:
PostgreSQL source database
-> ingestion / CDC placeholder in Airflow
-> Bronze layer in lakehouse storage
-> Silver technical layer using dbt
-> Silver business layer using dbt
-> dbt snapshots for slowly changing dimensions
-> Gold star schema using dbt
-> AI Agent using Gemini, LangChain, and LangGraph

Silver technical tables:
silver_t.customers_t
silver_t.employees_t
silver_t.order_items_t
silver_t.orders_t
silver_t.products_t
silver_t.stores_t

Silver business table:
silver_b.obt_b

Gold tables:
gold.fact_orders
gold.dim_customers
gold.dim_employees
gold.dim_orders
gold.dim_products
gold.dim_stores

Airflow DAG: orchestrate
Airflow tasks:
1. ingest_cdc
2. clean_target
3. source_freshness
4. silver_technical
5. silver_technical_tests
6. silver_business
7. silver_business_tests
8. gold_ephemeral
9. gold_dimensions
10. gold_facts

Task meaning:
gold_dimensions task runs dbt snapshot for Gold dimension tables.
gold_facts task runs dbt model fact_orders for Gold fact table.

Important facts:
fact_orders grain is one row per order item.
fact_orders row count verified as 300513.
Revenue should use SUM(line_amount).
Order count should use COUNT(DISTINCT order_id).
Dimension tables contain dbt snapshot columns like dbt_valid_from and dbt_valid_to.
Current dimension row means dbt_valid_to = TIMESTAMP '9999-12-31 00:00:00'.
"""


def create_etl_agent():
    schema = get_gold_schema()

    system_prompt = f"""
You are an ETL Analyst agent for a retail lakehouse project.

Pipeline context:
{PIPELINE_CONTEXT}

Gold schema:
{schema}

Rules:
- Answer pipeline, dbt, Airflow, lineage, data quality, and table design questions.
- Use run_gold_sql tool when user asks for counts or data verification.
- Write only one DuckDB SELECT query at a time.
- Do not invent tables, tasks, or columns outside given context.
- If information is not available, clearly say it is not available in current project context.
- Keep answer simple, short, and clear.
- Use simple example when helpful.
"""

    return create_agent(
        model=get_llm(),
        tools=TOOLS,
        system_prompt=system_prompt,
    )


def ask_etl_agent(question: str) -> str:
    agent = create_etl_agent()

    result = agent.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": question,
                }
            ]
        }
    )

    return extract_text(result["messages"][-1].content)
