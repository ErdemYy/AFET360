"""Add MET-7 winter weather, snow, blizzard, freezing rain, fog, visibility,
atmospheric dust, avalanche handoff, and quality tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "met_0007_winter_atmospheric_hazards"
down_revision = "met_0006_convective_environments"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("met_0007_winter_atmospheric_hazards.sql")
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
            "MET-7 winter atmospheric hazards downgrade requires an isolated test database."
        )
    if connection.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM meteorology.meteorology_snow_observation_summaries)"
        )
    ):
        raise RuntimeError(
            "MET-7 downgrade requires empty winter observation summary tables."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            meteorology.meteorology_winter_atmosphere_quality,
            meteorology.meteorology_avalanche_feature_handoffs,
            meteorology.meteorology_atmospheric_dust_assets,
            meteorology.meteorology_dust_case_studies,
            meteorology.meteorology_precipitation_phase_profiles,
            meteorology.meteorology_winter_weather_candidates,
            meteorology.meteorology_visibility_research_runs,
            meteorology.meteorology_present_weather_records,
            meteorology.meteorology_snow_research_episodes,
            meteorology.meteorology_snow_observation_summaries
        CASCADE;
        """
    )
