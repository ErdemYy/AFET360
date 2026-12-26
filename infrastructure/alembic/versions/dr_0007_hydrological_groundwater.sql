-- DROUGHT-6: National Hydrological Drought, Snow Storage & Groundwater Research Tables
-- Additive-only PostGIS schema extension under drought.* (14 tables, 0 BYTEA)

CREATE TABLE IF NOT EXISTS drought.drought_hydrological_sources (
    source_id TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    dataset_id TEXT NOT NULL,
    license TEXT NOT NULL,
    access_status TEXT NOT NULL,
    temporal_coverage TEXT NOT NULL,
    spatial_resolution TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_runoff_observations (
    id BIGSERIAL PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES drought.drought_hydrological_sources(source_id),
    entity_type TEXT NOT NULL CHECK (entity_type IN ('NATIONAL', 'PROVINCE', 'HYDROBASIN_L6', 'GRID_CELL')),
    entity_id TEXT NOT NULL,
    obs_year SMALLINT NOT NULL CHECK (obs_year BETWEEN 1989 AND 2100),
    obs_month SMALLINT NOT NULL CHECK (obs_month BETWEEN 1 AND 12),
    ro_mm DOUBLE PRECISION,
    sro_mm DOUBLE PRECISION,
    ssro_mm DOUBLE PRECISION,
    runoff_volume_m3 DOUBLE PRECISION,
    partition_residual_mm DOUBLE PRECISION,
    is_routed_outlet_discharge BOOLEAN NOT NULL DEFAULT FALSE CHECK (is_routed_outlet_discharge = FALSE),
    qc_status TEXT NOT NULL,
    revision_tag TEXT NOT NULL DEFAULT 'V1',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dr6_runoff_obs UNIQUE (source_id, entity_type, entity_id, obs_year, obs_month, revision_tag, is_synthetic)
);

CREATE TABLE IF NOT EXISTS drought.drought_runoff_climatology (
    id BIGSERIAL PRIMARY KEY,
    baseline_id TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    calendar_month SMALLINT NOT NULL CHECK (calendar_month BETWEEN 1 AND 12),
    ref_start_year SMALLINT NOT NULL CHECK (ref_start_year = 1991),
    ref_end_year SMALLINT NOT NULL CHECK (ref_end_year = 2020),
    sample_count INTEGER NOT NULL CHECK (sample_count >= 0),
    mean_ro_mm DOUBLE PRECISION,
    median_ro_mm DOUBLE PRECISION,
    std_ro_mm DOUBLE PRECISION CHECK (std_ro_mm IS NULL OR std_ro_mm >= 0.0),
    zero_fraction DOUBLE PRECISION CHECK (zero_fraction IS NULL OR (zero_fraction BETWEEN 0.0 AND 1.0)),
    canonical_param_sha256 TEXT NOT NULL CHECK (canonical_param_sha256 ~ '^[0-9a-f]{64}$'),
    revision_tag TEXT NOT NULL DEFAULT 'V1',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dr6_runoff_clim UNIQUE (baseline_id, entity_type, entity_id, calendar_month, revision_tag, is_synthetic)
);

CREATE TABLE IF NOT EXISTS drought.drought_sri_results (
    id BIGSERIAL PRIMARY KEY,
    baseline_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    aggregation_approach TEXT NOT NULL CHECK (aggregation_approach IN ('CELL_SRI_AREA_WEIGHTED_SUMMARY', 'AGGREGATED_RUNOFF_SRI')),
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    window_months SMALLINT NOT NULL CHECK (window_months IN (1, 3, 6, 12, 24)),
    obs_year SMALLINT NOT NULL CHECK (obs_year BETWEEN 1989 AND 2100),
    obs_month SMALLINT NOT NULL CHECK (obs_month BETWEEN 1 AND 12),
    sri_value DOUBLE PRECISION,
    tail_status TEXT NOT NULL,
    valid_area_km2 DOUBLE PRECISION NOT NULL CHECK (valid_area_km2 >= 0.0),
    revision_tag TEXT NOT NULL DEFAULT 'V1',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dr6_sri UNIQUE (baseline_id, method_version, aggregation_approach, entity_type, entity_id, window_months, obs_year, obs_month, revision_tag, is_synthetic)
);

CREATE TABLE IF NOT EXISTS drought.drought_river_network_points (
    point_id TEXT PRIMARY KEY,
    river_name TEXT NOT NULL,
    basin_name TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES drought.drought_hydrological_sources(source_id),
    lat DOUBLE PRECISION NOT NULL CHECK (lat BETWEEN 35.0 AND 43.0),
    lon DOUBLE PRECISION NOT NULL CHECK (lon BETWEEN 25.0 AND 46.0),
    upstream_area_km2 DOUBLE PRECISION CHECK (upstream_area_km2 IS NULL OR upstream_area_km2 >= 0.0),
    turkiye_internal_area_km2 DOUBLE PRECISION CHECK (turkiye_internal_area_km2 IS NULL OR turkiye_internal_area_km2 >= 0.0),
    is_transboundary BOOLEAN NOT NULL DEFAULT FALSE,
    access_status TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_streamflow_observations (
    id BIGSERIAL PRIMARY KEY,
    point_id TEXT NOT NULL REFERENCES drought.drought_river_network_points(point_id),
    obs_year SMALLINT NOT NULL,
    obs_month SMALLINT NOT NULL CHECK (obs_month BETWEEN 1 AND 12),
    mean_discharge_m3_s DOUBLE PRECISION CHECK (mean_discharge_m3_s IS NULL OR mean_discharge_m3_s >= 0.0),
    monthly_volume_mcm DOUBLE PRECISION CHECK (monthly_volume_mcm IS NULL OR monthly_volume_mcm >= 0.0),
    daily_completeness DOUBLE PRECISION NOT NULL CHECK (daily_completeness BETWEEN 0.0 AND 1.0),
    is_in_situ_dsi_gauge BOOLEAN NOT NULL DEFAULT FALSE,
    revision_tag TEXT NOT NULL DEFAULT 'V1',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dr6_sf_obs UNIQUE (point_id, obs_year, obs_month, revision_tag, is_synthetic)
);

CREATE TABLE IF NOT EXISTS drought.drought_ssi_results (
    id BIGSERIAL PRIMARY KEY,
    point_id TEXT NOT NULL REFERENCES drought.drought_river_network_points(point_id),
    window_months SMALLINT NOT NULL CHECK (window_months IN (1, 3, 6, 12)),
    obs_year SMALLINT NOT NULL,
    obs_month SMALLINT NOT NULL CHECK (obs_month BETWEEN 1 AND 12),
    ssi_value DOUBLE PRECISION,
    low_flow_percentile DOUBLE PRECISION CHECK (low_flow_percentile IS NULL OR (low_flow_percentile BETWEEN 0.0 AND 100.0)),
    readiness_status TEXT NOT NULL,
    revision_tag TEXT NOT NULL DEFAULT 'V1',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dr6_ssi UNIQUE (point_id, window_months, obs_year, obs_month, revision_tag, is_synthetic)
);

CREATE TABLE IF NOT EXISTS drought.drought_snow_storage_research (
    id BIGSERIAL PRIMARY KEY,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    obs_year SMALLINT NOT NULL CHECK (obs_year BETWEEN 1989 AND 2100),
    obs_month SMALLINT NOT NULL CHECK (obs_month BETWEEN 1 AND 12),
    swe_mm_we DOUBLE PRECISION CHECK (swe_mm_we IS NULL OR swe_mm_we >= 0.0),
    physical_snow_depth_m DOUBLE PRECISION CHECK (physical_snow_depth_m IS NULL OR physical_snow_depth_m >= 0.0),
    snow_cover_fraction DOUBLE PRECISION CHECK (snow_cover_fraction IS NULL OR (snow_cover_fraction BETWEEN 0.0 AND 1.0)),
    snowfall_mm_we DOUBLE PRECISION,
    snowmelt_mm_we DOUBLE PRECISION,
    snow_drought_mechanism TEXT NOT NULL,
    revision_tag TEXT NOT NULL DEFAULT 'V1',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dr6_snow UNIQUE (entity_type, entity_id, obs_year, obs_month, revision_tag, is_synthetic)
);

CREATE TABLE IF NOT EXISTS drought.drought_surface_water_observations (
    id BIGSERIAL PRIMARY KEY,
    roi_id TEXT NOT NULL,
    roi_name TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES drought.drought_hydrological_sources(source_id),
    total_roi_area_km2 DOUBLE PRECISION NOT NULL CHECK (total_roi_area_km2 >= 0.0),
    valid_observation_area_km2 DOUBLE PRECISION NOT NULL CHECK (valid_observation_area_km2 >= 0.0),
    water_classified_area_km2 DOUBLE PRECISION NOT NULL CHECK (water_classified_area_km2 >= 0.0),
    permanent_water_area_km2 DOUBLE PRECISION NOT NULL CHECK (permanent_water_area_km2 >= 0.0),
    seasonal_water_area_km2 DOUBLE PRECISION NOT NULL CHECK (seasonal_water_area_km2 >= 0.0),
    no_observation_area_km2 DOUBLE PRECISION NOT NULL CHECK (no_observation_area_km2 >= 0.0),
    reservoir_storage_volume_status TEXT NOT NULL CHECK (reservoir_storage_volume_status = 'INSUFFICIENT_INPUTS'),
    artifact_sha256 TEXT NOT NULL CHECK (artifact_sha256 ~ '^[0-9a-f]{64}$'),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dr6_sw UNIQUE (roi_id, source_id, is_synthetic)
);

CREATE TABLE IF NOT EXISTS drought.drought_tws_research_records (
    id BIGSERIAL PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES drought.drought_hydrological_sources(source_id),
    obs_year SMALLINT NOT NULL,
    obs_month SMALLINT NOT NULL CHECK (obs_month BETWEEN 1 AND 12),
    tws_anomaly_cm_we DOUBLE PRECISION,
    uncertainty_cm_we DOUBLE PRECISION CHECK (uncertainty_cm_we IS NULL OR uncertainty_cm_we >= 0.0),
    not_direct_groundwater BOOLEAN NOT NULL DEFAULT TRUE CHECK (not_direct_groundwater = TRUE),
    access_status TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_groundwater_readiness (
    component_id TEXT PRIMARY KEY,
    readiness_status TEXT NOT NULL,
    spatial_support TEXT NOT NULL,
    temporal_support TEXT NOT NULL,
    blocking_reason TEXT NOT NULL,
    groundwater_prediction_active BOOLEAN NOT NULL DEFAULT FALSE CHECK (groundwater_prediction_active = FALSE),
    updated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drought.drought_hydrological_episodes (
    id BIGSERIAL PRIMARY KEY,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    indicator_id TEXT NOT NULL,
    baseline_id TEXT NOT NULL,
    start_year SMALLINT NOT NULL,
    start_month SMALLINT NOT NULL CHECK (start_month BETWEEN 1 AND 12),
    end_year SMALLINT NOT NULL,
    end_month SMALLINT NOT NULL CHECK (end_month BETWEEN 1 AND 12),
    duration_months INTEGER NOT NULL CHECK (duration_months >= 1),
    min_index_value DOUBLE PRECISION,
    cumulative_severity DOUBLE PRECISION,
    left_censored BOOLEAN NOT NULL DEFAULT FALSE,
    right_censored BOOLEAN NOT NULL DEFAULT FALSE,
    recovery_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    revision_tag TEXT NOT NULL DEFAULT 'V1',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_dr6_ep_order CHECK ((start_year * 12 + start_month) <= (end_year * 12 + end_month))
);

CREATE TABLE IF NOT EXISTS drought.drought_hydrological_spatial_summaries (
    id BIGSERIAL PRIMARY KEY,
    entity_type TEXT NOT NULL CHECK (entity_type IN ('PROVINCE', 'HYDROBASIN_L6')),
    entity_id TEXT NOT NULL,
    obs_year SMALLINT NOT NULL,
    obs_month SMALLINT NOT NULL CHECK (obs_month BETWEEN 1 AND 12),
    total_target_area_km2 DOUBLE PRECISION NOT NULL CHECK (total_target_area_km2 >= 0.0),
    valid_data_area_km2 DOUBLE PRECISION NOT NULL CHECK (valid_data_area_km2 >= 0.0),
    ro_mm DOUBLE PRECISION,
    runoff_volume_mcm DOUBLE PRECISION,
    sri_12_cell_weighted DOUBLE PRECISION,
    sri_12_aggregated_runoff DOUBLE PRECISION,
    swe_mm_we DOUBLE PRECISION,
    revision_tag TEXT NOT NULL DEFAULT 'V1',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dr6_spatial UNIQUE (entity_type, entity_id, obs_year, obs_month, revision_tag, is_synthetic)
);

CREATE TABLE IF NOT EXISTS drought.drought_hydrological_propagation (
    id BIGSERIAL PRIMARY KEY,
    driver_indicator TEXT NOT NULL,
    target_indicator TEXT NOT NULL,
    ref_selected_lag_months SMALLINT NOT NULL CHECK (ref_selected_lag_months BETWEEN 0 AND 12),
    ref_pearson_r DOUBLE PRECISION CHECK (ref_pearson_r IS NULL OR (ref_pearson_r BETWEEN -1.0 AND 1.0)),
    eval_pearson_r_at_fixed_lag DOUBLE PRECISION CHECK (eval_pearson_r_at_fixed_lag IS NULL OR (eval_pearson_r_at_fixed_lag BETWEEN -1.0 AND 1.0)),
    ref_sample_count INTEGER NOT NULL CHECK (ref_sample_count >= 0),
    eval_sample_count INTEGER NOT NULL CHECK (eval_sample_count >= 0),
    exploratory_only BOOLEAN NOT NULL DEFAULT TRUE CHECK (exploratory_only = TRUE),
    revision_tag TEXT NOT NULL DEFAULT 'V1',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dr6_prop UNIQUE (driver_indicator, target_indicator, revision_tag, is_synthetic)
);

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT USAGE ON SCHEMA drought TO afet360_app;
        GRANT SELECT ON
            drought.drought_hydrological_sources,
            drought.drought_runoff_observations,
            drought.drought_runoff_climatology,
            drought.drought_sri_results,
            drought.drought_river_network_points,
            drought.drought_streamflow_observations,
            drought.drought_ssi_results,
            drought.drought_snow_storage_research,
            drought.drought_surface_water_observations,
            drought.drought_tws_research_records,
            drought.drought_groundwater_readiness,
            drought.drought_hydrological_episodes,
            drought.drought_hydrological_spatial_summaries,
            drought.drought_hydrological_propagation
        TO afet360_app;
    END IF;
END
$$;
