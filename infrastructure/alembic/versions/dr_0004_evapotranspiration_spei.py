"""DROUGHT-3: Reference Evapotranspiration (ET0), Provider PEV, Climatic Water Balance,
and 3-Parameter Log-Logistic SPEI-1..24 Additive PostGIS Migration.

Explicit dependency chain:
  met_0009_verification -> dr_0001_foundation -> dr_0002_national_data
  -> dr_0003_meteorological_drought -> dr_0004_evapotranspiration_spei
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "dr_0004_evapotranspiration_spei"
down_revision = "dr_0003_meteorological_drought"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("dr_0004_evapotranspiration_spei.sql")
        .read_text(encoding="utf-8")
    )


def downgrade() -> None:
    connection = op.get_bind()
    database = connection.scalar(text("SELECT current_database()"))
    cfg = op.get_context().config
    if not (
        isinstance(database, str)
        and database.startswith("afet360_test_")
        and cfg is not None
        and cfg.attributes.get("isolated_database") == database
    ):
        raise RuntimeError(
            "DROUGHT-3 evapotranspiration/SPEI downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM drought.drought_spei_baselines)")
    ):
        raise RuntimeError(
            "DROUGHT-3 downgrade requires empty drought_spei_baselines table."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            drought.drought_spei_validation_results,
            drought.drought_spi_spei_comparisons,
            drought.drought_spei_spatial_summaries,
            drought.drought_spei_episodes,
            drought.drought_spei_results,
            drought.drought_spei_parameter_artifacts,
            drought.drought_spei_baselines,
            drought.drought_climatic_water_balance,
            drought.drought_evapotranspiration_results,
            drought.drought_et_input_readiness,
            drought.drought_et_method_registry
        CASCADE;
        """
    )
