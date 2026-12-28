"""TSUNAMI-3: Tsunami Source Characterization Additive Migration.

Explicit dependency chain:
  ts_0004_ts2_historical_inventory -> ts_0005_ts3_source_characterization
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "ts_0005_ts3_source_characterization"
down_revision = "ts_0004_ts2_historical_inventory"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("ts_0005_ts3_source_characterization.sql")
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
        raise RuntimeError("TSUNAMI-3 downgrade requires an isolated test database.")
    for tbl in (
        "tsunami_nonseismic_source_gaps",
        "tsunami_source_sensitivity_runs",
        "tsunami_deformation_runs",
        "tsunami_fault_scenarios",
        "tsunami_seismic_sources",
    ):
        op.execute(f"DROP TABLE IF EXISTS tsunami.{tbl} CASCADE")
