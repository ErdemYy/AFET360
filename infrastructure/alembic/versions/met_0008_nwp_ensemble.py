"""Add MET-8 NWP model registry, forecast runs, assets, strict as-of availability evidence,
ensemble members/summaries, exceedance research, station matches, and quality tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "met_0008_nwp_ensemble"
down_revision = "met_0007_winter_atmosphere"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("met_0008_nwp_ensemble.sql")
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
            "MET-8 NWP ensemble downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM meteorology.meteorology_forecast_runs)")
    ):
        raise RuntimeError("MET-8 downgrade requires empty forecast run tables.")
    op.execute(
        """
        DROP TABLE IF EXISTS
            meteorology.meteorology_nwp_quality,
            meteorology.meteorology_forecast_station_matches,
            meteorology.meteorology_forecast_exceedance_research,
            meteorology.meteorology_ensemble_summaries,
            meteorology.meteorology_ensemble_members,
            meteorology.meteorology_forecast_availability_evidence,
            meteorology.meteorology_forecast_assets,
            meteorology.meteorology_forecast_runs,
            meteorology.meteorology_forecast_grid_definitions,
            meteorology.meteorology_nwp_model_registry
        CASCADE;
        """
    )
