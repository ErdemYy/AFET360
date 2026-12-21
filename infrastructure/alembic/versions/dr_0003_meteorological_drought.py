"""DROUGHT-2: Meteorological Drought (SPI-1/3/6/9/12/24, Frozen Baseline Artifact,
Gamma Fit Parameters, Distribution QC, Anomalies, Episodes, Spatial Summaries,
and Multi-Source Comparisons) Additive PostGIS Migration.

Explicit dependency chain:
  met_0009_verification -> dr_0001_foundation -> dr_0002_national_data -> dr_0003_meteorological_drought
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "dr_0003_meteorological_drought"
down_revision = "dr_0002_national_data"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("dr_0003_meteorological_drought.sql")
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
            "DROUGHT-2 meteorological drought downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM drought.drought_scientific_baselines)")
    ):
        raise RuntimeError(
            "DROUGHT-2 downgrade requires empty drought_scientific_baselines table."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            drought.drought_cross_source_comparisons,
            drought.drought_meteorological_episodes,
            drought.drought_severity_area_summaries,
            drought.drought_spatial_aggregate_summaries,
            drought.drought_precipitation_anomalies,
            drought.drought_indicator_availability,
            drought.drought_spi_grid_assets,
            drought.drought_spi_distribution_qc,
            drought.drought_spi_fit_parameters,
            drought.drought_methodology_revisions,
            drought.drought_scientific_baselines
        CASCADE;
        """
    )
