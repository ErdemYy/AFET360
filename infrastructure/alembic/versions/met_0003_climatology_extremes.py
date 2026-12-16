"""Add MET-3 climatology baseline, ETCCDI extreme indices, regional summary,
station climatology, and climatology quality tables."""

from pathlib import Path

from alembic import op

revision = "met_0003_climatology_extremes"
down_revision = "met_0002_historical_inventory"
branch_labels = None
depends_on = None

SQL_PATH = Path(__file__).with_suffix(".sql")


def upgrade() -> None:
    op.execute(SQL_PATH.read_text(encoding="utf-8"))


def downgrade() -> None:
    for table in (
        "meteorology_climatology_quality",
        "meteorology_station_climatology",
        "meteorology_regional_summaries",
        "meteorology_extreme_index_assets",
        "meteorology_extreme_index_runs",
        "meteorology_extreme_index_definitions",
        "meteorology_climatology_assets",
        "meteorology_climatology_runs",
        "meteorology_daily_grid_assets",
    ):
        op.execute(f"DROP TABLE IF EXISTS meteorology.{table} CASCADE;")
