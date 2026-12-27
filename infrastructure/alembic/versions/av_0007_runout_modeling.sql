-- AVALANCHE-6: Avalanche Runout Modeling, Topographic Routing & Scenario Research Schema
-- Additive migration on av_0006_dynamic_triggers.
-- ZERO binary raster storage; afet360_app receives USAGE + SELECT ONLY.
-- Separates synthetic vs real records and active vs superseded revisions.

CREATE TABLE IF NOT EXISTS avalanche.avalanche_runout_methods (
    method_id TEXT PRIMARY KEY,
    method_family TEXT NOT NULL,
    product_type TEXT NOT NULL,
    method_version TEXT NOT NULL,
    calibration_status TEXT NOT NULL,
    is_physics_based_dynamic_model BOOLEAN NOT NULL DEFAULT FALSE,
    scientific_rationale TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_runout_scenarios (
    scenario_id TEXT PRIMARY KEY,
    scenario_code TEXT NOT NULL UNIQUE,
    alpha_angle_deg DOUBLE PRECISION NOT NULL,
    deposition_slope_threshold_deg DOUBLE PRECISION NOT NULL,
    calibration_status TEXT NOT NULL DEFAULT 'UNCALIBRATED_RESEARCH_SCENARIO',
    is_event_probability BOOLEAN NOT NULL DEFAULT FALSE,
    is_calibrated_hazard_class BOOLEAN NOT NULL DEFAULT FALSE,
    rationale TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_runout_tracks (
    track_id TEXT PRIMARY KEY,
    pra_candidate_id TEXT NOT NULL,
    pilot_id TEXT NOT NULL,
    province_code TEXT NOT NULL,
    tile_id TEXT NOT NULL,
    starting_zone_group TEXT NOT NULL,
    pra_geometry_sha256 TEXT NOT NULL,
    dem_tile_sha256 TEXT NOT NULL,
    routing_algorithm TEXT NOT NULL,
    termination_status TEXT NOT NULL,
    boundary_censored BOOLEAN NOT NULL DEFAULT FALSE,
    track_boundary_censored BOOLEAN NOT NULL DEFAULT FALSE,
    pra_boundary_censored BOOLEAN NOT NULL DEFAULT FALSE,
    start_elevation_m DOUBLE PRECISION NOT NULL,
    end_elevation_m DOUBLE PRECISION NOT NULL,
    track_length_m DOUBLE PRECISION NOT NULL,
    vertical_drop_m DOUBLE PRECISION NOT NULL,
    final_travel_angle_deg DOUBLE PRECISION,
    step_count INTEGER NOT NULL,
    geometry_valid BOOLEAN NOT NULL DEFAULT TRUE,
    beta_point_found BOOLEAN NOT NULL DEFAULT FALSE,
    beta_angle_deg DOUBLE PRECISION,
    beta_distance_m DOUBLE PRECISION,
    norway_reference_alpha_deg DOUBLE PRECISION,
    alpha_beta_calibration_status TEXT NOT NULL DEFAULT 'FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE',
    geometry_wgs84 GEOMETRY(LineString, 4326),
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_av6_tracks_pilot ON avalanche.avalanche_runout_tracks (pilot_id, starting_zone_group);
CREATE INDEX IF NOT EXISTS idx_av6_tracks_geom ON avalanche.avalanche_runout_tracks USING GIST (geometry_wgs84);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_runout_envelopes (
    envelope_id TEXT PRIMARY KEY,
    track_id TEXT NOT NULL REFERENCES avalanche.avalanche_runout_tracks (track_id) ON DELETE CASCADE,
    pra_candidate_id TEXT NOT NULL,
    pilot_id TEXT NOT NULL,
    province_code TEXT NOT NULL,
    tile_id TEXT NOT NULL,
    starting_zone_group TEXT NOT NULL,
    scenario_id TEXT NOT NULL REFERENCES avalanche.avalanche_runout_scenarios (scenario_id),
    scenario_code TEXT NOT NULL,
    alpha_angle_deg DOUBLE PRECISION NOT NULL,
    status TEXT NOT NULL,
    boundary_censored BOOLEAN NOT NULL DEFAULT FALSE,
    runout_length_m DOUBLE PRECISION NOT NULL,
    vertical_drop_m DOUBLE PRECISION NOT NULL,
    achieved_travel_angle_deg DOUBLE PRECISION,
    envelope_area_m2 DOUBLE PRECISION NOT NULL,
    deposition_scenario_length_m DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    geometry_valid BOOLEAN NOT NULL DEFAULT TRUE,
    calibration_status TEXT NOT NULL DEFAULT 'UNCALIBRATED_RESEARCH_SCENARIO',
    geometry_wgs84 GEOMETRY(Geometry, 4326),
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_av6_envelopes_pilot_scen ON avalanche.avalanche_runout_envelopes (pilot_id, scenario_id);
CREATE INDEX IF NOT EXISTS idx_av6_envelopes_geom ON avalanche.avalanche_runout_envelopes USING GIST (geometry_wgs84);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_runout_terrain_profiles (
    profile_id TEXT PRIMARY KEY,
    track_id TEXT NOT NULL REFERENCES avalanche.avalanche_runout_tracks (track_id) ON DELETE CASCADE,
    pilot_id TEXT NOT NULL,
    sample_count INTEGER NOT NULL,
    beta_step INTEGER,
    profile_samples_json JSONB NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_runout_pilot_summaries (
    pilot_summary_id TEXT PRIMARY KEY,
    pilot_id TEXT NOT NULL,
    province_code TEXT NOT NULL,
    tile_id TEXT NOT NULL,
    total_pra_count INTEGER NOT NULL,
    complete_interior_pra_count INTEGER NOT NULL,
    boundary_censored_pra_count INTEGER NOT NULL,
    track_count INTEGER NOT NULL,
    track_boundary_censored_count INTEGER NOT NULL,
    beta_point_found_count INTEGER NOT NULL,
    median_track_length_m DOUBLE PRECISION,
    max_track_length_m DOUBLE PRECISION,
    median_vertical_drop_m DOUBLE PRECISION,
    scenario_aggregations_json JSONB NOT NULL,
    double_counting_prevented BOOLEAN NOT NULL DEFAULT TRUE,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_runout_provincial_summaries (
    provincial_summary_id TEXT PRIMARY KEY,
    province_id TEXT NOT NULL,
    province_code TEXT NOT NULL,
    province_name TEXT NOT NULL,
    target_area_km2 DOUBLE PRECISION NOT NULL,
    av4r_full_physical_support_km2 DOUBLE PRECISION NOT NULL,
    unassessed_area_km2 DOUBLE PRECISION NOT NULL,
    runout_assessment_status TEXT NOT NULL,
    pilot_id TEXT,
    routed_track_count INTEGER NOT NULL DEFAULT 0,
    s2_alpha24_interior_union_km2 DOUBLE PRECISION,
    s2_alpha24_all_union_km2 DOUBLE PRECISION,
    double_counting_prevented BOOLEAN NOT NULL DEFAULT TRUE,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_runout_boundary_censoring (
    censoring_id TEXT PRIMARY KEY,
    pra_candidate_id TEXT NOT NULL,
    pilot_id TEXT NOT NULL,
    tile_id TEXT NOT NULL,
    touches_pilot_aoi_boundary BOOLEAN NOT NULL DEFAULT FALSE,
    touches_dem_tile_boundary BOOLEAN NOT NULL DEFAULT FALSE,
    track_boundary_censored BOOLEAN NOT NULL DEFAULT FALSE,
    starting_zone_eligibility TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_runout_dynamic_solver_readiness (
    readiness_id TEXT PRIMARY KEY,
    solver_name TEXT NOT NULL,
    solver_status TEXT NOT NULL DEFAULT 'DYNAMIC_SOLVER_NOT_RUN',
    pypi_version_audited TEXT,
    license TEXT,
    requires_python TEXT,
    production_dependencies_modified BOOLEAN NOT NULL DEFAULT FALSE,
    blocking_constraints_json JSONB NOT NULL,
    required_inputs_json JSONB NOT NULL,
    scientific_integrity_note TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_runout_validation_readiness (
    validation_id TEXT PRIMARY KEY,
    validation_status TEXT NOT NULL DEFAULT 'NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS',
    canonical_historical_event_count INTEGER NOT NULL,
    observed_avalanche_footprint_count INTEGER NOT NULL DEFAULT 0,
    iou_computed BOOLEAN NOT NULL DEFAULT FALSE,
    success_rate_pct_computed BOOLEAN NOT NULL DEFAULT FALSE,
    model_calibrated BOOLEAN NOT NULL DEFAULT FALSE,
    historical_hindcast_claimed BOOLEAN NOT NULL DEFAULT FALSE,
    sar_optical_feasibility_json JSONB NOT NULL,
    scientific_rationale TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_runout_data_quality (
    quality_id TEXT PRIMARY KEY,
    scope_level TEXT NOT NULL,
    scope_id TEXT NOT NULL,
    assessed_terrain_support_pct DOUBLE PRECISION,
    unassessed_area_pct DOUBLE PRECISION,
    geometry_validity_pass BOOLEAN NOT NULL DEFAULT TRUE,
    double_counting_prevented BOOLEAN NOT NULL DEFAULT TRUE,
    official_avalanche_hazard_zone BOOLEAN NOT NULL DEFAULT FALSE,
    validated_runout_prediction BOOLEAN NOT NULL DEFAULT FALSE,
    qa_details_json JSONB NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_runout_artifacts (
    artifact_id TEXT PRIMARY KEY,
    pilot_id TEXT,
    artifact_type TEXT NOT NULL,
    artifact_sha256 TEXT NOT NULL,
    artifact_bytes BIGINT NOT NULL,
    feature_count INTEGER NOT NULL DEFAULT 0,
    parent_dem_sha256 TEXT,
    parent_av4r_sha256 TEXT,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Strict read-only permissions for afet360_app
GRANT USAGE ON SCHEMA avalanche TO afet360_app;
GRANT SELECT ON
    avalanche.avalanche_runout_methods,
    avalanche.avalanche_runout_scenarios,
    avalanche.avalanche_runout_tracks,
    avalanche.avalanche_runout_envelopes,
    avalanche.avalanche_runout_terrain_profiles,
    avalanche.avalanche_runout_pilot_summaries,
    avalanche.avalanche_runout_provincial_summaries,
    avalanche.avalanche_runout_boundary_censoring,
    avalanche.avalanche_runout_dynamic_solver_readiness,
    avalanche.avalanche_runout_validation_readiness,
    avalanche.avalanche_runout_data_quality,
    avalanche.avalanche_runout_artifacts
TO afet360_app;
