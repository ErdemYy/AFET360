"""DROUGHT-8: National Historical Drought Inventory, Agricultural Impacts,
Water Resource Impacts, Economic Consequences & Label Readiness Migration.

Explicit dependency chain:
  met_0009_verification -> dr_0001_foundation -> dr_0002_national_data
  -> dr_0003_meteorological_drought -> dr_0004_evapotranspiration_spei
  -> dr_0005_soil_moisture_agri -> dr_0006_vegetation_stress
  -> dr_0007_hydrological_drought -> dr_0008_compound_drought
  -> dr_0009_historical_impacts
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "dr_0009_historical_impacts"
down_revision = "dr_0008_compound_drought"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("dr_0009_historical_impacts.sql")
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
            "DROUGHT-8 historical impacts downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM drought.drought_source_documents)")
    ):
        raise RuntimeError(
            "DROUGHT-8 downgrade requires empty drought_source_documents table."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            drought.drought_label_readiness,
            drought.drought_impact_coverage,
            drought.drought_impact_indicator_links,
            drought.drought_economic_impact_records,
            drought.drought_water_resource_impacts,
            drought.drought_yield_anomaly_records,
            drought.drought_agricultural_statistics,
            drought.drought_crop_calendars,
            drought.drought_crop_registry,
            drought.drought_impact_observations,
            drought.drought_event_reconciliations,
            drought.drought_canonical_events,
            drought.drought_historical_source_records,
            drought.drought_source_documents;
        """
    )
