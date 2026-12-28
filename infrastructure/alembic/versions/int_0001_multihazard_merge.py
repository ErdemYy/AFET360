"""Merge all seven hazard Alembic migration branches into a single unified head.

Additive merge revision for INTEGRATION-01. Does not alter any existing
migration files. Unites:
- ts_0010_ts8_verification (Meteorology + Drought + Avalanche + Tsunami stack)
- eq_be4_advanced_scientific (Earthquake frozen PR #7 backend)
- fl_0004_flood_fl2c_semantics (Flood PR #12 backend)
- ls_0006_spatiotemporal_triggers (Landslide PR #18 backend)
"""

from __future__ import annotations

revision = "int_0001_multihazard_merge"
down_revision = (
    "ts_0010_ts8_verification",
    "eq_be4_advanced_scientific",
    "fl_0004_flood_fl2c_semantics",
    "ls_0006_spatiotemporal_triggers",
)
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
