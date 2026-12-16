"""MET-9: Historical Meteorological Forecast Verification, Ensemble Skill & Calibration Readiness."""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "met_0009_verification"
down_revision = "met_0008_nwp_ensemble"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("met_0009_verification.sql")
        .read_text(encoding="utf-8")
    )


def downgrade() -> None:
    connection = op.get_bind()
    database = connection.scalar(text("SELECT current_database()"))
    if not (
        isinstance(database, str)
        and database.startswith("afet360_test_")
        and op.get_context().config.attributes.get("isolated_database") == database
    ):
        raise RuntimeError(
            "MET-9 verification downgrade requires an isolated test database."
        )
    if connection.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM meteorology.meteorology_verification_studies)"
        )
    ):
        raise RuntimeError(
            "MET-9 downgrade requires empty verification studies tables."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            meteorology.meteorology_verification_quality,
            meteorology.meteorology_calibration_readiness,
            meteorology.meteorology_baseline_comparisons,
            meteorology.meteorology_spread_skill,
            meteorology.meteorology_rank_histograms,
            meteorology.meteorology_reliability_bins,
            meteorology.meteorology_brier_scores,
            meteorology.meteorology_ensemble_verification,
            meteorology.meteorology_categorical_verification,
            meteorology.meteorology_deterministic_verification,
            meteorology.meteorology_forecast_observation_pairs,
            meteorology.meteorology_verification_packages,
            meteorology.meteorology_verification_studies
        CASCADE;
        """
    )
