from __future__ import annotations

from collections.abc import Generator, Sequence
from typing import Any
from urllib.parse import unquote, urlparse

import pymysql
from pymysql.cursors import DictCursor

from .config import DATABASE_URL


class DatabaseConnection:
    def __init__(self, connection: pymysql.Connection) -> None:
        self._connection = connection

    @staticmethod
    def _mysql_sql(statement: str) -> str:
        return statement.replace("?", "%s")

    def execute(self, statement: str, parameters: Sequence[Any] = ()) -> DictCursor:
        cursor = self._connection.cursor()
        cursor.execute(self._mysql_sql(statement), parameters)
        return cursor

    def executemany(self, statement: str, parameters: Sequence[Sequence[Any]]) -> DictCursor:
        cursor = self._connection.cursor()
        cursor.executemany(self._mysql_sql(statement), parameters)
        return cursor

    def commit(self) -> None:
        self._connection.commit()

    def rollback(self) -> None:
        self._connection.rollback()

    def close(self) -> None:
        self._connection.close()


def connect() -> DatabaseConnection:
    parsed = urlparse(DATABASE_URL)
    if parsed.scheme not in {"mysql", "mysql+pymysql"} or not parsed.hostname or not parsed.path.strip("/"):
        raise ValueError("DATABASE_URL deve ser uma URL mysql:// com host e nome do banco.")
    connection = pymysql.connect(
        host=parsed.hostname,
        port=parsed.port or 3306,
        user=unquote(parsed.username or ""),
        password=unquote(parsed.password or ""),
        database=parsed.path.strip("/"),
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=False,
    )
    return DatabaseConnection(connection)


def get_db() -> Generator[DatabaseConnection, None, None]:
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()
