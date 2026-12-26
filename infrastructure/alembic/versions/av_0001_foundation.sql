-- AFET360 AVALANCHE-0: Turkiye National Avalanche Research Module Foundation
-- Revision: av_0001_foundation (18 chars <= varchar(32))
-- Down revision: dr_0010_forecast_verification
-- Separate avalanche schema; zero changes to meteorology/drought/science/operational;
-- zero BYTEA rasters; strict license & redistribution governance;
-- canonical 10-field historical event guardrails; afet360_app SELECT-only.

CREATE SCHEMA IF NOT EXISTS avalanche;

-- 1. Fail-closed data source registry (open access vs redistribution separated)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_source_registry (
    source_id VARCHAR(128) PRIMARY KEY,
    category VARCHAR(64) NOT NULL,
    official_provider VARCHAR(256) NOT NULL,
    product_name VARCHAR(256) NOT NULL,
    reference_url_or_doi TEXT NOT NULL,
    data_license TEXT NOT NULL,
    license_status VARCHAR(64) NOT NULL,
    access_terms TEXT NOT NULL,
    acquisition_permission VARCHAR(64) NOT NULL,
    redistribution_permission VARCHAR(64) NOT NULL,
    temporal_coverage VARCHAR(128) NOT NULL,
    spatial_resolution VARCHAR(128) NOT NULL,
    observation_latency VARCHAR(128) NOT NULL,
    acquisition_status VARCHAR(64) NOT NULL,
    production_ingestion_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    reused_from_afet360_module VARCHAR(128),
    scientific_limitations TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av_source_license_allowlist CHECK (
        NOT production_ingestion_eligible
        OR license_status IN (
            'OPEN_VERIFIED',
            'OPEN_WITH_SHAREALIKE',
            'AUTH_AND_TERMS_REQUIRED'
        )
    ),
    CONSTRAINT chk_av_source_permission_allowlist CHECK (
        NOT production_ingestion_eligible
        OR acquisition_permission <> 'BLOCKED_PERMISSION_REQUIRED'
    )
);

-- 2. Dataset revisions (immutable provenance per source)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_dataset_revisions (
    revision_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_source_registry(source_id) ON DELETE RESTRICT,
    source_revision VARCHAR(128) NOT NULL,
    release_date_utc TIMESTAMPTZ,
    retrieved_at_utc TIMESTAMPTZ,
    sha256_manifest TEXT,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    notes TEXT,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (source_id, source_revision)
);

-- 3. Physical variable registry (explicit units, support, non-equivalence guards)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_variable_registry (
    variable_id VARCHAR(128) PRIMARY KEY,
    display_name VARCHAR(256) NOT NULL,
    category VARCHAR(64) NOT NULL,
    canonical_unit VARCHAR(64) NOT NULL,
    physical_quantity TEXT NOT NULL,
    spatial_support VARCHAR(128) NOT NULL,
    temporal_resolution VARCHAR(64) NOT NULL,
    valid_min DOUBLE PRECISION,
    valid_max DOUBLE PRECISION,
    non_equivalence_guard TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Scientific methods registry (foreign thresholds prohibited as official TR warnings)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_method_registry (
    method_id VARCHAR(128) PRIMARY KEY,
    display_name VARCHAR(256) NOT NULL,
    product_class VARCHAR(64) NOT NULL,
    primary_literature TEXT NOT NULL,
    source_url_or_doi TEXT NOT NULL,
    implementation_status VARCHAR(64) NOT NULL,
    turkiye_calibration_status VARCHAR(64) NOT NULL DEFAULT 'NOT_CALIBRATED',
    foreign_threshold_prohibited_as_official_tr BOOLEAN NOT NULL DEFAULT TRUE,
    official_warning_allowed BOOLEAN NOT NULL DEFAULT FALSE,
    scientific_scope_and_limits TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av_method_no_official_warning CHECK (official_warning_allowed = FALSE),
    CONSTRAINT chk_av_method_no_foreign_threshold CHECK (foreign_threshold_prohibited_as_official_tr = TRUE)
);

-- 5. Spatial domains (81 provinces + alpine domains; low risk != no data)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_spatial_domains (
    domain_id VARCHAR(128) PRIMARY KEY,
    domain_type VARCHAR(64) NOT NULL,
    entity_code VARCHAR(128) NOT NULL,
    entity_name VARCHAR(256) NOT NULL,
    research_status VARCHAR(64) NOT NULL,
    elevation_band_m VARCHAR(64),
    native_crs VARCHAR(64) NOT NULL DEFAULT 'EPSG:4326',
    area_km2 DOUBLE PRECISION,
    source_reference TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av_domain_status CHECK (
        research_status IN (
            'HIGH_PRIORITY_ALPINE_RESEARCH',
            'MODERATE_MOUNTAIN_RESEARCH',
            'LOW_PHYSICAL_SUSCEPTIBILITY_CLIMATE_TERRAIN',
            'DATA_INSUFFICIENT_UNASSESSED'
        )
    )
);

-- 6. Canonical historical avalanche events (10-field contract; unverified != training label)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_historical_events (
    event_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_source_registry(source_id) ON DELETE RESTRICT,
    source_record_id VARCHAR(128) NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    event_time_utc TIMESTAMPTZ,
    event_time_precision VARCHAR(32) NOT NULL,
    geometry_type VARCHAR(64) NOT NULL,
    latitude_deg DOUBLE PRECISION,
    longitude_deg DOUBLE PRECISION,
    location_uncertainty_m DOUBLE PRECISION,
    location_uncertainty_band VARCHAR(32) NOT NULL DEFAULT 'UNKNOWN',
    location_uncertainty_basis TEXT NOT NULL,
    avalanche_type VARCHAR(32) NOT NULL DEFAULT 'UNKNOWN',
    trigger_type VARCHAR(64) NOT NULL DEFAULT 'UNKNOWN',
    documented_impacts_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    evidence_status VARCHAR(64) NOT NULL,
    province_code VARCHAR(16),
    training_label_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (source_id, source_record_id, source_revision),
    CONSTRAINT chk_av_event_coords_pair CHECK (
        (latitude_deg IS NULL AND longitude_deg IS NULL)
        OR (latitude_deg IS NOT NULL AND longitude_deg IS NOT NULL)
    ),
    CONSTRAINT chk_av_event_no_fabricated_time CHECK (
        NOT (event_time_precision = 'UNKNOWN' AND event_time_utc IS NOT NULL)
    ),
    CONSTRAINT chk_av_event_no_fabricated_coords CHECK (
        NOT (geometry_type = 'UNKNOWN' AND latitude_deg IS NOT NULL)
    ),
    CONSTRAINT chk_av_event_verified_for_training CHECK (
        NOT training_label_eligible
        OR (
            NOT is_synthetic
            AND evidence_status IN (
                'VERIFIED_PRIMARY_OFFICIAL',
                'VERIFIED_PEER_REVIEWED',
                'CORROBORATED_MULTI_SOURCE'
            )
        )
    )
);

CREATE INDEX IF NOT EXISTS idx_av_events_evidence_time
    ON avalanche.avalanche_historical_events (evidence_status, event_time_utc);

-- 7. Research runs (strict real vs synthetic separation, versioned methods)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_research_runs (
    run_id VARCHAR(128) PRIMARY KEY,
    phase_code VARCHAR(32) NOT NULL,
    method_id VARCHAR(128) REFERENCES avalanche.avalanche_method_registry(method_id) ON DELETE RESTRICT,
    method_version VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    model_status VARCHAR(64) NOT NULL DEFAULT 'MODEL_NOT_TRAINED',
    official_avalanche_warning BOOLEAN NOT NULL DEFAULT FALSE,
    operational_avalanche_forecast BOOLEAN NOT NULL DEFAULT FALSE,
    started_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at_utc TIMESTAMPTZ,
    notes TEXT,
    CONSTRAINT chk_av_run_no_official_warning CHECK (
        official_avalanche_warning = FALSE
        AND operational_avalanche_forecast = FALSE
    )
);

-- 8. Data quality assessments
CREATE TABLE IF NOT EXISTS avalanche.avalanche_data_quality (
    assessment_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_source_registry(source_id) ON DELETE RESTRICT,
    revision_id VARCHAR(128) REFERENCES avalanche.avalanche_dataset_revisions(revision_id) ON DELETE RESTRICT,
    spatial_coverage_turkiye TEXT NOT NULL,
    temporal_resolution VARCHAR(64) NOT NULL,
    suitable_for_daily_snowpack_stability BOOLEAN NOT NULL DEFAULT FALSE,
    quality_status VARCHAR(64) NOT NULL,
    limitations_summary TEXT NOT NULL,
    evaluated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 9. Controlled acquisition manifests (transfer budget & SHA-256 ledger metadata)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_acquisition_manifests (
    manifest_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_source_registry(source_id) ON DELETE RESTRICT,
    phase_code VARCHAR(32) NOT NULL,
    transfer_bytes BIGINT NOT NULL DEFAULT 0,
    budget_cap_bytes BIGINT NOT NULL,
    asset_count INTEGER NOT NULL DEFAULT 0,
    manifest_sha256 VARCHAR(64),
    acquisition_status VARCHAR(64) NOT NULL,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av_manifest_bytes CHECK (transfer_bytes >= 0 AND transfer_bytes <= budget_cap_bytes)
);

-- 10. Observation & asset metadata (NO BYTEA raster blobs; file URI + SHA-256 only)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_observation_asset_metadata (
    asset_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_source_registry(source_id) ON DELETE RESTRICT,
    revision_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_dataset_revisions(revision_id) ON DELETE RESTRICT,
    variable_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_variable_registry(variable_id) ON DELETE RESTRICT,
    domain_id VARCHAR(128) REFERENCES avalanche.avalanche_spatial_domains(domain_id) ON DELETE RESTRICT,
    temporal_resolution VARCHAR(64) NOT NULL,
    valid_start_utc TIMESTAMPTZ NOT NULL,
    valid_end_utc TIMESTAMPTZ NOT NULL,
    storage_uri TEXT NOT NULL,
    file_bytes BIGINT NOT NULL DEFAULT 0,
    sha256 VARCHAR(64) NOT NULL,
    qc_status VARCHAR(32) NOT NULL DEFAULT 'UNVERIFIED',
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_av_obs_asset_source_var_time
    ON avalanche.avalanche_observation_asset_metadata (source_id, variable_id, valid_start_utc);

-- 11. Scientific readiness assessments
CREATE TABLE IF NOT EXISTS avalanche.avalanche_readiness_assessments (
    readiness_id VARCHAR(128) PRIMARY KEY,
    phase_code VARCHAR(32) NOT NULL,
    review_status VARCHAR(64) NOT NULL DEFAULT 'REVIEW_REQUIRED_WITH_LIMITATIONS',
    model_status VARCHAR(64) NOT NULL DEFAULT 'MODEL_NOT_TRAINED',
    readiness_status VARCHAR(64) NOT NULL DEFAULT 'NOT_MODEL_READY',
    calibration_status VARCHAR(64) NOT NULL DEFAULT 'NOT_CALIBRATED',
    official_avalanche_warning BOOLEAN NOT NULL DEFAULT FALSE,
    operational_avalanche_forecast BOOLEAN NOT NULL DEFAULT FALSE,
    forecast_active BOOLEAN NOT NULL DEFAULT FALSE,
    blockers_summary TEXT NOT NULL,
    evaluated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av_readiness_no_official_warning CHECK (
        official_avalanche_warning = FALSE
        AND operational_avalanche_forecast = FALSE
        AND forecast_active = FALSE
    )
);

-- 12. Cross-hazard handoff contracts
CREATE TABLE IF NOT EXISTS avalanche.avalanche_cross_hazard_handoffs (
    handoff_id VARCHAR(128) PRIMARY KEY,
    source_module VARCHAR(64) NOT NULL,
    target_module VARCHAR(64) NOT NULL,
    direction VARCHAR(128) NOT NULL,
    contract_or_asset_ref TEXT NOT NULL,
    runtime_status VARCHAR(64) NOT NULL,
    prohibited_uses_summary TEXT NOT NULL,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Read-only application role grants (SELECT only)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT USAGE ON SCHEMA avalanche TO afet360_app;
        GRANT SELECT ON
            avalanche.avalanche_source_registry,
            avalanche.avalanche_dataset_revisions,
            avalanche.avalanche_variable_registry,
            avalanche.avalanche_method_registry,
            avalanche.avalanche_spatial_domains,
            avalanche.avalanche_historical_events,
            avalanche.avalanche_research_runs,
            avalanche.avalanche_data_quality,
            avalanche.avalanche_acquisition_manifests,
            avalanche.avalanche_observation_asset_metadata,
            avalanche.avalanche_readiness_assessments,
            avalanche.avalanche_cross_hazard_handoffs
        TO afet360_app;
    END IF;
END
$$;
