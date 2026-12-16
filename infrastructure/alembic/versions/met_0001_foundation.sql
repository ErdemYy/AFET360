-- AFET360 MET-1 Türkiye National Meteorological Data Infrastructure (Additive Foundation)
-- Preserves science and operational schemas; stores zero large GRIB2/NetCDF bytea blobs.

CREATE SCHEMA IF NOT EXISTS meteorology;

-- 1. Fail-closed source registry with explicit license allowlist
CREATE TABLE IF NOT EXISTS meteorology.meteorology_source_registry (
    dataset_id VARCHAR(128) PRIMARY KEY,
    provider VARCHAR(256) NOT NULL,
    product_name VARCHAR(256) NOT NULL,
    data_origin VARCHAR(32) NOT NULL,
    license_status VARCHAR(64) NOT NULL,
    acquisition_status VARCHAR(64) NOT NULL,
    production_ingestion_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    license_summary TEXT NOT NULL,
    attribution TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_met_source_license_allowlist CHECK (
        NOT production_ingestion_eligible
        OR license_status IN (
            'OPEN_VERIFIED',
            'NON_COMMERCIAL_FREE_VERIFIED',
            'AUTH_AND_TERMS_REQUIRED'
        )
    ),
    CONSTRAINT chk_met_source_acq_allowlist CHECK (
        NOT production_ingestion_eligible
        OR acquisition_status IN (
            'METADATA_PROBED_ACCESS_VERIFIED',
            'DOC_VERIFIED_NOT_INGESTED'
        )
    )
);

-- 2. Immutable source revisions with composite (dataset_id, revision) integrity
CREATE TABLE IF NOT EXISTS meteorology.meteorology_source_revisions (
    dataset_id VARCHAR(128) NOT NULL REFERENCES meteorology.meteorology_source_registry(dataset_id),
    revision VARCHAR(128) NOT NULL,
    asset_url TEXT NOT NULL,
    local_sha256 CHAR(64) NOT NULL CHECK (local_sha256 ~ '^[0-9a-f]{64}$'),
    provider_checksum VARCHAR(256),
    upstream_parity_verified BOOLEAN NOT NULL DEFAULT FALSE,
    actual_size_bytes BIGINT NOT NULL CHECK (actual_size_bytes >= 0),
    retrieved_at TIMESTAMPTZ NOT NULL,
    license_evidence TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (dataset_id, revision)
);

-- 3. Türkiye 81-province administrative reference
CREATE TABLE IF NOT EXISTS meteorology.meteorology_provinces (
    province_id VARCHAR(64) PRIMARY KEY,
    shape_iso VARCHAR(32),
    name_tr VARCHAR(128) NOT NULL,
    name_en VARCHAR(128) NOT NULL,
    region_tr VARCHAR(64) NOT NULL,
    region_en VARCHAR(64) NOT NULL,
    geometry_sha256 CHAR(64) NOT NULL CHECK (geometry_sha256 ~ '^[0-9a-f]{64}$'),
    bbox_min_lon DOUBLE PRECISION NOT NULL,
    bbox_min_lat DOUBLE PRECISION NOT NULL,
    bbox_max_lon DOUBLE PRECISION NOT NULL,
    bbox_max_lat DOUBLE PRECISION NOT NULL,
    representative_lon DOUBLE PRECISION NOT NULL,
    representative_lat DOUBLE PRECISION NOT NULL,
    geodesic_area_km2 DOUBLE PRECISION NOT NULL CHECK (geodesic_area_km2 > 0),
    elevation_context_available BOOLEAN NOT NULL DEFAULT FALSE,
    source_dataset_id VARCHAR(128) NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    attribution TEXT NOT NULL,
    geom geometry(MultiPolygon, 4326) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_met_prov_source_rev FOREIGN KEY (source_dataset_id, source_revision)
        REFERENCES meteorology.meteorology_source_revisions(dataset_id, revision)
);
CREATE INDEX IF NOT EXISTS idx_met_provinces_geom
    ON meteorology.meteorology_provinces USING GIST (geom);

-- 4. Grid definitions (Native ERA5 0.25 deg & Provisional 10 km EPSG:3035)
CREATE TABLE IF NOT EXISTS meteorology.meteorology_grid_definitions (
    grid_id VARCHAR(128) PRIMARY KEY,
    grid_version VARCHAR(64) NOT NULL,
    crs VARCHAR(64) NOT NULL,
    origin_lon_or_x DOUBLE PRECISION NOT NULL,
    origin_lat_or_y DOUBLE PRECISION NOT NULL,
    resolution_label VARCHAR(128) NOT NULL,
    cell_count INTEGER NOT NULL CHECK (cell_count >= 0),
    provisional BOOLEAN NOT NULL DEFAULT TRUE,
    is_native_meteorological_grid BOOLEAN NOT NULL,
    source_support TEXT NOT NULL,
    mapping_method VARCHAR(128) NOT NULL,
    scientific_note TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Grid cells
CREATE TABLE IF NOT EXISTS meteorology.meteorology_grid_cells (
    grid_id VARCHAR(128) NOT NULL REFERENCES meteorology.meteorology_grid_definitions(grid_id),
    cell_id VARCHAR(128) NOT NULL,
    crs VARCHAR(64) NOT NULL,
    center_lon DOUBLE PRECISION NOT NULL,
    center_lat DOUBLE PRECISION NOT NULL,
    cell_area_km2 DOUBLE PRECISION NOT NULL CHECK (cell_area_km2 > 0),
    turkiye_intersection_fraction DOUBLE PRECISION NOT NULL CHECK (
        turkiye_intersection_fraction >= 0 AND turkiye_intersection_fraction <= 1
    ),
    land_fraction DOUBLE PRECISION NOT NULL CHECK (land_fraction >= 0 AND land_fraction <= 1),
    boundary_status VARCHAR(32) NOT NULL CHECK (boundary_status IN ('INTERIOR', 'BOUNDARY_PARTIAL')),
    source_support TEXT NOT NULL,
    mapping_method VARCHAR(128) NOT NULL,
    geom geometry(Polygon, 4326) NOT NULL,
    PRIMARY KEY (grid_id, cell_id)
);
CREATE INDEX IF NOT EXISTS idx_met_grid_cells_geom
    ON meteorology.meteorology_grid_cells USING GIST (geom);

-- 6. Conservative area crosswalk (never a downscaling model)
CREATE TABLE IF NOT EXISTS meteorology.meteorology_grid_crosswalk (
    id BIGSERIAL PRIMARY KEY,
    source_grid_id VARCHAR(128) NOT NULL,
    source_cell_id VARCHAR(128) NOT NULL,
    target_type VARCHAR(32) NOT NULL CHECK (target_type IN ('PROVINCE', 'RESEARCH_GRID_10KM')),
    target_id VARCHAR(128) NOT NULL,
    intersection_area_km2 DOUBLE PRECISION NOT NULL CHECK (intersection_area_km2 > 0),
    area_fraction_of_target DOUBLE PRECISION NOT NULL CHECK (
        area_fraction_of_target >= 0 AND area_fraction_of_target <= 1
    ),
    mapping_algorithm VARCHAR(64) NOT NULL DEFAULT 'CONSERVATIVE_AREA_INTERSECTION',
    spatial_support TEXT NOT NULL,
    source_resolution VARCHAR(128) NOT NULL,
    is_downscaling_model BOOLEAN NOT NULL DEFAULT FALSE CHECK (is_downscaling_model = FALSE),
    uncertainty_note TEXT NOT NULL,
    CONSTRAINT fk_met_cw_source_cell FOREIGN KEY (source_grid_id, source_cell_id)
        REFERENCES meteorology.meteorology_grid_cells(grid_id, cell_id)
);
CREATE INDEX IF NOT EXISTS idx_met_crosswalk_target
    ON meteorology.meteorology_grid_crosswalk (target_type, target_id);

-- 7. National station metadata registry
CREATE TABLE IF NOT EXISTS meteorology.meteorology_stations (
    station_uid VARCHAR(160) PRIMARY KEY,
    provider_station_id VARCHAR(64) NOT NULL,
    source_dataset_id VARCHAR(128) NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    station_name VARCHAR(256) NOT NULL,
    country_code VARCHAR(16) NOT NULL,
    latitude DOUBLE PRECISION NOT NULL CHECK (latitude >= -90 AND latitude <= 90),
    longitude DOUBLE PRECISION NOT NULL CHECK (longitude >= -180 AND longitude <= 180),
    elevation_m DOUBLE PRECISION,
    province_id VARCHAR(64) REFERENCES meteorology.meteorology_provinces(province_id),
    wmo_id VARCHAR(16),
    icao_id VARCHAR(16),
    usaf_wban VARCHAR(32),
    record_start VARCHAR(32),
    record_end VARCHAR(32),
    observation_type VARCHAR(32) NOT NULL,
    location_uncertainty_note TEXT NOT NULL,
    station_history JSONB NOT NULL DEFAULT '{}'::jsonb,
    license TEXT NOT NULL,
    attribution TEXT NOT NULL,
    geom geometry(Point, 4326) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (source_dataset_id, provider_station_id),
    CONSTRAINT fk_met_station_source_rev FOREIGN KEY (source_dataset_id, source_revision)
        REFERENCES meteorology.meteorology_source_revisions(dataset_id, revision)
);
CREATE INDEX IF NOT EXISTS idx_met_stations_geom
    ON meteorology.meteorology_stations USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_met_stations_province
    ON meteorology.meteorology_stations (province_id);

-- 8. Candidate GHCN <-> ISD station aliases (no blind auto-merge)
CREATE TABLE IF NOT EXISTS meteorology.meteorology_station_aliases (
    alias_id VARCHAR(160) PRIMARY KEY,
    primary_station_uid VARCHAR(160) NOT NULL REFERENCES meteorology.meteorology_stations(station_uid),
    secondary_station_uid VARCHAR(160) NOT NULL REFERENCES meteorology.meteorology_stations(station_uid),
    match_evidence JSONB NOT NULL DEFAULT '[]'::jsonb,
    distance_km DOUBLE PRECISION NOT NULL CHECK (distance_km >= 0),
    elevation_diff_m DOUBLE PRECISION,
    auto_merged BOOLEAN NOT NULL DEFAULT FALSE CHECK (auto_merged = FALSE),
    reconciliation_status VARCHAR(64) NOT NULL,
    CONSTRAINT chk_met_alias_distinct CHECK (primary_station_uid <> secondary_station_uid)
);

-- 9. Per-station variable availability & 1991-2020 climatology readiness
CREATE TABLE IF NOT EXISTS meteorology.meteorology_station_variable_coverage (
    id BIGSERIAL PRIMARY KEY,
    station_uid VARCHAR(160) NOT NULL REFERENCES meteorology.meteorology_stations(station_uid),
    variable_id VARCHAR(64) NOT NULL,
    first_year INTEGER,
    last_year INTEGER,
    available_years_1991_2020 INTEGER,
    complete_years_1991_2020 INTEGER,
    daily_completeness_1991_2020 DOUBLE PRECISION,
    longest_gap_days INTEGER,
    met3_candidate_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (station_uid, variable_id)
);

-- 10. Normalized station observations (unique identity, real vs synthetic separated)
CREATE TABLE IF NOT EXISTS meteorology.meteorology_observations (
    id BIGSERIAL PRIMARY KEY,
    station_uid VARCHAR(160) NOT NULL REFERENCES meteorology.meteorology_stations(station_uid),
    source_dataset_id VARCHAR(128) NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    variable_id VARCHAR(64) NOT NULL,
    observation_time_utc TIMESTAMPTZ NOT NULL,
    observation_date DATE NOT NULL,
    interval_hours DOUBLE PRECISION NOT NULL DEFAULT -1.0,
    value DOUBLE PRECISION,
    unit VARCHAR(32) NOT NULL,
    is_trace BOOLEAN NOT NULL DEFAULT FALSE,
    is_multi_day_accumulation BOOLEAN NOT NULL DEFAULT FALSE,
    measurement_flag VARCHAR(16),
    quality_flag VARCHAR(16),
    source_flag VARCHAR(16),
    report_type VARCHAR(32),
    quality_status VARCHAR(32) NOT NULL CHECK (
        quality_status IN ('VALID', 'SUSPECT', 'REJECTED', 'UNASSESSED')
    ),
    scientific_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    quality_note TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (station_uid, variable_id, observation_time_utc, interval_hours, is_synthetic),
    CONSTRAINT fk_met_obs_source_rev FOREIGN KEY (source_dataset_id, source_revision)
        REFERENCES meteorology.meteorology_source_revisions(dataset_id, revision)
);
CREATE INDEX IF NOT EXISTS idx_met_obs_station_time
    ON meteorology.meteorology_observations (station_uid, observation_time_utc);

-- 11. Local meteorological grid/pilot asset manifests (NO bytea storage!)
CREATE TABLE IF NOT EXISTS meteorology.meteorology_grid_assets (
    asset_id VARCHAR(160) PRIMARY KEY,
    source_dataset_id VARCHAR(128) NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    grid_id VARCHAR(128) REFERENCES meteorology.meteorology_grid_definitions(grid_id),
    relative_path TEXT NOT NULL,
    format VARCHAR(32) NOT NULL,
    local_sha256 CHAR(64) NOT NULL CHECK (local_sha256 ~ '^[0-9a-f]{64}$'),
    size_bytes BIGINT NOT NULL CHECK (size_bytes >= 0),
    valid_start_utc TIMESTAMPTZ,
    valid_end_utc TIMESTAMPTZ,
    variables JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_met_asset_source_rev FOREIGN KEY (source_dataset_id, source_revision)
        REFERENCES meteorology.meteorology_source_revisions(dataset_id, revision)
);

-- 12. Data quality & quarantine summary records
CREATE TABLE IF NOT EXISTS meteorology.meteorology_data_quality (
    id BIGSERIAL PRIMARY KEY,
    source_dataset_id VARCHAR(128) NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    scope_label VARCHAR(128) NOT NULL,
    total_records INTEGER NOT NULL CHECK (total_records >= 0),
    valid_count INTEGER NOT NULL CHECK (valid_count >= 0),
    suspect_count INTEGER NOT NULL CHECK (suspect_count >= 0),
    rejected_count INTEGER NOT NULL CHECK (rejected_count >= 0),
    unassessed_count INTEGER NOT NULL CHECK (unassessed_count >= 0),
    missingness_fraction DOUBLE PRECISION,
    homogenization_applied BOOLEAN NOT NULL DEFAULT FALSE,
    notes TEXT NOT NULL,
    evaluated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_met_dq_source_rev FOREIGN KEY (source_dataset_id, source_revision)
        REFERENCES meteorology.meteorology_source_revisions(dataset_id, revision)
);

-- Read-only SELECT grants for application role (afet360_app)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT USAGE ON SCHEMA meteorology TO afet360_app;
        GRANT SELECT ON ALL TABLES IN SCHEMA meteorology TO afet360_app;
        ALTER DEFAULT PRIVILEGES IN SCHEMA meteorology GRANT SELECT ON TABLES TO afet360_app;
    END IF;
END
$$;
