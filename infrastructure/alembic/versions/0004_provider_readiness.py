"""Store bounded Phase 2A provider access evidence on the operational registry."""

from alembic import op

revision = "0004_provider_readiness"
down_revision = "0003_operational_foundation"
branch_labels = None
depends_on = None


LEGACY_FIELDS = "id, kind, adapter_version, status, health, checked_at, error_class"


def upgrade() -> None:
    op.execute("""
        ALTER TABLE operational.providers
        ADD COLUMN readiness_probe jsonb,
        ADD COLUMN last_access_success_at timestamptz,
        ADD CONSTRAINT ck_provider_probe_evidence CHECK (
            readiness_probe IS NULL OR (
                jsonb_typeof(readiness_probe)='object'
                AND readiness_probe->>'source_id'=id
                AND readiness_probe->>'schema_version'='1'
                AND kind='EXTERNAL'
                AND octet_length(readiness_probe::text)<=2048
            ) IS TRUE
        )
    """)
    op.execute(f"""
        CREATE OR REPLACE VIEW operational.provider_status AS
        SELECT {LEGACY_FIELDS}, readiness_probe, last_access_success_at FROM operational.providers
    """)
    op.execute("""
        GRANT UPDATE (readiness_probe, last_access_success_at)
        ON operational.providers TO afet360_ops_worker
    """)


def downgrade() -> None:
    name = op.get_bind().exec_driver_sql("SELECT current_database()").scalar_one()
    if not (
        op.get_context().config.attributes.get("isolated_database") == name
        and name.startswith("afet360_test_")
    ):
        raise RuntimeError(
            "Destructive provider downgrade is restricted to isolated test databases."
        )
    op.execute("DROP VIEW operational.provider_status")
    op.execute(
        "ALTER TABLE operational.providers DROP COLUMN readiness_probe, DROP COLUMN last_access_success_at"
    )
    op.execute(
        f"CREATE VIEW operational.provider_status AS SELECT {LEGACY_FIELDS} FROM operational.providers"
    )
    op.execute("GRANT SELECT ON operational.provider_status TO afet360_app")
