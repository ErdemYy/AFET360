"""Add EQ-BE2 Atlas composite indexes and immutable temporal Mc, sequence member, and observed series tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "eq_be2_advanced_backend"
down_revision = "eq6_earthquake_aftershock"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("eq_be2_advanced_scientific_backend.sql")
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
        raise RuntimeError("EQ-BE2 downgrade requires an isolated test database.")
    for tbl in (
        "earthquake_temporal_completeness_windows",
        "earthquake_sequence_members",
        "earthquake_observed_aftershock_series",
    ):
        if connection.scalar(text(f"SELECT EXISTS (SELECT 1 FROM science.{tbl})")):
            raise RuntimeError(f"EQ-BE2 downgrade requires empty science.{tbl}.")
    op.execute(
        """
        DROP TABLE science.earthquake_observed_aftershock_series,
            science.earthquake_sequence_members,
            science.earthquake_temporal_completeness_windows;
        DROP INDEX IF EXISTS science.ix_eq_canonical_run_time_id;
        DROP INDEX IF EXISTS science.ix_eq_canonical_run_lat_lon;
        """
    )
