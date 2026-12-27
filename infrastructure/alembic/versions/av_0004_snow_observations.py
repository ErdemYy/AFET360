"""AVALANCHE-3: National Snow Cover, Climatology, SWE & Satellite Observation Schema.

Revision ID: av_0004_snow_observations
Revises: av_0003_historical_inventory
Create Date: 2026-12-27
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "av_0004_snow_observations"
down_revision = "av_0003_historical_inventory"
branch_labels = None
depends_on = None

SQL_PATH = Path(__file__).with_suffix(".sql")


def upgrade() -> None:
    op.get_bind().exec_driver_sql(SQL_PATH.read_text(encoding="utf-8"))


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
            "AVALANCHE-3 snow observations downgrade requires an isolated test database."
        )
    tables = (
        "avalanche_snow_historical_matches",
        "avalanche_snow_data_quality",
        "avalanche_snow_source_comparisons",
        "avalanche_wet_snow_feasibility",
        "avalanche_snowline_estimates",
        "avalanche_snow_elevation_bands",
        "avalanche_snow_swe_summaries",
        "avalanche_snow_climatology",
        "avalanche_snow_cover_summaries",
        "avalanche_snow_observation_assets",
        "avalanche_snow_satellite_scenes",
        "avalanche_snow_source_products",
    )
    for tbl in tables:
        op.execute(f"DROP TABLE IF EXISTS avalanche.{tbl} CASCADE;")
