"""Add bounded forecast ingestion receipts to the existing scientific schema."""

from alembic import op

revision = "0005_weather_forecast"
down_revision = "0004_provider_readiness"
branch_labels = None
depends_on = None

SCHEDULE_CHECK = (
    "interval_seconds BETWEEN 5 AND 86400 AND misfire_policy = 'COALESCE' AND "
    "{kind} AND jsonb_typeof(payload)='object' AND octet_length(payload::text)<=4096"
)
LEGACY_KIND = "kind = 'SYNTHETIC_PROBE'"
WEATHER_KIND = "kind IN ('SYNTHETIC_PROBE','OPEN_METEO_FORECAST')"


def queue_constraints(kind: str) -> None:
    op.drop_constraint("ck_job_type", "jobs", schema="operational")
    op.create_check_constraint("ck_job_type", "jobs", f"{kind} AND payload_version = 1", schema="operational")
    op.drop_constraint("ck_schedule_configuration", "job_schedules", schema="operational")
    op.create_check_constraint(
        "ck_schedule_configuration", "job_schedules", SCHEDULE_CHECK.format(kind=kind), schema="operational",
    )


def upgrade() -> None:
    queue_constraints(WEATHER_KIND)
    op.execute("""
        ALTER TABLE operational.job_schedules ADD CONSTRAINT ck_weather_schedule_budget
        CHECK (kind <> 'OPEN_METEO_FORECAST' OR
            (interval_seconds >= 21600 AND payload @> '{"retain_raw": false}'::jsonb));

        ALTER TABLE science.forecast_runs ALTER COLUMN forecast_initialized_at DROP NOT NULL,
            ADD CONSTRAINT ck_forecast_runs_unknown_run_time
            CHECK (forecast_initialized_at IS NOT NULL OR
                (provider='open_meteo' AND origin='FORECAST' AND forecast_issued_at IS NULL)),
            ADD CONSTRAINT uq_forecast_id_revision UNIQUE (id, source_revision_id);

        CREATE TABLE operational.weather_ingestions (
            job_id uuid PRIMARY KEY REFERENCES operational.jobs(id),
            forecast_run_id uuid NOT NULL,
            source_revision_id uuid NOT NULL,
            provenance_id uuid NOT NULL,
            location_id varchar(32) NOT NULL,
            requested_location geometry(POINT,4326) NOT NULL,
            returned_location geometry(POINT,4326) NOT NULL,
            retrieved_at timestamptz NOT NULL,
            first_valid_at timestamptz NOT NULL,
            last_valid_at timestamptz NOT NULL,
            request_url varchar(1024) NOT NULL,
            request_signature varchar(64) NOT NULL,
            http_status integer NOT NULL,
            response_format varchar(24) NOT NULL,
            http_attempts integer NOT NULL,
            response_bytes integer NOT NULL,
            response_sha256 varchar(64) NOT NULL,
            parser_version varchar(64) NOT NULL,
            documentation_url varchar(256) NOT NULL,
            documentation_reviewed varchar(10) NOT NULL,
            record_count integer NOT NULL,
            missing_value_count integer NOT NULL,
            raw_body bytea,
            CONSTRAINT fk_weather_ingestion_run FOREIGN KEY (forecast_run_id, source_revision_id)
                REFERENCES science.forecast_runs(id, source_revision_id),
            CONSTRAINT fk_weather_ingestion_provenance FOREIGN KEY (provenance_id, source_revision_id)
                REFERENCES science.provenance_records(id, source_revision_id),
            CONSTRAINT ck_weather_receipt CHECK (
                location_id IN ('mugla-central','mugla-coast','mugla-inland')
                AND first_valid_at <= last_valid_at AND last_valid_at > retrieved_at
                AND last_valid_at - first_valid_at <= interval '72 hours'
                AND request_signature ~ '^[0-9a-f]{64}$' AND response_sha256 ~ '^[0-9a-f]{64}$'
                AND http_status = 200 AND response_format = 'application/json'
                AND http_attempts BETWEEN 1 AND 3 AND response_bytes BETWEEN 1 AND 16384
                AND record_count > 0 AND missing_value_count >= 0
                AND record_count + missing_value_count =
                    6 * (1 + extract(epoch FROM last_valid_at - first_valid_at) / 3600)
                AND (raw_body IS NULL OR octet_length(raw_body) = response_bytes)
            ),
            CONSTRAINT ck_weather_receipt_geometry CHECK (
                NOT ST_IsEmpty(requested_location) AND NOT ST_IsEmpty(returned_location)
                AND ST_X(requested_location) BETWEEN -180 AND 180 AND ST_Y(requested_location) BETWEEN -90 AND 90
                AND ST_X(returned_location) BETWEEN -180 AND 180 AND ST_Y(returned_location) BETWEEN -90 AND 90
            )
        );
        CREATE INDEX ix_weather_receipt_location ON operational.weather_ingestions
            (location_id, retrieved_at DESC, job_id DESC);
        CREATE INDEX ix_weather_receipt_run ON operational.weather_ingestions (forecast_run_id, retrieved_at DESC);
        CREATE TRIGGER immutable_record BEFORE UPDATE OR DELETE ON operational.weather_ingestions
            FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();

        CREATE TRIGGER immutable_receipts BEFORE TRUNCATE ON operational.weather_ingestions
            FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

        GRANT USAGE ON SCHEMA science TO afet360_ops_worker;
        GRANT SELECT, INSERT ON science.source_revisions, science.provenance_records,
            science.forecast_runs, science.weather_forecasts TO afet360_ops_worker;
        GRANT SELECT, INSERT ON operational.weather_ingestions TO afet360_ops_worker;
        GRANT SELECT (job_id, forecast_run_id, source_revision_id, provenance_id, location_id,
            requested_location, returned_location, retrieved_at, first_valid_at, last_valid_at, request_url,
            request_signature, http_status, response_format, http_attempts, response_bytes, response_sha256,
            parser_version, documentation_url, documentation_reviewed, record_count, missing_value_count)
            ON operational.weather_ingestions TO afet360_app;

        INSERT INTO science.data_sources (id, key, name, provider, documentation_url, retrieval_method,
            status, verification)
        VALUES ('bc37ae98-c736-5ec3-8b61-62113b53cd2a', 'open_meteo_forecast', 'Open-Meteo Forecast API',
            'open_meteo', 'https://open-meteo.com/en/docs', 'HTTPS GET', 'UNKNOWN', 'UNVERIFIED');
        INSERT INTO science.source_datasets (id, source_id, identifier, version, product_type, license_ref,
            attribution, native_spatial_resolution, spatial_unit)
        VALUES ('85c3b246-84ba-59f1-ac5c-462dac6af00a', 'bc37ae98-c736-5ec3-8b61-62113b53cd2a',
            'icon_global', 'live-api-v1', 'NUMERICAL_WEATHER_FORECAST', 'https://creativecommons.org/licenses/by/4.0/',
            'Weather data by Open-Meteo.com, based on DWD ICON Global. Normalized by AFET360.', 13, 'km');
        UPDATE operational.providers SET adapter_version='2B.1', status='DISABLED' WHERE id='open_meteo';
    """)


def downgrade() -> None:
    connection = op.get_bind()
    name = connection.exec_driver_sql("SELECT current_database()").scalar_one()
    if not (op.get_context().config.attributes.get("isolated_database") == name
            and name.startswith("afet360_test_")):
        raise RuntimeError("Destructive forecast downgrade is restricted to isolated test databases.")
    if connection.exec_driver_sql("""
        SELECT EXISTS (SELECT 1 FROM operational.jobs WHERE kind='OPEN_METEO_FORECAST')
            OR EXISTS (SELECT 1 FROM operational.job_schedules WHERE kind='OPEN_METEO_FORECAST')
    """).scalar_one():
        raise RuntimeError("Forecast downgrade requires an isolated database without pilot jobs.")
    op.execute("""
        DROP TABLE operational.weather_ingestions;
        REVOKE SELECT, INSERT ON science.source_revisions, science.provenance_records,
            science.forecast_runs, science.weather_forecasts FROM afet360_ops_worker;
        REVOKE USAGE ON SCHEMA science FROM afet360_ops_worker;
        ALTER TABLE science.forecast_runs DROP CONSTRAINT ck_forecast_runs_unknown_run_time,
            DROP CONSTRAINT uq_forecast_id_revision, ALTER COLUMN forecast_initialized_at SET NOT NULL;
        ALTER TABLE operational.job_schedules DROP CONSTRAINT ck_weather_schedule_budget;
        ALTER TABLE science.source_datasets DISABLE TRIGGER immutable_rows;
        DELETE FROM science.source_datasets WHERE id='85c3b246-84ba-59f1-ac5c-462dac6af00a';
        ALTER TABLE science.source_datasets ENABLE TRIGGER immutable_rows;
        ALTER TABLE science.data_sources DISABLE TRIGGER immutable_rows;
        DELETE FROM science.data_sources WHERE id='bc37ae98-c736-5ec3-8b61-62113b53cd2a';
        ALTER TABLE science.data_sources ENABLE TRIGGER immutable_rows;
        UPDATE operational.providers SET adapter_version=NULL, status='NOT_IMPLEMENTED' WHERE id='open_meteo';
    """)
    queue_constraints(LEGACY_KIND)
