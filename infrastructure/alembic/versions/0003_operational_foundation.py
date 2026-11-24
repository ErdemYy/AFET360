"""Add the local operational queue, scheduler, and read-only projections."""

from pathlib import Path

from alembic import op
from sqlalchemy.engine import Connection

revision = "0003_operational_foundation"
down_revision = "0002_scientific_integrity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    assert isinstance(bind, Connection)
    ddl = Path(__file__).with_name("0003_operational.sql").read_text(encoding="utf-8")
    with bind.connection.driver_connection.cursor() as cursor:
        cursor.execute(ddl, prepare=False)


def downgrade() -> None:
    bind = op.get_bind()
    name = bind.exec_driver_sql("SELECT current_database()").scalar_one()
    if not (
        op.get_context().config.attributes.get("isolated_database") == name
        and name.startswith("afet360_test_")
    ):
        raise RuntimeError("Destructive operational downgrade is restricted to isolated test databases.")
    op.execute("DROP SCHEMA operational CASCADE")
