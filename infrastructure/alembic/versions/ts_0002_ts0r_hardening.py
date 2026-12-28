"""TSUNAMI-0R: Scientific Contract Hardening Additive Migration.

Explicit dependency chain:
  av_0009_model_verification -> ts_0001_foundation -> ts_0002_ts0r_hardening
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "ts_0002_ts0r_hardening"
down_revision = "ts_0001_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("ts_0002_ts0r_hardening.sql")
        .read_text(encoding="utf-8")
    )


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
            "TSUNAMI-0R hardening downgrade requires an isolated test database."
        )
    op.execute(
        "DROP TABLE IF EXISTS tsunami.tsunami_vertical_datum_transformations CASCADE"
    )
    op.execute(
        """
        ALTER TABLE tsunami.tsunami_historical_events
            DROP CONSTRAINT IF EXISTS chk_ts_event_no_eq_only_verification,
            DROP CONSTRAINT IF EXISTS chk_ts_event_mag_pair,
            DROP CONSTRAINT IF EXISTS chk_ts_event_ancient_calendar,
            DROP COLUMN IF EXISTS event_month,
            DROP COLUMN IF EXISTS event_day,
            DROP COLUMN IF EXISTS calendar_system,
            DROP COLUMN IF EXISTS year_numbering_system,
            DROP COLUMN IF EXISTS verification_evidence_json,
            DROP COLUMN IF EXISTS source_latitude_deg,
            DROP COLUMN IF EXISTS source_longitude_deg,
            DROP COLUMN IF EXISTS observation_latitude_deg,
            DROP COLUMN IF EXISTS observation_longitude_deg,
            DROP COLUMN IF EXISTS sea_level_anomaly_m,
            DROP COLUMN IF EXISTS drawdown_m;
        """
    )
    op.execute(
        """
        ALTER TABLE tsunami.tsunami_source_registry
            DROP COLUMN IF EXISTS access_statuses_json;
        """
    )
    op.execute(
        """
        ALTER TABLE tsunami.tsunami_coastal_units
            DROP COLUMN IF EXISTS classification_status;
        """
    )
