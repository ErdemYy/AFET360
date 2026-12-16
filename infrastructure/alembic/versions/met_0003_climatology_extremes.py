"""Add MET-3 climatology baseline, ETCCDI extreme indices, regional summary,
station climatology, and climatology quality tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "met_0003_climatology_extremes"
down_revision = "met_0002_historical_inventory"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("met_0003_climatology_extremes.sql")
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
            "MET-3 climatology extremes downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM meteorology.meteorology_climatology_runs)")
    ):
        raise RuntimeError(
            "MET-3 downgrade requires an empty meteorology_climatology_runs table."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            meteorology.meteorology_climatology_quality,
            meteorology.meteorology_station_climatology,
            meteorology.meteorology_regional_summaries,
            meteorology.meteorology_extreme_index_assets,
            meteorology.meteorology_extreme_index_runs,
            meteorology.meteorology_extreme_index_definitions,
            meteorology.meteorology_climatology_assets,
            meteorology.meteorology_climatology_runs,
            meteorology.meteorology_daily_grid_assets
        CASCADE;
        """
    )
