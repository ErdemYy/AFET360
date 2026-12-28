"""Add EQ-5 immutable spatiotemporal clustering, KDE density, and spatial statistics tables."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "eq5_earthquake_clustering"
down_revision = "eq4_earthquake_seismicity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("eq5_earthquake_spatiotemporal_clustering.sql")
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
            "EQ-5 clustering downgrade requires an isolated test database."
        )
    if connection.scalar(
        text("SELECT EXISTS (SELECT 1 FROM science.earthquake_clustering_runs)")
    ):
        raise RuntimeError(
            "EQ-5 clustering downgrade requires empty clustering tables."
        )
    op.execute(
        """
        DROP TABLE science.earthquake_spatial_statistics_studies,
            science.earthquake_density_runs,
            science.earthquake_cluster_stability_results,
            science.earthquake_cluster_memberships,
            science.earthquake_clusters,
            science.earthquake_clustering_runs;
        """
    )
