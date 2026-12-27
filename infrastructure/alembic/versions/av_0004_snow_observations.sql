-- AFET360 AVALANCHE-3: National Snow Cover, Climatology, SWE & Satellite Observation Schema
-- Revision: av_0004_snow_observations (25 chars <= varchar(32))
-- Down revision: av_0003_historical_inventory
-- Additive 12 tables in avalanche schema (total 44 avalanche tables);
-- Zero BYTEA columns; afet360_app strictly SELECT-only.

-- 1. Snow source products (license, collection, auth & acquisition status)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_snow_source_products (
    product_record_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_source_registry(source_id) ON DELETE RESTRICT,
    provider VARCHAR(128) NOT NULL,
    exact_product_id VARCHAR(128) NOT NULL,
    collection_id VARCHAR(128) NOT NULL,
    product_version VARCHAR(64) NOT NULL,
    native_resolution VARCHAR(64) NOT NULL,
    acquisition_permission VARCHAR(64) NOT NULL,
    redistribution_permission VARCHAR(64) NOT NULL,
    authentication_status VARCHAR(64) NOT NULL,
    license TEXT NOT NULL,
    terms_acceptance VARCHAR(64) NOT NULL,
    acquisition_status VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Satellite scene inventory (real MODIS Terra/Aqua, Sentinel-2 L2A, Sentinel-1 GRD)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_snow_satellite_scenes (
    scene_id VARCHAR(256) PRIMARY KEY,
    pilot_id VARCHAR(64) NOT NULL,
    season_tag VARCHAR(64) NOT NULL,
    sensor VARCHAR(64) NOT NULL,
    platform VARCHAR(64) NOT NULL,
    collection_id VARCHAR(128) NOT NULL,
    acquisition_time_utc TIMESTAMPTZ,
    observation_date DATE NOT NULL,
    native_resolution_text VARCHAR(64) NOT NULL,
    processing_resolution_m DOUBLE PRECISION,
    processing_baseline VARCHAR(32),
    cloud_cover_metadata_pct DOUBLE PRECISION,
    license TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_av3_scenes_pilot_date
    ON avalanche.avalanche_snow_satellite_scenes (pilot_id, observation_date, sensor);

-- 3. Snow observation assets & artifact provenance (zero BYTEA; file-backed GeoTIFF metadata)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_snow_observation_assets (
    artifact_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_source_registry(source_id) ON DELETE RESTRICT,
    stac_item_id VARCHAR(256) NOT NULL,
    product_id VARCHAR(128) NOT NULL,
    acquisition_time_utc TIMESTAMPTZ,
    retrieval_time_utc TIMESTAMPTZ NOT NULL,
    native_resolution VARCHAR(64) NOT NULL,
    processing_resolution VARCHAR(64) NOT NULL,
    crs TEXT NOT NULL,
    shape_json JSONB NOT NULL,
    processing_method_version VARCHAR(64) NOT NULL,
    parent_artifact_hashes_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    output_sha256 VARCHAR(64) NOT NULL,
    output_bytes BIGINT NOT NULL CHECK (output_bytes > 0),
    license TEXT NOT NULL,
    scientific_limitations TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 4. Dual-denominator snow-cover area summaries
CREATE TABLE IF NOT EXISTS avalanche.avalanche_snow_cover_summaries (
    summary_id VARCHAR(128) PRIMARY KEY,
    pilot_id VARCHAR(64) NOT NULL,
    season_tag VARCHAR(64) NOT NULL,
    sensor VARCHAR(64) NOT NULL,
    scene_id VARCHAR(256) NOT NULL REFERENCES avalanche.avalanche_snow_satellite_scenes(scene_id) ON DELETE RESTRICT,
    observation_date DATE NOT NULL,
    total_target_area_km2 DOUBLE PRECISION NOT NULL CHECK (total_target_area_km2 > 0),
    source_footprint_area_km2 DOUBLE PRECISION NOT NULL CHECK (source_footprint_area_km2 >= 0),
    valid_observation_area_km2 DOUBLE PRECISION NOT NULL CHECK (valid_observation_area_km2 >= 0),
    classified_area_km2 DOUBLE PRECISION NOT NULL CHECK (classified_area_km2 >= 0),
    snow_covered_area_km2 DOUBLE PRECISION NOT NULL CHECK (snow_covered_area_km2 >= 0),
    snow_free_area_km2 DOUBLE PRECISION NOT NULL CHECK (snow_free_area_km2 >= 0),
    cloud_obscured_area_km2 DOUBLE PRECISION NOT NULL CHECK (cloud_obscured_area_km2 >= 0),
    water_excluded_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0 CHECK (water_excluded_area_km2 >= 0),
    invalid_area_km2 DOUBLE PRECISION NOT NULL CHECK (invalid_area_km2 >= 0),
    unobserved_area_km2 DOUBLE PRECISION NOT NULL CHECK (unobserved_area_km2 >= 0),
    snow_fraction_of_target_area DOUBLE PRECISION CHECK (snow_fraction_of_target_area IS NULL OR (snow_fraction_of_target_area >= 0 AND snow_fraction_of_target_area <= 1)),
    snow_fraction_of_valid_observed_area DOUBLE PRECISION CHECK (snow_fraction_of_valid_observed_area IS NULL OR (snow_fraction_of_valid_observed_area >= 0 AND snow_fraction_of_valid_observed_area <= 1)),
    mean_ndsi_valid DOUBLE PRECISION,
    sensitivity_by_threshold_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    area_accounting_method VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_av3_cov_null_when_zero_valid CHECK (
        valid_observation_area_km2 > 0
        OR (snow_fraction_of_valid_observed_area IS NULL AND snow_fraction_of_target_area IS NULL)
    )
);

-- 5. ERA5-Land monthly snow climatology (1991-2020 reference vs 2021-2025 evaluation)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_snow_climatology (
    climatology_id VARCHAR(128) PRIMARY KEY,
    scope_level VARCHAR(32) NOT NULL,
    scope_id VARCHAR(64) NOT NULL,
    month_number INTEGER NOT NULL CHECK (month_number BETWEEN 1 AND 12),
    ref_1991_2020_swe_mm_mean DOUBLE PRECISION NOT NULL,
    eval_2021_2025_swe_mm_mean DOUBLE PRECISION NOT NULL,
    swe_anomaly_2021_2025_mm DOUBLE PRECISION NOT NULL,
    swe_anomaly_pct DOUBLE PRECISION,
    ref_1991_2020_sde_m_mean DOUBLE PRECISION NOT NULL,
    eval_2021_2025_sde_m_mean DOUBLE PRECISION NOT NULL,
    ref_1991_2020_rsn_kg_m3_mean DOUBLE PRECISION NOT NULL,
    ref_1991_2020_snowfall_mm_day DOUBLE PRECISION NOT NULL,
    ref_1991_2020_snowmelt_mm_day DOUBLE PRECISION NOT NULL,
    ref_1991_2020_snow_presence_frac DOUBLE PRECISION NOT NULL,
    eval_2021_2025_snow_presence_frac DOUBLE PRECISION NOT NULL,
    source_revision VARCHAR(128) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 6. SWE, physical snow depth & density storage summaries (pilot & national)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_snow_swe_summaries (
    swe_summary_id VARCHAR(128) PRIMARY KEY,
    scope_level VARCHAR(32) NOT NULL,
    scope_id VARCHAR(64) NOT NULL,
    ref_1991_2020_jfm_swe_mm DOUBLE PRECISION,
    eval_2021_2025_jfm_swe_mm DOUBLE PRECISION,
    jfm_swe_anomaly_pct DOUBLE PRECISION,
    feb_2024_swe_mm DOUBLE PRECISION,
    feb_2024_sde_m DOUBLE PRECISION,
    feb_2024_rsn_kg_m3 DOUBLE PRECISION,
    constant_density_assumed BOOLEAN NOT NULL DEFAULT FALSE,
    monthly_context_is_daily_stability BOOLEAN NOT NULL DEFAULT FALSE,
    source_revision VARCHAR(128) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_av3_swe_guards CHECK (
        constant_density_assumed = FALSE
        AND monthly_context_is_daily_stability = FALSE
    )
);

-- 7. Elevation-band snow summaries (AV-1R GLO-30 DEM x optical snow)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_snow_elevation_bands (
    band_id VARCHAR(128) PRIMARY KEY,
    snowline_id VARCHAR(128) NOT NULL,
    pilot_id VARCHAR(64) NOT NULL,
    observation_date DATE NOT NULL,
    sensor VARCHAR(64) NOT NULL,
    elev_min_m DOUBLE PRECISION NOT NULL,
    elev_max_m DOUBLE PRECISION NOT NULL,
    total_pixels INTEGER NOT NULL,
    valid_pixels INTEGER NOT NULL,
    snow_pixels INTEGER NOT NULL,
    snow_fraction_of_valid DOUBLE PRECISION,
    sufficient_support BOOLEAN NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 8. Snowline elevation research estimates
CREATE TABLE IF NOT EXISTS avalanche.avalanche_snowline_estimates (
    snowline_id VARCHAR(128) PRIMARY KEY,
    pilot_id VARCHAR(64) NOT NULL,
    season_tag VARCHAR(64) NOT NULL,
    sensor VARCHAR(64) NOT NULL,
    scene_id VARCHAR(256) NOT NULL REFERENCES avalanche.avalanche_snow_satellite_scenes(scene_id) ON DELETE RESTRICT,
    observation_date DATE NOT NULL,
    dem_tile_id VARCHAR(16) NOT NULL,
    support_status VARCHAR(64) NOT NULL,
    snowline_elevation_m DOUBLE PRECISION,
    transition_band_low_m DOUBLE PRECISION,
    transition_band_high_m DOUBLE PRECISION,
    lowest_snow_pixel_is_snowline BOOLEAN NOT NULL DEFAULT FALSE,
    reason TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_av3_sl_no_lowest_pixel_claim CHECK (lowest_snow_pixel_is_snowline = FALSE)
);

-- 9. Sentinel-1 wet-snow processing feasibility assessments
CREATE TABLE IF NOT EXISTS avalanche.avalanche_wet_snow_feasibility (
    feasibility_id VARCHAR(128) PRIMARY KEY,
    pilot_id VARCHAR(64) NOT NULL,
    winter_scene_id VARCHAR(256),
    reference_scene_id VARCHAR(256),
    has_compatible_reference BOOLEAN NOT NULL,
    same_orbit_geometry_verified BOOLEAN NOT NULL,
    polarization_parity_verified BOOLEAN NOT NULL,
    radiometric_calibration_ready BOOLEAN NOT NULL,
    terrain_correction_ready BOOLEAN NOT NULL,
    layover_mask_ready BOOLEAN NOT NULL,
    radar_shadow_mask_ready BOOLEAN NOT NULL,
    feasibility_status VARCHAR(64) NOT NULL,
    missing_requirements_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    wet_snow_map_generated BOOLEAN NOT NULL DEFAULT FALSE,
    sar_proves_avalanche_debris BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_av3_s1_no_fake_debris CHECK (sar_proves_avalanche_debris = FALSE)
);

-- 10. Cross-source snow comparisons (never presented as ground-truth accuracy)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_snow_source_comparisons (
    comparison_id VARCHAR(128) PRIMARY KEY,
    pilot_id VARCHAR(64) NOT NULL,
    season_tag VARCHAR(64) NOT NULL,
    source_a VARCHAR(64) NOT NULL,
    source_b VARCHAR(64) NOT NULL,
    observation_date DATE NOT NULL,
    common_valid_count INTEGER NOT NULL DEFAULT 0,
    bias DOUBLE PRECISION,
    mae DOUBLE PRECISION,
    categorical_agreement DOUBLE PRECISION,
    physical_equivalence_note TEXT NOT NULL,
    is_ground_truth_accuracy BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_av3_cmp_not_ground_truth CHECK (is_ground_truth_accuracy = FALSE)
);

-- 11. Snow data quality & 81-province sufficiency matrix
CREATE TABLE IF NOT EXISTS avalanche.avalanche_snow_data_quality (
    quality_id VARCHAR(128) PRIMARY KEY,
    province_id VARCHAR(64) NOT NULL,
    province_code VARCHAR(16) NOT NULL,
    province_name VARCHAR(128) NOT NULL,
    administrative_group_label VARCHAR(64) NOT NULL DEFAULT 'ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP',
    era5_land_monthly_status VARCHAR(64) NOT NULL,
    av1r_dem_footprint_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    valid_terrain_derivative_status VARCHAR(64) NOT NULL,
    modis_pilot_status VARCHAR(64) NOT NULL,
    sentinel2_pilot_status VARCHAR(64) NOT NULL,
    sentinel1_pilot_status VARCHAR(64) NOT NULL,
    high_altitude_station_status VARCHAR(64) NOT NULL,
    snowpack_stratigraphy_status VARCHAR(64) NOT NULL DEFAULT 'NOT_AVAILABLE',
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 12. Historical AV-2R event snow observation matching
CREATE TABLE IF NOT EXISTS avalanche.avalanche_snow_historical_matches (
    match_id VARCHAR(128) PRIMARY KEY,
    event_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_historical_events(event_id) ON DELETE RESTRICT,
    event_date_local VARCHAR(16),
    event_year INTEGER,
    event_time_precision VARCHAR(32) NOT NULL,
    geometry_type VARCHAR(64) NOT NULL,
    dem_tile_id VARCHAR(16),
    modis_terra_archive_era BOOLEAN NOT NULL,
    modis_aqua_archive_era BOOLEAN NOT NULL,
    sentinel2_archive_era BOOLEAN NOT NULL,
    sentinel1_archive_era BOOLEAN NOT NULL,
    era5_land_monthly_archive_era BOOLEAN NOT NULL,
    satellite_observation_date DATE,
    observation_time_diff_days INTEGER,
    snow_match_status VARCHAR(64) NOT NULL,
    settlement_context_is_release_snow BOOLEAN NOT NULL DEFAULT FALSE,
    reason TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_av3_hm_settlement_not_release CHECK (settlement_context_is_release_snow = FALSE)
);

-- Strictly SELECT-only permissions for afet360_app on all 12 new AV-3 tables
GRANT SELECT ON
    avalanche.avalanche_snow_source_products,
    avalanche.avalanche_snow_satellite_scenes,
    avalanche.avalanche_snow_observation_assets,
    avalanche.avalanche_snow_cover_summaries,
    avalanche.avalanche_snow_climatology,
    avalanche.avalanche_snow_swe_summaries,
    avalanche.avalanche_snow_elevation_bands,
    avalanche.avalanche_snowline_estimates,
    avalanche.avalanche_wet_snow_feasibility,
    avalanche.avalanche_snow_source_comparisons,
    avalanche.avalanche_snow_data_quality,
    avalanche.avalanche_snow_historical_matches
TO afet360_app;
