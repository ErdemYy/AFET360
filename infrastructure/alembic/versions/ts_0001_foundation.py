"""TSUNAMI-0: Turkiye National Tsunami Research Module Additive Foundation.

Explicit dependency chain:
  av_0009_model_verification -> ts_0001_foundation
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "ts_0001_foundation"
down_revision = "av_0009_model_verification"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__).with_name("ts_0001_foundation.sql").read_text(encoding="utf-8")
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
            "TSUNAMI-0 foundation downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM tsunami.tsunami_historical_events)")
    ):
        raise RuntimeError(
            "TSUNAMI-0 downgrade requires empty tsunami_historical_events table."
        )
    op.execute("DROP SCHEMA IF EXISTS tsunami CASCADE")
