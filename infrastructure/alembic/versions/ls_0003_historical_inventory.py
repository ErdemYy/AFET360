"""Add LS-2 historical landslide inventory, canonical events, geometries, coverage, and quality tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "ls_0003_historical_inventory"
down_revision = "ls_0002_license_allowlist"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("ls_0003_historical_inventory.sql")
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
            "Landslide LS-2 downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM landslide.landslide_inventory_records)")
    ):
        raise RuntimeError(
            "Landslide LS-2 downgrade requires an empty inventory table."
        )
    op.execute(
        """
        DROP TABLE landslide.landslide_data_quality,
                   landslide.landslide_mapping_coverage,
                   landslide.landslide_trigger_evidence,
                   landslide.landslide_duplicate_relations,
                   landslide.landslide_geometries,
                   landslide.landslide_event_source_records,
                   landslide.landslide_events,
                   landslide.landslide_inventory_records;
        """
    )
