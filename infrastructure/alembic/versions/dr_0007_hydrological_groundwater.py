"""DROUGHT-6: National Hydrological Drought, Runoff (ro/sro/ssro), SRI-1/3/6/12/24,
Snow Storage (SWE/sde/snowfall/snowmelt), JRC Surface Water, GloFAS/GRACE/Groundwater
Readiness, Episodes & Propagation Migration.

Explicit dependency chain:
  met_0009_verification -> dr_0001_foundation -> dr_0002_national_data
  -> dr_0003_meteorological_drought -> dr_0004_evapotranspiration_spei
  -> dr_0005_soil_moisture_agri -> dr_0006_vegetation_stress
  -> dr_0007_hydrological_drought
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "dr_0007_hydrological_drought"
down_revision = "dr_0006_vegetation_stress"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("dr_0007_hydrological_groundwater.sql")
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
            "DROUGHT-6 hydrological drought downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM drought.drought_hydrological_sources)")
    ):
        raise RuntimeError(
            "DROUGHT-6 downgrade requires empty drought_hydrological_sources table."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            drought.drought_hydrological_propagation,
            drought.drought_hydrological_spatial_summaries,
            drought.drought_hydrological_episodes,
            drought.drought_groundwater_readiness,
            drought.drought_tws_research_records,
            drought.drought_surface_water_observations,
            drought.drought_snow_storage_research,
            drought.drought_ssi_results,
            drought.drought_streamflow_observations,
            drought.drought_river_network_points,
            drought.drought_sri_results,
            drought.drought_runoff_climatology,
            drought.drought_runoff_observations,
            drought.drought_hydrological_sources
        CASCADE;
        """
    )
