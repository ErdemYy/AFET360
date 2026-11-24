"""Create a disposable Phase 1C database with the same migrations as development."""

from collections.abc import Iterator
from contextlib import contextmanager
from uuid import uuid4

from alembic import command
from psycopg import sql
from sqlalchemy import Engine

from .science_db import database_engine, migration_config


@contextmanager
def isolated_database(*, migrate: bool = True) -> Iterator[tuple[str, Engine, Engine]]:
    name = f"afet360_test_{uuid4().hex}"
    server = database_engine(owner=True)
    owner = database_engine(owner=True, isolated_database=name)
    app = database_engine(isolated_database=name)
    created = False
    try:
        with server.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
            with connection.connection.driver_connection.cursor() as cursor:
                cursor.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(name)))
                created = True
        if migrate:
            with owner.begin() as connection:
                connection.exec_driver_sql("CREATE EXTENSION postgis WITH SCHEMA public")
                command.upgrade(migration_config(connection, name), "head")
        yield name, owner, app
    finally:
        owner.dispose()
        app.dispose()
        try:
            if created:
                with server.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
                    with connection.connection.driver_connection.cursor() as cursor:
                        cursor.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
        finally:
            server.dispose()
