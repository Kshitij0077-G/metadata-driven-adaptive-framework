import re

import duckdb

from .config import DUCKDB_PATH

BLOCKED_KEYWORDS = {
    "insert",
    "update",
    "delete",
    "drop",
    "alter",
    "create",
    "copy",
    "attach",
    "detach",
    "pragma",
    "call",
    "install",
    "load",
    "export",
    "replace",
    "truncate",
    "vacuum",
    "checkpoint",
}


def _connect():
    return duckdb.connect(str(DUCKDB_PATH), read_only=True)


def list_gold_tables() -> list[str]:
    with _connect() as con:
        rows = con.execute("""
            select table_name
            from information_schema.tables
            where table_schema = 'gold'
            order by table_name
            """).fetchall()

    return [row[0] for row in rows]


def get_gold_schema() -> str:
    with _connect() as con:
        rows = con.execute("""
            select table_name, column_name, data_type
            from information_schema.columns
            where table_schema = 'gold'
            order by table_name, ordinal_position
            """).fetchall()

    schema = {}

    for table_name, column_name, data_type in rows:
        schema.setdefault(table_name, []).append(f"{column_name} {data_type}")

    lines = []

    for table_name, columns in schema.items():
        lines.append(f"gold.{table_name}({', '.join(columns)})")

    return "\n".join(lines)


def validate_read_only_sql(sql: str) -> str:
    cleaned = sql.strip().rstrip(";").strip()
    lowered = cleaned.lower()

    if not (lowered.startswith("select") or lowered.startswith("with")):
        raise ValueError("Only SELECT queries are allowed.")

    if ";" in cleaned:
        raise ValueError("Only one SQL query is allowed.")

    words = set(re.findall(r"\b[a-z_]+\b", lowered))
    blocked = words.intersection(BLOCKED_KEYWORDS)

    if blocked:
        raise ValueError(f"Blocked SQL keyword found: {', '.join(sorted(blocked))}")

    return cleaned


def run_read_only_query(sql: str, limit: int = 100) -> list[dict]:
    cleaned_sql = validate_read_only_sql(sql)

    with _connect() as con:
        cursor = con.execute(cleaned_sql)
        columns = [column[0] for column in cursor.description]
        rows = cursor.fetchmany(limit)

    return [dict(zip(columns, row)) for row in rows]
