"""Add immutable raster dataset, asset, and grid terrain summary tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "0010_terrain_raster_foundation"
down_revision = "0009_geospatial_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("0010_terrain_raster_foundation.sql")
        .read_text(encoding="utf-8")
    )


def downgrade() -> None:
    connection = op.get_bind()
    database = connection.scalar(text("SELECT current_database()"))
    if not (
        isinstance(database, str)
        and database.startswith("afet360_test_")
        and op.get_context().config.attributes.get("isolated_database") == database
    ):
        raise RuntimeError("Terrain downgrade requires an isolated test database.")
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM science.raster_datasets)")
    ):
        raise RuntimeError("Terrain downgrade requires an empty terrain catalog.")
    op.execute("""
        DROP TABLE science.grid_terrain_summaries, science.raster_assets, science.raster_datasets;
    """)
