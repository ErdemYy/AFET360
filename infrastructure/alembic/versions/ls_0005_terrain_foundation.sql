-- LS-3 Terrain Conditioning Factors, Slope Units, Enrichment, and Quality Tables
-- Additive revision on top of ls_0004_inventory_hardening.
-- Large rasters are NEVER embedded as PostgreSQL bytea; metadata + SHA-256 lineage only.

CREATE TABLE landslide.landslide_terrain_processing_runs (
    run_id VARCHAR(96) NOT NULL,
    pilot_id VARCHAR(64) NOT NULL,
    source_dataset_id VARCHAR(96) NOT NULL,
    source_revision_id UUID NOT NULL,
    data_origin VARCHAR(24) NOT NULL DEFAULT 'DERIVED',
    processing_crs VARCHAR(32) NOT NULL,
    target_resolution_m DOUBLE PRECISION NOT NULL,
    algorithm_version VARCHAR(64) NOT NULL,
    status VARCHAR(32) NOT NULL,
    wall_seconds DOUBLE PRECISION,
    peak_ram_mib DOUBLE PRECISION,
    processed_disk_mib DOUBLE PRECISION,
    parameters_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_terrain_runs PRIMARY KEY (run_id),
    CONSTRAINT fk_ls_trun_revision_dataset FOREIGN KEY (source_revision_id, source_dataset_id)
        REFERENCES landslide.landslide_source_revisions (revision_id, dataset_id),
    CONSTRAINT ck_ls_trun_integrity CHECK (
        data_origin IN ('OBSERVED', 'DERIVED', 'SYNTHETIC')
        AND target_resolution_m > 0
        AND status IN ('COMPLETED', 'PARTIAL', 'FAILED')
    )
);

GRANT SELECT ON landslide.landslide_terrain_processing_runs TO afet360_app;

CREATE TABLE landslide.landslide_terrain_assets (
    asset_id VARCHAR(128) NOT NULL,
    run_id VARCHAR(96) NOT NULL,
    source_dataset_id VARCHAR(96) NOT NULL,
    source_revision_id UUID NOT NULL,
    data_origin VARCHAR(24) NOT NULL DEFAULT 'DERIVED',
    asset_role VARCHAR(32) NOT NULL,
    factor_id VARCHAR(64) NOT NULL,
    file_format VARCHAR(24) NOT NULL,
    logical_artifact_name VARCHAR(256) NOT NULL,
    sha256_digest VARCHAR(64) NOT NULL,
    parent_hashes_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    algorithm_version VARCHAR(64) NOT NULL,
    source_crs VARCHAR(32) NOT NULL,
    processing_crs VARCHAR(32) NOT NULL,
    resolution_m DOUBLE PRECISION NOT NULL,
    extent_wgs84_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    nodata_value DOUBLE PRECISION,
    unit VARCHAR(32) NOT NULL,
    scientific_classification VARCHAR(48) NOT NULL,
    license_text VARCHAR(256) NOT NULL,
    attribution TEXT NOT NULL,
    byte_size BIGINT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_terrain_assets PRIMARY KEY (asset_id),
    CONSTRAINT fk_ls_tasset_run FOREIGN KEY (run_id)
        REFERENCES landslide.landslide_terrain_processing_runs (run_id),
    CONSTRAINT fk_ls_tasset_revision_dataset FOREIGN KEY (source_revision_id, source_dataset_id)
        REFERENCES landslide.landslide_source_revisions (revision_id, dataset_id),
    CONSTRAINT ck_ls_tasset_integrity CHECK (
        data_origin IN ('OBSERVED', 'DERIVED', 'SYNTHETIC')
        AND asset_role IN ('RAW_SOURCE', 'DERIVED_COG', 'SLOPE_UNIT_VECTOR', 'ENRICHMENT_TABLE', 'MANIFEST_JSON')
        AND file_format IN ('GeoTIFF', 'COG', 'GeoParquet', 'GeoJSON', 'ManifestJSON')
        AND sha256_digest ~ '^[0-9a-f]{64}$'
        AND resolution_m > 0
        AND byte_size >= 0
        AND logical_artifact_name NOT LIKE '/%'
        AND logical_artifact_name NOT LIKE '%:\%'
    )
);

GRANT SELECT ON landslide.landslide_terrain_assets TO afet360_app;

CREATE TABLE landslide.landslide_slope_units (
    unit_id VARCHAR(96) NOT NULL,
    run_id VARCHAR(96) NOT NULL,
    pilot_id VARCHAR(64) NOT NULL,
    data_origin VARCHAR(24) NOT NULL DEFAULT 'DERIVED',
    delineation_method VARCHAR(64) NOT NULL,
    area_km2 DOUBLE PRECISION NOT NULL,
    pixel_count INTEGER NOT NULL,
    elevation_min_m DOUBLE PRECISION,
    elevation_mean_m DOUBLE PRECISION,
    elevation_max_m DOUBLE PRECISION,
    relief_m DOUBLE PRECISION,
    slope_mean_deg DOUBLE PRECISION,
    slope_std_deg DOUBLE PRECISION,
    slope_max_deg DOUBLE PRECISION,
    aspect_circular_mean_deg DOUBLE PRECISION,
    aspect_circular_variance DOUBLE PRECISION,
    provenance_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    geom geometry(MultiPolygon, 4326) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_slope_units PRIMARY KEY (unit_id),
    CONSTRAINT fk_ls_su_run FOREIGN KEY (run_id)
        REFERENCES landslide.landslide_terrain_processing_runs (run_id),
    CONSTRAINT ck_ls_su_integrity CHECK (
        data_origin IN ('OBSERVED', 'DERIVED', 'SYNTHETIC')
        AND area_km2 > 0
        AND pixel_count > 0
        AND NOT ST_IsEmpty(geom)
        AND ST_IsValid(geom)
        AND (aspect_circular_variance IS NULL OR (aspect_circular_variance >= 0 AND aspect_circular_variance <= 1))
    )
);

CREATE INDEX idx_landslide_slope_units_geom
    ON landslide.landslide_slope_units USING GIST (geom);

GRANT SELECT ON landslide.landslide_slope_units TO afet360_app;

CREATE TABLE landslide.landslide_inventory_terrain_features (
    feature_id VARCHAR(128) NOT NULL,
    record_id VARCHAR(96) NOT NULL,
    run_id VARCHAR(96) NOT NULL,
    data_origin VARCHAR(24) NOT NULL DEFAULT 'DERIVED',
    coverage_status VARCHAR(32) NOT NULL,
    terrain_coverage_fraction DOUBLE PRECISION NOT NULL,
    valid_pixel_count INTEGER NOT NULL,
    insufficient_pixel_support BOOLEAN NOT NULL DEFAULT FALSE,
    elevation_mean_m DOUBLE PRECISION,
    slope_mean_deg DOUBLE PRECISION,
    aspect_circular_mean_deg DOUBLE PRECISION,
    aspect_circular_variance DOUBLE PRECISION,
    plan_curvature_mean DOUBLE PRECISION,
    profile_curvature_mean DOUBLE PRECISION,
    tri_mean_m DOUBLE PRECISION,
    tpi_mean_m DOUBLE PRECISION,
    relative_relief_mean_m DOUBLE PRECISION,
    twi_mean DOUBLE PRECISION,
    spi_mean DOUBLE PRECISION,
    drainage_distance_mean_m DOUBLE PRECISION,
    soilgrids_sampling_method VARCHAR(64),
    soilgrids_native_resolution_m INTEGER,
    soilgrids_features_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_inv_terrain_features PRIMARY KEY (feature_id),
    CONSTRAINT uq_ls_inv_tfeat_record_run UNIQUE (record_id, run_id),
    CONSTRAINT fk_ls_tfeat_record FOREIGN KEY (record_id)
        REFERENCES landslide.landslide_inventory_records (record_id),
    CONSTRAINT fk_ls_tfeat_run FOREIGN KEY (run_id)
        REFERENCES landslide.landslide_terrain_processing_runs (run_id),
    CONSTRAINT ck_ls_tfeat_integrity CHECK (
        data_origin IN ('OBSERVED', 'DERIVED', 'SYNTHETIC')
        AND coverage_status IN ('IN_PILOT_COVERAGE', 'OUT_OF_PILOT_COVERAGE', 'INSUFFICIENT_PIXEL_SUPPORT')
        AND terrain_coverage_fraction >= 0 AND terrain_coverage_fraction <= 1
        AND valid_pixel_count >= 0
        AND (soilgrids_native_resolution_m IS NULL OR soilgrids_native_resolution_m = 250)
    )
);

GRANT SELECT ON landslide.landslide_inventory_terrain_features TO afet360_app;

CREATE TABLE landslide.landslide_terrain_quality (
    quality_id VARCHAR(96) NOT NULL,
    run_id VARCHAR(96) NOT NULL,
    source_dataset_id VARCHAR(96) NOT NULL,
    source_revision_id UUID NOT NULL,
    check_name VARCHAR(64) NOT NULL,
    status VARCHAR(24) NOT NULL,
    details_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    assessed_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_terrain_quality PRIMARY KEY (quality_id),
    CONSTRAINT fk_ls_tqual_run FOREIGN KEY (run_id)
        REFERENCES landslide.landslide_terrain_processing_runs (run_id),
    CONSTRAINT fk_ls_tqual_revision_dataset FOREIGN KEY (source_revision_id, source_dataset_id)
        REFERENCES landslide.landslide_source_revisions (revision_id, dataset_id),
    CONSTRAINT ck_ls_tqual_status CHECK (
        status IN ('PASS', 'CONFLICTS_FOUND', 'FAIL', 'NOT_ASSESSED', 'NOT_VALIDATED')
    )
);

GRANT SELECT ON landslide.landslide_terrain_quality TO afet360_app;
