"""TSUNAMI-5: Coastal Inundation Readiness & Connected Screening Additive Migration.

Explicit dependency chain:
  ts_0006_ts4_wave_propagation -> ts_0007_ts5_coastal_inundation
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "ts_0007_ts5_coastal_inundation"
down_revision = "ts_0006_ts4_wave_propagation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("ts_0007_ts5_coastal_inundation.sql")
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
        raise RuntimeError("TSUNAMI-5 downgrade requires an isolated test database.")
    for tbl in (
        "tsunami_inundation_sensitivity_design",
        "tsunami_connected_screening_runs",
        "tsunami_inundation_pilot_blocks",
        "tsunami_inundation_readiness_gates",
    ):
        op.execute(f"DROP TABLE IF EXISTS tsunami.{tbl} CASCADE")
