"""Provision the local operational worker login after the reviewed migration."""

import secrets
import subprocess
import sys

from psycopg import sql
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from afet360_api.config import get_settings
from afet360_api.operational.runtime import ROOT, WORKER_ROLE, WORKER_SECRET, create_worker_engine
from scripts.science_db import database_engine


def provision() -> None:
    if not WORKER_SECRET.parent.is_dir() or subprocess.run(
        ["git", "check-ignore", "--no-index", "--quiet", "--", str(WORKER_SECRET.relative_to(ROOT))],
        cwd=ROOT, check=False,
    ).returncode != 0:
        raise ValueError("Expected an ignored local secret directory")
    owner = database_engine(owner=True)
    try:
        with owner.begin() as connection:
            if not connection.scalar(text("SELECT to_regclass('operational.jobs') IS NOT NULL")):
                raise ValueError("Apply the operational migration first")
            try:
                with WORKER_SECRET.open("x", encoding="ascii") as handle:
                    handle.write(secrets.token_hex(32))
            except FileExistsError:
                pass
            password = WORKER_SECRET.read_bytes().strip()
            if len(password) != 64 or any(c not in b"0123456789abcdef" for c in password):
                raise ValueError("Invalid worker credential format")
            existing = create_worker_engine(get_settings())
            try:
                with existing.connect() as worker:
                    if worker.scalar(text("SELECT current_user")) == WORKER_ROLE:
                        return
            except SQLAlchemyError:
                pass
            finally:
                existing.dispose()
            pg = connection.connection.driver_connection
            verifier = pg.pgconn.encrypt_password(password, WORKER_ROLE.encode(), b"scram-sha-256")
            with pg.cursor() as cursor:
                cursor.execute(sql.SQL("ALTER ROLE {} LOGIN PASSWORD {}").format(
                    sql.Identifier(WORKER_ROLE), sql.Literal(verifier.decode("ascii")),
                ))
    finally:
        owner.dispose()

    worker = create_worker_engine(get_settings())
    try:
        with worker.connect() as connection:
            if connection.scalar(text("SELECT current_user")) != WORKER_ROLE:
                raise ValueError("Operational worker login failed")
    finally:
        worker.dispose()


if __name__ == "__main__":
    try:
        provision()
    except (OSError, ValueError, SQLAlchemyError):
        sys.exit("Could not provision the local worker login. Check migration and local configuration.")
    print("Operational worker login verified.")
