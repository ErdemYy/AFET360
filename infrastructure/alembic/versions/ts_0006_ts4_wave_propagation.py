"""TSUNAMI-4: Physical Wave Propagation Research Additive Migration.

Explicit dependency chain:
  ts_0005_ts3_source_characterization -> ts_0006_ts4_wave_propagation
"""

from __future__ import annotations

from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "ts_0006_ts4_wave_propagation"
down_revision = "ts_0005_ts3_source_char"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql(
        Path(__file__)
        .with_name("ts_0006_ts4_wave_propagation.sql")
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
        raise RuntimeError("TSUNAMI-4 downgrade requires an isolated test database.")
    for tbl in (
        "tsunami_regional_domain_coverage",
        "tsunami_virtual_gauge_outputs",
        "tsunami_propagation_runs",
        "tsunami_travel_time_runs",
        "tsunami_numerical_benchmarks",
    ):
        op.execute(f"DROP TABLE IF EXISTS tsunami.{tbl} CASCADE")
