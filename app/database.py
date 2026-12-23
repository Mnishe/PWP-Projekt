import os
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated

import psycopg
from fastapi import Depends
from psycopg.rows import dict_row


def connect():
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("Ustaw DATABASE_URL przed uruchomieniem WeatherWise.")
    return psycopg.connect(database_url, row_factory=dict_row, connect_timeout=5)


def get_db() -> Iterator[psycopg.Connection]:
    with connect() as connection:
        yield connection


Database = Annotated[psycopg.Connection, Depends(get_db, scope="function")]


def initialize_database() -> None:
    schema = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
    with connect() as connection:
        connection.execute("SELECT pg_advisory_xact_lock(74203021)")
        connection.execute(schema.read_text(encoding="utf-8"))


if __name__ == "__main__":
    initialize_database()
    print("Schemat WeatherWise jest gotowy.")
