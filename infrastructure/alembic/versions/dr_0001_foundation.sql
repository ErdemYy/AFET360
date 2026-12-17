-- AFET360 DROUGHT-0: Turkiye National Drought Research Module Foundation
-- Revision: dr_0001_foundation (18 chars <= varchar(32))
-- Down revision: met_0009_verification
-- Separate drought schema; zero duplication of meteorology tables; zero BYTEA rasters;
-- strict license allowlist, real vs synthetic separation, afet360_app SELECT-only.

CREATE SCHEMA IF NOT EXISTS drought;

-- 1. Fail-closed source registry with license allowlist
CREATE TABLE IF NOT EXISTS drought.drought_source_registry (
    source_id VARCHAR(128) PRIMARY KEY,
    category VARCHAR(64) NOT NULL,
    official_provider VARCHAR(256) NOT NULL,
    product_name VARCHAR(256) NOT NULL,
    data_version VARCHAR(128) NOT NULL,
    temporal_coverage VARCHAR(128) NOT NULL,
    turkiye_geographic_coverage TEXT NOT NULL,
    covers_all_turkiye_verified BOOLEAN NOT NULL DEFAULT FALSE,
    native_resolution VARCHAR(128) NOT NULL,
    data_license TEXT NOT NULL,
    license_status VARCHAR(64) NOT NULL,
    acquisition_permission VARCHAR(64) NOT NULL,
    production_ingestion_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    access_status VARCHAR(64) NOT NULL,
    provenance_notes TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_dr_source_license_allowlist CHECK (
        NOT production_ingestion_eligible
        OR license_status IN (
            'OPEN_VERIFIED',
            'NON_COMMERCIAL_FREE_VERIFIED',
            'AUTH_AND_TERMS_REQUIRED'
        )
    ),
    CONSTRAINT chk_dr_source_permission_allowlist CHECK (
        NOT production_ingestion_eligible
        OR acquisition_permission <> 'BLOCKED_PERMISSION_REQUIRED'
    )
);

-- 2. Dataset revisions (immutable provenance per source)
CREATE TABLE IF NOT EXISTS drought.drought_dataset_revisions (
    revision_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES drought.drought_source_registry(source_id) ON DELETE RESTRICT,
    source_revision VARCHAR(128) NOT NULL,
    release_date_utc TIMESTAMPTZ,
    retrieved_at_utc TIMESTAMPTZ,
    sha256_manifest TEXT,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    notes TEXT,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (source_id, source_revision)
);

-- 3. Physical variable registry (explicit units, depths, non-equivalence)
CREATE TABLE IF NOT EXISTS drought.drought_variable_registry (
    variable_id VARCHAR(128) PRIMARY KEY,
    display_name VARCHAR(256) NOT NULL,
    canonical_unit VARCHAR(64) NOT NULL,
    physical_quantity TEXT NOT NULL,
    temporal_aggregation VARCHAR(64) NOT NULL,
    vertical_level_or_depth VARCHAR(128) NOT NULL,
    measurement_basis VARCHAR(128) NOT NULL,
    valid_min DOUBLE PRECISION,
    valid_max DOUBLE PRECISION,
    non_equivalence_guard TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Indicator definitions (SPI, SPEI, SSMI, SSI, VHI, ESI, Flash Drought, ET0/PET)
CREATE TABLE IF NOT EXISTS drought.drought_indicator_definitions (
    indicator_id VARCHAR(128) PRIMARY KEY,
    display_name VARCHAR(256) NOT NULL,
    primary_literature TEXT NOT NULL,
    source_url_or_doi TEXT NOT NULL,
    literature_access_level VARCHAR(32) NOT NULL,
    mathematical_definition TEXT NOT NULL,
    reference_period_requirement TEXT NOT NULL,
    distribution_assumptions TEXT NOT NULL,
    official_declaration_allowed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_dr_indicator_no_official_decl CHECK (official_declaration_allowed = FALSE)
);

-- 5. Spatial references (links to 81 provinces / 25 basins / native grids without copying meteorology tables)
CREATE TABLE IF NOT EXISTS drought.drought_spatial_references (
    spatial_ref_id VARCHAR(128) PRIMARY KEY,
    spatial_support VARCHAR(64) NOT NULL,
    entity_code VARCHAR(128) NOT NULL,
    entity_name VARCHAR(256) NOT NULL,
    native_crs VARCHAR(64) NOT NULL DEFAULT 'EPSG:4326',
    area_km2 DOUBLE PRECISION,
    source_reference TEXT NOT NULL,
    is_provisional BOOLEAN NOT NULL DEFAULT TRUE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. Baseline references (fitting vs evaluation separation & baseline_frozen gate)
CREATE TABLE IF NOT EXISTS drought.drought_baseline_references (
    baseline_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES drought.drought_source_registry(source_id) ON DELETE RESTRICT,
    revision_id VARCHAR(128) REFERENCES drought.drought_dataset_revisions(revision_id) ON DELETE RESTRICT,
    variable_id VARCHAR(128) NOT NULL REFERENCES drought.drought_variable_registry(variable_id) ON DELETE RESTRICT,
    reference_period_start DATE NOT NULL,
    reference_period_end DATE NOT NULL,
    fitting_period_start DATE NOT NULL,
    fitting_period_end DATE NOT NULL,
    evaluation_period_start DATE,
    evaluation_period_end DATE,
    distinct_complete_years INTEGER NOT NULL DEFAULT 0,
    calendar_month_completeness_verified BOOLEAN NOT NULL DEFAULT FALSE,
    baseline_frozen BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    method_version VARCHAR(64) NOT NULL,
    provenance_note TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_dr_baseline_period_order CHECK (
        reference_period_start <= reference_period_end
        AND fitting_period_start <= fitting_period_end
    )
);

-- 7. Research runs (strict real vs synthetic separation, versioned methods)
CREATE TABLE IF NOT EXISTS drought.drought_research_runs (
    run_id VARCHAR(128) PRIMARY KEY,
    phase_code VARCHAR(32) NOT NULL,
    indicator_id VARCHAR(128) REFERENCES drought.drought_indicator_definitions(indicator_id) ON DELETE RESTRICT,
    baseline_id VARCHAR(128) REFERENCES drought.drought_baseline_references(baseline_id) ON DELETE RESTRICT,
    method_version VARCHAR(64) NOT NULL,
    parameter_artifact_id VARCHAR(128),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    model_status VARCHAR(64) NOT NULL DEFAULT 'MODEL_NOT_TRAINED',
    official_drought_declaration BOOLEAN NOT NULL DEFAULT FALSE,
    started_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at_utc TIMESTAMPTZ,
    notes TEXT,
    CONSTRAINT chk_dr_run_no_official_decl CHECK (official_drought_declaration = FALSE)
);

-- 8. Data quality assessments
CREATE TABLE IF NOT EXISTS drought.drought_data_quality (
    assessment_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES drought.drought_source_registry(source_id) ON DELETE RESTRICT,
    revision_id VARCHAR(128) REFERENCES drought.drought_dataset_revisions(revision_id) ON DELETE RESTRICT,
    completeness_fraction DOUBLE PRECISION,
    missing_months_count INTEGER NOT NULL DEFAULT 0,
    homogenization_applied BOOLEAN NOT NULL DEFAULT FALSE,
    baseline_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    quality_status VARCHAR(64) NOT NULL,
    limitations_summary TEXT NOT NULL,
    evaluated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_dr_dq_completeness CHECK (
        completeness_fraction IS NULL OR (completeness_fraction >= 0.0 AND completeness_fraction <= 1.0)
    )
);

-- 9. Controlled acquisition manifests (transfer budget & SHA-256 ledger metadata)
CREATE TABLE IF NOT EXISTS drought.drought_acquisition_manifests (
    manifest_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES drought.drought_source_registry(source_id) ON DELETE RESTRICT,
    phase_code VARCHAR(32) NOT NULL,
    transfer_bytes BIGINT NOT NULL DEFAULT 0,
    budget_cap_bytes BIGINT NOT NULL,
    asset_count INTEGER NOT NULL DEFAULT 0,
    manifest_sha256 VARCHAR(64),
    acquisition_status VARCHAR(64) NOT NULL,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_dr_manifest_bytes CHECK (transfer_bytes >= 0 AND transfer_bytes <= budget_cap_bytes)
);

-- 10. Observation & asset metadata (NO BYTEA raster blobs; file URI + SHA-256 only)
CREATE TABLE IF NOT EXISTS drought.drought_observation_asset_metadata (
    asset_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES drought.drought_source_registry(source_id) ON DELETE RESTRICT,
    revision_id VARCHAR(128) NOT NULL REFERENCES drought.drought_dataset_revisions(revision_id) ON DELETE RESTRICT,
    variable_id VARCHAR(128) NOT NULL REFERENCES drought.drought_variable_registry(variable_id) ON DELETE RESTRICT,
    spatial_ref_id VARCHAR(128) REFERENCES drought.drought_spatial_references(spatial_ref_id) ON DELETE RESTRICT,
    temporal_resolution VARCHAR(64) NOT NULL,
    valid_start_utc TIMESTAMPTZ NOT NULL,
    valid_end_utc TIMESTAMPTZ NOT NULL,
    availability_time_utc TIMESTAMPTZ,
    storage_uri TEXT NOT NULL,
    file_bytes BIGINT NOT NULL DEFAULT 0,
    sha256 VARCHAR(64) NOT NULL,
    qc_status VARCHAR(32) NOT NULL DEFAULT 'UNVERIFIED',
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_dr_obs_asset_source_var_time
    ON drought.drought_observation_asset_metadata (source_id, variable_id, valid_start_utc);

-- 11. Scientific readiness assessments
CREATE TABLE IF NOT EXISTS drought.drought_readiness_assessments (
    readiness_id VARCHAR(128) PRIMARY KEY,
    phase_code VARCHAR(32) NOT NULL,
    model_status VARCHAR(64) NOT NULL DEFAULT 'MODEL_NOT_TRAINED',
    readiness_status VARCHAR(64) NOT NULL DEFAULT 'NOT_MODEL_READY',
    baseline_frozen BOOLEAN NOT NULL DEFAULT FALSE,
    operational_drought_declaration BOOLEAN NOT NULL DEFAULT FALSE,
    official_drought_declaration BOOLEAN NOT NULL DEFAULT FALSE,
    forecast_active BOOLEAN NOT NULL DEFAULT FALSE,
    blockers_summary TEXT NOT NULL,
    evaluated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_dr_readiness_no_official_decl CHECK (
        operational_drought_declaration = FALSE
        AND official_drought_declaration = FALSE
    )
);

-- 12. Cross-hazard handoff contracts
CREATE TABLE IF NOT EXISTS drought.drought_cross_hazard_handoffs (
    handoff_id VARCHAR(128) PRIMARY KEY,
    source_module VARCHAR(64) NOT NULL,
    target_module VARCHAR(64) NOT NULL,
    direction VARCHAR(128) NOT NULL,
    runtime_status VARCHAR(64) NOT NULL,
    prohibited_conversions_summary TEXT NOT NULL,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Read-only application role grants (SELECT only)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT USAGE ON SCHEMA drought TO afet360_app;
        GRANT SELECT ON
            drought.drought_source_registry,
            drought.drought_dataset_revisions,
            drought.drought_variable_registry,
            drought.drought_indicator_definitions,
            drought.drought_spatial_references,
            drought.drought_baseline_references,
            drought.drought_research_runs,
            drought.drought_data_quality,
            drought.drought_acquisition_manifests,
            drought.drought_observation_asset_metadata,
            drought.drought_readiness_assessments,
            drought.drought_cross_hazard_handoffs
        TO afet360_app;
    END IF;
END
$$;
