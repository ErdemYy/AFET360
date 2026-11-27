"""Add EQ-2 immutable reconciliation run, canonical event, match evidence, and review queue tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "eq2_earthquake_reconciliation"
down_revision = "eq1_earthquake_source_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("eq2_earthquake_reconciliation.sql")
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
            "EQ-2 reconciliation downgrade requires an isolated test database."
        )
    if connection.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM science.earthquake_reconciliation_runs) "
            "OR EXISTS (SELECT 1 FROM science.canonical_earthquake_events)"
        )
    ):
        raise RuntimeError(
            "EQ-2 reconciliation downgrade requires empty reconciliation tables."
        )
    op.execute(
        """
        DROP TABLE science.earthquake_ambiguous_reviews,
            science.earthquake_match_evidence,
            science.canonical_earthquake_events,
            science.earthquake_reconciliation_runs;
        """
    )
