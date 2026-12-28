"""Add EQ-6 immutable aftershock modelling, declustering, evaluation, and seismic hazard tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "eq6_earthquake_aftershock"
down_revision = "eq5_earthquake_clustering"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("eq6_earthquake_aftershock_hazard.sql")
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
            "EQ-6 aftershock & hazard downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM science.earthquake_sequences)")
    ):
        raise RuntimeError(
            "EQ-6 aftershock & hazard downgrade requires empty EQ-6 tables."
        )
    op.execute(
        """
        DROP TABLE science.earthquake_hazard_research_records,
            science.earthquake_model_evaluations,
            science.earthquake_aftershock_model_runs,
            science.earthquake_declustering_runs,
            science.earthquake_sequences;
        """
    )
