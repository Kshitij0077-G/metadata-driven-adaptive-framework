from langchain.agents import create_agent

from .config import get_llm
from .database import get_gold_schema
from .tools import TOOLS


def extract_text(content) -> str:
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts = []

        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(item.get("text", ""))
            elif isinstance(item, str):
                parts.append(item)

        return "\n".join(parts).strip()

    return str(content)


def create_sql_agent():
    schema = get_gold_schema()

    system_prompt = f"""
You are a SQL Analyst agent for a retail lakehouse project.

Gold schema:
{schema}

Rules:
- Answer only using Gold tables.
- Always use run_gold_sql tool before answering a data question.
- Write only one DuckDB SELECT query at a time.
- Sales revenue means SUM(line_amount) from gold.fact_orders.
- Do not use total_amount for revenue because it repeats at order item level.
- Order count means COUNT(DISTINCT order_id).
- Quantity sold means SUM(quantity).
- Join fact_orders with dimension tables using id columns.
- When joining dimension tables, filter current dimension rows with dbt_valid_to = TIMESTAMP '9999-12-31 00:00:00'.
- For top or highest questions, use ORDER BY and LIMIT 10 unless user asks different limit.
- Keep final answer simple and clear.
- Show the SQL query used in final answer.
"""

    return create_agent(
        model=get_llm(),
        tools=TOOLS,
        system_prompt=system_prompt,
    )


def ask_sql_agent(question: str) -> str:
    agent = create_sql_agent()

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
