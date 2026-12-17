"""DROUGHT-1: National Hydrological Geography, Native Grids, Crosswalks, Land Cover,
Controlled Acquisition & Baseline Adequacy Additive PostGIS Migration.

Explicit dependency chain:
  met_0009_verification -> dr_0001_foundation -> dr_0002_national_data
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "dr_0002_national_data"
down_revision = "dr_0001_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("dr_0002_national_data.sql")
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
            "DROUGHT-1 national data downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM drought.drought_acquisition_packages)")
    ):
        raise RuntimeError(
            "DROUGHT-1 downgrade requires empty drought_acquisition_packages table."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            drought.drought_source_qa_records,
            drought.drought_station_grid_comparisons,
            drought.drought_baseline_adequacy,
            drought.drought_monthly_coverage,
            drought.drought_acquisition_packages,
            drought.drought_land_cover_summaries,
            drought.drought_land_cover_classes,
            drought.drought_spatial_crosswalk,
            drought.drought_native_grid_cells,
            drought.drought_native_grids,
            drought.drought_basin_geometries
        CASCADE;
        ALTER TABLE drought.drought_baseline_references
            DROP CONSTRAINT IF EXISTS chk_dr_baseline_frozen_proof,
            DROP CONSTRAINT IF EXISTS chk_dr_baseline_eval_pair,
            DROP CONSTRAINT IF EXISTS chk_dr_baseline_fit_eval_disjoint;
        ALTER TABLE drought.drought_observation_asset_metadata
            DROP CONSTRAINT IF EXISTS chk_dr_obs_asset_sha256_fmt,
            DROP CONSTRAINT IF EXISTS chk_dr_obs_asset_nonneg_bytes,
            DROP CONSTRAINT IF EXISTS chk_dr_obs_asset_valid_order;
        """
    )
