"""Replace denylist with explicit license/acquisition allowlist and redistribution gate."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "ls_0002_license_allowlist"
down_revision = "ls_0001_landslide_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("ls_0002_license_allowlist.sql")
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
            "Landslide allowlist downgrade requires an isolated test database."
        )
    op.execute(
        """
        ALTER TABLE landslide.landslide_source_registry
            DROP CONSTRAINT IF EXISTS ck_landslide_source_allowlist,
            DROP COLUMN IF EXISTS redistribution_eligible;
        ALTER TABLE landslide.landslide_source_registry
            ADD CONSTRAINT ck_landslide_source_fail_closed CHECK (
                scope IN ('TURKEY_NATIONAL', 'TURKEY_REGIONAL', 'INTERNATIONAL')
                AND turkey_coverage IN ('NATIONAL', 'REGIONAL_ONLY', 'PARTIAL_GLOBAL', 'NONE')
                AND (
                    production_ingestion_eligible = FALSE
                    OR (
                        turkey_coverage <> 'NONE'
                        AND license_status NOT IN ('LICENSE_REVIEW_REQUIRED', 'PURCHASE_REQUIRED', 'RESTRICTED_INSTITUTIONAL')
                        AND acquisition_status NOT IN ('LICENSE_REVIEW_REQUIRED', 'AUTH_REQUIRED', 'PURCHASE_REQUIRED', 'NO_TURKEY_COVERAGE')
                    )
                )
            );
        """
    )
