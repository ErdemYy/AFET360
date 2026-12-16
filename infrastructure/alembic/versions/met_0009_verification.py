"""MET-9: Historical Meteorological Forecast Verification, Ensemble Skill & Calibration Readiness."""

from __future__ import annotations

from pathlib import Path
import re

from alembic import op
from sqlalchemy import text

revision = "met_0009_verification"
down_revision = "met_0008_nwp_ensemble"
branch_labels = None
depends_on = None

ISOLATED_TEST_DB = re.compile(r"afet360_test_[0-9a-f]{32}\Z")


def upgrade() -> None:
    sql_path = Path(__file__).with_suffix(".sql")
    op.execute(sql_path.read_text(encoding="utf-8"))


def downgrade() -> None:
    conn = op.get_bind()
    db_name = str(conn.execute(text("SELECT current_database()")).scalar_one())
    if not ISOLATED_TEST_DB.fullmatch(db_name):
        raise RuntimeError(
            f"Refusing destructive downgrade of {revision} outside isolated test database (got {db_name!r})."
        )
    for tbl in (
        "meteorology_verification_quality",
        "meteorology_calibration_readiness",
        "meteorology_baseline_comparisons",
        "meteorology_spread_skill",
        "meteorology_rank_histograms",
        "meteorology_reliability_bins",
        "meteorology_brier_scores",
        "meteorology_ensemble_verification",
        "meteorology_categorical_verification",
        "meteorology_deterministic_verification",
        "meteorology_forecast_observation_pairs",
        "meteorology_verification_packages",
        "meteorology_verification_studies",
    ):
        op.execute(f"DROP TABLE IF EXISTS meteorology.{tbl} CASCADE;")
