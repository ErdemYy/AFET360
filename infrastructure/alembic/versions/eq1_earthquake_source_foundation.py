"""Add EQ-1 immutable earthquake research AOIs, acquisition runs, and provider records."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "eq1_earthquake_source_foundation"
down_revision = "0010_terrain_raster_foundation"
branch_labels = None
depends_on = None

EMSC_SOURCE = "c7e4f821-8b14-5c3a-9d12-4a8e9f2c1b01"
EMSC_DATASET = "c7e4f821-8b14-5c3a-9d12-4a8e9f2c1b02"
ISC_SOURCE = "d9a2b614-3e71-5f4c-8a23-7b5c1d9e2a01"
ISC_DATASET = "d9a2b614-3e71-5f4c-8a23-7b5c1d9e2a02"


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("eq1_earthquake_source_foundation.sql")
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
            "EQ-1 earthquake downgrade requires an isolated test database."
        )
    if connection.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM science.earthquake_provider_records) "
            "OR EXISTS (SELECT 1 FROM science.earthquake_acquisition_runs)"
        )
    ):
        raise RuntimeError(
            "EQ-1 earthquake downgrade requires empty provider record and run tables."
        )
    op.execute(
        f"""
        DROP TABLE science.earthquake_provider_records,
            science.earthquake_acquisition_runs,
            science.earthquake_research_aois;
        ALTER TABLE science.source_datasets DISABLE TRIGGER immutable_rows;
        DELETE FROM science.source_datasets WHERE id IN ('{EMSC_DATASET}', '{ISC_DATASET}');
        ALTER TABLE science.source_datasets ENABLE TRIGGER immutable_rows;
        ALTER TABLE science.data_sources DISABLE TRIGGER immutable_rows;
        DELETE FROM science.data_sources WHERE id IN ('{EMSC_SOURCE}', '{ISC_SOURCE}');
        ALTER TABLE science.data_sources ENABLE TRIGGER immutable_rows;
        """
    )
