"""Add LS-3 terrain conditioning assets, processing runs, slope units, footprint features, and quality tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "ls_0005_terrain_foundation"
down_revision = "ls_0004_inventory_hardening"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("ls_0005_terrain_foundation.sql")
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
            "Landslide LS-3 downgrade requires an isolated test database."
        )
    op.execute(
        """
        DROP TABLE landslide.landslide_terrain_quality,
                   landslide.landslide_inventory_terrain_features,
                   landslide.landslide_slope_units,
                   landslide.landslide_terrain_assets,
                   landslide.landslide_terrain_processing_runs;
        """
    )
