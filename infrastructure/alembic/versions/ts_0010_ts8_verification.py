"""TSUNAMI-8: Scientific Verification & Uncertainty Additive Migration.

Explicit dependency chain:
  ts_0009_ts7_monitoring_ready -> ts_0010_ts8_verification
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "ts_0010_ts8_verification"
down_revision = "ts_0009_ts7_monitoring_ready"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("ts_0010_ts8_verification.sql")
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
        raise RuntimeError("TSUNAMI-8 downgrade requires an isolated test database.")
    for tbl in (
        "tsunami_ml_readiness_matrix",
        "tsunami_uncertainty_decomposition",
        "tsunami_observation_match_metrics",
        "tsunami_verification_classes",
    ):
        op.execute(f"DROP TABLE IF EXISTS tsunami.{tbl} CASCADE")
