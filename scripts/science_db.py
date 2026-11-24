"""Apply the reviewed migration to the existing AFET360 loopback database."""
import argparse
import json
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, Engine, create_engine, text
from sqlalchemy.engine import make_url

from afet360_api.config import get_settings

ROOT = Path(__file__).resolve().parents[1]


def database_engine(*, owner: bool = False, isolated_database: str | None = None) -> Engine:
    url = make_url(get_settings().database_url.get_secret_value())
    if (
        url.host not in ("127.0.0.1", "localhost", "::1")
        or url.database != "afet360"
        or url.username != "afet360_app"
        or url.port != 55432
    ):
        raise RuntimeError("Expected the Phase 1A loopback database configuration.")
    if owner:
        password = (ROOT / ".local/secrets/db-admin").read_text(encoding="utf-8-sig").strip()
        url = url.set(username="afet360_admin", password=password)
    if isolated_database is not None:
        name_suffix = isolated_database.removeprefix("afet360_test_")
        if isolated_database == name_suffix or len(name_suffix) != 32 or any(
            char not in "0123456789abcdef" for char in name_suffix
        ):
            raise ValueError("Expected an isolated Phase 1B test database name.")
        url = url.set(database=isolated_database)
    return create_engine(url, connect_args={"connect_timeout": 5}, hide_parameters=True)


def migration_config(connection: Connection, isolated_database: str | None = None) -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.attributes["connection"] = connection
    if isolated_database is not None:
        config.attributes["isolated_database"] = isolated_database
    return config


def identity(connection: Connection) -> dict[str, object]:
    return dict(connection.execute(text("""
        SELECT current_database() AS database, oid AS database_oid,
               (SELECT system_identifier::text FROM pg_control_system()) AS instance_id,
               current_setting('server_version') AS postgres, postgis_version() AS postgis,
               (SELECT array_agg(tablename ORDER BY tablename) FROM pg_tables
                WHERE schemaname = 'public' AND tablename <> 'afet360_alembic_version')
                   AS existing_public_tables
        FROM pg_database WHERE datname = current_database()
    """)).mappings().one())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("upgrade", "check", "status"))
    action = parser.parse_args().action
    engine = database_engine(owner=True)
    try:
        with engine.begin() as connection:
            config = migration_config(connection)
            if action == "upgrade":
                before = identity(connection)
                command.upgrade(config, "head")
                after = identity(connection)
                if before != after:
                    raise RuntimeError("Existing database identity or tables changed.")
                print(json.dumps({"before": before, "after": after}))
            if action == "check":
                command.check(config)
            if action == "status":
                print(json.dumps(identity(connection)))
                command.current(config, verbose=True)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
