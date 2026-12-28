from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from .etl_agent import ask_etl_agent
from .sql_agent import ask_sql_agent


class AgentState(TypedDict):
    question: str
    route: str
    answer: str


ETL_KEYWORDS = {
    "airflow",
    "dbt",
    "pipeline",
    "bronze",
    "silver",
    "snapshot",
    "lineage",
    "orchestration",
    "dag",
    "etl",
    "ingestion",
    "cdc",
    "grain",
    "data flow",
    "how does data",
    "which task",
    "gold layer",
    "star schema",
}

SQL_KEYWORDS = {
    "revenue",
    "sales",
    "order",
    "orders",
    "customer",
    "customers",
    "product",
    "products",
    "store",
    "stores",
    "employee",
    "employees",
    "category",
    "top",
    "highest",
    "lowest",
    "total",
    "average",
    "count",
    "quantity",
    "how many",
}


def route_question(state: AgentState) -> AgentState:
    question = state["question"].lower()

    etl_score = sum(1 for keyword in ETL_KEYWORDS if keyword in question)
    sql_score = sum(1 for keyword in SQL_KEYWORDS if keyword in question)

    route = "etl" if etl_score > sql_score else "sql"

    return {"route": route}


def sql_node(state: AgentState) -> AgentState:
    return {"answer": ask_sql_agent(state["question"])}


def etl_node(state: AgentState) -> AgentState:
    return {"answer": ask_etl_agent(state["question"])}


def choose_route(state: AgentState) -> str:
    return state["route"]


def create_graph():
    builder = StateGraph(AgentState)

    builder.add_node("router", route_question)
    builder.add_node("sql", sql_node)
    builder.add_node("etl", etl_node)

    builder.add_edge(START, "router")
    builder.add_conditional_edges(
        "router",
        choose_route,
        {
            "sql": "sql",
            "etl": "etl",
        },
    )
    builder.add_edge("sql", END)
    builder.add_edge("etl", END)

    return builder.compile()


def ask_agent(question: str) -> dict:
    graph = create_graph()

    result = graph.invoke(
        {
            "question": question,
            "route": "",
            "answer": "",
        }
    )

    return {
        "route": result["route"],
        "answer": result["answer"],
    }
