"""DROUGHT-5: National Satellite Vegetation Stress (MODIS C6.1 NDVI/EVI/LST),
VCI/TCI/VHI, ESA WorldCover Fractional Land Cover, Exploratory Evaporative Fraction,
and Cross-Indicator Comparison Migration.

Explicit dependency chain:
  met_0009_verification -> dr_0001_foundation -> dr_0002_national_data
  -> dr_0003_meteorological_drought -> dr_0004_evapotranspiration_spei
  -> dr_0005_soil_moisture_agri -> dr_0006_vegetation_stress
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "dr_0006_vegetation_stress"
down_revision = "dr_0005_soil_moisture_agri"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("dr_0006_satellite_vegetation_stress.sql")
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
            "DROUGHT-5 vegetation stress downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM drought.drought_satellite_products)")
    ):
        raise RuntimeError(
            "DROUGHT-5 downgrade requires empty drought_satellite_products table."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            drought.drought_vegetation_cross_indicator,
            drought.drought_vegetation_spatial_summaries,
            drought.drought_vegetation_stress_episodes,
            drought.drought_evaporative_stress_exploratory,
            drought.drought_land_cover_fractions,
            drought.drought_vegetation_stress_indices,
            drought.drought_vegetation_climatology,
            drought.drought_satellite_lst_observations,
            drought.drought_satellite_vi_observations,
            drought.drought_satellite_products
        CASCADE;
        """
    )
