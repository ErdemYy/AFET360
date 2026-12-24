-- DROUGHT-5: National Satellite Vegetation Stress & Agricultural Drought Research Tables
-- Additive-only PostGIS schema extension under drought.*
-- Preserves all DROUGHT-0R..DROUGHT-4R tables untouched.

CREATE TABLE IF NOT EXISTS drought.drought_satellite_products (
    product_id TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    sensor_platform TEXT NOT NULL,
    spatial_resolution TEXT NOT NULL,
    temporal_cadence TEXT NOT NULL,
    access_status TEXT NOT NULL,
    auth_required BOOLEAN NOT NULL,
    license TEXT NOT NULL,
    coverage_scope TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_dr5_prod_nonempty CHECK (length(trim(product_id)) > 0)
);

CREATE TABLE IF NOT EXISTS drought.drought_satellite_vi_observations (
    id BIGSERIAL PRIMARY KEY,
    region_id TEXT NOT NULL,
    product_id TEXT NOT NULL REFERENCES drought.drought_satellite_products(product_id),
    obs_year SMALLINT NOT NULL CHECK (obs_year BETWEEN 2000 AND 2100),
    obs_month SMALLINT NOT NULL CHECK (obs_month BETWEEN 1 AND 12),
    stac_item_id TEXT NOT NULL,
    ndvi_mean DOUBLE PRECISION CHECK (ndvi_mean IS NULL OR (ndvi_mean BETWEEN -0.2 AND 1.0)),
    evi_mean DOUBLE PRECISION CHECK (evi_mean IS NULL OR (evi_mean BETWEEN -0.2 AND 1.0)),
    valid_pixel_fraction DOUBLE PRECISION NOT NULL CHECK (valid_pixel_fraction BETWEEN 0.0 AND 1.0),
    cloudy_pixel_fraction DOUBLE PRECISION NOT NULL CHECK (cloudy_pixel_fraction BETWEEN 0.0 AND 1.0),
    snow_ice_pixel_fraction DOUBLE PRECISION NOT NULL CHECK (snow_ice_pixel_fraction BETWEEN 0.0 AND 1.0),
    negative_valid_ndvi_count INTEGER NOT NULL DEFAULT 0 CHECK (negative_valid_ndvi_count >= 0),
    qa_status TEXT NOT NULL,
    artifact_sha256 TEXT NOT NULL CHECK (artifact_sha256 ~ '^[0-9a-f]{64}$'),
    revision_tag TEXT NOT NULL DEFAULT 'V1',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dr5_vi_obs UNIQUE (region_id, product_id, obs_year, obs_month, revision_tag, is_synthetic)
);

CREATE TABLE IF NOT EXISTS drought.drought_satellite_lst_observations (
    id BIGSERIAL PRIMARY KEY,
    region_id TEXT NOT NULL,
    product_id TEXT NOT NULL REFERENCES drought.drought_satellite_products(product_id),
    obs_year SMALLINT NOT NULL CHECK (obs_year BETWEEN 2000 AND 2100),
    obs_month SMALLINT NOT NULL CHECK (obs_month BETWEEN 1 AND 12),
    stac_item_id TEXT NOT NULL,
    lst_day_c_mean DOUBLE PRECISION CHECK (lst_day_c_mean IS NULL OR (lst_day_c_mean BETWEEN -80.0 AND 90.0)),
    lst_night_c_mean DOUBLE PRECISION CHECK (lst_night_c_mean IS NULL OR (lst_night_c_mean BETWEEN -80.0 AND 70.0)),
    day_valid_fraction DOUBLE PRECISION NOT NULL CHECK (day_valid_fraction BETWEEN 0.0 AND 1.0),
    night_valid_fraction DOUBLE PRECISION NOT NULL CHECK (night_valid_fraction BETWEEN 0.0 AND 1.0),
    cloud_not_produced_fraction DOUBLE PRECISION NOT NULL CHECK (cloud_not_produced_fraction BETWEEN 0.0 AND 1.0),
    not_equivalent_to_t2m BOOLEAN NOT NULL DEFAULT TRUE CHECK (not_equivalent_to_t2m = TRUE),
    qa_status TEXT NOT NULL,
    artifact_sha256 TEXT NOT NULL CHECK (artifact_sha256 ~ '^[0-9a-f]{64}$'),
    revision_tag TEXT NOT NULL DEFAULT 'V1',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dr5_lst_obs UNIQUE (region_id, product_id, obs_year, obs_month, revision_tag, is_synthetic)
);

CREATE TABLE IF NOT EXISTS drought.drought_vegetation_climatology (
    id BIGSERIAL PRIMARY KEY,
    baseline_id TEXT NOT NULL,
    region_id TEXT NOT NULL,
    variable_id TEXT NOT NULL,
    calendar_month SMALLINT NOT NULL CHECK (calendar_month BETWEEN 1 AND 12),
    ref_start_year SMALLINT NOT NULL CHECK (ref_start_year = 2001),
    ref_end_year SMALLINT NOT NULL CHECK (ref_end_year = 2020),
    sample_count INTEGER NOT NULL CHECK (sample_count >= 0),
    mean_value DOUBLE PRECISION,
    median_value DOUBLE PRECISION,
    std_value DOUBLE PRECISION CHECK (std_value IS NULL OR std_value >= 0.0),
    min_value DOUBLE PRECISION,
    max_value DOUBLE PRECISION,
    p10_value DOUBLE PRECISION,
    p50_value DOUBLE PRECISION,
    p90_value DOUBLE PRECISION,
    status TEXT NOT NULL,
    canonical_param_sha256 TEXT NOT NULL CHECK (canonical_param_sha256 ~ '^[0-9a-f]{64}$'),
    revision_tag TEXT NOT NULL DEFAULT 'V1',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_dr5_clim_minmax CHECK (min_value IS NULL OR max_value IS NULL OR min_value <= max_value),
    CONSTRAINT uq_dr5_clim UNIQUE (baseline_id, region_id, variable_id, calendar_month, revision_tag, is_synthetic)
);

CREATE TABLE IF NOT EXISTS drought.drought_vegetation_stress_indices (
    id BIGSERIAL PRIMARY KEY,
    baseline_id TEXT NOT NULL,
    region_id TEXT NOT NULL,
    obs_year SMALLINT NOT NULL CHECK (obs_year BETWEEN 2001 AND 2100),
    obs_month SMALLINT NOT NULL CHECK (obs_month BETWEEN 1 AND 12),
    period_role TEXT NOT NULL CHECK (period_role IN ('REFERENCE_2001_2020', 'EVALUATION_2021_2025')),
    vci_raw DOUBLE PRECISION,
    vci_bounded DOUBLE PRECISION CHECK (vci_bounded IS NULL OR (vci_bounded BETWEEN 0.0 AND 100.0)),
    vci_status TEXT NOT NULL,
    tci_day_raw DOUBLE PRECISION,
    tci_day_bounded DOUBLE PRECISION CHECK (tci_day_bounded IS NULL OR (tci_day_bounded BETWEEN 0.0 AND 100.0)),
    tci_day_status TEXT NOT NULL,
    tci_night_raw DOUBLE PRECISION,
    tci_night_bounded DOUBLE PRECISION CHECK (tci_night_bounded IS NULL OR (tci_night_bounded BETWEEN 0.0 AND 100.0)),
    tci_night_status TEXT NOT NULL,
    vhi_day_bounded DOUBLE PRECISION CHECK (vhi_day_bounded IS NULL OR (vhi_day_bounded BETWEEN 0.0 AND 100.0)),
    vhi_alpha DOUBLE PRECISION NOT NULL DEFAULT 0.5 CHECK (vhi_alpha BETWEEN 0.0 AND 1.0),
    vhi_severity_class TEXT NOT NULL,
    energy_limited_caveat BOOLEAN NOT NULL DEFAULT FALSE,
    ndvi_anomaly DOUBLE PRECISION,
    ndvi_percentile DOUBLE PRECISION CHECK (ndvi_percentile IS NULL OR (ndvi_percentile BETWEEN 0.0 AND 100.0)),
    method_version TEXT NOT NULL,
    revision_tag TEXT NOT NULL DEFAULT 'V1',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dr5_indices UNIQUE (baseline_id, region_id, obs_year, obs_month, method_version, revision_tag, is_synthetic)
);

CREATE TABLE IF NOT EXISTS drought.drought_land_cover_fractions (
    id BIGSERIAL PRIMARY KEY,
    region_id TEXT NOT NULL,
    source_product_id TEXT NOT NULL REFERENCES drought.drought_satellite_products(product_id),
    epoch_year SMALLINT NOT NULL CHECK (epoch_year = 2021),
    cropland_fraction DOUBLE PRECISION NOT NULL CHECK (cropland_fraction BETWEEN 0.0 AND 1.0),
    forest_fraction DOUBLE PRECISION NOT NULL CHECK (forest_fraction BETWEEN 0.0 AND 1.0),
    grassland_fraction DOUBLE PRECISION NOT NULL CHECK (grassland_fraction BETWEEN 0.0 AND 1.0),
    shrubland_fraction DOUBLE PRECISION NOT NULL CHECK (shrubland_fraction BETWEEN 0.0 AND 1.0),
    urban_fraction DOUBLE PRECISION NOT NULL CHECK (urban_fraction BETWEEN 0.0 AND 1.0),
    water_fraction DOUBLE PRECISION NOT NULL CHECK (water_fraction BETWEEN 0.0 AND 1.0),
    bare_fraction DOUBLE PRECISION NOT NULL CHECK (bare_fraction BETWEEN 0.0 AND 1.0),
    unknown_fraction DOUBLE PRECISION NOT NULL CHECK (unknown_fraction BETWEEN 0.0 AND 1.0),
    irrigation_distinction_status TEXT NOT NULL CHECK (irrigation_distinction_status = 'NOT_AVAILABLE_IN_ESA_WORLDCOVER'),
    artifact_sha256 TEXT NOT NULL CHECK (artifact_sha256 ~ '^[0-9a-f]{64}$'),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dr5_land_cover UNIQUE (region_id, source_product_id, epoch_year, is_synthetic)
);

CREATE TABLE IF NOT EXISTS drought.drought_evaporative_stress_exploratory (
    id BIGSERIAL PRIMARY KEY,
    spatial_entity_type TEXT NOT NULL CHECK (spatial_entity_type IN ('NATIONAL', 'PROVINCE', 'RESEARCH_BASIN', 'PILOT_REGION')),
    spatial_entity_id TEXT NOT NULL,
    obs_year SMALLINT NOT NULL CHECK (obs_year BETWEEN 1989 AND 2100),
    obs_month SMALLINT NOT NULL CHECK (obs_month BETWEEN 1 AND 12),
    evap_fraction_mean DOUBLE PRECISION CHECK (evap_fraction_mean IS NULL OR evap_fraction_mean >= 0.0),
    evap_fraction_anomaly DOUBLE PRECISION,
    valid_area_km2 DOUBLE PRECISION NOT NULL CHECK (valid_area_km2 >= 0.0),
    not_standard_alexi_esi BOOLEAN NOT NULL DEFAULT TRUE CHECK (not_standard_alexi_esi = TRUE),
    revision_tag TEXT NOT NULL DEFAULT 'V1',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dr5_ef_exp UNIQUE (spatial_entity_type, spatial_entity_id, obs_year, obs_month, revision_tag, is_synthetic)
);

CREATE TABLE IF NOT EXISTS drought.drought_vegetation_stress_episodes (
    id BIGSERIAL PRIMARY KEY,
    region_id TEXT NOT NULL,
    indicator_id TEXT NOT NULL,
    start_year SMALLINT NOT NULL,
    start_month SMALLINT NOT NULL CHECK (start_month BETWEEN 1 AND 12),
    end_year SMALLINT NOT NULL,
    end_month SMALLINT NOT NULL CHECK (end_month BETWEEN 1 AND 12),
    min_index_value DOUBLE PRECISION,
    censoring_status TEXT NOT NULL CHECK (censoring_status IN ('CLOSED', 'RIGHT_CENSORED', 'LEFT_CENSORED', 'SEASONAL_SNAPSHOT_ONLY')),
    severity_class TEXT NOT NULL,
    revision_tag TEXT NOT NULL DEFAULT 'V1',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_dr5_ep_order CHECK ((start_year * 12 + start_month) <= (end_year * 12 + end_month))
);

CREATE TABLE IF NOT EXISTS drought.drought_vegetation_spatial_summaries (
    id BIGSERIAL PRIMARY KEY,
    region_id TEXT NOT NULL,
    obs_year SMALLINT NOT NULL,
    obs_month SMALLINT NOT NULL CHECK (obs_month BETWEEN 1 AND 12),
    coverage_scope TEXT NOT NULL,
    valid_pixel_fraction DOUBLE PRECISION NOT NULL CHECK (valid_pixel_fraction BETWEEN 0.0 AND 1.0),
    ndvi_mean DOUBLE PRECISION,
    evi_mean DOUBLE PRECISION,
    lst_day_c_mean DOUBLE PRECISION,
    lst_night_c_mean DOUBLE PRECISION,
    vci_bounded DOUBLE PRECISION,
    tci_day_bounded DOUBLE PRECISION,
    vhi_day_bounded DOUBLE PRECISION,
    revision_tag TEXT NOT NULL DEFAULT 'V1',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_dr5_spatial_sum UNIQUE (region_id, obs_year, obs_month, coverage_scope, revision_tag, is_synthetic)
);

CREATE TABLE IF NOT EXISTS drought.drought_vegetation_cross_indicator (
    id BIGSERIAL PRIMARY KEY,
    region_id TEXT NOT NULL,
    calendar_month SMALLINT NOT NULL CHECK (calendar_month BETWEEN 1 AND 12),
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
    CONSTRAINT uq_dr5_cross_ind UNIQUE (region_id, calendar_month, driver_indicator, target_indicator, revision_tag, is_synthetic)
);
