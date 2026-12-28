"""TSUNAMI-2: Historical Tsunami Inventory, Field Surveys & Sea-Level Observations Additive Migration.

Explicit dependency chain:
  ts_0003_ts1_coastal_bathymetry -> ts_0004_ts2_historical_inventory
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "ts_0004_ts2_historical_inventory"
down_revision = "ts_0003_ts1_coastal_bathymetry"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("ts_0004_ts2_historical_inventory.sql")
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
        raise RuntimeError("TSUNAMI-2 downgrade requires an isolated test database.")
    for tbl in (
        "tsunami_historical_atlas_summary",
        "tsunami_sea_level_observations",
        "tsunami_sea_level_series_meta",
        "tsunami_sea_level_stations",
        "tsunami_field_survey_records",
        "tsunami_reconciliation_candidates",
    ):
        op.execute(f"DROP TABLE IF EXISTS tsunami.{tbl} CASCADE")
