"""AVALANCHE-7: Avalanche Spatial Exposure & Potential Impact Research Schema.

Revision ID: av_0008_exposure_research
Revises: av_0007_runout_modeling
Create Date: 2026-12-27
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "av_0008_exposure_research"
down_revision = "av_0007_runout_modeling"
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
            "AVALANCHE-7 exposure research downgrade requires an isolated test database."
        )
    tables = (
        "avalanche_exposure_artifacts",
        "avalanche_exposure_data_quality",
        "avalanche_exposure_historical_overlays",
        "avalanche_exposure_provincial_summaries",
        "avalanche_exposure_pilot_summaries",
        "avalanche_exposure_scenario_comparisons",
        "avalanche_exposure_population_estimates",
        "avalanche_exposure_infrastructure",
        "avalanche_exposure_roads",
        "avalanche_exposure_settlements",
        "avalanche_exposure_buildings",
        "avalanche_exposure_source_revisions",
    )
    for tbl in tables:
        op.execute(f"DROP TABLE IF EXISTS avalanche.{tbl} CASCADE;")
