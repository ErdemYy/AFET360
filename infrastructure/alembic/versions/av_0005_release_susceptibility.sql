-- AFET360 AVALANCHE-4: Physically Informed Potential Release Areas (PRA) & Static Susceptibility Schema
-- Revision: av_0005_release_susceptibility (30 chars <= varchar(32))
-- Down revision: av_0004_snow_observations
-- Additive 12 tables in avalanche schema (total 56 avalanche tables);
-- Zero BYTEA columns; afet360_app strictly SELECT-only.

-- 1. PRA Method & Literature Registry
CREATE TABLE IF NOT EXISTS avalanche.avalanche_pra_method_registry (
    method_id VARCHAR(128) PRIMARY KEY,
    method_version VARCHAR(64) NOT NULL,
    display_name VARCHAR(256) NOT NULL,
    literature_ref_id VARCHAR(64) NOT NULL,
    doi TEXT NOT NULL,
    scope_description TEXT NOT NULL,
    calibration_status VARCHAR(64) NOT NULL DEFAULT 'RESEARCH_PARAMETER_SET_NOT_CALIBRATED',
    validated_for_turkiye BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_av4_method_not_validated CHECK (validated_for_turkiye = FALSE)
);

-- 2. Membership Parameter Sets (Slope Broad/Standard/Core, VRM, Curvature, Forest, Snow)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_pra_parameter_sets (
    param_set_id VARCHAR(128) PRIMARY KEY,
    parameter_family VARCHAR(64) NOT NULL,
    label VARCHAR(64) NOT NULL,
    method_version VARCHAR(64) NOT NULL,
    parameters_json JSONB NOT NULL,
    calibration_status VARCHAR(64) NOT NULL DEFAULT 'RESEARCH_PARAMETER_SET_NOT_CALIBRATED',
    is_calibrated_probability BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_av4_param_not_prob CHECK (is_calibrated_probability = FALSE)
);

-- 3. Terrain Feature Assessments (VRM, Openness, Winstral Sx, Curvature, TRI, Relief per tile)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_pra_terrain_features (
    feature_assessment_id VARCHAR(128) PRIMARY KEY,
    tile_id VARCHAR(32) NOT NULL,
    feature_name VARCHAR(64) NOT NULL,
    method_version VARCHAR(64) NOT NULL,
    units VARCHAR(32) NOT NULL,
    native_resolution_m DOUBLE PRECISION NOT NULL,
    neighborhood_support VARCHAR(64) NOT NULL,
    valid_pixel_count BIGINT NOT NULL DEFAULT 0,
    mean_value DOUBLE PRECISION,
    p50_value DOUBLE PRECISION,
    p95_value DOUBLE PRECISION,
    max_value DOUBLE PRECISION,
    processing_status VARCHAR(64) NOT NULL,
    is_current_wind_loading BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_av4_feat_no_wind_loading CHECK (is_current_wind_loading = FALSE)
);

CREATE INDEX IF NOT EXISTS idx_av4_feat_tile
    ON avalanche.avalanche_pra_terrain_features (tile_id, feature_name);

-- 4. Scientific PRA Research Scenarios (A..E)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_pra_scenarios (
    scenario_id VARCHAR(128) PRIMARY KEY,
    scenario_code VARCHAR(8) NOT NULL,
    product_category VARCHAR(64) NOT NULL,
    required_variables_json JSONB NOT NULL,
    optional_variables_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    weights_json JSONB NOT NULL,
    combination_rule VARCHAR(64) NOT NULL,
    pra_candidate_threshold DOUBLE PRECISION NOT NULL,
    missingness_policy VARCHAR(64) NOT NULL DEFAULT 'STRICT_NO_SILENT_WEIGHT_REDISTRIBUTION',
    calibration_status VARCHAR(64) NOT NULL DEFAULT 'RESEARCH_PARAMETER_SET_NOT_CALIBRATED',
    method_version VARCHAR(64) NOT NULL,
    scientific_rationale TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 5. Required Input Coverage & Evaluated vs Persisted Scope (per tile)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_pra_input_coverage (
    coverage_id VARCHAR(128) PRIMARY KEY,
    tile_id VARCHAR(32) NOT NULL,
    av1r_persistence_class VARCHAR(32) NOT NULL,
    dem_valid_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    worldcover_supported_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    snow_context_supported_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    full_input_supported_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    unassessed_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    av4_rasters_persisted BOOLEAN NOT NULL DEFAULT FALSE,
    method_version VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 6. Candidate Release Polygons (POTENTIAL_RELEASE_AREA_CANDIDATE — never historical release)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_pra_release_candidates (
    candidate_id VARCHAR(128) PRIMARY KEY,
    record_type VARCHAR(64) NOT NULL DEFAULT 'POTENTIAL_RELEASE_AREA_CANDIDATE',
    tile_id VARCHAR(32) NOT NULL,
    province_code VARCHAR(16),
    mountain_domain VARCHAR(128),
    scenario_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_pra_scenarios(scenario_id) ON DELETE RESTRICT,
    method_version VARCHAR(64) NOT NULL,
    source_raster_revision VARCHAR(64) NOT NULL,
    connectivity INTEGER NOT NULL CHECK (connectivity IN (4, 8)),
    min_patch_area_m2 DOUBLE PRECISION NOT NULL,
    pixel_count INTEGER NOT NULL CHECK (pixel_count > 0),
    planimetric_area_m2 DOUBLE PRECISION NOT NULL CHECK (planimetric_area_m2 > 0),
    surface_area_m2 DOUBLE PRECISION NOT NULL CHECK (surface_area_m2 > 0),
    mean_susceptibility_score DOUBLE PRECISION NOT NULL CHECK (mean_susceptibility_score >= 0 AND mean_susceptibility_score <= 1),
    max_susceptibility_score DOUBLE PRECISION NOT NULL CHECK (max_susceptibility_score >= 0 AND max_susceptibility_score <= 1),
    mean_slope_deg DOUBLE PRECISION NOT NULL,
    mean_elevation_m DOUBLE PRECISION NOT NULL,
    max_elevation_m DOUBLE PRECISION NOT NULL,
    centroid_lon DOUBLE PRECISION NOT NULL,
    centroid_lat DOUBLE PRECISION NOT NULL,
    touches_tile_boundary BOOLEAN NOT NULL DEFAULT FALSE,
    geometry_valid BOOLEAN NOT NULL DEFAULT TRUE,
    geometry_sha256 VARCHAR(64) NOT NULL,
    geometry_geojson JSONB NOT NULL,
    is_historical_release_polygon BOOLEAN NOT NULL DEFAULT FALSE,
    is_calibrated_probability BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_av4_cand_guards CHECK (
        record_type = 'POTENTIAL_RELEASE_AREA_CANDIDATE'
        AND is_historical_release_polygon = FALSE
        AND is_calibrated_probability = FALSE
    )
);

CREATE INDEX IF NOT EXISTS idx_av4_cand_scenario_tile
    ON avalanche.avalanche_pra_release_candidates (scenario_id, tile_id);
CREATE INDEX IF NOT EXISTS idx_av4_cand_centroid
    ON avalanche.avalanche_pra_release_candidates (centroid_lon, centroid_lat);

-- 7. Static Susceptibility Research Summaries (per tile & scenario)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_pra_susceptibility_summaries (
    summary_id VARCHAR(128) PRIMARY KEY,
    scope_level VARCHAR(32) NOT NULL,
    scope_id VARCHAR(64) NOT NULL,
    scenario_id VARCHAR(128) NOT NULL REFERENCES avalanche.avalanche_pra_scenarios(scenario_id) ON DELETE RESTRICT,
    method_version VARCHAR(64) NOT NULL,
    evaluated_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    pra_candidate_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    very_low_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    low_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    moderate_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    high_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    very_high_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    unassessed_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    mean_research_score DOUBLE PRECISION,
    is_eaws_danger_scale BOOLEAN NOT NULL DEFAULT FALSE,
    is_calibrated_probability BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_av4_sum_guards CHECK (
        is_eaws_danger_scale = FALSE AND is_calibrated_probability = FALSE
    )
);

-- 8. 81-Province & Mountain Domain Area Accounting Summaries
CREATE TABLE IF NOT EXISTS avalanche.avalanche_pra_province_summaries (
    province_summary_id VARCHAR(128) PRIMARY KEY,
    scope_level VARCHAR(32) NOT NULL,
    province_id VARCHAR(64) NOT NULL,
    province_code VARCHAR(16) NOT NULL,
    province_name VARCHAR(128) NOT NULL,
    administrative_group_label VARCHAR(64) NOT NULL DEFAULT 'ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP',
    target_area_km2 DOUBLE PRECISION NOT NULL CHECK (target_area_km2 > 0),
    dem_covered_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    valid_derivative_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    terrain_candidate_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    worldcover_supported_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    snow_context_supported_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    full_input_supported_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    pra_candidate_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    unassessed_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0,
    pra_pct_of_province_total DOUBLE PRECISION,
    pra_pct_of_valid_dem DOUBLE PRECISION,
    pra_pct_of_full_support DOUBLE PRECISION,
    method_version VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 9. Sensitivity Analysis Results (slope ranges, curvature, VRM, forest, snow, fuzzy rule, threshold, patch area)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_pra_sensitivity_analysis (
    sensitivity_id VARCHAR(128) PRIMARY KEY,
    dimension VARCHAR(64) NOT NULL,
    variant_label VARCHAR(128) NOT NULL,
    baseline_label VARCHAR(128) NOT NULL,
    scope_id VARCHAR(64) NOT NULL,
    variant_candidate_area_km2 DOUBLE PRECISION NOT NULL,
    baseline_candidate_area_km2 DOUBLE PRECISION NOT NULL,
    area_delta_km2 DOUBLE PRECISION NOT NULL,
    area_delta_pct DOUBLE PRECISION,
    spatial_agreement_iou DOUBLE PRECISION,
    method_version VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 10. Empirical & Numerical Scientific Validation Assessments
CREATE TABLE IF NOT EXISTS avalanche.avalanche_pra_scientific_validation (
    validation_id VARCHAR(128) PRIMARY KEY,
    validation_type VARCHAR(64) NOT NULL,
    validation_status VARCHAR(64) NOT NULL,
    verified_release_polygon_count INTEGER NOT NULL DEFAULT 0,
    total_events_evaluated INTEGER NOT NULL DEFAULT 0,
    roc_auc DOUBLE PRECISION,
    accuracy DOUBLE PRECISION,
    f1_score DOUBLE PRECISION,
    settlement_coords_used_as_release BOOLEAN NOT NULL DEFAULT FALSE,
    details_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    reason TEXT NOT NULL,
    method_version VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_av4_val_no_settlement_labels CHECK (settlement_coords_used_as_release = FALSE)
);

-- 11. AV-4 Research Artifact Metadata (0 BYTEA; file-backed GeoTIFF & GeoJSON metadata)
CREATE TABLE IF NOT EXISTS avalanche.avalanche_pra_artifacts (
    artifact_id VARCHAR(128) PRIMARY KEY,
    tile_id VARCHAR(32) NOT NULL,
    artifact_type VARCHAR(64) NOT NULL,
    scenario_id VARCHAR(128),
    source_revision VARCHAR(64) NOT NULL,
    method_version VARCHAR(64) NOT NULL,
    grid_fingerprint VARCHAR(64) NOT NULL,
    parent_hashes_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    output_sha256 VARCHAR(64) NOT NULL,
    output_bytes BIGINT NOT NULL CHECK (output_bytes > 0),
    native_support VARCHAR(64) NOT NULL,
    valid_coverage_fraction DOUBLE PRECISION,
    scientific_limitations TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- 12. AV-4 Scientific Limitations Register
CREATE TABLE IF NOT EXISTS avalanche.avalanche_pra_limitations (
    limitation_id VARCHAR(128) PRIMARY KEY,
    category VARCHAR(64) NOT NULL,
    severity VARCHAR(32) NOT NULL,
    title VARCHAR(256) NOT NULL,
    description TEXT NOT NULL,
    method_version VARCHAR(64) NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

-- Strictly SELECT-only permissions for afet360_app on all 12 new AV-4 tables
GRANT SELECT ON
    avalanche.avalanche_pra_method_registry,
    avalanche.avalanche_pra_parameter_sets,
    avalanche.avalanche_pra_terrain_features,
    avalanche.avalanche_pra_scenarios,
    avalanche.avalanche_pra_input_coverage,
    avalanche.avalanche_pra_release_candidates,
    avalanche.avalanche_pra_susceptibility_summaries,
    avalanche.avalanche_pra_province_summaries,
    avalanche.avalanche_pra_sensitivity_analysis,
    avalanche.avalanche_pra_scientific_validation,
    avalanche.avalanche_pra_artifacts,
    avalanche.avalanche_pra_limitations
TO afet360_app;
