"""Add NASA FIRMS VIIRS observation ingestion receipts and normalized attributes."""

from alembic import op

revision = "0006_firms_observations"
down_revision = "0005_weather_forecast"
branch_labels = None
depends_on = None

SCHEDULE_CHECK = (
    "interval_seconds BETWEEN 5 AND 86400 AND misfire_policy = 'COALESCE' AND "
    "{kind} AND jsonb_typeof(payload)='object' AND octet_length(payload::text)<=4096"
)
PREV_KIND = "kind IN ('SYNTHETIC_PROBE','OPEN_METEO_FORECAST')"
FIRMS_KIND = "kind IN ('SYNTHETIC_PROBE','OPEN_METEO_FORECAST','NASA_FIRMS_INGESTION')"


def queue_constraints(kind: str) -> None:
    op.drop_constraint("ck_job_type", "jobs", schema="operational")
    op.create_check_constraint(
        "ck_job_type", "jobs", f"{kind} AND payload_version = 1", schema="operational"
    )
    op.drop_constraint("ck_schedule_configuration", "job_schedules", schema="operational")
    op.create_check_constraint(
        "ck_schedule_configuration",
        "job_schedules",
        SCHEDULE_CHECK.format(kind=kind),
        schema="operational",
    )


def upgrade() -> None:
    queue_constraints(FIRMS_KIND)
    op.execute("""
        ALTER TABLE operational.job_schedules ADD CONSTRAINT ck_firms_schedule_budget
        CHECK (kind <> 'NASA_FIRMS_INGESTION' OR
            (interval_seconds >= 3600 AND payload @> '{"retain_raw": false}'::jsonb));

        CREATE TABLE operational.firms_ingestions (
            job_id uuid PRIMARY KEY REFERENCES operational.jobs(id),
            source_revision_id uuid NOT NULL,
            provenance_id uuid NOT NULL,
            source_id varchar(32) NOT NULL,
            product_family varchar(16) NOT NULL,
            satellite varchar(32) NOT NULL,
            instrument varchar(16) NOT NULL,
            bbox_id varchar(32) NOT NULL,
            bbox_geometry geometry(POLYGON,4326) NOT NULL,
            day_range integer NOT NULL,
            requested_date varchar(10),
            retrieved_at timestamptz NOT NULL,
            request_url_redacted varchar(512) NOT NULL,
            request_signature varchar(64) NOT NULL,
            http_status integer NOT NULL,
            response_format varchar(24) NOT NULL,
            http_attempts integer NOT NULL,
            response_bytes integer NOT NULL,
            response_sha256 varchar(64) NOT NULL,
            canonical_sha256 varchar(64) NOT NULL,
            parser_version varchar(64) NOT NULL,
            documentation_url varchar(256) NOT NULL,
            documentation_reviewed varchar(10) NOT NULL,
            accepted_row_count integer NOT NULL,
            rejected_row_count integer NOT NULL,
            duplicate_row_count integer NOT NULL,
            coverage_status varchar(24) NOT NULL,
            raw_body bytea,
            CONSTRAINT fk_firms_ingestion_provenance FOREIGN KEY (provenance_id, source_revision_id)
                REFERENCES science.provenance_records(id, source_revision_id),
            CONSTRAINT ck_firms_receipt CHECK (
                source_id IN ('VIIRS_SNPP_NRT','VIIRS_SNPP_SP','VIIRS_NOAA20_NRT',
                    'VIIRS_NOAA20_SP','VIIRS_NOAA21_NRT','VIIRS_NOAA21_SP')
                AND product_family IN ('NRT','STANDARD') AND instrument = 'VIIRS'
                AND bbox_id = 'mugla-pilot-bbox' AND day_range BETWEEN 1 AND 5
                AND (requested_date IS NULL OR requested_date ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$')
                AND request_url_redacted LIKE '%/[REDACTED]/%'
                AND request_signature ~ '^[0-9a-f]{64}$'
                AND response_sha256 ~ '^[0-9a-f]{64}$' AND canonical_sha256 ~ '^[0-9a-f]{64}$'
                AND http_status = 200 AND response_format IN ('text/csv','text/plain')
                AND http_attempts BETWEEN 1 AND 3 AND response_bytes BETWEEN 1 AND 2097152
                AND accepted_row_count >= 0 AND rejected_row_count >= 0 AND duplicate_row_count >= 0
                AND coverage_status = 'UNKNOWN'
                AND (raw_body IS NULL OR octet_length(raw_body) = response_bytes)
            ),
            CONSTRAINT ck_firms_receipt_geometry CHECK (
                NOT ST_IsEmpty(bbox_geometry) AND ST_IsValid(bbox_geometry)
            )
        );
        CREATE INDEX ix_firms_receipt_source ON operational.firms_ingestions
            (source_id, retrieved_at DESC, job_id DESC);
        CREATE INDEX ix_firms_receipt_revision ON operational.firms_ingestions
            (source_revision_id, retrieved_at DESC);
        CREATE TRIGGER immutable_firms_receipt_row BEFORE UPDATE OR DELETE ON operational.firms_ingestions
            FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
        CREATE TRIGGER immutable_firms_receipt_truncate BEFORE TRUNCATE ON operational.firms_ingestions
            FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

        CREATE TABLE operational.firms_observation_attributes (
            observation_id uuid PRIMARY KEY REFERENCES science.observations(id),
            source_revision_id uuid NOT NULL,
            ingestion_job_id uuid NOT NULL REFERENCES operational.jobs(id),
            source_id varchar(32) NOT NULL,
            product_family varchar(16) NOT NULL,
            satellite varchar(32) NOT NULL,
            instrument varchar(16) NOT NULL,
            product_version varchar(32) NOT NULL,
            bright_ti4_k double precision NOT NULL,
            bright_ti5_k double precision NOT NULL,
            scan_km double precision NOT NULL,
            track_km double precision NOT NULL,
            raw_confidence varchar(16) NOT NULL,
            confidence_class varchar(16) NOT NULL,
            frp_mw double precision NOT NULL,
            daynight varchar(1) NOT NULL,
            anomaly_type integer,
            CONSTRAINT ck_firms_obs_attributes CHECK (
                source_id IN ('VIIRS_SNPP_NRT','VIIRS_SNPP_SP','VIIRS_NOAA20_NRT',
                    'VIIRS_NOAA20_SP','VIIRS_NOAA21_NRT','VIIRS_NOAA21_SP')
                AND product_family IN ('NRT','STANDARD') AND instrument = 'VIIRS'
                AND confidence_class IN ('LOW','NOMINAL','HIGH') AND daynight IN ('D','N')
                AND bright_ti4_k > 0 AND bright_ti5_k > 0 AND scan_km > 0 AND track_km > 0 AND frp_mw >= 0
                AND (anomaly_type IS NULL OR anomaly_type BETWEEN 0 AND 3)
            )
        );
        CREATE INDEX ix_firms_obs_source_conf ON operational.firms_observation_attributes
            (source_id, confidence_class);
        CREATE TRIGGER immutable_firms_attr_row BEFORE UPDATE OR DELETE ON operational.firms_observation_attributes
            FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
        CREATE TRIGGER immutable_firms_attr_truncate BEFORE TRUNCATE ON operational.firms_observation_attributes
            FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

        GRANT SELECT, INSERT ON science.observations TO afet360_ops_worker;
        GRANT SELECT, INSERT ON operational.firms_ingestions,
            operational.firms_observation_attributes TO afet360_ops_worker;
        GRANT SELECT (job_id, source_revision_id, provenance_id, source_id, product_family,
            satellite, instrument, bbox_id, bbox_geometry, day_range, requested_date, retrieved_at,
            request_url_redacted, request_signature, http_status, response_format, http_attempts,
            response_bytes, response_sha256, canonical_sha256, parser_version, documentation_url,
            documentation_reviewed, accepted_row_count, rejected_row_count, duplicate_row_count,
            coverage_status)
            ON operational.firms_ingestions TO afet360_app;
        GRANT SELECT ON operational.firms_observation_attributes TO afet360_app;

        INSERT INTO science.data_sources (id, key, name, provider, documentation_url, retrieval_method,
            status, verification)
        VALUES ('2e62e60e-7b25-5e8b-a7cc-9988f8a4b211', 'nasa_firms_viirs', 'NASA FIRMS VIIRS 375m Area API',
            'nasa_firms', 'https://firms.modaps.eosdis.nasa.gov/content/academy/data_api/firms_api_use.html',
            'HTTPS GET CSV', 'UNKNOWN', 'UNVERIFIED');

        INSERT INTO science.source_datasets (id, source_id, identifier, version, product_type, license_ref,
            attribution, native_spatial_resolution, spatial_unit)
        VALUES
            ('3a4d620a-1767-513f-8b3d-90910f3c6a01', '2e62e60e-7b25-5e8b-a7cc-9988f8a4b211',
             'VIIRS_SNPP_NRT', 'nrt-v1', 'ACTIVE_FIRE_DETECTION',
             'https://science.nasa.gov/researchers/science-information-policy/',
             'Active fire / thermal anomaly data by NASA LANCE FIRMS (EOSDIS), VIIRS 375m. Normalized by AFET360.', 375, 'm'),
            ('3a4d620a-1767-513f-8b3d-90910f3c6a02', '2e62e60e-7b25-5e8b-a7cc-9988f8a4b211',
             'VIIRS_SNPP_SP', 'sp-v1', 'ACTIVE_FIRE_DETECTION',
             'https://science.nasa.gov/researchers/science-information-policy/',
             'Active fire / thermal anomaly data by NASA LANCE FIRMS (EOSDIS), VIIRS 375m. Normalized by AFET360.', 375, 'm'),
            ('3a4d620a-1767-513f-8b3d-90910f3c6a03', '2e62e60e-7b25-5e8b-a7cc-9988f8a4b211',
             'VIIRS_NOAA20_NRT', 'nrt-v1', 'ACTIVE_FIRE_DETECTION',
             'https://science.nasa.gov/researchers/science-information-policy/',
             'Active fire / thermal anomaly data by NASA LANCE FIRMS (EOSDIS), VIIRS 375m. Normalized by AFET360.', 375, 'm'),
            ('3a4d620a-1767-513f-8b3d-90910f3c6a04', '2e62e60e-7b25-5e8b-a7cc-9988f8a4b211',
             'VIIRS_NOAA20_SP', 'sp-v1', 'ACTIVE_FIRE_DETECTION',
             'https://science.nasa.gov/researchers/science-information-policy/',
             'Active fire / thermal anomaly data by NASA LANCE FIRMS (EOSDIS), VIIRS 375m. Normalized by AFET360.', 375, 'm'),
            ('3a4d620a-1767-513f-8b3d-90910f3c6a05', '2e62e60e-7b25-5e8b-a7cc-9988f8a4b211',
             'VIIRS_NOAA21_NRT', 'nrt-v1', 'ACTIVE_FIRE_DETECTION',
             'https://science.nasa.gov/researchers/science-information-policy/',
             'Active fire / thermal anomaly data by NASA LANCE FIRMS (EOSDIS), VIIRS 375m. Normalized by AFET360.', 375, 'm'),
            ('3a4d620a-1767-513f-8b3d-90910f3c6a06', '2e62e60e-7b25-5e8b-a7cc-9988f8a4b211',
             'VIIRS_NOAA21_SP', 'sp-v1', 'ACTIVE_FIRE_DETECTION',
             'https://science.nasa.gov/researchers/science-information-policy/',
             'Active fire / thermal anomaly data by NASA LANCE FIRMS (EOSDIS), VIIRS 375m. Normalized by AFET360.', 375, 'm');

        UPDATE operational.providers SET adapter_version='2C.1', status='DISABLED' WHERE id='nasa_firms';
    """)


def downgrade() -> None:
    connection = op.get_bind()
    name = connection.exec_driver_sql("SELECT current_database()").scalar_one()
    if not (
        op.get_context().config.attributes.get("isolated_database") == name
        and name.startswith("afet360_test_")
    ):
        raise RuntimeError(
            "Destructive FIRMS downgrade is restricted to isolated test databases."
        )
    if connection.exec_driver_sql("""
        SELECT EXISTS (SELECT 1 FROM operational.jobs WHERE kind='NASA_FIRMS_INGESTION')
            OR EXISTS (SELECT 1 FROM operational.job_schedules WHERE kind='NASA_FIRMS_INGESTION')
    """).scalar_one():
        raise RuntimeError(
            "FIRMS downgrade requires an isolated database without FIRMS jobs."
        )
    op.execute("""
        DROP TABLE operational.firms_observation_attributes;
        DROP TABLE operational.firms_ingestions;
        REVOKE SELECT, INSERT ON science.observations FROM afet360_ops_worker;
        ALTER TABLE operational.job_schedules DROP CONSTRAINT ck_firms_schedule_budget;
        ALTER TABLE science.source_datasets DISABLE TRIGGER immutable_rows;
        DELETE FROM science.source_datasets WHERE source_id='2e62e60e-7b25-5e8b-a7cc-9988f8a4b211';
        ALTER TABLE science.source_datasets ENABLE TRIGGER immutable_rows;
        ALTER TABLE science.data_sources DISABLE TRIGGER immutable_rows;
        DELETE FROM science.data_sources WHERE id='2e62e60e-7b25-5e8b-a7cc-9988f8a4b211';
        ALTER TABLE science.data_sources ENABLE TRIGGER immutable_rows;
        UPDATE operational.providers SET adapter_version=NULL, status='NOT_IMPLEMENTED' WHERE id='nasa_firms';
    """)
    queue_constraints(PREV_KIND)
