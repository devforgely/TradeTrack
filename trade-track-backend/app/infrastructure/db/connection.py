"""Apply the market-data schema."""

from pathlib import Path

import psycopg

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def connect(database_url: str) -> psycopg.Connection:
    return psycopg.connect(database_url, connect_timeout=2)


def ensure_schema(database_url: str) -> None:
    script = SCHEMA_PATH.read_text(encoding="utf-8")
    statements = [part.strip() for part in script.split(";") if part.strip()]
    with connect(database_url) as conn:
        for statement in statements:
            conn.execute(statement)
