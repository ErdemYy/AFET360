import asyncio
from datetime import UTC, datetime, timedelta
import os
import sys
from uuid import uuid4

from alembic import command
import httpx
import pytest
from sqlalchemy import create_engine, event, text
from sqlalchemy.exc import DBAPIError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.probe_contracts import (
    AccessState,
    ProbeError,
    ProbeEvidence,
    ProbeName,
)
from afet360_api.operational.readiness import record_probe
from scripts.operations_test_db import isolated_database
from scripts.science_db import migration_config


pytestmark = pytest.mark.skipif(
    os.environ.get("AFET360_RUN_OPERATIONS_DB_TESTS") != "1",
    reason="Explicit opt-in for isolated PostgreSQL integration",
)


def sample(when, *, success):
    return ProbeEvidence(
        source_id=ProbeName.OPEN_METEO,
        correlation_id=uuid4(),
        checked_at=when,
        attempts=1,
        state=AccessState.ACCESS_VERIFIED
        if success
        else AccessState.TEMPORARILY_UNAVAILABLE,
        error=None if success else ProbeError.READ_TIMEOUT,
        http_status=200 if success else None,
        response_bytes=20 if success else None,
        response_format="application/json" if success else None,
        record_count=1 if success else None,
        response_sha256="a" * 64 if success else None,
    )


def test_readiness_registry_acl_and_late_evidence():
    with isolated_database() as (_, owner, app_db):
        worker = create_engine(owner.url, hide_parameters=True)

        @event.listens_for(worker, "connect")
        def assume_role(connection, _record):
            with connection.cursor() as cursor:
                cursor.execute("SET ROLE afet360_ops_worker")
            connection.commit()

        now = datetime.now(UTC)
        try:
            assert record_probe(worker, sample(now, success=False))
            assert record_probe(
                worker, sample(now - timedelta(seconds=3), success=True)
            )
            assert not record_probe(
                worker, sample(now - timedelta(seconds=4), success=True)
            )
        finally:
            worker.dispose()
        with app_db.begin() as conn, pytest.raises(DBAPIError) as error:
            conn.exec_driver_sql(
                "UPDATE operational.providers SET readiness_probe=NULL"
            )
        assert error.value.orig.sqlstate == "42501"
        with owner.connect() as conn:
            assert conn.scalar(text("SELECT count(*) FROM science.source_revisions")) == 0
            assert conn.scalar(text("SELECT count(*) FROM science.forecast_runs")) == 0
            assert conn.scalar(text("SELECT count(*) FROM operational.jobs")) == 0

        async def check():
            cfg = Settings(
                _env_file=None,
                env="test",
                database_url=app_db.url.render_as_string(hide_password=False),
            )
            app = create_app(cfg)
            async with (
                app.router.lifespan_context(app),
                httpx.AsyncClient(
                    transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1"
                ) as client,
            ):
                path = "/api/v1/operations/providers"
                legacy = await client.get(path)
                assert legacy.status_code == 200 and len(legacy.json()) == 7
                new = await client.get(path + "/readiness")
                assert new.status_code == 200 and len(new.json()) == 19
                assert all(row["collection_status"] == "DISABLED" for row in new.json())
                value = (await client.get(path + "/readiness/open_meteo")).json()
                assert value["access_status"] == "TEMPORARILY_UNAVAILABLE"
                assert value["last_probe"]["error"] == "READ_TIMEOUT"
                assert datetime.fromisoformat(
                    value["last_access_success_at"]
                ) == now - timedelta(seconds=3)
                assert value["last_probe"]["response_sha256"] is None
                assert (
                    "postgresql" not in new.text and "map_key" not in new.text.lower()
                )
                assert (
                    await client.get(path + "/readiness/unregistered")
                ).status_code == 404
                assert (
                    await client.post(path + "/readiness/open_meteo")
                ).status_code == 405
                capabilities = (await client.get("/api/v1/system/capabilities")).json()
                assert (
                    next(
                        x["status"]
                        for x in capabilities
                        if x["id"] == "live_data_sources"
                    )
                    == "DISABLED"
                )

        loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
        asyncio.run(check(), loop_factory=loop_factory)


def test_provider_migration_reversible_in_isolation_and_safe_projection_preserved():
    with isolated_database() as (name, owner, _):
        with owner.begin() as conn:
            config = migration_config(conn, name)
            command.check(config)
            with pytest.raises(RuntimeError, match="isolated test"):
                command.downgrade(migration_config(conn), "0003_operational_foundation")
            command.downgrade(config, "0003_operational_foundation")
            assert not conn.scalar(
                text("""
                SELECT EXISTS (SELECT 1 FROM information_schema.columns
                WHERE table_schema='operational' AND table_name='providers' AND column_name='readiness_probe')
            """)
            )
            command.upgrade(config, "head")
            assert (
                conn.scalar(text("SELECT count(*) FROM operational.provider_status"))
                == 7
            )
            command.check(config)
