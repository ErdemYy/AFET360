"""Add LS-4 rainfall episodes, temporal evidence, meteorological assets, antecedent features, and model readiness tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "ls_0006_spatiotemporal_triggers"
down_revision = "ls_0005_terrain_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("ls_0006_spatiotemporal_triggers.sql")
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
            "Landslide LS-4 downgrade requires an isolated test database."
        )
    op.execute(
        """
        DROP TABLE landslide.landslide_model_readiness_assessments,
                   landslide.landslide_spatiotemporal_analysis_runs,
                   landslide.landslide_antecedent_features,
                   landslide.landslide_trigger_time_series,
                   landslide.landslide_meteorological_assets,
                   landslide.landslide_episode_temporal_evidence,
                   landslide.landslide_rainfall_episodes;
        """
    )
