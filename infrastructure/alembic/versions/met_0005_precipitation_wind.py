"""Add MET-5 extreme precipitation, multi-duration windows, rainfall episodes,
wind/gust exceedances, compound wind-rainfall candidates, EVT readiness, and quality tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "met_0005_precipitation_wind"
down_revision = "met_0004_temperature_extremes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("met_0005_precipitation_wind.sql")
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
            "MET-5 precipitation-wind downgrade requires an isolated test database."
        )
    if connection.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM meteorology.meteorology_precipitation_runs) "
            "OR EXISTS (SELECT 1 FROM meteorology.meteorology_wind_runs)"
        )
    ):
        raise RuntimeError(
            "MET-5 downgrade requires empty precipitation and wind run tables."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            meteorology.meteorology_precipitation_wind_quality,
            meteorology.meteorology_extreme_value_readiness,
            meteorology.meteorology_compound_weather_candidates,
            meteorology.meteorology_wind_exceedances,
            meteorology.meteorology_wind_runs,
            meteorology.meteorology_wind_definitions,
            meteorology.meteorology_precipitation_episodes,
            meteorology.meteorology_precipitation_windows,
            meteorology.meteorology_precipitation_runs,
            meteorology.meteorology_precipitation_definitions
        CASCADE;
        """
    )
