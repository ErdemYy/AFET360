"""AVALANCHE-1: National Geography, Terrain Derivatives, Land Cover & AV-0R Contract Parity.

Explicit dependency chain:
  av_0001_foundation -> av_0002_national_terrain
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "av_0002_national_terrain"
down_revision = "av_0001_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("av_0002_national_terrain.sql")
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
            "AVALANCHE-1 terrain downgrade requires an isolated test database."
        )
    for tbl in (
        "avalanche_terrain_qa_runs",
        "avalanche_coverage_assessments",
        "avalanche_artifact_provenance",
        "avalanche_province_terrain_summaries",
        "avalanche_land_cover_summaries",
        "avalanche_terrain_derivatives",
        "avalanche_province_tile_crosswalk",
        "avalanche_terrain_tiles",
        "avalanche_mountain_domains",
        "avalanche_provinces",
    ):
        op.execute(f"DROP TABLE IF EXISTS avalanche.{tbl} CASCADE")
