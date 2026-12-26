"""DROUGHT-7: National Compound Drought, Flash Drought (Pentad Pilot), Multi-Indicator
Agreement/Disagreement, Sensitivity Analysis, Heat-Drought Context, EDDI/SESR Readiness
& Cross-Hazard Handoff Contracts Migration.

Explicit dependency chain:
  met_0009_verification -> dr_0001_foundation -> dr_0002_national_data
  -> dr_0003_meteorological_drought -> dr_0004_evapotranspiration_spei
  -> dr_0005_soil_moisture_agri -> dr_0006_vegetation_stress
  -> dr_0007_hydrological_drought -> dr_0008_compound_drought
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "dr_0008_compound_drought"
down_revision = "dr_0007_hydrological_drought"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("dr_0008_compound_drought.sql")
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
            "DROUGHT-7 compound drought downgrade requires an isolated test database."
        )
    if connection.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM drought.drought_compound_indicator_registry)"
        )
    ):
        raise RuntimeError(
            "DROUGHT-7 downgrade requires empty drought_compound_indicator_registry table."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            drought.drought_compound_cross_hazard_handoffs,
            drought.drought_compound_data_quality_audit,
            drought.drought_compound_spatial_summaries,
            drought.drought_compound_episodes,
            drought.drought_compound_modis_overlap,
            drought.drought_compound_heat_drought_records,
            drought.drought_flash_eddi_sesr_readiness,
            drought.drought_flash_drought_events,
            drought.drought_flash_pentad_percentiles,
            drought.drought_compound_sensitivity_runs,
            drought.drought_compound_state_series,
            drought.drought_compound_indicator_registry;
        """
    )
