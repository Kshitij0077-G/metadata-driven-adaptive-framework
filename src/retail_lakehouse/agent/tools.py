import json

from langchain.tools import tool

from .database import get_gold_schema, run_read_only_query


@tool
def gold_schema() -> str:
    """Return the Gold layer table schema for writing SQL queries."""
    return get_gold_schema()


@tool
def run_gold_sql(sql: str) -> str:
    """Run one safe read-only SELECT query on Gold tables and return rows as JSON."""
    try:
        rows = run_read_only_query(sql)
    except Exception as error:
        return f"SQL error: {error}"

    return json.dumps(rows, default=str)


TOOLS = [gold_schema, run_gold_sql]
