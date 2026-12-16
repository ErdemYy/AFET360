"""Add MET-6 severe convective storm, atmospheric profile, shear/SRH/freezing-level,
lightning coverage, readiness, and quality tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "met_0006_convective_environments"
down_revision = "met_0005_precipitation_wind"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("met_0006_convective_environments.sql")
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
            "MET-6 convective environments downgrade requires an isolated test database."
        )
    if connection.scalar(
        text(
            "SELECT EXISTS (SELECT 1 FROM meteorology.meteorology_convective_environment_runs)"
        )
    ):
        raise RuntimeError(
            "MET-6 downgrade requires empty convective environment run tables."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS
            meteorology.meteorology_convective_quality,
            meteorology.meteorology_convective_readiness,
            meteorology.meteorology_lightning_observation_assets,
            meteorology.meteorology_convective_observation_evidence,
            meteorology.meteorology_convective_environment_metrics,
            meteorology.meteorology_convective_environment_runs,
            meteorology.meteorology_convective_environment_definitions,
            meteorology.meteorology_atmospheric_profile_levels,
            meteorology.meteorology_atmospheric_profile_assets,
            meteorology.meteorology_convective_case_studies
        CASCADE;
        """
    )
