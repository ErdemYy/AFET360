"""Add EQ-4 immutable catalogue completeness, Gutenberg-Richter, and spatial analytics tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "eq4_earthquake_seismicity_analytics"
down_revision = "eq3_earthquake_active_faults"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("eq4_earthquake_seismicity_analytics.sql")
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
            "EQ-4 seismicity analytics downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM science.earthquake_analysis_runs)")
    ):
        raise RuntimeError(
            "EQ-4 seismicity analytics downgrade requires empty analysis tables."
        )
    op.execute(
        """
        DROP TABLE science.earthquake_spatial_completeness_cells,
            science.earthquake_gr_estimates,
            science.earthquake_completeness_estimates,
            science.earthquake_analysis_runs;
        """
    )
