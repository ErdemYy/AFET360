"""AVALANCHE-6: Avalanche Runout Modeling, Topographic Routing & Scenario Research Schema.

Revision ID: av_0007_runout_modeling
Revises: av_0006_dynamic_triggers
Create Date: 2026-12-27
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "av_0007_runout_modeling"
down_revision = "av_0006_dynamic_triggers"
branch_labels = None
depends_on = None

SQL_PATH = Path(__file__).with_suffix(".sql")


def upgrade() -> None:
    op.get_bind().exec_driver_sql(SQL_PATH.read_text(encoding="utf-8"))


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
            "AVALANCHE-6 runout modeling downgrade requires an isolated test database."
        )
    tables = (
        "avalanche_runout_artifacts",
        "avalanche_runout_data_quality",
        "avalanche_runout_validation_readiness",
        "avalanche_runout_dynamic_solver_readiness",
        "avalanche_runout_boundary_censoring",
        "avalanche_runout_provincial_summaries",
        "avalanche_runout_pilot_summaries",
        "avalanche_runout_terrain_profiles",
        "avalanche_runout_envelopes",
        "avalanche_runout_tracks",
        "avalanche_runout_scenarios",
        "avalanche_runout_methods",
    )
    for tbl in tables:
        op.execute(f"DROP TABLE IF EXISTS avalanche.{tbl} CASCADE;")
