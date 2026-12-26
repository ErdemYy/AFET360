-- AFET360 AVALANCHE-1: National Geography, Terrain Derivatives, Land Cover & AV-0R Contract Parity
-- Revision: av_0002_national_terrain (24 chars <= varchar(32))
-- Down revision: av_0001_foundation
-- Additive only: zero destructive edits to av_0001_foundation or other hazard schemas;
-- zero BYTEA raster blobs; afet360_app strictly USAGE + SELECT on all 22 avalanche tables.

-- ============================================================================
-- PART A: AV-0R Additive Contract Hardening on Existing av_0001 Tables
-- ============================================================================

ALTER TABLE avalanche.avalanche_source_registry
    ADD COLUMN IF NOT EXISTS authentication_status VARCHAR(64) NOT NULL DEFAULT 'NOT_REQUIRED',
    ADD COLUMN IF NOT EXISTS terms_acceptance_status VARCHAR(64) NOT NULL DEFAULT 'NOT_REQUIRED';

ALTER TABLE avalanche.avalanche_source_registry
    DROP CONSTRAINT IF EXISTS chk_av_source_auth_terms_parity;
ALTER TABLE avalanche.avalanche_source_registry
    ADD CONSTRAINT chk_av_source_auth_terms_parity CHECK (
        NOT production_ingestion_eligible
        OR (
            (license_status = 'OPEN_VERIFIED'
             AND acquisition_permission = 'PERMITTED_WITH_ATTRIBUTION'
             AND authentication_status IN ('NOT_REQUIRED', 'ACCOUNT_VERIFIED_LOCAL')
             AND terms_acceptance_status IN ('NOT_REQUIRED', 'ACCEPTED_VERIFIED'))
            OR (license_status = 'OPEN_WITH_SHAREALIKE'
             AND acquisition_permission = 'PERMITTED_WITH_SHAREALIKE_COMPLIANCE'
             AND redistribution_permission = 'REDISTRIBUTION_REQUIRES_ODBL_SHAREALIKE')
            OR (license_status = 'AUTH_AND_TERMS_REQUIRED'
             AND acquisition_permission = 'PERMITTED_AFTER_ACCOUNT_AND_TERMS')
        )
    );

ALTER TABLE avalanche.avalanche_dataset_revisions
    DROP CONSTRAINT IF EXISTS chk_av_rev_sha256_format;
ALTER TABLE avalanche.avalanche_dataset_revisions
    ADD CONSTRAINT chk_av_rev_sha256_format CHECK (
        sha256_manifest IS NULL OR sha256_manifest ~ '^[0-9a-f]{64}$'
    );

ALTER TABLE avalanche.avalanche_variable_registry
    DROP CONSTRAINT IF EXISTS chk_av_var_finite_bounds;
ALTER TABLE avalanche.avalanche_variable_registry
    ADD CONSTRAINT chk_av_var_finite_bounds CHECK (
        (valid_min IS NULL OR (valid_min <> 'NaN'::double precision AND valid_min <> 'Infinity'::double precision AND valid_min <> '-Infinity'::double precision))
        AND (valid_max IS NULL OR (valid_max <> 'NaN'::double precision AND valid_max <> 'Infinity'::double precision AND valid_max <> '-Infinity'::double precision))
        AND (valid_min IS NULL OR valid_max IS NULL OR valid_min <= valid_max)
    );

ALTER TABLE avalanche.avalanche_spatial_domains
    DROP CONSTRAINT IF EXISTS chk_av_domain_area_positive;
ALTER TABLE avalanche.avalanche_spatial_domains
    ADD CONSTRAINT chk_av_domain_area_positive CHECK (
        area_km2 IS NULL OR (area_km2 > 0 AND area_km2 <> 'NaN'::double precision AND area_km2 <> 'Infinity'::double precision)
    );

ALTER TABLE avalanche.avalanche_historical_events
    ADD COLUMN IF NOT EXISTS event_year INTEGER,
    ADD COLUMN IF NOT EXISTS event_month INTEGER,
    ADD COLUMN IF NOT EXISTS event_season_label VARCHAR(32),
    ADD COLUMN IF NOT EXISTS has_verified_polygon_geometry BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS geometry_wkt_or_uri TEXT,
    ADD COLUMN IF NOT EXISTS geometry_sha256 VARCHAR(64),
    ADD COLUMN IF NOT EXISTS source_license_cleared_for_training BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS training_target_problem VARCHAR(64) NOT NULL DEFAULT 'DYNAMIC_HAZARD_TIMING';

ALTER TABLE avalanche.avalanche_historical_events
    DROP CONSTRAINT IF EXISTS fk_av_event_dataset_revision;
ALTER TABLE avalanche.avalanche_historical_events
    ADD CONSTRAINT fk_av_event_dataset_revision
    FOREIGN KEY (source_id, source_revision)
    REFERENCES avalanche.avalanche_dataset_revisions (source_id, source_revision)
    ON DELETE RESTRICT;

ALTER TABLE avalanche.avalanche_historical_events
    DROP CONSTRAINT IF EXISTS chk_av_event_temporal_precision_parity;
ALTER TABLE avalanche.avalanche_historical_events
    ADD CONSTRAINT chk_av_event_temporal_precision_parity CHECK (
        (event_time_precision IN ('EXACT_MINUTE', 'EXACT_HOUR', 'EXACT_DAY') AND event_time_utc IS NOT NULL)
        OR (event_time_precision = 'MONTH_ONLY' AND event_time_utc IS NULL AND event_year IS NOT NULL AND event_month BETWEEN 1 AND 12)
        OR (event_time_precision = 'YEAR_ONLY' AND event_time_utc IS NULL AND event_year IS NOT NULL AND event_month IS NULL)
        OR (event_time_precision = 'SEASON_ONLY' AND event_time_utc IS NULL AND event_season_label IS NOT NULL)
        OR (event_time_precision = 'UNKNOWN' AND event_time_utc IS NULL AND event_year IS NULL AND event_month IS NULL AND event_season_label IS NULL)
    );

ALTER TABLE avalanche.avalanche_historical_events
    DROP CONSTRAINT IF EXISTS chk_av_event_polygon_support;
ALTER TABLE avalanche.avalanche_historical_events
    ADD CONSTRAINT chk_av_event_polygon_support CHECK (
        geometry_type NOT IN ('RELEASE_POLYGON', 'PATH_POLYGON', 'DEPOSIT_POLYGON')
        OR (has_verified_polygon_geometry = TRUE AND geometry_wkt_or_uri IS NOT NULL AND geometry_sha256 ~ '^[0-9a-f]{64}$')
    );

ALTER TABLE avalanche.avalanche_historical_events
    DROP CONSTRAINT IF EXISTS chk_av_event_training_full_parity;
ALTER TABLE avalanche.avalanche_historical_events
    ADD CONSTRAINT chk_av_event_training_full_parity CHECK (
        NOT training_label_eligible
        OR (
            NOT is_synthetic
            AND source_license_cleared_for_training = TRUE
            AND evidence_status IN ('VERIFIED_PRIMARY_OFFICIAL', 'VERIFIED_PEER_REVIEWED', 'CORROBORATED_MULTI_SOURCE')
            AND geometry_type NOT IN ('ADMIN_PROVINCE_ONLY', 'UNKNOWN')
            AND event_time_precision <> 'UNKNOWN'
        )
    );

ALTER TABLE avalanche.avalanche_research_runs
    DROP CONSTRAINT IF EXISTS chk_av_run_time_order;
ALTER TABLE avalanche.avalanche_research_runs
    ADD CONSTRAINT chk_av_run_time_order CHECK (
        completed_at_utc IS NULL OR completed_at_utc >= started_at_utc
    );

ALTER TABLE avalanche.avalanche_acquisition_manifests
    DROP CONSTRAINT IF EXISTS chk_av_manifest_integrity;
ALTER TABLE avalanche.avalanche_acquisition_manifests
    ADD CONSTRAINT chk_av_manifest_integrity CHECK (
        budget_cap_bytes >= 0
        AND asset_count >= 0
        AND (manifest_sha256 IS NULL OR manifest_sha256 ~ '^[0-9a-f]{64}$')
    );

ALTER TABLE avalanche.avalanche_observation_asset_metadata
    DROP CONSTRAINT IF EXISTS chk_av_obs_asset_integrity;
ALTER TABLE avalanche.avalanche_observation_asset_metadata
    ADD CONSTRAINT chk_av_obs_asset_integrity CHECK (
        valid_end_utc >= valid_start_utc
        AND file_bytes >= 0
        AND sha256 ~ '^[0-9a-f]{64}$'
    );

-- ============================================================================
-- PART B: 10 New AVALANCHE-1 National Geography & Terrain Research Tables
-- ============================================================================

-- 13. National 81-province reference geography (reused read-only from geoBoundaries TUR ADM1)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_provinces (
    province_id VARCHAR(64) PRIMARY KEY,
    province_code VARCHAR(16) NOT NULL UNIQUE,
    province_name VARCHAR(128) NOT NULL,
    region_tr VARCHAR(64) NOT NULL,
    region_en VARCHAR(64) NOT NULL,
    native_crs VARCHAR(32) NOT NULL DEFAULT 'EPSG:4326',
    geodesic_area_km2 DOUBLE PRECISION NOT NULL,
    geometry_valid BOOLEAN NOT NULL DEFAULT TRUE,
    geometry_sha256 VARCHAR(64) NOT NULL,
    bbox_min_lon DOUBLE PRECISION NOT NULL,
    bbox_min_lat DOUBLE PRECISION NOT NULL,
    bbox_max_lon DOUBLE PRECISION NOT NULL,
    bbox_max_lat DOUBLE PRECISION NOT NULL,
    geom geometry(MultiPolygon, 4326) NOT NULL,
    source_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_source_registry(source_id) ON DELETE RESTRICT,
    source_revision VARCHAR(128) NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av_prov_area_pos CHECK (geodesic_area_km2 > 0),
    CONSTRAINT chk_av_prov_sha256 CHECK (geometry_sha256 ~ '^[0-9a-f]{64}$')
);
CREATE INDEX IF NOT EXISTS idx_av_provinces_geom ON avalanche.avalanche_provinces USING GIST (geom);

-- 14. Research mountain domains (non-administrative alpine research regions)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_mountain_domains (
    domain_id VARCHAR(64) PRIMARY KEY,
    name_tr VARCHAR(128) NOT NULL,
    name_en VARCHAR(128) NOT NULL,
    research_priority VARCHAR(64) NOT NULL,
    representative_provinces_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    total_domain_provinces_area_km2 DOUBLE PRECISION NOT NULL,
    dem_covered_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    valid_dem_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    candidate_terrain_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    coverage_fraction DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    scientific_rationale TEXT NOT NULL,
    snow_climatology_context TEXT NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av_mdomain_cov CHECK (coverage_fraction >= 0.0 AND coverage_fraction <= 1.0)
);

-- 15. National 1x1 deg Copernicus DEM GLO-30 tile index (reused + newly acquired + unacquired)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_terrain_tiles (
    tile_id VARCHAR(32) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_source_registry(source_id) ON DELETE RESTRICT,
    source_revision VARCHAR(128) NOT NULL,
    acquisition_origin VARCHAR(64) NOT NULL,
    lat_sw INTEGER NOT NULL,
    lon_sw INTEGER NOT NULL,
    turkey_intersection_km2 DOUBLE PRECISION NOT NULL,
    file_bytes BIGINT NOT NULL DEFAULT 0,
    new_transfer_bytes BIGINT NOT NULL DEFAULT 0,
    file_sha256 VARCHAR(64),
    native_crs VARCHAR(32) NOT NULL DEFAULT 'EPSG:4326',
    vertical_datum VARCHAR(32) NOT NULL DEFAULT 'EGM2008',
    raster_width INTEGER,
    raster_height INTEGER,
    valid_pixel_fraction DOUBLE PRECISION,
    min_elevation_m DOUBLE PRECISION,
    max_elevation_m DOUBLE PRECISION,
    mean_elevation_m DOUBLE PRECISION,
    storage_uri TEXT,
    qc_status VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av_tile_bytes CHECK (file_bytes >= 0 AND new_transfer_bytes >= 0),
    CONSTRAINT chk_av_tile_sha256 CHECK (file_sha256 IS NULL OR file_sha256 ~ '^[0-9a-f]{64}$'),
    CONSTRAINT chk_av_tile_valid_frac CHECK (valid_pixel_fraction IS NULL OR (valid_pixel_fraction >= 0.0 AND valid_pixel_fraction <= 1.0))
);

-- 16. Province-to-tile conservative geodesic spatial crosswalk
CREATE TABLE IF NOT EXISTS avalanche.avalanche_province_tile_crosswalk (
    crosswalk_id VARCHAR(128) PRIMARY KEY,
    province_id VARCHAR(64) NOT NULL REFERENCES avalanche.avalanche_provinces(province_id) ON DELETE RESTRICT,
    tile_id VARCHAR(32) NOT NULL REFERENCES avalanche.avalanche_terrain_tiles(tile_id) ON DELETE RESTRICT,
    intersection_area_km2 DOUBLE PRECISION NOT NULL,
    fraction_of_province DOUBLE PRECISION NOT NULL,
    tile_available_locally BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (province_id, tile_id),
    CONSTRAINT chk_av_xwalk_area CHECK (intersection_area_km2 >= 0.0 AND fraction_of_province >= 0.0 AND fraction_of_province <= 1.0001)
);

-- 17. Derived topographic summary metrics per acquired DEM tile
CREATE TABLE IF NOT EXISTS avalanche.avalanche_terrain_derivatives (
    derivative_id VARCHAR(128) PRIMARY KEY,
    tile_id VARCHAR(32) NOT NULL REFERENCES avalanche.avalanche_terrain_tiles(tile_id) ON DELETE RESTRICT,
    method_version VARCHAR(128) NOT NULL,
    neighborhood_support VARCHAR(64) NOT NULL DEFAULT '3x3_horn_zt_riley_geodesic_wgs84',
    valid_interior_pixels BIGINT NOT NULL,
    flat_aspect_null_pixels BIGINT NOT NULL DEFAULT 0,
    slope_mean_deg DOUBLE PRECISION NOT NULL,
    slope_p90_deg DOUBLE PRECISION NOT NULL,
    slope_max_deg DOUBLE PRECISION NOT NULL,
    tri_mean_m DOUBLE PRECISION NOT NULL,
    tri_p90_m DOUBLE PRECISION NOT NULL,
    relief_mean_m DOUBLE PRECISION NOT NULL,
    profile_curv_p10 DOUBLE PRECISION NOT NULL,
    profile_curv_p90 DOUBLE PRECISION NOT NULL,
    plan_curv_p10 DOUBLE PRECISION NOT NULL,
    plan_curv_p90 DOUBLE PRECISION NOT NULL,
    candidate_28_55_area_km2 DOUBLE PRECISION NOT NULL,
    candidate_25_60_area_km2 DOUBLE PRECISION NOT NULL,
    candidate_30_50_area_km2 DOUBLE PRECISION NOT NULL,
    candidate_label VARCHAR(64) NOT NULL DEFAULT 'TERRAIN_RESEARCH_CANDIDATE_ONLY',
    seam_max_abs_diff_m DOUBLE PRECISION,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av_deriv_label CHECK (candidate_label = 'TERRAIN_RESEARCH_CANDIDATE_ONLY')
);

-- 18. ESA WorldCover 2021 v200 categorical land-cover & forest context summaries
CREATE TABLE IF NOT EXISTS avalanche.avalanche_land_cover_summaries (
    summary_id VARCHAR(128) PRIMARY KEY,
    entity_type VARCHAR(32) NOT NULL,
    entity_id VARCHAR(64) NOT NULL,
    source_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_source_registry(source_id) ON DELETE RESTRICT,
    source_revision VARCHAR(128) NOT NULL,
    covered_area_km2 DOUBLE PRECISION NOT NULL,
    valid_pixel_count BIGINT NOT NULL,
    tree_cover_fraction DOUBLE PRECISION,
    shrubland_fraction DOUBLE PRECISION,
    grassland_fraction DOUBLE PRECISION,
    bare_sparse_fraction DOUBLE PRECISION,
    snow_ice_fraction DOUBLE PRECISION,
    water_fraction DOUBLE PRECISION,
    other_classes_fraction DOUBLE PRECISION,
    categorical_interpolation_used BOOLEAN NOT NULL DEFAULT FALSE,
    forest_proves_avalanche_protection BOOLEAN NOT NULL DEFAULT FALSE,
    is_live_forest_state BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av_lc_no_bilinear CHECK (categorical_interpolation_used = FALSE),
    CONSTRAINT chk_av_lc_honest_forest CHECK (forest_proves_avalanche_protection = FALSE AND is_live_forest_state = FALSE)
);

-- 19. 81-province honest terrain coverage & candidate summaries
CREATE TABLE IF NOT EXISTS avalanche.avalanche_province_terrain_summaries (
    summary_id VARCHAR(128) PRIMARY KEY,
    province_id VARCHAR(64) NOT NULL UNIQUE REFERENCES avalanche.avalanche_provinces(province_id) ON DELETE RESTRICT,
    total_target_area_km2 DOUBLE PRECISION NOT NULL,
    dem_covered_area_km2 DOUBLE PRECISION NOT NULL,
    valid_dem_area_km2 DOUBLE PRECISION NOT NULL,
    unassessed_area_km2 DOUBLE PRECISION NOT NULL,
    land_cover_covered_area_km2 DOUBLE PRECISION NOT NULL,
    candidate_terrain_area_km2 DOUBLE PRECISION NOT NULL,
    candidate_broad_25_60_km2 DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    candidate_core_30_50_km2 DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    candidate_fraction_of_total_area DOUBLE PRECISION NOT NULL,
    candidate_fraction_of_valid_area DOUBLE PRECISION,
    coverage_fraction DOUBLE PRECISION NOT NULL,
    mean_elevation_m DOUBLE PRECISION,
    max_elevation_m DOUBLE PRECISION,
    mean_slope_deg DOUBLE PRECISION,
    tree_cover_fraction_in_valid DOUBLE PRECISION,
    source_revision VARCHAR(128) NOT NULL,
    assessment_status VARCHAR(64) NOT NULL,
    candidate_label VARCHAR(64) NOT NULL DEFAULT 'TERRAIN_RESEARCH_CANDIDATE_ONLY',
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av_psum_status CHECK (
        assessment_status IN (
            'HIGH_PRIORITY_ALPINE_RESEARCH',
            'MODERATE_MOUNTAIN_RESEARCH',
            'LOW_PHYSICAL_SUSCEPTIBILITY_CLIMATE_TERRAIN',
            'DATA_INSUFFICIENT_UNASSESSED'
        )
    ),
    CONSTRAINT chk_av_psum_cov CHECK (coverage_fraction >= 0.0 AND coverage_fraction <= 1.0001),
    CONSTRAINT chk_av_psum_label CHECK (candidate_label = 'TERRAIN_RESEARCH_CANDIDATE_ONLY')
);

-- 20. Immutable artifact provenance ledger (0 BYTEA; file URI + SHA-256 only)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_artifact_provenance (
    artifact_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_source_registry(source_id) ON DELETE RESTRICT,
    source_revision VARCHAR(128) NOT NULL,
    parent_artifact_ids_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    input_manifest_sha256 VARCHAR(64) NOT NULL,
    processing_method_version VARCHAR(128) NOT NULL,
    output_sha256 VARCHAR(64) NOT NULL,
    storage_uri TEXT NOT NULL,
    file_bytes BIGINT NOT NULL,
    native_crs VARCHAR(32) NOT NULL,
    native_resolution VARCHAR(64) NOT NULL,
    valid_coverage DOUBLE PRECISION NOT NULL,
    scientific_limitations TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av_art_hashes CHECK (
        input_manifest_sha256 ~ '^[0-9a-f]{64}$'
        AND output_sha256 ~ '^[0-9a-f]{64}$'
        AND file_bytes >= 0
    )
);

-- 21. National & domain coverage assessments
CREATE TABLE IF NOT EXISTS avalanche.avalanche_coverage_assessments (
    assessment_id VARCHAR(128) PRIMARY KEY,
    scope_level VARCHAR(32) NOT NULL,
    scope_id VARCHAR(64) NOT NULL,
    total_area_km2 DOUBLE PRECISION NOT NULL,
    dem_covered_area_km2 DOUBLE PRECISION NOT NULL,
    valid_dem_area_km2 DOUBLE PRECISION NOT NULL,
    unassessed_area_km2 DOUBLE PRECISION NOT NULL,
    worldcover_covered_area_km2 DOUBLE PRECISION NOT NULL,
    acquired_tile_count INTEGER NOT NULL,
    reused_tile_count INTEGER NOT NULL,
    missing_tile_count INTEGER NOT NULL,
    coverage_fraction DOUBLE PRECISION NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    limitations_note TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av_cov_nonneg CHECK (
        total_area_km2 > 0
        AND dem_covered_area_km2 >= 0
        AND unassessed_area_km2 >= 0
        AND acquired_tile_count >= 0
        AND reused_tile_count >= 0
        AND missing_tile_count >= 0
    )
);

-- 22. Scientific terrain QA & analytical numerical validation records
CREATE TABLE IF NOT EXISTS avalanche.avalanche_terrain_qa_runs (
    qa_run_id VARCHAR(128) PRIMARY KEY,
    phase_code VARCHAR(32) NOT NULL DEFAULT 'AVALANCHE-1',
    method_version VARCHAR(128) NOT NULL,
    analytical_tests_passed BOOLEAN NOT NULL,
    external_gdal_comparison_status VARCHAR(64) NOT NULL,
    seam_pairs_checked INTEGER NOT NULL DEFAULT 0,
    seam_max_abs_diff_m DOUBLE PRECISION,
    peak_os_rss_mib DOUBLE PRECISION NOT NULL,
    total_new_transfer_bytes BIGINT NOT NULL,
    retry_and_failed_bytes BIGINT NOT NULL DEFAULT 0,
    within_all_budgets BOOLEAN NOT NULL,
    details_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Read-only application role grants (USAGE + SELECT ONLY on all 10 new tables)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT USAGE ON SCHEMA avalanche TO afet360_app;
        GRANT SELECT ON
            avalanche.avalanche_provinces,
            avalanche.avalanche_mountain_domains,
            avalanche.avalanche_terrain_tiles,
            avalanche.avalanche_province_tile_crosswalk,
            avalanche.avalanche_terrain_derivatives,
            avalanche.avalanche_land_cover_summaries,
            avalanche.avalanche_province_terrain_summaries,
            avalanche.avalanche_artifact_provenance,
            avalanche.avalanche_coverage_assessments,
            avalanche.avalanche_terrain_qa_runs
        TO afet360_app;
    END IF;
END
$$;
