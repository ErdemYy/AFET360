"""LS-2R additive hardening for dataset/revision consistency, geometry non-empty/type checks, and accounting columns."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "ls_0004_inventory_integrity_hardening"
down_revision = "ls_0003_historical_inventory"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("ls_0004_inventory_integrity_hardening.sql")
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
            "Landslide LS-2R downgrade requires an isolated test database."
        )
    op.execute(
        """
        ALTER TABLE landslide.landslide_data_quality
            DROP CONSTRAINT IF EXISTS ck_ls_dq_geometry_counts_nonneg,
            DROP COLUMN IF EXISTS repair_pending_count,
            DROP COLUMN IF EXISTS repair_completed_count,
            DROP COLUMN IF EXISTS directly_valid_count;
        ALTER TABLE landslide.landslide_mapping_coverage
            DROP CONSTRAINT IF EXISTS ck_ls_cov_nonempty_geom;
        ALTER TABLE landslide.landslide_geometries
            DROP CONSTRAINT IF EXISTS ck_ls_geom_nonempty_and_role_type;
        ALTER TABLE landslide.landslide_events
            DROP CONSTRAINT IF EXISTS ck_ls_evt_taxonomy_and_window;
        ALTER TABLE landslide.landslide_inventory_records
            DROP CONSTRAINT IF EXISTS ck_ls_inv_license_status_allowlist;
        ALTER TABLE landslide.landslide_data_quality
            DROP CONSTRAINT IF EXISTS fk_ls_dq_revision_dataset;
        ALTER TABLE landslide.landslide_mapping_coverage
            DROP CONSTRAINT IF EXISTS fk_ls_cov_revision_dataset;
        ALTER TABLE landslide.landslide_inventory_records
            DROP CONSTRAINT IF EXISTS fk_ls_inv_revision_dataset;
        ALTER TABLE landslide.landslide_source_revisions
            DROP CONSTRAINT IF EXISTS uq_landslide_source_revisions_rev_dataset;
        """
    )
