"""AVALANCHE-5: Dynamic Meteorological Trigger Research Engine Schema.

Revision ID: av_0006_dynamic_triggers
Revises: av_0005_release_susceptibility
Create Date: 2026-12-27
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "av_0006_dynamic_triggers"
down_revision = "av_0005_release_susceptibility"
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
            "AVALANCHE-5 dynamic triggers downgrade requires an isolated test database."
        )
    tables = (
        "avalanche_trigger_data_quality",
        "avalanche_trigger_temporal_provenance",
        "avalanche_trigger_historical_matches",
        "avalanche_trigger_pra_weather_crosswalk",
        "avalanche_trigger_dynamic_indicators",
        "avalanche_trigger_rain_on_snow_episodes",
        "avalanche_trigger_wind_snow_indicators",
        "avalanche_trigger_wind_observations",
        "avalanche_trigger_temperature_transitions",
        "avalanche_trigger_snowfall_windows",
        "avalanche_trigger_hourly_observations",
        "avalanche_trigger_source_revisions",
    )
    for tbl in tables:
        op.execute(f"DROP TABLE IF EXISTS avalanche.{tbl} CASCADE;")
