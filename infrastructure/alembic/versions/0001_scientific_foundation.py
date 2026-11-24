"""Freeze the Phase 1B scientific schema and its integrity guards."""

from pathlib import Path

from alembic import op
from sqlalchemy.engine import Connection

revision = "0001_scientific_foundation"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    bind.exec_driver_sql("""
        DO $check$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_extension
                           WHERE extname = 'postgis' AND extnamespace = 'public'::regnamespace) THEN
                RAISE EXCEPTION 'Required PostGIS extension is missing from public';
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
                RAISE EXCEPTION 'Required AFET360 application role is missing';
            END IF;
        END
        $check$;
    """)
    for name in ("0001_tables.sql", "0001_guards.sql"):
        sql = (Path(__file__).parent / name).read_text(encoding="utf-8")
        # The revision is a static SQL script, including literal PL/pgSQL format codes.
        assert isinstance(bind, Connection)
        with bind.connection.driver_connection.cursor() as cursor:
            cursor.execute(sql, prepare=False)


def downgrade() -> None:
    bind = op.get_bind()
    name = bind.exec_driver_sql("SELECT current_database()").scalar_one()
    if not (
        op.get_context().config.attributes.get("isolated_database") == name
        and name.startswith("afet360_test_")
    ):
        raise RuntimeError("Destructive science downgrade is restricted to isolated test databases.")
    # Reviewed destructive rollback, only after the isolated-name check above.
    op.execute("DROP SCHEMA science CASCADE")
