"""Add isolated flood national geospatial and hydrological foundation schema (FL-1)."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "fl_0001_flood_geography"
down_revision = "0010_terrain_raster_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("0011_flood_geography_foundation.sql")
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
            "Flood geography downgrade requires an isolated test database."
        )
    if connection.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM flood.flood_provinces) "
            "OR EXISTS (SELECT 1 FROM flood.flood_terrain_assets)"
        )
    ):
        raise RuntimeError("Flood geography downgrade requires empty flood tables.")
    op.execute("DROP SCHEMA IF EXISTS flood CASCADE;")
