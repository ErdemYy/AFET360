"""Add EQ-BE3 immutable numerical ESHM20 hazard curves and COG raster persistence tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "eq_be3_eshm20_numerical_hazard"
down_revision = "eq_be2_advanced_backend"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("eq_be3_eshm20_numerical_hazard.sql")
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
        raise RuntimeError("EQ-BE3 downgrade requires an isolated test database.")
    for tbl in (
        "earthquake_numerical_hazard_curves",
        "earthquake_numerical_hazard_rasters",
    ):
        if connection.scalar(text(f"SELECT EXISTS (SELECT 1 FROM science.{tbl})")):
            raise RuntimeError(f"EQ-BE3 downgrade requires empty science.{tbl}.")
    op.execute(
        """
        DROP TABLE science.earthquake_numerical_hazard_rasters,
            science.earthquake_numerical_hazard_curves;
        """
    )
