"""Add MET-4 temperature extremes, heatwave/cold-wave/compound-heat episodes,
frost/tropical-night metrics, readiness, and quality tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "met_0004_temperature_extremes"
down_revision = "met_0003_climatology_extremes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("met_0004_temperature_extremes.sql")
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
            "MET-4 temperature extremes downgrade requires an isolated test database."
        )
    if connection.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM meteorology.meteorology_temperature_episode_runs)"
        )
    ):
        raise RuntimeError(
            "MET-4 downgrade requires an empty meteorology_temperature_episode_runs table."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            meteorology.meteorology_temperature_quality,
            meteorology.meteorology_temperature_readiness,
            meteorology.meteorology_temperature_episode_metrics,
            meteorology.meteorology_temperature_episodes,
            meteorology.meteorology_temperature_episode_runs,
            meteorology.meteorology_temperature_episode_definitions
        CASCADE;
        """
    )
