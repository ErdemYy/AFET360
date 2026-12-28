-- AFET360 TSUNAMI-0: Turkiye National Tsunami Research Module Foundation
-- Revision: ts_0001_foundation (18 chars <= varchar(32))
-- Down revision: av_0009_model_verification
-- Separate tsunami schema (13 tables); zero changes to avalanche/drought/meteorology/science/operational;
-- zero BYTEA rasters; mandatory vertical datum metadata; strict license & redistribution governance;
-- canonical 20-field historical tsunami event guardrails; afet360_app SELECT-only.

CREATE SCHEMA IF NOT EXISTS tsunami;

-- 1. Fail-closed data source registry
CREATE TABLE IF NOT EXISTS tsunami.tsunami_source_registry (
    source_id VARCHAR(128) PRIMARY KEY,
    category VARCHAR(64) NOT NULL,
    official_provider VARCHAR(256) NOT NULL,
    official_source_url TEXT NOT NULL,
    product_and_version TEXT NOT NULL,
    geographic_coverage TEXT NOT NULL,
    temporal_coverage VARCHAR(256) NOT NULL,
    native_resolution VARCHAR(256) NOT NULL,
    access_method TEXT NOT NULL,
    api_or_service_status TEXT NOT NULL,
    license TEXT NOT NULL,
    license_status VARCHAR(64) NOT NULL,
    acquisition_permission VARCHAR(64) NOT NULL,
    redistribution_permission VARCHAR(64) NOT NULL,
    authentication_requirement VARCHAR(64) NOT NULL,
    estimated_data_size VARCHAR(128) NOT NULL,
    scientific_limitations TEXT NOT NULL,
    last_verified_utc TIMESTAMPTZ NOT NULL,
    acquisition_status VARCHAR(64) NOT NULL,
    production_ingestion_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    reused_from_afet360_module VARCHAR(128),
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts_source_license_allowlist CHECK (
        NOT production_ingestion_eligible
        OR license_status IN (
            'OPEN_VERIFIED',
            'OPEN_WITH_SHAREALIKE',
            'AUTH_AND_TERMS_REQUIRED'
        )
    ),
    CONSTRAINT chk_ts_source_permission_allowlist CHECK (
        NOT production_ingestion_eligible
        OR acquisition_permission <> 'BLOCKED_PERMISSION_REQUIRED'
    )
);

-- 2. Dataset revisions (immutable provenance per source)
CREATE TABLE IF NOT EXISTS tsunami.tsunami_dataset_revisions (
    revision_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES tsunami.tsunami_source_registry(source_id) ON DELETE RESTRICT,
    dataset_revision VARCHAR(128) NOT NULL,
    release_date_utc TIMESTAMPTZ,
    retrieved_at_utc TIMESTAMPTZ,
    sha256_manifest VARCHAR(64),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    notes TEXT,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (source_id, dataset_revision)
);

-- 3. Physical variable registry (mandatory vertical datum & unit governance)
CREATE TABLE IF NOT EXISTS tsunami.tsunami_variable_registry (
    variable_id VARCHAR(128) PRIMARY KEY,
    display_name VARCHAR(256) NOT NULL,
    category VARCHAR(64) NOT NULL,
    canonical_unit VARCHAR(32) NOT NULL,
    vertical_datum VARCHAR(64) NOT NULL,
    physical_quantity TEXT NOT NULL,
    spatial_support VARCHAR(256) NOT NULL,
    temporal_resolution VARCHAR(64) NOT NULL,
    valid_min DOUBLE PRECISION,
    valid_max DOUBLE PRECISION,
    non_equivalence_guard TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts_var_datum_valid CHECK (
        vertical_datum IN (
            'MEAN_SEA_LEVEL_MSL',
            'EGM2008_ORTHOMETRIC',
            'WGS84_ELLIPSOIDAL',
            'CHART_DATUM_LAT',
            'LOCAL_TIDE_GAUGE_ZERO',
            'TURKISH_NATIONAL_VERTICAL_DATUM_TUDKA99',
            'RELATIVE_LOCAL_GROUND',
            'RELATIVE_STILL_WATER_LEVEL',
            'NOT_APPLICABLE_NON_VERTICAL'
        )
    )
);

-- 4. Physical/numerical methods & solver registry
CREATE TABLE IF NOT EXISTS tsunami.tsunami_method_registry (
    method_id VARCHAR(128) PRIMARY KEY,
    display_name VARCHAR(256) NOT NULL,
    category VARCHAR(64) NOT NULL,
    primary_literature TEXT NOT NULL,
    reference_url_or_doi TEXT NOT NULL,
    required_inputs_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    physical_assumptions TEXT NOT NULL,
    application_domains TEXT NOT NULL,
    numerical_stability_requirements TEXT NOT NULL,
    software_license_and_availability TEXT NOT NULL,
    turkiye_validation_requirements TEXT NOT NULL,
    hardware_requirements TEXT NOT NULL,
    implementation_status VARCHAR(64) NOT NULL,
    turkiye_calibration_status VARCHAR(64) NOT NULL DEFAULT 'NOT_CALIBRATED',
    official_warning_allowed BOOLEAN NOT NULL DEFAULT FALSE,
    early_warning_substitution_prohibited BOOLEAN NOT NULL DEFAULT TRUE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts_method_no_official_warning CHECK (
        official_warning_allowed = FALSE
        AND early_warning_substitution_prohibited = TRUE
    )
);

-- 5. Coastal geographic units & 81-province national framework
CREATE TABLE IF NOT EXISTS tsunami.tsunami_coastal_units (
    unit_id VARCHAR(128) PRIMARY KEY,
    unit_type VARCHAR(64) NOT NULL,
    province_code VARCHAR(16),
    sea_basin VARCHAR(64) NOT NULL,
    unit_name VARCHAR(256) NOT NULL,
    has_marine_coastline BOOLEAN NOT NULL,
    exposure_assessment_status VARCHAR(64) NOT NULL,
    vertical_datum VARCHAR(64) NOT NULL DEFAULT 'EGM2008_ORTHOMETRIC',
    native_crs VARCHAR(64) NOT NULL DEFAULT 'EPSG:4326',
    area_km2 DOUBLE PRECISION,
    coastline_length_km DOUBLE PRECISION,
    geom GEOMETRY(MultiPolygon, 4326),
    source_reference TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts_unit_interior_not_safe CHECK (
        exposure_assessment_status IN (
            'COASTAL_MARINE_RESEARCH_SCOPE',
            'TRANSBOUNDARY_SOURCE_BASIN',
            'NO_DIRECT_MARINE_COASTLINE_UNASSESSED_FOR_MARINE_EXPOSURE',
            'DATA_INSUFFICIENT_UNASSESSED'
        )
    )
);

CREATE INDEX IF NOT EXISTS idx_ts_coastal_units_geom
    ON tsunami.tsunami_coastal_units USING GIST (geom);

-- 6. Data coverage separation (national scope vs actual data vs high-res pilot vs model)
CREATE TABLE IF NOT EXISTS tsunami.tsunami_data_coverage (
    coverage_id VARCHAR(128) PRIMARY KEY,
    unit_id VARCHAR(128) REFERENCES tsunami.tsunami_coastal_units(unit_id) ON DELETE RESTRICT,
    source_id VARCHAR(128) NOT NULL REFERENCES tsunami.tsunami_source_registry(source_id) ON DELETE RESTRICT,
    coverage_layer VARCHAR(64) NOT NULL,
    coverage_status VARCHAR(64) NOT NULL,
    coverage_fraction DOUBLE PRECISION,
    native_resolution VARCHAR(128),
    vertical_datum VARCHAR(64) NOT NULL DEFAULT 'NOT_APPLICABLE_NON_VERTICAL',
    notes TEXT,
    evaluated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts_coverage_layer CHECK (
        coverage_layer IN (
            'NATIONAL_ARCHITECTURAL_SCOPE',
            'ACTUAL_DATA_COVERAGE',
            'HIGH_RESOLUTION_PILOT_COVERAGE',
            'SCIENTIFIC_MODEL_COVERAGE'
        )
    ),
    CONSTRAINT chk_ts_coverage_fraction CHECK (
        coverage_fraction IS NULL
        OR (coverage_fraction >= 0.0 AND coverage_fraction <= 1.0)
    )
);

-- 7. Canonical 20-field historical tsunami events
CREATE TABLE IF NOT EXISTS tsunami.tsunami_historical_events (
    event_id VARCHAR(128) PRIMARY KEY,
    source_dataset_id VARCHAR(128) NOT NULL REFERENCES tsunami.tsunami_source_registry(source_id) ON DELETE RESTRICT,
    dataset_revision VARCHAR(128) NOT NULL,
    source_record_ids_json JSONB NOT NULL,
    event_time_utc TIMESTAMPTZ,
    temporal_precision VARCHAR(32) NOT NULL,
    event_year INTEGER,
    latitude_deg DOUBLE PRECISION,
    longitude_deg DOUBLE PRECISION,
    sea_basin VARCHAR(64) NOT NULL DEFAULT 'UNKNOWN',
    coastal_province_code VARCHAR(16),
    location_name VARCHAR(256),
    spatial_precision VARCHAR(64) NOT NULL,
    source_mechanism VARCHAR(64) NOT NULL,
    associated_earthquake_id VARCHAR(128),
    earthquake_magnitude DOUBLE PRECISION,
    magnitude_type VARCHAR(32),
    verification_status VARCHAR(64) NOT NULL,
    observed_wave_height_m DOUBLE PRECISION,
    observed_runup_m DOUBLE PRECISION,
    inundation_distance_m DOUBLE PRECISION,
    observation_station_id VARCHAR(128),
    has_non_earthquake_wave_evidence BOOLEAN NOT NULL DEFAULT FALSE,
    evidence_reference TEXT NOT NULL,
    uncertainty_metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    provenance_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    auto_merged BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts_event_coords_pair CHECK (
        (latitude_deg IS NULL AND longitude_deg IS NULL)
        OR (
            latitude_deg BETWEEN -90.0 AND 90.0
            AND longitude_deg BETWEEN -180.0 AND 180.0
        )
    ),
    CONSTRAINT chk_ts_event_no_fabricated_time CHECK (
        NOT (
            temporal_precision IN ('MONTH_ONLY', 'YEAR_ONLY', 'DECADE_OR_CENTURY', 'UNKNOWN')
            AND event_time_utc IS NOT NULL
        )
    ),
    CONSTRAINT chk_ts_event_no_fabricated_coords CHECK (
        NOT (spatial_precision = 'UNKNOWN' AND latitude_deg IS NOT NULL)
    ),
    CONSTRAINT chk_ts_event_nonneg_obs CHECK (
        (observed_wave_height_m IS NULL OR observed_wave_height_m >= 0.0)
        AND (observed_runup_m IS NULL OR observed_runup_m >= 0.0)
        AND (inundation_distance_m IS NULL OR inundation_distance_m >= 0.0)
    ),
    CONSTRAINT chk_ts_event_no_auto_merge CHECK (auto_merged = FALSE),
    CONSTRAINT chk_ts_event_no_eq_only_verification CHECK (
        verification_status NOT IN (
            'VERIFIED_INSTRUMENTAL_TIDE_GAUGE',
            'VERIFIED_FIELD_RUNUP_SURVEY',
            'VERIFIED_HISTORICAL_CATALOG_DEFINITE'
        )
        OR observed_wave_height_m IS NOT NULL
        OR observed_runup_m IS NOT NULL
        OR inundation_distance_m IS NOT NULL
        OR observation_station_id IS NOT NULL
        OR has_non_earthquake_wave_evidence = TRUE
    )
);

CREATE INDEX IF NOT EXISTS idx_ts_events_basin_status
    ON tsunami.tsunami_historical_events (sea_basin, verification_status, event_year);

-- 8. Source observations (tide gauges, field run-up measurements, separate from canonical events)
CREATE TABLE IF NOT EXISTS tsunami.tsunami_source_observations (
    observation_id VARCHAR(128) PRIMARY KEY,
    event_id VARCHAR(128) REFERENCES tsunami.tsunami_historical_events(event_id) ON DELETE RESTRICT,
    source_id VARCHAR(128) NOT NULL REFERENCES tsunami.tsunami_source_registry(source_id) ON DELETE RESTRICT,
    revision_id VARCHAR(128) REFERENCES tsunami.tsunami_dataset_revisions(revision_id) ON DELETE RESTRICT,
    station_or_site_id VARCHAR(128),
    observation_type VARCHAR(64) NOT NULL,
    observed_at_utc TIMESTAMPTZ,
    latitude_deg DOUBLE PRECISION,
    longitude_deg DOUBLE PRECISION,
    vertical_datum VARCHAR(64) NOT NULL,
    wave_amplitude_m DOUBLE PRECISION,
    wave_height_m DOUBLE PRECISION,
    runup_elevation_m DOUBLE PRECISION,
    inundation_depth_m DOUBLE PRECISION,
    wave_period_s DOUBLE PRECISION,
    qc_status VARCHAR(32) NOT NULL DEFAULT 'UNVERIFIED',
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts_obs_nonneg CHECK (
        (wave_amplitude_m IS NULL OR wave_amplitude_m >= 0.0)
        AND (wave_height_m IS NULL OR wave_height_m >= 0.0)
        AND (runup_elevation_m IS NULL OR runup_elevation_m >= 0.0)
        AND (inundation_depth_m IS NULL OR inundation_depth_m >= 0.0)
        AND (wave_period_s IS NULL OR wave_period_s > 0.0)
    ),
    CONSTRAINT chk_ts_obs_height_ge_amp CHECK (
        wave_amplitude_m IS NULL
        OR wave_height_m IS NULL
        OR wave_height_m >= wave_amplitude_m
    )
);

-- 9. Scientific readiness assessments
CREATE TABLE IF NOT EXISTS tsunami.tsunami_readiness_assessments (
    readiness_id VARCHAR(128) PRIMARY KEY,
    phase_code VARCHAR(32) NOT NULL,
    review_status VARCHAR(64) NOT NULL DEFAULT 'REVIEW_REQUIRED_WITH_LIMITATIONS',
    model_status VARCHAR(64) NOT NULL DEFAULT 'MODEL_NOT_TRAINED',
    readiness_status VARCHAR(64) NOT NULL DEFAULT 'NOT_MODEL_READY',
    calibration_status VARCHAR(64) NOT NULL DEFAULT 'NOT_CALIBRATED',
    forecast_active BOOLEAN NOT NULL DEFAULT FALSE,
    operational_tsunami_forecast BOOLEAN NOT NULL DEFAULT FALSE,
    official_tsunami_warning BOOLEAN NOT NULL DEFAULT FALSE,
    official_tsunami_hazard_zone BOOLEAN NOT NULL DEFAULT FALSE,
    official_evacuation_zone BOOLEAN NOT NULL DEFAULT FALSE,
    validated_wave_propagation BOOLEAN NOT NULL DEFAULT FALSE,
    validated_arrival_time_prediction BOOLEAN NOT NULL DEFAULT FALSE,
    validated_inundation_prediction BOOLEAN NOT NULL DEFAULT FALSE,
    casualty_prediction_active BOOLEAN NOT NULL DEFAULT FALSE,
    building_damage_prediction_active BOOLEAN NOT NULL DEFAULT FALSE,
    economic_loss_prediction_active BOOLEAN NOT NULL DEFAULT FALSE,
    blockers_summary TEXT NOT NULL,
    evaluated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts_readiness_immutable_bounds CHECK (
        forecast_active = FALSE
        AND operational_tsunami_forecast = FALSE
        AND official_tsunami_warning = FALSE
        AND official_tsunami_hazard_zone = FALSE
        AND official_evacuation_zone = FALSE
        AND casualty_prediction_active = FALSE
        AND building_damage_prediction_active = FALSE
        AND economic_loss_prediction_active = FALSE
    )
);

-- 10. Provenance & external asset metadata (NO BYTEA rasters; URI + SHA-256 only)
CREATE TABLE IF NOT EXISTS tsunami.tsunami_provenance_records (
    provenance_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES tsunami.tsunami_source_registry(source_id) ON DELETE RESTRICT,
    revision_id VARCHAR(128) REFERENCES tsunami.tsunami_dataset_revisions(revision_id) ON DELETE RESTRICT,
    phase_code VARCHAR(32) NOT NULL,
    asset_uri TEXT NOT NULL,
    file_bytes BIGINT NOT NULL DEFAULT 0,
    sha256 VARCHAR(64) NOT NULL,
    vertical_datum VARCHAR(64) NOT NULL DEFAULT 'NOT_APPLICABLE_NON_VERTICAL',
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts_prov_bytes CHECK (file_bytes >= 0)
);

-- 11. Data quality assessments
CREATE TABLE IF NOT EXISTS tsunami.tsunami_data_quality (
    assessment_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES tsunami.tsunami_source_registry(source_id) ON DELETE RESTRICT,
    dimension VARCHAR(128) NOT NULL,
    quality_status VARCHAR(64) NOT NULL,
    current_evidence TEXT NOT NULL,
    blocking_gap TEXT NOT NULL,
    evaluated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 12. Limitations register
CREATE TABLE IF NOT EXISTS tsunami.tsunami_limitations_register (
    limitation_id VARCHAR(64) PRIMARY KEY,
    severity VARCHAR(32) NOT NULL,
    category VARCHAR(64) NOT NULL,
    summary TEXT NOT NULL,
    scientific_impact TEXT NOT NULL,
    mitigation_phase VARCHAR(128) NOT NULL,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 13. Cross-hazard read-only handoffs
CREATE TABLE IF NOT EXISTS tsunami.tsunami_cross_hazard_handoffs (
    handoff_id VARCHAR(128) PRIMARY KEY,
    source_module VARCHAR(64) NOT NULL,
    target_module VARCHAR(64) NOT NULL DEFAULT 'tsunami',
    access_mode VARCHAR(64) NOT NULL DEFAULT 'READ_ONLY_CONTRACT',
    runtime_modification_to_source BOOLEAN NOT NULL DEFAULT FALSE,
    shared_inputs_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    scientific_boundary TEXT NOT NULL,
    known_data_gaps_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    runtime_status VARCHAR(64) NOT NULL,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts_handoff_readonly CHECK (runtime_modification_to_source = FALSE)
);

-- Read-only application role grants (SELECT only on all 13 tables)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT USAGE ON SCHEMA tsunami TO afet360_app;
        GRANT SELECT ON
            tsunami.tsunami_source_registry,
            tsunami.tsunami_dataset_revisions,
            tsunami.tsunami_variable_registry,
            tsunami.tsunami_method_registry,
            tsunami.tsunami_coastal_units,
            tsunami.tsunami_data_coverage,
            tsunami.tsunami_historical_events,
            tsunami.tsunami_source_observations,
            tsunami.tsunami_readiness_assessments,
            tsunami.tsunami_provenance_records,
            tsunami.tsunami_data_quality,
            tsunami.tsunami_limitations_register,
            tsunami.tsunami_cross_hazard_handoffs
        TO afet360_app;
    END IF;
END
$$;
