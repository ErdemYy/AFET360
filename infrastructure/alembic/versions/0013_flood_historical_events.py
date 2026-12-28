"""Add FL-2 National Historical Flood Event Catalog schema under `flood`."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "fl_0003_flood_hist_events"
down_revision = "fl_0002_flood_geo_enrichment"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("0013_flood_historical_events.sql")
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
            "Historical flood event catalog downgrade requires an isolated test database."
        )
    for table in (
        "flood.flood_event_quality_checks",
        "flood.flood_event_duplicates",
        "flood.flood_event_impacts",
        "flood.flood_event_rivers",
        "flood.flood_event_basins",
        "flood.flood_event_provinces",
        "flood.flood_event_evidence",
        "flood.flood_event_source_records",
        "flood.flood_event_sources",
        "flood.flood_historical_events",
        "flood.flood_data_sources",
    ):
        op.execute(f"DROP TABLE IF EXISTS {table} CASCADE;")
