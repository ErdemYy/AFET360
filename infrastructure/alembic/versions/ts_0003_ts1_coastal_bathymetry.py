"""TSUNAMI-1: National Coastal Geography, Real Bathymetry, Coastal DEM & Vertical Datum Additive Migration.

Explicit dependency chain:
  av_0009_model_verification -> ts_0001_foundation -> ts_0002_ts0r_hardening -> ts_0003_ts1_coastal_bathymetry
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "ts_0003_ts1_coastal_bathymetry"
down_revision = "ts_0002_ts0r_hardening"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("ts_0003_ts1_coastal_bathymetry.sql")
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
        raise RuntimeError("TSUNAMI-1 downgrade requires an isolated test database.")
    for tbl in (
        "tsunami_coastal_profiles",
        "tsunami_national_coverage_matrix",
        "tsunami_nearshore_adequacy",
        "tsunami_bathymetry_comparisons",
        "tsunami_grid_supports",
        "tsunami_dem_tiles",
        "tsunami_raster_catalog",
        "tsunami_province_coastline_links",
        "tsunami_marine_systems",
        "tsunami_coastal_segments",
    ):
        op.execute(f"DROP TABLE IF EXISTS tsunami.{tbl} CASCADE")
