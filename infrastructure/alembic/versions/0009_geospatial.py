"""Add immutable research geometry lineage and point associations."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "0009_geospatial_foundation"
down_revision = "0008_historical_acquisition"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("0009_geospatial_foundation.sql")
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
        raise RuntimeError("Geospatial downgrade requires an isolated test database.")
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM science.reference_boundaries)")
    ):
        raise RuntimeError("Geospatial downgrade requires an empty geospatial catalog.")
    op.execute("""
        DROP TRIGGER managed_grid_cells ON science.spatial_cells;
        DROP FUNCTION science.restrict_managed_cell_insert();
        DROP TABLE science.spatial_associations, science.grid_cell_metrics,
            science.grid_manifests, science.aoi_manifests, science.reference_boundaries;
        ALTER TABLE science.spatial_cells DROP CONSTRAINT uq_cell_grid_id;
    """)
