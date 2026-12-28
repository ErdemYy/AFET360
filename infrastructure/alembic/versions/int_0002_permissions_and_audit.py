"""INTEGRATION-01: Fix Drought-5 SELECT grants, add restricted importer role & import audit tables."""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "int_0002_permissions_and_audit"
down_revision = "int_0001_multihazard_merge"
branch_labels = None
depends_on = None

SQL_PATH = Path(__file__).with_suffix(".sql")


def upgrade() -> None:
    op.execute(SQL_PATH.read_text(encoding="utf-8"))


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
            "INTEGRATION-01 downgrade requires an isolated test database."
        )
    op.execute(
        """
        DROP TABLE IF EXISTS integration.import_quarantine;
        DROP TABLE IF EXISTS integration.import_audit_journal;

        REVOKE SELECT ON TABLE
            drought.drought_satellite_products,
            drought.drought_satellite_vi_observations,
            drought.drought_satellite_lst_observations,
            drought.drought_vegetation_climatology,
            drought.drought_vegetation_stress_indices,
            drought.drought_land_cover_fractions,
            drought.drought_evaporative_stress_exploratory,
            drought.drought_vegetation_stress_episodes,
            drought.drought_vegetation_spatial_summaries,
            drought.drought_vegetation_cross_indicator
        FROM afet360_app;

        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_importer') THEN
                REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA
                    flood, landslide, meteorology, drought, avalanche, tsunami, integration
                FROM afet360_importer;
                REVOKE ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA
                    flood, landslide, meteorology, drought, avalanche, tsunami, integration
                FROM afet360_importer;
                REVOKE USAGE ON SCHEMA
                    public, science, operational, integration, flood, landslide, meteorology, drought, avalanche, tsunami
                FROM afet360_importer;
            END IF;
        END
        $$;

        DROP SCHEMA IF EXISTS integration;
        """
    )
