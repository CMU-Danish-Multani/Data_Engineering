"""Request-scoped, read-only database transactions."""

from fastapi import Request
from sqlalchemy import text


def get_connection(request: Request):
    with request.app.state.engine.connect() as connection:
        with connection.begin():
            connection.execute(text("SET TRANSACTION READ ONLY"))
            connection.execute(text("SET LOCAL statement_timeout = '15s'"))
            yield connection


def rows(connection, sql, **params):
    return [dict(row) for row in connection.execute(text(sql), params).mappings()]
