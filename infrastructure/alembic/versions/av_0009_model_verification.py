"""AVALANCHE-8: Model Verification, Data Adequacy, Uncertainty & Calibration Readiness Schema.

Revision ID: av_0009_model_verification
Revises: av_0008_exposure_research
Create Date: 2026-12-27
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "av_0009_model_verification"
down_revision = "av_0008_exposure_research"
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
            "AVALANCHE-8 model verification downgrade requires an isolated test database."
        )
    tables = (
        "avalanche_prospective_capture_contracts",
        "avalanche_model_readiness_matrix",
        "avalanche_calibration_readiness",
        "avalanche_verification_uncertainty",
        "avalanche_verification_results",
        "avalanche_spatial_splits",
        "avalanche_temporal_splits",
        "avalanche_baseline_methods",
        "avalanche_negative_label_evidence",
        "avalanche_eligible_event_labels",
        "avalanche_validation_datasets",
        "avalanche_verification_definitions",
    )
    for tbl in tables:
        op.execute(f"DROP TABLE IF EXISTS avalanche.{tbl} CASCADE;")
