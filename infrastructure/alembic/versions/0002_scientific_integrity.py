"""Permit optional spatial support and tighten cross-record scientific integrity."""
from pathlib import Path

from alembic import op
from sqlalchemy.engine import Connection

revision = "0002_scientific_integrity"
down_revision = "0001_scientific_foundation"
branch_labels = None
depends_on = None

OPTIONAL_GEOMETRIES = (
    ("hazard_events", "footprint"),
    ("observation_coverage", "geometry"),
    ("weather_forecasts", "location"),
)


def upgrade() -> None:
    for table, column in OPTIONAL_GEOMETRIES:
        op.alter_column(table, column, nullable=True, schema="science")
    bind = op.get_bind()
    assert isinstance(bind, Connection)
    with bind.connection.driver_connection.cursor() as cursor:
        cursor.execute(Path(__file__).with_name("0002_guards.sql").read_text(encoding="utf-8"), prepare=False)


def downgrade() -> None:
    bind = op.get_bind()
    name = bind.exec_driver_sql("SELECT current_database()").scalar_one()
    if not (
        op.get_context().config.attributes.get("isolated_database") == name
        and name.startswith("afet360_test_")
    ):
        raise RuntimeError("Destructive science downgrade is restricted to isolated test databases.")
    for table, guard in (
        ("observation_coverage", "coverage_source"),
        ("research_predictions", "training_cutoff"),
        ("prediction_outcomes", "outcome_protocol"),
        ("prediction_corrections", "correction_domain"),
    ):
        op.execute(f"DROP TRIGGER verify_{guard} ON science.{table}")
        op.execute(f"DROP FUNCTION science.check_{guard}()")
    for table, column in OPTIONAL_GEOMETRIES:
        op.alter_column(table, column, nullable=False, schema="science")
