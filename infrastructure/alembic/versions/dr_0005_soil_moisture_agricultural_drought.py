"""DROUGHT-4: National Soil Moisture (L1-L4, Root-Zone 0-100 cm), Climatology,
Anomalies, Percentiles, Empirical SSMI-1/3/6/12 & Agricultural Drought Readiness Migration.

Explicit dependency chain:
  met_0009_verification -> dr_0001_foundation -> dr_0002_national_data
  -> dr_0003_meteorological_drought -> dr_0004_evapotranspiration_spei
  -> dr_0005_soil_moisture_agricultural_drought
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "dr_0005_soil_moisture_agricultural_drought"
down_revision = "dr_0004_evapotranspiration_spei"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("dr_0005_soil_moisture_agricultural_drought.sql")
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
            "DROUGHT-4 soil moisture downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM drought.drought_ssmi_baselines)")
    ):
        raise RuntimeError(
            "DROUGHT-4 downgrade requires empty drought_ssmi_baselines table."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            drought.drought_agricultural_readiness,
            drought.drought_soil_moisture_cross_source,
            drought.drought_land_cover_readiness,
            drought.drought_soil_moisture_spatial_summaries,
            drought.drought_soil_moisture_episodes,
            drought.drought_ssmi_results,
            drought.drought_ssmi_baselines,
            drought.drought_soil_moisture_climatology,
            drought.drought_root_zone_moisture,
            drought.drought_soil_moisture_monthly,
            drought.drought_soil_moisture_layers
        CASCADE;
        """
    )
