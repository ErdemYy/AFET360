"""TSUNAMI-6: Coastal Exposure Research Overlay Additive Migration.

Explicit dependency chain:
  ts_0007_ts5_coastal_inundation -> ts_0008_ts6_coastal_exposure
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "ts_0008_ts6_coastal_exposure"
down_revision = "ts_0007_ts5_coastal_inundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("ts_0008_ts6_coastal_exposure.sql")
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
        raise RuntimeError("TSUNAMI-6 downgrade requires an isolated test database.")
    for tbl in (
        "tsunami_exposure_source_licenses",
        "tsunami_exposure_osm_inventory",
        "tsunami_exposure_provincial_buffers",
        "tsunami_exposure_pilot_summaries",
    ):
        op.execute(f"DROP TABLE IF EXISTS tsunami.{tbl} CASCADE")
