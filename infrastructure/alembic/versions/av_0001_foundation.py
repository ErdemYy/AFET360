"""AVALANCHE-0: Turkiye National Avalanche Research Module Additive Foundation.

Explicit dependency chain:
  dr_0010_forecast_verification -> av_0001_foundation
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "av_0001_foundation"
down_revision = "dr_0010_forecast_verification"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__).with_name("av_0001_foundation.sql").read_text(encoding="utf-8")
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
            "AVALANCHE-0 foundation downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM avalanche.avalanche_research_runs)")
    ):
        raise RuntimeError(
            "AVALANCHE-0 downgrade requires empty avalanche_research_runs table."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            avalanche.avalanche_cross_hazard_handoffs,
            avalanche.avalanche_readiness_assessments,
            avalanche.avalanche_observation_asset_metadata,
            avalanche.avalanche_acquisition_manifests,
            avalanche.avalanche_data_quality,
            avalanche.avalanche_research_runs,
            avalanche.avalanche_historical_events,
            avalanche.avalanche_spatial_domains,
            avalanche.avalanche_method_registry,
            avalanche.avalanche_variable_registry,
            avalanche.avalanche_dataset_revisions,
            avalanche.avalanche_source_registry
        CASCADE;
        DROP SCHEMA IF EXISTS avalanche;
        """
    )
