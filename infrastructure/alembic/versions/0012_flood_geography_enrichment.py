"""Enrich flood geography schema with national boundary, spatial scope flags, and coverage metrics (FL-1)."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "fl_0002_flood_geography_enrichment"
down_revision = "fl_0001_flood_geography"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("0012_flood_geography_enrichment.sql")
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
            "Flood geography enrichment downgrade requires an isolated test database."
        )
    op.execute("DROP TABLE IF EXISTS flood.flood_coverage_metrics;")
    op.execute("DROP TABLE IF EXISTS flood.flood_national_boundary;")
    op.execute("DROP INDEX IF EXISTS flood.idx_flood_basins_level_intersects;")
    op.execute(
        "DROP INDEX IF EXISTS flood.idx_flood_river_reaches_strahler_intersects;"
    )
    op.execute(
        """
        ALTER TABLE flood.flood_terrain_assets
            DROP COLUMN IF EXISTS scientific_disclaimer,
            DROP COLUMN IF EXISTS bbox_wgs84;
        ALTER TABLE flood.flood_river_reaches
            DROP COLUMN IF EXISTS bbox_wgs84,
            DROP COLUMN IF EXISTS license,
            DROP COLUMN IF EXISTS geometry_quality_status,
            DROP COLUMN IF EXISTS within_turkey,
            DROP COLUMN IF EXISTS intersects_turkey,
            DROP COLUMN IF EXISTS coverage_scope;
        ALTER TABLE flood.flood_basins
            DROP COLUMN IF EXISTS bbox_wgs84,
            DROP COLUMN IF EXISTS license,
            DROP COLUMN IF EXISTS repair_notes,
            DROP COLUMN IF EXISTS geometry_quality_status,
            DROP COLUMN IF EXISTS within_turkey,
            DROP COLUMN IF EXISTS intersects_turkey,
            DROP COLUMN IF EXISTS coverage_scope;
        ALTER TABLE flood.flood_basin_registry
            DROP COLUMN IF EXISTS geometry_status;
        ALTER TABLE flood.flood_provinces
            DROP COLUMN IF EXISTS repair_notes,
            DROP COLUMN IF EXISTS name_verification_status;
        """
    )
