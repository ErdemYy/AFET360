-- AFET360 TSUNAMI-1: National Coastal Geography, Bathymetry, Coastal DEM & Coverage Accounting
-- Revision: ts_0003_ts1_coastal_bathymetry (30 chars <= varchar(32))
-- Down revision: ts_0002_ts0r_hardening
-- 10 new additive tables (total 24 tsunami tables); zero BYTEA; 3 GiST indices total;
-- afet360_app SELECT-only preserved.

-- 15. Verified coastal segments (8-class boundary separation)
CREATE TABLE IF NOT EXISTS tsunami.tsunami_coastal_segments (
    segment_id VARCHAR(128) PRIMARY KEY,
    province_code VARCHAR(16) NOT NULL,
    province_name VARCHAR(128) NOT NULL,
    segment_class VARCHAR(64) NOT NULL,
    geodesic_length_km DOUBLE PRECISION NOT NULL,
    marine_basins_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    source_reference TEXT NOT NULL,
    scale_dependency_note TEXT NOT NULL,
    geom GEOMETRY(Geometry, 4326),
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts1_seg_class CHECK (
        segment_class IN (
            'TRUE_MARINE_COASTLINE',
            'PROVINCIAL_INTERNAL_BOUNDARY',
            'INTERNATIONAL_LAND_BORDER',
            'LAKE_OR_INLAND_WATER_BOUNDARY',
            'RIVER_BOUNDARY',
            'ISLAND_COASTLINE',
            'STRAIT_COASTLINE',
            'AMBIGUOUS_COASTAL_SEGMENT'
        )
    ),
    CONSTRAINT chk_ts1_seg_len_nonneg CHECK (geodesic_length_km >= 0.0)
);

CREATE INDEX IF NOT EXISTS idx_ts1_coastal_segments_geom
    ON tsunami.tsunami_coastal_segments USING GIST (geom);

CREATE INDEX IF NOT EXISTS idx_ts1_coastal_segments_prov_class
    ON tsunami.tsunami_coastal_segments (province_code, segment_class);

-- 16. Seven coastal & transboundary marine systems
CREATE TABLE IF NOT EXISTS tsunami.tsunami_marine_systems (
    system_id VARCHAR(128) PRIMARY KEY,
    name_tr VARCHAR(256) NOT NULL,
    name_en VARCHAR(256) NOT NULL,
    boundary_status VARCHAR(64) NOT NULL DEFAULT 'PROVISIONAL_RESEARCH_BOUNDARY',
    source_reference TEXT NOT NULL,
    geodesic_area_km2 DOUBLE PRECISION NOT NULL,
    coastline_length_km DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    associated_provinces_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    data_coverage_summary_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    native_resolution_note TEXT NOT NULL,
    uncertainty_note TEXT NOT NULL,
    scientific_usability_status VARCHAR(64) NOT NULL DEFAULT 'RESEARCH_EXPLORATORY_ONLY',
    geom GEOMETRY(MultiPolygon, 4326),
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts1_ms_nonneg CHECK (geodesic_area_km2 >= 0.0 AND coastline_length_km >= 0.0)
);

CREATE INDEX IF NOT EXISTS idx_ts1_marine_systems_geom
    ON tsunami.tsunami_marine_systems USING GIST (geom);

-- 17. 81-province coastline classification & provisional reconciliation
CREATE TABLE IF NOT EXISTS tsunami.tsunami_province_coastline_links (
    province_code VARCHAR(16) PRIMARY KEY,
    province_name VARCHAR(128) NOT NULL,
    area_km2 DOUBLE PRECISION NOT NULL,
    full_admin_perimeter_km DOUBLE PRECISION NOT NULL,
    has_verified_marine_coastline BOOLEAN NOT NULL,
    in_provisional_ts0_list BOOLEAN NOT NULL,
    reconciliation_status VARCHAR(64) NOT NULL,
    marine_coastline_total_km DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    marine_basins_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    boundary_breakdown_km_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    scale_dependency_note TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts1_pcl_nonneg CHECK (
        area_km2 > 0.0 AND full_admin_perimeter_km > 0.0 AND marine_coastline_total_km >= 0.0
    )
);

-- 18. Verified raster catalog (14-field metadata, NO BYTEA)
CREATE TABLE IF NOT EXISTS tsunami.tsunami_raster_catalog (
    asset_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL,
    sha256 CHAR(64) NOT NULL,
    file_bytes BIGINT NOT NULL,
    dataset_revision VARCHAR(128) NOT NULL,
    crs VARCHAR(64) NOT NULL,
    grid_fingerprint VARCHAR(64) NOT NULL,
    extent_wgs84_json JSONB NOT NULL,
    native_resolution_x DOUBLE PRECISION NOT NULL,
    native_resolution_y DOUBLE PRECISION NOT NULL,
    resolution_units VARCHAR(32) NOT NULL,
    geodesic_spacing_center_m_ew DOUBLE PRECISION,
    geodesic_spacing_center_m_ns DOUBLE PRECISION,
    shape_rows INTEGER NOT NULL,
    shape_cols INTEGER NOT NULL,
    transform_affine_6_json JSONB NOT NULL,
    nodata_value DOUBLE PRECISION,
    valid_pixel_count BIGINT NOT NULL,
    total_pixel_count BIGINT NOT NULL,
    valid_pixel_fraction DOUBLE PRECISION NOT NULL,
    elevation_or_depth_unit VARCHAR(32) NOT NULL,
    sign_convention VARCHAR(64) NOT NULL,
    vertical_datum VARCHAR(64) NOT NULL,
    source_provenance TEXT NOT NULL,
    seamless_inundation_readiness VARCHAR(64) NOT NULL DEFAULT 'NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL',
    qa_summary_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts1_rc_positive CHECK (file_bytes >= 0 AND shape_rows > 0 AND shape_cols > 0)
);

-- 19. Coastal Copernicus DEM GLO-30 tiles inventory (DSM strictly separated from bare-earth DTM)
CREATE TABLE IF NOT EXISTS tsunami.tsunami_dem_tiles (
    tile_name VARCHAR(128) PRIMARY KEY,
    lat_deg INTEGER NOT NULL,
    lon_deg INTEGER NOT NULL,
    acquisition_mode VARCHAR(64) NOT NULL,
    is_dsm_not_bare_earth_dtm BOOLEAN NOT NULL DEFAULT TRUE,
    sha256 CHAR(64),
    file_bytes BIGINT NOT NULL DEFAULT 0,
    vertical_datum VARCHAR(64) NOT NULL DEFAULT 'EGM2008_ORTHOMETRIC',
    valid_pixel_fraction DOUBLE PRECISION,
    grid_fingerprint VARCHAR(64),
    status_note TEXT NOT NULL DEFAULT '',
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts1_dem_is_dsm CHECK (is_dsm_not_bare_earth_dtm = TRUE)
);

-- 20. Grid supports (native & common-support definitions)
CREATE TABLE IF NOT EXISTS tsunami.tsunami_grid_supports (
    support_id VARCHAR(128) PRIMARY KEY,
    support_role VARCHAR(64) NOT NULL,
    crs VARCHAR(64) NOT NULL,
    grid_fingerprint VARCHAR(64) NOT NULL,
    extent_wgs84_json JSONB NOT NULL,
    native_spacing_deg_x DOUBLE PRECISION NOT NULL,
    native_spacing_deg_y DOUBLE PRECISION NOT NULL,
    geodesic_spacing_center_m_ew DOUBLE PRECISION,
    geodesic_spacing_center_m_ns DOUBLE PRECISION,
    vertical_datum VARCHAR(64) NOT NULL,
    domain_adequacy_note TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 21. GEBCO vs EMODnet cross-product bathymetry comparisons
CREATE TABLE IF NOT EXISTS tsunami.tsunami_bathymetry_comparisons (
    comparison_id VARCHAR(128) PRIMARY KEY,
    region_id VARCHAR(128) NOT NULL,
    comparison_mode VARCHAR(64) NOT NULL,
    datum_compatible BOOLEAN NOT NULL DEFAULT FALSE,
    datum_status_note TEXT NOT NULL,
    valid_overlap_cells BIGINT NOT NULL DEFAULT 0,
    valid_overlap_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    nodata_fraction DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    mean_difference_m DOUBLE PRECISION,
    median_difference_m DOUBLE PRECISION,
    mae_m DOUBLE PRECISION,
    rmse_m DOUBLE PRECISION,
    quantiles_m_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    nearshore_stats_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    deep_water_stats_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_independent_ground_truth_validation BOOLEAN NOT NULL DEFAULT FALSE,
    high_res_treated_as_absolute_truth BOOLEAN NOT NULL DEFAULT FALSE,
    resampling_is_true_downscaling BOOLEAN NOT NULL DEFAULT FALSE,
    seamless_inundation_readiness VARCHAR(64) NOT NULL DEFAULT 'NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL',
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts1_cmp_honest CHECK (
        is_independent_ground_truth_validation = FALSE
        AND high_res_treated_as_absolute_truth = FALSE
        AND resampling_is_true_downscaling = FALSE
    )
);

-- 22. Strait & nearshore geometric resolution adequacy evaluations
CREATE TABLE IF NOT EXISTS tsunami.tsunami_nearshore_adequacy (
    adequacy_id VARCHAR(128) PRIMARY KEY,
    feature_name VARCHAR(256) NOT NULL,
    min_channel_width_m DOUBLE PRECISION NOT NULL,
    effective_grid_spacing_m DOUBLE PRECISION NOT NULL,
    approximate_cells_across DOUBLE PRECISION NOT NULL,
    required_cross_channel_cells INTEGER NOT NULL,
    adequacy_status VARCHAR(64) NOT NULL,
    harbor_and_inundation_ready BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts1_ns_no_inund CHECK (harbor_and_inundation_ready = FALSE)
);

-- 23. National coverage accounting matrix (81 provinces + 7 marine systems x 9 metrics)
CREATE TABLE IF NOT EXISTS tsunami.tsunami_national_coverage_matrix (
    coverage_row_id VARCHAR(128) PRIMARY KEY,
    unit_id VARCHAR(128) NOT NULL,
    unit_type VARCHAR(32) NOT NULL,
    metrics_json JSONB NOT NULL,
    missing_data_classified_as_zero_hazard BOOLEAN NOT NULL DEFAULT FALSE,
    pilot_generalized_to_national BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ts1_ncm_unit_type CHECK (unit_type IN ('PROVINCE', 'MARINE_SYSTEM')),
    CONSTRAINT chk_ts1_ncm_no_zero_hazard CHECK (
        missing_data_classified_as_zero_hazard = FALSE
        AND pilot_generalized_to_national = FALSE
    )
);

-- 24. Coastal profiles (honest empty until real transect profiles are persisted)
CREATE TABLE IF NOT EXISTS tsunami.tsunami_coastal_profiles (
    profile_id VARCHAR(128) PRIMARY KEY,
    province_code VARCHAR(16) NOT NULL,
    marine_system_id VARCHAR(128) NOT NULL,
    vertical_datum VARCHAR(64) NOT NULL DEFAULT 'UNKNOWN',
    transect_length_km DOUBLE PRECISION NOT NULL,
    sample_points_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    source_provenance TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Read-only application role grants (SELECT only on all 10 new TSUNAMI-1 tables)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT USAGE ON SCHEMA tsunami TO afet360_app;
        GRANT SELECT ON
            tsunami.tsunami_coastal_segments,
            tsunami.tsunami_marine_systems,
            tsunami.tsunami_province_coastline_links,
            tsunami.tsunami_raster_catalog,
            tsunami.tsunami_dem_tiles,
            tsunami.tsunami_grid_supports,
            tsunami.tsunami_bathymetry_comparisons,
            tsunami.tsunami_nearshore_adequacy,
            tsunami.tsunami_national_coverage_matrix,
            tsunami.tsunami_coastal_profiles
        TO afet360_app;
    END IF;
END
$$;
