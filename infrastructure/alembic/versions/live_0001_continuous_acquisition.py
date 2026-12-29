"""LIVE-1: Common Persistent Live Multi-Hazard Acquisition Schema (`live`)."""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "live_0001_continuous_acquisition"
down_revision = "int_0002_permissions_and_audit"
branch_labels = None
depends_on = None

SQL_PATH = Path(__file__).with_suffix(".sql")


def upgrade() -> None:
    op.execute(SQL_PATH.read_text(encoding="utf-8"))


def downgrade() -> None:
    connection = op.get_bind()
    database = connection.scalar(text("SELECT current_database()"))
    cfg = op.get_context().config
    if not (
        isinstance(database, str)
        and database.startswith("afet360_test_")
        and cfg is not None
        and cfg.attributes.get("isolated_database") == database
    ):
        raise RuntimeError(
            "LIVE-1 downgrade requires an isolated test database."
        )
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_live_ingestor') THEN
                REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA live FROM afet360_live_ingestor;
                REVOKE ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA live FROM afet360_live_ingestor;
                REVOKE USAGE ON SCHEMA live FROM afet360_live_ingestor;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
                REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA live FROM afet360_app;
                REVOKE USAGE ON SCHEMA live FROM afet360_app;
            END IF;
        END
        $$;

        DROP TABLE IF EXISTS live.acquisition_manifests;
        DROP TABLE IF EXISTS live.quarantine;
        DROP TABLE IF EXISTS live.worker_leases;
        DROP TABLE IF EXISTS live.scheduler_job_state;
        DROP TABLE IF EXISTS live.source_health;
        DROP TABLE IF EXISTS live.provider_forecasts;
        DROP TABLE IF EXISTS live.observation_revisions;
        DROP TABLE IF EXISTS live.normalized_observations;
        DROP TABLE IF EXISTS live.acquisition_runs;
        DROP TABLE IF EXISTS live.source_registry_revisions;
        DROP FUNCTION IF EXISTS live.prevent_append_only_mutation();
        DROP SCHEMA IF EXISTS live;
        """
    )
