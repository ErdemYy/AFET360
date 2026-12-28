"""TSUNAMI-7: Monitoring & Early-Warning Integration Readiness Additive Migration.

Explicit dependency chain:
  ts_0008_ts6_coastal_exposure -> ts_0009_ts7_monitoring_ready
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "ts_0009_ts7_monitoring_ready"
down_revision = "ts_0008_ts6_coastal_exposure"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("ts_0009_ts7_monitoring_ready.sql")
        .read_text(encoding="utf-8")
    )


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
        raise RuntimeError("TSUNAMI-7 downgrade requires an isolated test database.")
    for tbl in (
        "tsunami_monitoring_readiness_status",
        "tsunami_official_bulletins",
        "tsunami_signal_replay_runs",
        "tsunami_live_adapter_contracts",
    ):
        op.execute(f"DROP TABLE IF EXISTS tsunami.{tbl} CASCADE")
