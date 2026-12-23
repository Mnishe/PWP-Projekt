import os
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated

import psycopg
from fastapi import Depends, HTTPException
from psycopg.rows import dict_row

from app.services.sample_data import SAMPLE_LOCATIONS


def connect():
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise psycopg.OperationalError("Ustaw DATABASE_URL przed uruchomieniem WeatherWise.")
    return psycopg.connect(database_url, row_factory=dict_row, connect_timeout=5)


def get_db() -> Iterator[psycopg.Connection]:
    try:
        with connect() as connection:
            yield connection
    except psycopg.OperationalError as error:
        raise HTTPException(status_code=503, detail="Baza danych jest niedostępna.") from error


Database = Annotated[psycopg.Connection, Depends(get_db, scope="function")]


def initialize_database() -> None:
    schema = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
    with connect() as connection:
        connection.execute("SELECT pg_advisory_xact_lock(74203021)")
        connection.execute(schema.read_text(encoding="utf-8"))
        with connection.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO locations (name, country_code, latitude, longitude, timezone)
                VALUES (%(name)s, %(country_code)s, %(latitude)s, %(longitude)s, 'Europe/Warsaw')
                ON CONFLICT (latitude, longitude) DO NOTHING
                """,
                SAMPLE_LOCATIONS.values(),
            )


if __name__ == "__main__":
    initialize_database()
    print("Schemat WeatherWise jest gotowy.")
