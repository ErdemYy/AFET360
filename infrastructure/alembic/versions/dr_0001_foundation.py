"""DROUGHT-0: Turkiye National Drought Research Module Additive Foundation.

Explicit dependency chain:
  met_0009_verification -> dr_0001_foundation
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "dr_0001_foundation"
down_revision = "met_0009_verification"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__).with_name("dr_0001_foundation.sql").read_text(encoding="utf-8")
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
            "DROUGHT-0 foundation downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM drought.drought_research_runs)")
    ):
        raise RuntimeError(
            "DROUGHT-0 downgrade requires empty drought_research_runs table."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            drought.drought_cross_hazard_handoffs,
            drought.drought_readiness_assessments,
            drought.drought_observation_asset_metadata,
            drought.drought_acquisition_manifests,
            drought.drought_data_quality,
            drought.drought_research_runs,
            drought.drought_baseline_references,
            drought.drought_spatial_references,
            drought.drought_indicator_definitions,
            drought.drought_variable_registry,
            drought.drought_dataset_revisions,
            drought.drought_source_registry
        CASCADE;
        DROP SCHEMA IF EXISTS drought;
        """
    )
