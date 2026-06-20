"""Read-only database access.

Safety is deliberate: only a single SELECT (or WITH ... SELECT) statement is
allowed, so a generated query can never modify the database.
"""
import sqlite3

from src.config import DB_PATH

_FORBIDDEN = {
    "insert", "update", "delete", "drop", "alter", "create",
    "replace", "truncate", "attach", "detach", "pragma", "vacuum",
}


def get_connection() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


def get_schema() -> str:
    """Return the CREATE TABLE statements, used as context for the LLM."""
    con = get_connection()
    try:
        rows = con.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND sql IS NOT NULL"
        ).fetchall()
    finally:
        con.close()
    return ";\n\n".join(r[0] for r in rows) + ";"


def is_safe_select(sql: str) -> bool:
    stripped = sql.strip().rstrip(";").strip()
    lowered = stripped.lower()
    if not (lowered.startswith("select") or lowered.startswith("with")):
        return False
    if ";" in stripped:  # block stacked statements
        return False
    tokens = set(lowered.replace("(", " ").replace(")", " ").split())
    return tokens.isdisjoint(_FORBIDDEN)


def run_select(sql: str):
    """Run a read-only SELECT and return (columns, rows)."""
    if not is_safe_select(sql):
        raise ValueError("Only a single read-only SELECT statement is allowed.")
    con = get_connection()
    try:
        cursor = con.execute(sql)
        columns = [d[0] for d in cursor.description]
        rows = cursor.fetchall()
    finally:
        con.close()
    return columns, rows
