"""Add the bounded USGS catalog pilot and its immutable lineage."""

from alembic import op

revision = "0007_earthquake_catalog"
down_revision = "0006_firms_observations"
branch_labels = None
depends_on = None

OLD_KINDS = "'SYNTHETIC_PROBE','OPEN_METEO_FORECAST','NASA_FIRMS_INGESTION'"
USGS_SOURCE = "9b44d11e-eb0f-4995-96db-1b1d9710bb45"
USGS_DATASET = "baa4535d-3182-45c3-b228-fd3acd1c0a66"


def job_types(kinds: str) -> None:
    op.drop_constraint("ck_job_type", "jobs", schema="operational")
    op.create_check_constraint(
        "ck_job_type",
        "jobs",
        f"kind IN ({kinds}) AND payload_version = 1",
        schema="operational",
    )


def upgrade() -> None:
    job_types(OLD_KINDS + ",'EARTHQUAKE_PILOT'")
    op.execute(f"""
        CREATE TABLE operational.earthquake_revisions (
            revision_id uuid PRIMARY KEY REFERENCES science.source_revisions(id),
            observation_id uuid NOT NULL UNIQUE REFERENCES science.observations(id),
            event_id uuid NOT NULL,
            provider varchar(8) NOT NULL,
            updated_at timestamptz,
            magnitude double precision NOT NULL,
            magnitude_type varchar(32),
            event_status varchar(32),
            attributes jsonb NOT NULL,
            CONSTRAINT ck_earthquake_rights CHECK (
                provider = 'usgs' AND jsonb_typeof(attributes) = 'object'
            )
        );
        CREATE INDEX ix_earthquake_event_revision ON operational.earthquake_revisions (event_id, updated_at DESC);
        CREATE TABLE operational.earthquake_ingestions (
            job_id uuid PRIMARY KEY REFERENCES operational.jobs(id),
            retrieved_at timestamptz NOT NULL,
            raw_sha256 varchar(64) NOT NULL,
            request_sha256 varchar(64) NOT NULL,
            revision_ids jsonb NOT NULL,
            record_count integer NOT NULL,
            response_bytes integer NOT NULL,
            CONSTRAINT ck_earthquake_receipt CHECK (
                record_count BETWEEN 0 AND 4 AND response_bytes BETWEEN 1 AND 65536
                AND raw_sha256 ~ '^[0-9a-f]{{64}}$' AND request_sha256 ~ '^[0-9a-f]{{64}}$'
                AND jsonb_typeof(revision_ids)='array' AND jsonb_array_length(revision_ids)=record_count
            )
        );
        GRANT SELECT ON operational.earthquake_revisions, operational.earthquake_ingestions TO afet360_app;
        GRANT SELECT, INSERT ON operational.earthquake_revisions, operational.earthquake_ingestions
            TO afet360_ops_worker;
        INSERT INTO science.data_sources (id, key, name, provider, documentation_url, retrieval_method,
            status, verification)
        VALUES ('{USGS_SOURCE}', 'usgs_fdsn_catalog', 'USGS Earthquake Catalog', 'usgs',
            'https://earthquake.usgs.gov/fdsnws/event/1/', 'HTTPS GET GeoJSON', 'UNKNOWN', 'UNVERIFIED');
        INSERT INTO science.source_datasets (id, source_id, identifier, version, product_type, license_ref,
            attribution)
        VALUES ('{USGS_DATASET}', '{USGS_SOURCE}', 'usgs-neic-catalog', 'fdsn-v1', 'EARTHQUAKE_CATALOG',
            'https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits',
            'U.S. Geological Survey');
        UPDATE operational.providers SET adapter_version='2D.1', status='DISABLED' WHERE id='usgs';
    """)
    for table in ("earthquake_revisions", "earthquake_ingestions"):
        op.execute(f"""
            CREATE TRIGGER immutable_{table}_row BEFORE UPDATE OR DELETE ON operational.{table}
                FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
            CREATE TRIGGER immutable_{table}_truncate BEFORE TRUNCATE ON operational.{table}
                FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();
        """)


def downgrade() -> None:
    connection = op.get_bind()
    name = connection.exec_driver_sql("SELECT current_database()").scalar_one()
    if not (
        op.get_context().config.attributes.get("isolated_database") == name
        and name.startswith("afet360_test_")
    ):
        raise RuntimeError("Earthquake downgrade requires an isolated test database.")
    if connection.exec_driver_sql(
        "SELECT EXISTS (SELECT 1 FROM operational.jobs WHERE kind='EARTHQUAKE_PILOT') "
        f"OR EXISTS (SELECT 1 FROM science.source_revisions WHERE dataset_id='{USGS_DATASET}')"
    ).scalar_one():
        raise RuntimeError("Earthquake downgrade requires an empty pilot catalog.")
    op.execute(f"""
        DROP TABLE operational.earthquake_ingestions, operational.earthquake_revisions;
        ALTER TABLE science.source_datasets DISABLE TRIGGER immutable_rows;
        DELETE FROM science.source_datasets WHERE id='{USGS_DATASET}';
        ALTER TABLE science.source_datasets ENABLE TRIGGER immutable_rows;
        ALTER TABLE science.data_sources DISABLE TRIGGER immutable_rows;
        DELETE FROM science.data_sources WHERE id='{USGS_SOURCE}';
        ALTER TABLE science.data_sources ENABLE TRIGGER immutable_rows;
        UPDATE operational.providers SET adapter_version=NULL, status='NOT_IMPLEMENTED' WHERE id='usgs';
    """)
    job_types(OLD_KINDS)
