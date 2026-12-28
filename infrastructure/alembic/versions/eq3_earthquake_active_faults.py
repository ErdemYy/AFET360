"""Add EQ-3 immutable active fault datasets, segments, geometry revisions, and proximity tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "eq3_earthquake_active_faults"
down_revision = "eq2_earthquake_reconciliation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("eq3_earthquake_active_faults.sql")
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
            "EQ-3 active faults downgrade requires an isolated test database."
        )
    if connection.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM science.earthquake_fault_datasets) "
            "OR EXISTS (SELECT 1 FROM science.earthquake_fault_segments)"
        )
    ):
        raise RuntimeError(
            "EQ-3 active faults downgrade requires empty fault tables."
        )
    op.execute(
        """
        DROP TABLE science.earthquake_fault_proximity_results,
            science.earthquake_fault_geometry_revisions,
            science.earthquake_fault_segments,
            science.earthquake_fault_datasets;
        ALTER TABLE science.source_datasets DISABLE TRIGGER immutable_rows;
        DELETE FROM science.source_datasets
        WHERE id = 'e3a1f900-4b2c-5d1e-8f03-6a7b8c9d0e02';
        ALTER TABLE science.source_datasets ENABLE TRIGGER immutable_rows;
        ALTER TABLE science.data_sources DISABLE TRIGGER immutable_rows;
        DELETE FROM science.data_sources
        WHERE id = 'e3a1f900-4b2c-5d1e-8f03-6a7b8c9d0e01';
        ALTER TABLE science.data_sources ENABLE TRIGGER immutable_rows;
        """
    )
