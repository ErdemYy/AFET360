-- AFET360 DROUGHT-1: National Hydrological Geography, Native Grids, Crosswalks, Land Cover & QA
-- Revision: dr_0002_national_data (21 chars <= varchar(32))
-- Down revision: dr_0001_foundation
-- Zero binary raster blobs; PostGIS SRID 4326 with GIST indexes; afet360_app SELECT-only.

-- ---------------------------------------------------------------------------
-- A. DROUGHT-0R SQL Integrity Hardening on dr_0001_foundation tables
-- ---------------------------------------------------------------------------

ALTER TABLE drought.drought_baseline_references
    ADD CONSTRAINT chk_dr_baseline_frozen_proof CHECK (
        NOT baseline_frozen
        OR (calendar_month_completeness_verified = TRUE AND distinct_complete_years > 0)
    ),
    ADD CONSTRAINT chk_dr_baseline_eval_pair CHECK (
        (evaluation_period_start IS NULL AND evaluation_period_end IS NULL)
        OR (
            evaluation_period_start IS NOT NULL
            AND evaluation_period_end IS NOT NULL
            AND evaluation_period_start <= evaluation_period_end
        )
    ),
    ADD CONSTRAINT chk_dr_baseline_fit_eval_disjoint CHECK (
        evaluation_period_start IS NULL
        OR evaluation_period_start > fitting_period_end
        OR evaluation_period_end < fitting_period_start
    );

ALTER TABLE drought.drought_observation_asset_metadata
    ADD CONSTRAINT chk_dr_obs_asset_sha256_fmt CHECK (
        sha256 ~ '^[0-9a-f]{64}$'
    ),
    ADD CONSTRAINT chk_dr_obs_asset_nonneg_bytes CHECK (
        file_bytes >= 0
    ),
    ADD CONSTRAINT chk_dr_obs_asset_valid_order CHECK (
        valid_start_utc <= valid_end_utc
    );

-- ---------------------------------------------------------------------------
-- B. DROUGHT-1 Additive National Data Tables (11 Table Families)
-- ---------------------------------------------------------------------------

-- 1. Hydrological basin references & geometries (separates official SYGM vs HydroBASINS research)
CREATE TABLE IF NOT EXISTS drought.drought_basin_geometries (
    basin_id VARCHAR(128) PRIMARY KEY,
    basin_source_type VARCHAR(64) NOT NULL,
    basin_name VARCHAR(256) NOT NULL,
    hybas_id BIGINT,
    parent_basin_id BIGINT,
    hydrobasins_level SMALLINT,
    next_down_id BIGINT,
    is_endorheic BOOLEAN NOT NULL DEFAULT FALSE,
    is_transboundary BOOLEAN NOT NULL DEFAULT FALSE,
    full_area_km2 DOUBLE PRECISION NOT NULL CHECK (full_area_km2 >= 0.0),
    turkiye_area_km2 DOUBLE PRECISION NOT NULL CHECK (turkiye_area_km2 >= 0.0),
    turkiye_coverage_fraction DOUBLE PRECISION NOT NULL CHECK (
        turkiye_coverage_fraction >= 0.0 AND turkiye_coverage_fraction <= 1.0
    ),
    native_crs VARCHAR(64) NOT NULL DEFAULT 'EPSG:4326',
    original_geom_sha256 VARCHAR(64),
    repaired_geom_sha256 VARCHAR(64),
    was_repaired BOOLEAN NOT NULL DEFAULT FALSE,
    source_revision VARCHAR(128) NOT NULL,
    geom geometry(MultiPolygon, 4326),
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_dr_basin_geom_valid CHECK (geom IS NULL OR ST_IsValid(geom))
);

CREATE INDEX IF NOT EXISTS idx_dr_basin_geoms_gist
    ON drought.drought_basin_geometries USING GIST (geom);

-- 2. Native grid metadata registry
CREATE TABLE IF NOT EXISTS drought.drought_native_grids (
    grid_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES drought.drought_source_registry(source_id) ON DELETE RESTRICT,
    grid_name VARCHAR(256) NOT NULL,
    native_crs VARCHAR(64) NOT NULL,
    resolution_label VARCHAR(64) NOT NULL,
    is_provisional BOOLEAN NOT NULL DEFAULT FALSE,
    cell_count_turkiye INTEGER NOT NULL DEFAULT 0 CHECK (cell_count_turkiye >= 0),
    land_cell_count INTEGER NOT NULL DEFAULT 0 CHECK (land_cell_count >= 0),
    source_revision VARCHAR(128) NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Native grid cells intersecting Turkiye
CREATE TABLE IF NOT EXISTS drought.drought_native_grid_cells (
    cell_id VARCHAR(128) PRIMARY KEY,
    grid_id VARCHAR(128) NOT NULL REFERENCES drought.drought_native_grids(grid_id) ON DELETE CASCADE,
    row_idx INTEGER NOT NULL CHECK (row_idx >= 0),
    col_idx INTEGER NOT NULL CHECK (col_idx >= 0),
    centroid_lat DOUBLE PRECISION NOT NULL CHECK (centroid_lat >= -90.0 AND centroid_lat <= 90.0),
    centroid_lon DOUBLE PRECISION NOT NULL CHECK (centroid_lon >= -180.0 AND centroid_lon <= 180.0),
    cell_area_km2 DOUBLE PRECISION NOT NULL CHECK (cell_area_km2 > 0.0),
    land_valid BOOLEAN NOT NULL DEFAULT TRUE,
    turkiye_overlap_area_km2 DOUBLE PRECISION NOT NULL CHECK (turkiye_overlap_area_km2 >= 0.0),
    turkiye_overlap_fraction DOUBLE PRECISION NOT NULL CHECK (
        turkiye_overlap_fraction >= 0.0 AND turkiye_overlap_fraction <= 1.0
    ),
    geom geometry(Polygon, 4326) NOT NULL,
    CONSTRAINT chk_dr_cell_geom_valid CHECK (ST_IsValid(geom))
);

CREATE INDEX IF NOT EXISTS idx_dr_grid_cells_gist
    ON drought.drought_native_grid_cells USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_dr_grid_cells_grid
    ON drought.drought_native_grid_cells (grid_id);

-- 4. Area-conserving spatial overlap crosswalk (single non-nested level per target_level_tag)
CREATE TABLE IF NOT EXISTS drought.drought_spatial_crosswalk (
    crosswalk_id BIGSERIAL PRIMARY KEY,
    source_group VARCHAR(64) NOT NULL,
    source_id VARCHAR(128) NOT NULL,
    target_group VARCHAR(64) NOT NULL,
    target_id VARCHAR(128) NOT NULL,
    target_level_tag VARCHAR(64) NOT NULL,
    overlap_area_km2 DOUBLE PRECISION NOT NULL CHECK (overlap_area_km2 > 0.0),
    target_weight DOUBLE PRECISION NOT NULL CHECK (target_weight >= 0.0 AND target_weight <= 1.0001),
    source_overlap_fraction DOUBLE PRECISION NOT NULL CHECK (
        source_overlap_fraction >= 0.0 AND source_overlap_fraction <= 1.0001
    ),
    UNIQUE (source_group, source_id, target_group, target_id, target_level_tag)
);

CREATE INDEX IF NOT EXISTS idx_dr_crosswalk_target
    ON drought.drought_spatial_crosswalk (target_group, target_id);

-- 5. Categorical land cover classes (CORINE 2018)
CREATE TABLE IF NOT EXISTS drought.drought_land_cover_classes (
    clc_code SMALLINT PRIMARY KEY,
    class_name VARCHAR(256) NOT NULL,
    class_group VARCHAR(64) NOT NULL,
    reference_year SMALLINT NOT NULL DEFAULT 2018,
    is_categorical BOOLEAN NOT NULL DEFAULT TRUE,
    source_note TEXT NOT NULL
);

-- 6. Land cover categorical area summaries per province/basin
CREATE TABLE IF NOT EXISTS drought.drought_land_cover_summaries (
    summary_id VARCHAR(128) PRIMARY KEY,
    entity_type VARCHAR(64) NOT NULL,
    entity_id VARCHAR(128) NOT NULL,
    reference_year SMALLINT NOT NULL DEFAULT 2018,
    total_area_km2 DOUBLE PRECISION NOT NULL CHECK (total_area_km2 >= 0.0),
    valid_coverage_km2 DOUBLE PRECISION NOT NULL CHECK (valid_coverage_km2 >= 0.0),
    clc_211_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (clc_211_area_km2 >= 0.0),
    clc_212_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (clc_212_area_km2 >= 0.0),
    clc_213_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (clc_213_area_km2 >= 0.0),
    other_ag_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (other_ag_area_km2 >= 0.0),
    forest_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (forest_area_km2 >= 0.0),
    pasture_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (pasture_area_km2 >= 0.0),
    wetland_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (wetland_area_km2 >= 0.0),
    nodata_area_km2 DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (nodata_area_km2 >= 0.0),
    acquisition_status VARCHAR(64) NOT NULL,
    source_revision VARCHAR(128) NOT NULL
);

-- 7. Resumable acquisition package manifest
CREATE TABLE IF NOT EXISTS drought.drought_acquisition_packages (
    package_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES drought.drought_source_registry(source_id) ON DELETE RESTRICT,
    category VARCHAR(64) NOT NULL,
    state VARCHAR(64) NOT NULL,
    provider_request_id VARCHAR(128),
    time_range VARCHAR(128) NOT NULL,
    expected_bytes BIGINT NOT NULL DEFAULT 0 CHECK (expected_bytes >= 0),
    actual_bytes BIGINT NOT NULL DEFAULT 0 CHECK (actual_bytes >= 0),
    retry_failed_bytes BIGINT NOT NULL DEFAULT 0 CHECK (retry_failed_bytes >= 0),
    sha256 VARCHAR(64),
    qc_passed BOOLEAN NOT NULL DEFAULT FALSE,
    qc_note TEXT NOT NULL DEFAULT '',
    updated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_dr_pkg_sha256_fmt CHECK (sha256 IS NULL OR sha256 ~ '^[0-9a-f]{64}$')
);

-- 8. Monthly data completeness & coverage accounting
CREATE TABLE IF NOT EXISTS drought.drought_monthly_coverage (
    coverage_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES drought.drought_source_registry(source_id) ON DELETE RESTRICT,
    variable_id VARCHAR(128) NOT NULL REFERENCES drought.drought_variable_registry(variable_id) ON DELETE RESTRICT,
    entity_type VARCHAR(64) NOT NULL,
    entity_id VARCHAR(128) NOT NULL,
    expected_months INTEGER NOT NULL CHECK (expected_months >= 0),
    acquired_months INTEGER NOT NULL CHECK (acquired_months >= 0),
    valid_months INTEGER NOT NULL CHECK (valid_months >= 0),
    missing_months INTEGER NOT NULL CHECK (missing_months >= 0),
    duplicate_timestamps INTEGER NOT NULL DEFAULT 0 CHECK (duplicate_timestamps >= 0),
    qc_rejected_months INTEGER NOT NULL DEFAULT 0 CHECK (qc_rejected_months >= 0),
    zero_fraction DOUBLE PRECISION CHECK (zero_fraction IS NULL OR (zero_fraction >= 0.0 AND zero_fraction <= 1.0)),
    complete_calendar_years INTEGER NOT NULL DEFAULT 0 CHECK (complete_calendar_years >= 0),
    warmup_months_acquired INTEGER NOT NULL DEFAULT 0 CHECK (warmup_months_acquired >= 0),
    reference_months_acquired INTEGER NOT NULL DEFAULT 0 CHECK (reference_months_acquired >= 0),
    evaluation_months_acquired INTEGER NOT NULL DEFAULT 0 CHECK (evaluation_months_acquired >= 0),
    evaluated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 9. Window-specific SPI/SPEI baseline adequacy readiness
CREATE TABLE IF NOT EXISTS drought.drought_baseline_adequacy (
    adequacy_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES drought.drought_source_registry(source_id) ON DELETE RESTRICT,
    variable_id VARCHAR(128) NOT NULL REFERENCES drought.drought_variable_registry(variable_id) ON DELETE RESTRICT,
    indicator_family VARCHAR(32) NOT NULL,
    window_months SMALLINT NOT NULL CHECK (window_months IN (1, 3, 6, 9, 12, 24)),
    min_calendar_month_samples INTEGER NOT NULL CHECK (min_calendar_month_samples >= 0),
    required_years INTEGER NOT NULL DEFAULT 30 CHECK (required_years >= 1),
    candidate_status VARCHAR(64) NOT NULL,
    baseline_frozen BOOLEAN NOT NULL DEFAULT FALSE,
    note TEXT NOT NULL,
    evaluated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_dr_adequacy_no_false_freeze CHECK (
        NOT baseline_frozen OR candidate_status = 'CANDIDATE_QC_ELIGIBLE'
    )
);

-- 10. Exploratory station-vs-grid comparison metadata
CREATE TABLE IF NOT EXISTS drought.drought_station_grid_comparisons (
    comparison_id VARCHAR(128) PRIMARY KEY,
    station_id VARCHAR(64) NOT NULL,
    grid_cell_id VARCHAR(128) NOT NULL,
    variable_id VARCHAR(128) NOT NULL REFERENCES drought.drought_variable_registry(variable_id) ON DELETE RESTRICT,
    strict_complete_month_pairs INTEGER NOT NULL CHECK (strict_complete_month_pairs >= 0),
    bias DOUBLE PRECISION,
    mae DOUBLE PRECISION,
    rmse DOUBLE PRECISION,
    pearson_r DOUBLE PRECISION CHECK (pearson_r IS NULL OR (pearson_r >= -1.0 AND pearson_r <= 1.0)),
    station_elevation_m DOUBLE PRECISION,
    grid_orography_m DOUBLE PRECISION,
    comparison_status VARCHAR(64) NOT NULL,
    note TEXT NOT NULL,
    evaluated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 11. Source-specific QA records
CREATE TABLE IF NOT EXISTS drought.drought_source_qa_records (
    qa_id VARCHAR(128) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES drought.drought_source_registry(source_id) ON DELETE RESTRICT,
    variable_id VARCHAR(128),
    qa_dimension VARCHAR(64) NOT NULL,
    qa_status VARCHAR(64) NOT NULL,
    findings_summary TEXT NOT NULL,
    recorded_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Read-only application role grants (SELECT only)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_app') THEN
        GRANT SELECT ON
            drought.drought_basin_geometries,
            drought.drought_native_grids,
            drought.drought_native_grid_cells,
            drought.drought_spatial_crosswalk,
            drought.drought_land_cover_classes,
            drought.drought_land_cover_summaries,
            drought.drought_acquisition_packages,
            drought.drought_monthly_coverage,
            drought.drought_baseline_adequacy,
            drought.drought_station_grid_comparisons,
            drought.drought_source_qa_records
        TO afet360_app;
    END IF;
END
$$;
