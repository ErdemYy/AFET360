"""Add isolated LS-1 Landslide national geography and source foundation tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "ls_0001_landslide_foundation"
down_revision = "0010_terrain_raster_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("ls_0001_landslide_foundation.sql")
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
        raise RuntimeError(
            "Landslide foundation downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM landslide.landslide_source_registry)")
    ):
        raise RuntimeError(
            "Landslide foundation downgrade requires an empty source registry."
        )
    op.execute(
        """
        DROP TABLE landslide.landslide_province_basin_crosswalk,
                   landslide.landslide_provinces,
                   landslide.landslide_source_revisions,
                   landslide.landslide_source_registry;
        DROP SCHEMA landslide;
        """
    )
