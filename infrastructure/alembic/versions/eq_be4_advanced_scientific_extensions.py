"""Add EQ-BE4 immutable aftershock STAI, joint uncertainty, and sensitivity persistence table."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "eq_be4_advanced_scientific"
down_revision = "eq_be3_eshm20_numerical_hazard"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("eq_be4_advanced_scientific_extensions.sql")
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
        raise RuntimeError("EQ-BE4 downgrade requires an isolated test database.")
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM science.earthquake_aftershock_uncertainty_studies)")
    ):
        raise RuntimeError(
            "EQ-BE4 downgrade requires empty science.earthquake_aftershock_uncertainty_studies."
        )
    op.execute("DROP TABLE science.earthquake_aftershock_uncertainty_studies;")
