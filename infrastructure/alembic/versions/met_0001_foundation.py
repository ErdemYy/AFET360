"""Add MET-1 national meteorological geography, grid, station, observation, and quality tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "met_0001_foundation"
down_revision = "0010_terrain_raster_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__).with_name("met_0001_foundation.sql").read_text(encoding="utf-8")
    )


def downgrade() -> None:
    connection = op.get_bind()
    database = connection.scalar(text("SELECT current_database()"))
    if not (
        isinstance(database, str)
        and database.startswith("afet360_test_")
        and op.get_context().config.attributes.get("isolated_database") == database
    ):
        raise RuntimeError("Meteorology downgrade requires an isolated test database.")
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM meteorology.meteorology_observations)")
    ):
        raise RuntimeError(
            "Meteorology downgrade requires an empty meteorology_observations table."
        )
    op.execute("DROP SCHEMA IF EXISTS meteorology CASCADE;")
