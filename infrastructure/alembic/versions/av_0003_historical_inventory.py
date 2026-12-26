"""AVALANCHE-2: National Historical Avalanche Inventory & Reconciliation Schema.

Revision ID: av_0003_historical_inventory
Revises: av_0002_national_terrain
Create Date: 2026-12-26
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "av_0003_historical_inventory"
down_revision = "av_0002_national_terrain"
branch_labels = None
depends_on = None

SQL_PATH = Path(__file__).with_suffix(".sql")


def upgrade() -> None:
    op.get_bind().exec_driver_sql(SQL_PATH.read_text(encoding="utf-8"))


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
            "AVALANCHE-2 historical inventory downgrade requires an isolated test database."
        )
    tables = (
        "avalanche_event_label_readiness",
        "avalanche_event_coverage_summaries",
        "avalanche_event_aggregate_statistics",
        "avalanche_event_impacts",
        "avalanche_event_terrain_matches",
        "avalanche_event_uncertainty",
        "avalanche_event_revisions",
        "avalanche_event_reconciliation",
        "avalanche_event_evidence",
        "avalanche_event_source_records",
    )
    for tbl in tables:
        op.execute(f"DROP TABLE IF EXISTS avalanche.{tbl} CASCADE;")
