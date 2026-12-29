-- LIVE-1: Common Persistent Live Multi-Hazard Acquisition Schema (`live`)
-- Additive migration on top of `int_0002_permissions_and_audit`.
-- Enforces:
-- - Zero BYTEA columns.
-- - Least-privilege RBAC: `afet360_app` has SELECT only; `afet360_live_ingestor` has ZERO DELETE/TRUNCATE.
-- - Append-only immutability triggers on `live.observation_revisions` and `live.acquisition_manifests`.
-- - Provider event identity vs revision identity unique constraints.

CREATE SCHEMA IF NOT EXISTS live;

GRANT USAGE ON SCHEMA live TO afet360_app;

-- Dedicated minimum-privilege live ingestion writer role (no superuser, no createdb, no createrole, no delete)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_live_ingestor') THEN
        CREATE ROLE afet360_live_ingestor NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
    END IF;
END
$$;

GRANT USAGE ON SCHEMA live TO afet360_live_ingestor;

-- Immutability guard function for append-only audit/revision tables
CREATE OR REPLACE FUNCTION live.prevent_append_only_mutation()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'Table %.% is append-only immutable; % is prohibited.',
        TG_TABLE_SCHEMA, TG_TABLE_NAME, TG_OP;
END;
$$;

-- 1. Source registry revisions (immutable audit of 29-source registry snapshots)
CREATE TABLE IF NOT EXISTS live.source_registry_revisions (
    id BIGSERIAL PRIMARY KEY,
    source_id TEXT NOT NULL,
    registry_revision_hash TEXT NOT NULL CHECK (registry_revision_hash ~ '^[0-9a-f]{64}$'),
    hazard_module TEXT NOT NULL,
    provider TEXT NOT NULL,
    access_status TEXT NOT NULL,
    ingestion_permitted BOOLEAN NOT NULL,
    license_id TEXT NOT NULL,
    endpoint_url TEXT,
    recommended_interval_minutes INTEGER NOT NULL CHECK (recommended_interval_minutes >= 0),
    expected_latency_minutes INTEGER NOT NULL CHECK (expected_latency_minutes >= 0),
    rate_limit_rpm INTEGER NOT NULL CHECK (rate_limit_rpm >= 0),
    spec_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_live_source_registry_rev UNIQUE (source_id, registry_revision_hash)
);

-- 2. Acquisition runs (full byte accounting including failed/retried transfers)
CREATE TABLE IF NOT EXISTS live.acquisition_runs (
    id BIGSERIAL PRIMARY KEY,
    run_id TEXT NOT NULL UNIQUE,
    source_id TEXT NOT NULL,
    hazard_module TEXT NOT NULL,
    dataset_revision TEXT NOT NULL,
    endpoint_url TEXT NOT NULL,
    http_status INTEGER,
    not_modified BOOLEAN NOT NULL DEFAULT FALSE,
    wire_transfer_bytes BIGINT NOT NULL DEFAULT 0 CHECK (wire_transfer_bytes >= 0),
    failed_or_retried_bytes BIGINT NOT NULL DEFAULT 0 CHECK (failed_or_retried_bytes >= 0),
    payload_sha256 TEXT CHECK (payload_sha256 IS NULL OR payload_sha256 ~ '^[0-9a-f]{64}$'),
    etag TEXT,
    last_modified TEXT,
    watermark_before_utc TIMESTAMPTZ,
    watermark_after_utc TIMESTAMPTZ,
    records_read INTEGER NOT NULL DEFAULT 0 CHECK (records_read >= 0),
    records_inserted INTEGER NOT NULL DEFAULT 0 CHECK (records_inserted >= 0),
    records_revised INTEGER NOT NULL DEFAULT 0 CHECK (records_revised >= 0),
    records_duplicate_skipped INTEGER NOT NULL DEFAULT 0 CHECK (records_duplicate_skipped >= 0),
    records_out_of_order INTEGER NOT NULL DEFAULT 0 CHECK (records_out_of_order >= 0),
    records_late_arriving INTEGER NOT NULL DEFAULT 0 CHECK (records_late_arriving >= 0),
    records_quarantined INTEGER NOT NULL DEFAULT 0 CHECK (records_quarantined >= 0),
    outcome_status TEXT NOT NULL CHECK (outcome_status IN (
        'SUCCESS', 'NOT_MODIFIED', 'DUPLICATE_ONLY', 'DEGRADED', 'FAILED', 'BLOCKED_BUDGET', 'BLOCKED_PERMISSION'
    )),
    error_code TEXT,
    error_detail TEXT,
    started_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    elapsed_seconds DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (elapsed_seconds >= 0)
);

CREATE INDEX IF NOT EXISTS ix_live_acq_runs_source_time
    ON live.acquisition_runs (source_id, started_at_utc DESC);

-- 3. Normalized observations (current/latest view per provider_event_id; upsert target)
CREATE TABLE IF NOT EXISTS live.normalized_observations (
    id BIGSERIAL PRIMARY KEY,
    source_id TEXT NOT NULL,
    provider_event_id TEXT NOT NULL,
    current_revision_id TEXT NOT NULL,
    revision_count INTEGER NOT NULL DEFAULT 1 CHECK (revision_count >= 1),
    record_type TEXT NOT NULL CHECK (record_type IN (
        'OBSERVATION', 'EARTHQUAKE_EVENT', 'STATION_CATALOG'
    )),
    hazard_module TEXT NOT NULL,
    data_role TEXT NOT NULL CHECK (data_role IN (
        'LIVE_EVENT_DETECTION', 'LIVE_OBSERVATION', 'OPERATIONAL_FORECAST',
        'REANALYSIS_HISTORICAL', 'HISTORICAL_OBSERVATION', 'STATIC_REFERENCE'
    )),
    location_key TEXT,
    latitude DOUBLE PRECISION CHECK (latitude IS NULL OR (latitude >= -90.0 AND latitude <= 90.0)),
    longitude DOUBLE PRECISION CHECK (longitude IS NULL OR (longitude >= -180.0 AND longitude <= 180.0)),
    geom GEOMETRY(Point, 4326),
    observation_time_utc TIMESTAMPTZ,
    publication_time_utc TIMESTAMPTZ,
    available_at_time_utc TIMESTAMPTZ,
    revision_available_at_utc TIMESTAMPTZ,
    retrieval_time_utc TIMESTAMPTZ NOT NULL,
    as_of_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    unit TEXT NOT NULL,
    value DOUBLE PRECISION,
    qc_status TEXT NOT NULL CHECK (qc_status IN ('PASS', 'SUSPECT', 'REJECTED')),
    is_late_arriving BOOLEAN NOT NULL DEFAULT FALSE,
    payload_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    first_ingested_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_updated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_run_id TEXT NOT NULL,
    CONSTRAINT uq_live_obs_source_event UNIQUE (source_id, provider_event_id)
);

CREATE INDEX IF NOT EXISTS ix_live_obs_source_time
    ON live.normalized_observations (source_id, observation_time_utc DESC);
CREATE INDEX IF NOT EXISTS ix_live_obs_type_time
    ON live.normalized_observations (record_type, observation_time_utc DESC);
CREATE INDEX IF NOT EXISTS ix_live_obs_geom
    ON live.normalized_observations USING GIST (geom);

-- 4. Append-only observation revision history (strictly immutable)
CREATE TABLE IF NOT EXISTS live.observation_revisions (
    id BIGSERIAL PRIMARY KEY,
    observation_id BIGINT NOT NULL REFERENCES live.normalized_observations(id),
    source_id TEXT NOT NULL,
    provider_event_id TEXT NOT NULL,
    revision_id TEXT NOT NULL,
    revision_seq INTEGER NOT NULL CHECK (revision_seq >= 1),
    record_type TEXT NOT NULL,
    observation_time_utc TIMESTAMPTZ,
    publication_time_utc TIMESTAMPTZ,
    revision_available_at_utc TIMESTAMPTZ,
    retrieval_time_utc TIMESTAMPTZ NOT NULL,
    unit TEXT NOT NULL,
    value DOUBLE PRECISION,
    qc_status TEXT NOT NULL CHECK (qc_status IN ('PASS', 'SUSPECT', 'REJECTED')),
    is_out_of_order BOOLEAN NOT NULL DEFAULT FALSE,
    is_late_arriving BOOLEAN NOT NULL DEFAULT FALSE,
    payload_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    run_id TEXT NOT NULL,
    ingested_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_live_obs_rev UNIQUE (source_id, provider_event_id, revision_id)
);

CREATE INDEX IF NOT EXISTS ix_live_obs_rev_obs_id
    ON live.observation_revisions (observation_id, revision_seq DESC);

DROP TRIGGER IF EXISTS trg_live_obs_rev_immutable ON live.observation_revisions;
CREATE TRIGGER trg_live_obs_rev_immutable
    BEFORE UPDATE OR DELETE ON live.observation_revisions
    FOR EACH ROW EXECUTE FUNCTION live.prevent_append_only_mutation();

-- 5. External provider forecasts (strictly separated from AFET360 models)
CREATE TABLE IF NOT EXISTS live.provider_forecasts (
    id BIGSERIAL PRIMARY KEY,
    source_id TEXT NOT NULL,
    provider_event_id TEXT NOT NULL,
    revision_id TEXT NOT NULL,
    hazard_module TEXT NOT NULL,
    location_key TEXT NOT NULL,
    latitude DOUBLE PRECISION NOT NULL CHECK (latitude >= -90.0 AND latitude <= 90.0),
    longitude DOUBLE PRECISION NOT NULL CHECK (longitude >= -180.0 AND longitude <= 180.0),
    geom GEOMETRY(Point, 4326),
    forecast_reference_time_utc TIMESTAMPTZ,
    valid_time_utc TIMESTAMPTZ NOT NULL,
    publication_time_utc TIMESTAMPTZ,
    retrieval_time_utc TIMESTAMPTZ NOT NULL,
    provider_model_version TEXT NOT NULL,
    strict_as_of_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    provider_forecast_not_afet360_model BOOLEAN NOT NULL DEFAULT TRUE CHECK (provider_forecast_not_afet360_model = TRUE),
    temperature_2m_degc DOUBLE PRECISION,
    relative_humidity_2m_pct DOUBLE PRECISION,
    wind_speed_10m_kmh DOUBLE PRECISION,
    wind_direction_10m_deg DOUBLE PRECISION,
    precipitation_mm DOUBLE PRECISION,
    payload_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    run_id TEXT NOT NULL,
    ingested_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_live_forecast_event_rev UNIQUE (source_id, provider_event_id, revision_id)
);

CREATE INDEX IF NOT EXISTS ix_live_forecasts_source_valid
    ON live.provider_forecasts (source_id, valid_time_utc DESC);
CREATE INDEX IF NOT EXISTS ix_live_forecasts_location_valid
    ON live.provider_forecasts (location_key, valid_time_utc DESC);
CREATE INDEX IF NOT EXISTS ix_live_forecasts_geom
    ON live.provider_forecasts USING GIST (geom);

-- 6. Source health, separated timing checkpoints, and persistent rate-limit budget
CREATE TABLE IF NOT EXISTS live.source_health (
    source_id TEXT PRIMARY KEY,
    hazard_module TEXT NOT NULL,
    etag TEXT,
    last_modified TEXT,
    watermark_utc TIMESTAMPTZ,
    last_successful_http_retrieval_utc TIMESTAMPTZ,
    last_accepted_observation_utc TIMESTAMPTZ,
    last_provider_publication_utc TIMESTAMPTZ,
    last_data_revision_utc TIMESTAMPTZ,
    latest_forecast_valid_time_utc TIMESTAMPTZ,
    last_http_status INTEGER,
    last_run_was_not_modified BOOLEAN NOT NULL DEFAULT FALSE,
    has_real_measurements BOOLEAN NOT NULL DEFAULT FALSE,
    data_coverage_status TEXT NOT NULL DEFAULT 'NOT_ACQUIRED',
    total_transfer_bytes BIGINT NOT NULL DEFAULT 0 CHECK (total_transfer_bytes >= 0),
    failed_or_retried_bytes BIGINT NOT NULL DEFAULT 0 CHECK (failed_or_retried_bytes >= 0),
    rate_limit_state_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    updated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. Persistent scheduler job state
CREATE TABLE IF NOT EXISTS live.scheduler_job_state (
    source_id TEXT PRIMARY KEY,
    hazard_module TEXT NOT NULL,
    scheduler_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    interval_minutes INTEGER NOT NULL CHECK (interval_minutes >= 0),
    next_run_at_utc TIMESTAMPTZ,
    last_run_started_utc TIMESTAMPTZ,
    last_run_finished_utc TIMESTAMPTZ,
    last_run_id TEXT,
    last_outcome TEXT,
    consecutive_failures INTEGER NOT NULL DEFAULT 0 CHECK (consecutive_failures >= 0),
    circuit_state TEXT NOT NULL DEFAULT 'CLOSED' CHECK (circuit_state IN ('CLOSED', 'OPEN', 'HALF_OPEN')),
    circuit_opened_at_utc TIMESTAMPTZ,
    circuit_cooldown_until_utc TIMESTAMPTZ,
    backoff_until_utc TIMESTAMPTZ,
    heartbeat_utc TIMESTAMPTZ,
    worker_owner_id TEXT,
    updated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 8. Single worker lease & per-source lock with stale lease recovery + owner validation
CREATE TABLE IF NOT EXISTS live.worker_leases (
    lease_key TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL,
    lease_token TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    acquired_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    heartbeat_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at_utc TIMESTAMPTZ NOT NULL,
    released_at_utc TIMESTAMPTZ,
    stale_recovery_count INTEGER NOT NULL DEFAULT 0 CHECK (stale_recovery_count >= 0)
);

-- 9. Quarantine records (append-only)
CREATE TABLE IF NOT EXISTS live.quarantine (
    id BIGSERIAL PRIMARY KEY,
    run_id TEXT NOT NULL,
    source_id TEXT NOT NULL,
    reason_code TEXT NOT NULL,
    detail TEXT NOT NULL,
    raw_excerpt TEXT NOT NULL DEFAULT '',
    quarantined_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_live_quarantine_source_time
    ON live.quarantine (source_id, quarantined_at_utc DESC);

-- 10. Immutable acquisition manifests (append-only with DB trigger)
CREATE TABLE IF NOT EXISTS live.acquisition_manifests (
    id BIGSERIAL PRIMARY KEY,
    run_id TEXT NOT NULL UNIQUE,
    source_id TEXT NOT NULL,
    hazard_module TEXT NOT NULL,
    dataset_revision TEXT NOT NULL,
    endpoint_url TEXT NOT NULL,
    http_status INTEGER NOT NULL,
    not_modified BOOLEAN NOT NULL DEFAULT FALSE,
    payload_sha256 TEXT NOT NULL CHECK (payload_sha256 ~ '^[0-9a-f]{64}$'),
    manifest_sha256 TEXT NOT NULL CHECK (manifest_sha256 ~ '^[0-9a-f]{64}$'),
    manifest_json JSONB NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

DROP TRIGGER IF EXISTS trg_live_manifests_immutable ON live.acquisition_manifests;
CREATE TRIGGER trg_live_manifests_immutable
    BEFORE UPDATE OR DELETE ON live.acquisition_manifests
    FOR EACH ROW EXECUTE FUNCTION live.prevent_append_only_mutation();

-- ==================== LEAST-PRIVILEGE RBAC GRANTS ====================

-- afet360_app: STRICTLY SELECT ONLY on all live.* tables
GRANT SELECT ON ALL TABLES IN SCHEMA live TO afet360_app;

-- afet360_live_ingestor: Append-only tables get SELECT, INSERT only
GRANT SELECT, INSERT ON TABLE
    live.source_registry_revisions,
    live.acquisition_runs,
    live.observation_revisions,
    live.quarantine,
    live.acquisition_manifests
TO afet360_live_ingestor;

-- afet360_live_ingestor: Mutable current-state tables get SELECT, INSERT, UPDATE (ZERO DELETE/TRUNCATE)
GRANT SELECT, INSERT, UPDATE ON TABLE
    live.normalized_observations,
    live.provider_forecasts,
    live.source_health,
    live.scheduler_job_state,
    live.worker_leases
TO afet360_live_ingestor;

GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA live TO afet360_live_ingestor;
