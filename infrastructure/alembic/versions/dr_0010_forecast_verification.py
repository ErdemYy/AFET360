"""DROUGHT-9: National Seasonal Drought Forecasting, Hindcast Verification,
Reference Baselines, Calibration Readiness & Prospective Capture Migration.

Explicit dependency chain:
  met_0009_verification -> dr_0001_foundation -> dr_0002_national_data
  -> dr_0003_meteorological_drought -> dr_0004_evapotranspiration_spei
  -> dr_0005_soil_moisture_agri -> dr_0006_vegetation_stress
  -> dr_0007_hydrological_drought -> dr_0008_compound_drought
  -> dr_0009_historical_impacts -> dr_0010_forecast_verification
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "dr_0010_forecast_verification"
down_revision = "dr_0009_historical_impacts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("dr_0010_forecast_verification.sql")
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
            "DROUGHT-9 forecast verification downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM drought.seasonal_forecast_sources)")
    ):
        raise RuntimeError(
            "DROUGHT-9 downgrade requires empty seasonal_forecast_sources table."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            drought.drought_prospective_capture,
            drought.drought_calibration_readiness,
            drought.drought_probabilistic_metrics,
            drought.drought_categorical_metrics,
            drought.drought_deterministic_metrics,
            drought.drought_reference_baselines,
            drought.drought_verification_pairs,
            drought.drought_forecast_ensemble_statistics,
            drought.drought_forecast_indicators,
            drought.seasonal_model_climatologies,
            drought.seasonal_forecast_grid_crosswalk,
            drought.seasonal_forecast_coverage,
            drought.seasonal_forecast_members,
            drought.seasonal_forecast_runs,
            drought.seasonal_forecast_sources;
        """
    )
