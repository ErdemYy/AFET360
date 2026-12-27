"""AVALANCHE-4: Physically Informed Potential Release Areas (PRA) & Static Susceptibility Schema.

Revision ID: av_0005_release_susceptibility
Revises: av_0004_snow_observations
Create Date: 2026-12-27
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "av_0005_release_susceptibility"
down_revision = "av_0004_snow_observations"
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
            "AVALANCHE-4 release susceptibility downgrade requires an isolated test database."
        )
    tables = (
        "avalanche_pra_limitations",
        "avalanche_pra_artifacts",
        "avalanche_pra_scientific_validation",
        "avalanche_pra_sensitivity_analysis",
        "avalanche_pra_province_summaries",
        "avalanche_pra_susceptibility_summaries",
        "avalanche_pra_release_candidates",
        "avalanche_pra_input_coverage",
        "avalanche_pra_scenarios",
        "avalanche_pra_terrain_features",
        "avalanche_pra_parameter_sets",
        "avalanche_pra_method_registry",
    )
    for tbl in tables:
        op.execute(f"DROP TABLE IF EXISTS avalanche.{tbl} CASCADE;")
