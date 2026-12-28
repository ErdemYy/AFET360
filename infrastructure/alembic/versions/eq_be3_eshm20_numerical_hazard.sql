-- EQ-BE3 ESHM20 Numerical Seismic Hazard Persistence Migration
-- Adds 2 immutable append-only scientific tables:
--   1. science.earthquake_numerical_hazard_curves
--   2. science.earthquake_numerical_hazard_rasters
-- Preserves all existing 31 earthquake tables and EQ-7R GMM scenarios untouched.

CREATE TABLE science.earthquake_numerical_hazard_curves (
    id uuid PRIMARY KEY,
    dataset_key varchar(64) NOT NULL,
    source_model_id integer NOT NULL,
    source_revision varchar(64) NOT NULL,
    aoi_code varchar(64) NOT NULL,
    location_label varchar(64) NOT NULL,
    requested_latitude double precision NOT NULL,
    requested_longitude double precision NOT NULL,
    grid_node_latitude double precision NOT NULL,
    grid_node_longitude double precision NOT NULL,
    node_offset_km double precision NOT NULL,
    intensity_measure_type varchar(24) NOT NULL,
    oscillator_period_s double precision,
    unit varchar(16) NOT NULL,
    exceedance_quantity varchar(64) NOT NULL,
    time_horizon_years integer NOT NULL,
    reference_site_condition varchar(64) NOT NULL,
    reference_vs30_m_s double precision NOT NULL,
    aggregation_type varchar(32) NOT NULL,
    aggregation_level double precision NOT NULL,
    point_count integer NOT NULL,
    curve_points jsonb NOT NULL,
    derived_poisson_points jsonb NOT NULL,
    poisson_derivation_metadata jsonb NOT NULL,
    monotonicity_verified boolean NOT NULL,
    validation_status varchar(32) NOT NULL,
    source_url text NOT NULL,
    source_license varchar(64) NOT NULL,
    attribution text NOT NULL,
    rights_status varchar(48) NOT NULL,
    source_sha256 varchar(64) NOT NULL,
    content_sha256 varchar(64) NOT NULL,
    acquired_at timestamptz NOT NULL,
    limitations text NOT NULL,
    research_only boolean NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    as_of_eligible boolean NOT NULL,
    deterministic_earthquake_prediction boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_eq_be3_num_curves_integrity CHECK (
        source_model_id > 0
        AND requested_latitude BETWEEN -90.0 AND 90.0
        AND requested_longitude BETWEEN -180.0 AND 180.0
        AND grid_node_latitude BETWEEN -90.0 AND 90.0
        AND grid_node_longitude BETWEEN -180.0 AND 180.0
        AND node_offset_km >= 0.0
        AND intensity_measure_type IN ('PGA', 'SA_0_2S', 'SA_1_0S')
        AND unit = 'g'
        AND time_horizon_years > 0
        AND reference_vs30_m_s > 0.0
        AND point_count >= 2
        AND monotonicity_verified = true
        AND validation_status = 'VERIFIED_MONOTONIC'
        AND source_sha256 ~ '^[0-9a-f]{64}$'
        AND content_sha256 ~ '^[0-9a-f]{64}$'
        AND research_only = true AND official_warning = false
        AND official_early_warning = false AND as_of_eligible = false
        AND deterministic_earthquake_prediction = false
    )
);
CREATE UNIQUE INDEX uq_eq_be3_num_curve_identity
    ON science.earthquake_numerical_hazard_curves (
        dataset_key, location_label, grid_node_latitude, grid_node_longitude,
        intensity_measure_type, aggregation_type, aggregation_level
    );
CREATE INDEX ix_eq_be3_num_curve_lookup
    ON science.earthquake_numerical_hazard_curves (aoi_code, intensity_measure_type, aggregation_type);

CREATE TABLE science.earthquake_numerical_hazard_rasters (
    id uuid PRIMARY KEY,
    dataset_key varchar(64) NOT NULL,
    source_model_id integer NOT NULL,
    source_revision varchar(64) NOT NULL,
    aoi_code varchar(64) NOT NULL,
    product_key varchar(96) NOT NULL,
    intensity_measure_type varchar(24) NOT NULL,
    oscillator_period_s double precision,
    unit varchar(16) NOT NULL,
    return_period_years_nominal integer NOT NULL,
    return_period_years_exact double precision NOT NULL,
    annual_exceedance_probability double precision NOT NULL,
    exceedance_probability_50yr double precision NOT NULL,
    reference_site_condition varchar(64) NOT NULL,
    reference_vs30_m_s double precision NOT NULL,
    aggregation_type varchar(32) NOT NULL,
    aggregation_level double precision NOT NULL,
    crs varchar(32) NOT NULL,
    native_resolution_deg double precision NOT NULL,
    width integer NOT NULL,
    height integer NOT NULL,
    nodata_value double precision NOT NULL,
    valid_cell_count integer NOT NULL,
    total_cell_count integer NOT NULL,
    min_value double precision NOT NULL,
    max_value double precision NOT NULL,
    mean_value double precision NOT NULL,
    bounds_wgs84 jsonb NOT NULL,
    legend_metadata jsonb NOT NULL,
    object_ref varchar(256) NOT NULL,
    raw_sha256 varchar(64) NOT NULL,
    cog_sha256 varchar(64) NOT NULL,
    file_size_bytes integer NOT NULL,
    is_cog boolean NOT NULL,
    cog_valid boolean NOT NULL,
    resampling_method varchar(64) NOT NULL,
    source_url text NOT NULL,
    source_license varchar(64) NOT NULL,
    attribution text NOT NULL,
    rights_status varchar(48) NOT NULL,
    availability_status varchar(32) NOT NULL,
    acquired_at timestamptz NOT NULL,
    limitations text NOT NULL,
    research_only boolean NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    as_of_eligible boolean NOT NULL,
    deterministic_earthquake_prediction boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_eq_be3_num_rasters_integrity CHECK (
        source_model_id > 0
        AND intensity_measure_type IN ('PGA', 'SA_0_2S', 'SA_1_0S')
        AND unit = 'g'
        AND return_period_years_nominal > 0
        AND return_period_years_exact > 0.0
        AND annual_exceedance_probability > 0.0 AND annual_exceedance_probability <= 1.0
        AND exceedance_probability_50yr > 0.0 AND exceedance_probability_50yr <= 1.0
        AND reference_vs30_m_s > 0.0
        AND native_resolution_deg > 0.0
        AND width > 0 AND height > 0
        AND valid_cell_count > 0 AND total_cell_count >= valid_cell_count
        AND min_value >= 0.0 AND max_value >= min_value
        AND file_size_bytes > 0
        AND raw_sha256 ~ '^[0-9a-f]{64}$'
        AND cog_sha256 ~ '^[0-9a-f]{64}$'
        AND availability_status IN ('VERIFIED_AVAILABLE', 'NOT_AVAILABLE', 'METADATA_ONLY', 'BLOCKED', 'LICENSE_RESTRICTED')
        AND research_only = true AND official_warning = false
        AND official_early_warning = false AND as_of_eligible = false
        AND deterministic_earthquake_prediction = false
    )
);
CREATE UNIQUE INDEX uq_eq_be3_num_raster_product
    ON science.earthquake_numerical_hazard_rasters (dataset_key, product_key);
CREATE INDEX ix_eq_be3_num_raster_lookup
    ON science.earthquake_numerical_hazard_rasters (aoi_code, intensity_measure_type, return_period_years_nominal);

-- Immutable append-only triggers (4 triggers: 2 per new table).
CREATE TRIGGER immutable_earthquake_numerical_hazard_curves_row
    BEFORE UPDATE OR DELETE ON science.earthquake_numerical_hazard_curves
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_numerical_hazard_curves_truncate
    BEFORE TRUNCATE ON science.earthquake_numerical_hazard_curves
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_numerical_hazard_rasters_row
    BEFORE UPDATE OR DELETE ON science.earthquake_numerical_hazard_rasters
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_numerical_hazard_rasters_truncate
    BEFORE TRUNCATE ON science.earthquake_numerical_hazard_rasters
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

-- Least-privilege role grants.
GRANT SELECT ON science.earthquake_numerical_hazard_curves,
    science.earthquake_numerical_hazard_rasters TO afet360_app;
GRANT SELECT, INSERT ON science.earthquake_numerical_hazard_curves,
    science.earthquake_numerical_hazard_rasters TO afet360_ops_worker;
