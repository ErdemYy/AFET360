"""FL-2C additive schema correction: event/activation time split, geometry roles, COARSE_REGION, trigger cause & relation confidence."""

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "fl_0004_flood_fl2c_semantics"
down_revision = "fl_0003_flood_hist_events"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("0014_flood_fl2c_semantics.sql")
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
            "FL-2C semantics downgrade requires an isolated test database."
        )
    op.get_bind().exec_driver_sql(
        """
        ALTER TABLE flood.flood_event_basins
            DROP COLUMN IF EXISTS evidence_note,
            DROP COLUMN IF EXISTS confidence;
        ALTER TABLE flood.flood_event_provinces
            DROP COLUMN IF EXISTS evidence_note,
            DROP COLUMN IF EXISTS confidence;
        ALTER TABLE flood.flood_historical_events
            DROP CONSTRAINT IF EXISTS chk_flood_event_spatial_precision,
            DROP CONSTRAINT IF EXISTS chk_flood_event_geometry_role,
            DROP COLUMN IF EXISTS classification_confidence,
            DROP COLUMN IF EXISTS classification_basis,
            DROP COLUMN IF EXISTS trigger_cause_raw,
            DROP COLUMN IF EXISTS geometry_role,
            DROP COLUMN IF EXISTS source_last_updated_at,
            DROP COLUMN IF EXISTS activation_time;
        """
    )
