"""Add MET-2 historical severe weather event inventory, aggregate statistics, impact,
verification, duplicate, coverage, quality, and station-event link tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "met_0002_historical_inventory"
down_revision = "met_0001_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("met_0002_historical_inventory.sql")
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
            "MET-2 historical inventory downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM meteorology.meteorology_extreme_events)")
    ):
        raise RuntimeError(
            "MET-2 downgrade requires an empty meteorology_extreme_events table."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            meteorology.meteorology_station_event_links,
            meteorology.meteorology_event_quality,
            meteorology.meteorology_event_observation_coverage,
            meteorology.meteorology_aggregate_statistics,
            meteorology.meteorology_impact_reports,
            meteorology.meteorology_duplicate_relations,
            meteorology.meteorology_event_verification,
            meteorology.meteorology_event_geometries,
            meteorology.meteorology_event_source_links,
            meteorology.meteorology_extreme_events,
            meteorology.meteorology_event_source_records;
        """
    )
