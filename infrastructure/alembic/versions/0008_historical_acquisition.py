"""Add immutable metadata and bounded raw archive retention for historical pilots."""

from alembic import op

revision = "0008_historical_acquisition"
down_revision = "0007_earthquake_catalog"
branch_labels = None
depends_on = None

KINDS = (
    "'SYNTHETIC_PROBE','OPEN_METEO_FORECAST','NASA_FIRMS_INGESTION','EARTHQUAKE_PILOT'"
)
SOURCE = "ec11fc75-e413-48c4-ad01-5620dcaf0baa"
FORECAST = "4700067d-4e11-40f2-8a4a-a581bfcfa945"
REANALYSIS = "e6246065-1cc8-4ab2-a539-d34e44292d70"


def kinds(value: str) -> None:
    op.drop_constraint("ck_job_type", "jobs", schema="operational")
    op.create_check_constraint(
        "ck_job_type",
        "jobs",
        f"kind IN ({value}) AND payload_version = 1",
        schema="operational",
    )


def upgrade() -> None:
    kinds(KINDS + ",'HISTORICAL_PILOT'")
    op.execute(f"""
        CREATE TABLE operational.historical_acquisitions (
            id uuid PRIMARY KEY,
            job_id uuid NOT NULL UNIQUE REFERENCES operational.jobs(id),
            plan_id varchar(40) NOT NULL,
            provider varchar(16) NOT NULL,
            retrieved_at timestamptz NOT NULL,
            source_revision_id uuid,
            provenance_id uuid,
            quality_status varchar(16) NOT NULL,
            manifest jsonb NOT NULL,
            raw_body bytea,
            CONSTRAINT fk_historical_provenance FOREIGN KEY (provenance_id,source_revision_id)
                REFERENCES science.provenance_records(id,source_revision_id),
            CONSTRAINT ck_historical_acquisition CHECK (
                ((quality_status='QUARANTINED' AND source_revision_id IS NULL AND provenance_id IS NULL)
                OR (quality_status IN ('ACCEPTED','PARTIAL','EMPTY_VALID') AND source_revision_id IS NOT NULL
                    AND provenance_id IS NOT NULL))
                AND jsonb_typeof(manifest)='object' AND provider IN ('nasa_firms','open_meteo')
                AND (raw_body IS NULL OR (provider='open_meteo' AND quality_status IN ('ACCEPTED','PARTIAL')
                    AND octet_length(raw_body) BETWEEN 1 AND 16384))
            )
        );
        CREATE INDEX ix_historical_plan ON operational.historical_acquisitions (plan_id,retrieved_at DESC);
        CREATE TRIGGER immutable_historical_row BEFORE UPDATE OR DELETE ON operational.historical_acquisitions
            FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
        CREATE TRIGGER immutable_historical_truncate BEFORE TRUNCATE ON operational.historical_acquisitions
            FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();
        GRANT SELECT (id, job_id, plan_id, provider, retrieved_at, source_revision_id,
            provenance_id, quality_status, manifest) ON operational.historical_acquisitions TO afet360_app;
        GRANT SELECT, INSERT ON operational.historical_acquisitions TO afet360_ops_worker;
        INSERT INTO science.data_sources (id,key,name,provider,documentation_url,retrieval_method,status,verification)
        VALUES ('{SOURCE}', 'open_meteo_archive', 'Open-Meteo archive products', 'open_meteo',
            'https://open-meteo.com/en/docs/historical-forecast-api', 'HTTPS GET JSON', 'UNKNOWN', 'UNVERIFIED');
        INSERT INTO science.source_datasets (id,source_id,identifier,version,product_type,license_ref,attribution)
        VALUES ('{FORECAST}', '{SOURCE}', 'open-meteo-historical-forecast', 'icon_global', 'HISTORICAL_FORECAST',
            'https://creativecommons.org/licenses/by/4.0/', 'Open-Meteo'),
            ('{REANALYSIS}', '{SOURCE}', 'open-meteo-historical-weather', 'era5', 'REANALYSIS',
            'https://creativecommons.org/licenses/by/4.0/', 'Open-Meteo');
    """)


def downgrade() -> None:
    connection = op.get_bind()
    name = connection.exec_driver_sql("SELECT current_database()").scalar_one()
    if not (
        op.get_context().config.attributes.get("isolated_database") == name
        and name.startswith("afet360_test_")
    ):
        raise RuntimeError("Historical downgrade requires an isolated test database.")
    if connection.exec_driver_sql(
        "SELECT EXISTS (SELECT 1 FROM operational.jobs WHERE kind='HISTORICAL_PILOT') "
        f"OR EXISTS (SELECT 1 FROM science.source_revisions WHERE dataset_id IN ('{FORECAST}','{REANALYSIS}'))"
    ).scalar_one():
        raise RuntimeError("Historical downgrade requires an empty pilot catalog.")
    op.execute(f"""
        DROP TABLE operational.historical_acquisitions;
        ALTER TABLE science.source_datasets DISABLE TRIGGER immutable_rows;
        DELETE FROM science.source_datasets WHERE id IN ('{FORECAST}','{REANALYSIS}');
        ALTER TABLE science.source_datasets ENABLE TRIGGER immutable_rows;
        ALTER TABLE science.data_sources DISABLE TRIGGER immutable_rows;
        DELETE FROM science.data_sources WHERE id='{SOURCE}';
        ALTER TABLE science.data_sources ENABLE TRIGGER immutable_rows;
    """)
    kinds(KINDS)
