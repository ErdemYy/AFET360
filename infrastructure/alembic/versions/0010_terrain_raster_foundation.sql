CREATE TABLE science.raster_datasets (
    id UUID NOT NULL,
    source_dataset_id UUID NOT NULL,
    source_revision_id UUID NOT NULL,
    provenance_id UUID NOT NULL,
    provider VARCHAR(32) NOT NULL,
    product_id VARCHAR(64) NOT NULL,
    product_version VARCHAR(48) NOT NULL,
    surface_type VARCHAR(16) NOT NULL,
    horizontal_crs VARCHAR(32) NOT NULL,
    vertical_datum VARCHAR(32) NOT NULL,
    vertical_crs VARCHAR(32) NOT NULL,
    nominal_resolution_m DOUBLE PRECISION NOT NULL,
    elevation_unit VARCHAR(16) NOT NULL,
    acquisition_period VARCHAR(32) NOT NULL,
    license_ref VARCHAR(256) NOT NULL,
    attribution TEXT NOT NULL,
    details JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_raster_datasets PRIMARY KEY (id),
    CONSTRAINT uq_raster_dataset_identity UNIQUE (provider, product_id, product_version),
    CONSTRAINT ck_raster_datasets_semantics CHECK (surface_type IN ('DSM','DTM') AND nominal_resolution_m > 0),
    CONSTRAINT fk_raster_datasets_source_dataset_id FOREIGN KEY(source_dataset_id) REFERENCES science.source_datasets (id),
    CONSTRAINT fk_raster_datasets_source_revision_id FOREIGN KEY(source_revision_id) REFERENCES science.source_revisions (id),
    CONSTRAINT fk_raster_dataset_provenance FOREIGN KEY(provenance_id, source_revision_id) REFERENCES science.provenance_records (id, source_revision_id)
);

CREATE TRIGGER immutable_rows BEFORE UPDATE OR DELETE ON science.raster_datasets
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_truncate BEFORE TRUNCATE ON science.raster_datasets
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

GRANT SELECT ON science.raster_datasets TO afet360_app;

CREATE TABLE science.raster_assets (
    id UUID NOT NULL,
    raster_dataset_id UUID NOT NULL,
    region_id UUID NOT NULL,
    source_revision_id UUID NOT NULL,
    provenance_id UUID NOT NULL,
    asset_role VARCHAR(24) NOT NULL,
    object_ref VARCHAR(256) NOT NULL,
    file_sha256 VARCHAR(64) NOT NULL,
    content_sha256 VARCHAR(64) NOT NULL,
    file_size_bytes BIGINT NOT NULL,
    driver VARCHAR(32) NOT NULL,
    is_cog BOOLEAN NOT NULL,
    cog_valid BOOLEAN NOT NULL,
    horizontal_crs VARCHAR(32) NOT NULL,
    vertical_datum VARCHAR(32) NOT NULL,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    band_count INTEGER NOT NULL,
    dtype VARCHAR(16) NOT NULL,
    pixel_size_x DOUBLE PRECISION NOT NULL,
    pixel_size_y DOUBLE PRECISION NOT NULL,
    nodata DOUBLE PRECISION,
    unit VARCHAR(24) NOT NULL,
    bounds_wgs84 JSONB NOT NULL,
    transform JSONB NOT NULL,
    algorithm VARCHAR(64) NOT NULL,
    algorithm_version VARCHAR(32) NOT NULL,
    resampling VARCHAR(32) NOT NULL,
    valid_pixel_count BIGINT NOT NULL,
    total_pixel_count BIGINT NOT NULL,
    valid_pixel_fraction DOUBLE PRECISION NOT NULL,
    quality_status VARCHAR(24) NOT NULL,
    manifest JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_raster_assets PRIMARY KEY (id),
    CONSTRAINT uq_raster_asset_identity UNIQUE (raster_dataset_id, region_id, asset_role, algorithm_version, object_ref),
    CONSTRAINT ck_raster_assets_integrity CHECK (
        asset_role IN ('RAW_TILE','MOSAIC','ELEVATION','SLOPE','ASPECT','HILLSHADE')
        AND quality_status IN ('READY','DEGRADED','INVALID')
        AND file_sha256 ~ '^[0-9a-f]{64}$'
        AND content_sha256 ~ '^[0-9a-f]{64}$'
        AND file_size_bytes > 0 AND width > 0 AND height > 0 AND band_count > 0
        AND pixel_size_x > 0 AND pixel_size_y > 0
        AND valid_pixel_count >= 0 AND total_pixel_count > 0
        AND valid_pixel_count <= total_pixel_count
        AND valid_pixel_fraction >= 0 AND valid_pixel_fraction <= 1
        AND object_ref ~ '^[a-zA-Z0-9][a-zA-Z0-9._/-]*$'
        AND position('..' in object_ref) = 0
    ),
    CONSTRAINT fk_raster_assets_raster_dataset_id FOREIGN KEY(raster_dataset_id) REFERENCES science.raster_datasets (id),
    CONSTRAINT fk_raster_assets_region_id FOREIGN KEY(region_id) REFERENCES science.spatial_regions (id),
    CONSTRAINT fk_raster_assets_source_revision_id FOREIGN KEY(source_revision_id) REFERENCES science.source_revisions (id),
    CONSTRAINT fk_raster_asset_provenance FOREIGN KEY(provenance_id, source_revision_id) REFERENCES science.provenance_records (id, source_revision_id)
);

CREATE INDEX ix_raster_assets_dataset_role ON science.raster_assets (raster_dataset_id, asset_role);

CREATE TRIGGER immutable_rows BEFORE UPDATE OR DELETE ON science.raster_assets
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_truncate BEFORE TRUNCATE ON science.raster_assets
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

GRANT SELECT ON science.raster_assets TO afet360_app;

CREATE TABLE science.grid_terrain_summaries (
    grid_id UUID NOT NULL,
    cell_id UUID NOT NULL,
    raster_dataset_id UUID NOT NULL,
    algorithm_version VARCHAR(32) NOT NULL,
    elevation_asset_id UUID NOT NULL,
    slope_asset_id UUID NOT NULL,
    aspect_asset_id UUID NOT NULL,
    source_revision_id UUID NOT NULL,
    provenance_id UUID NOT NULL,
    expected_pixel_count INTEGER NOT NULL,
    valid_elevation_pixels INTEGER NOT NULL,
    nodata_elevation_pixels INTEGER NOT NULL,
    valid_elevation_fraction DOUBLE PRECISION NOT NULL,
    valid_slope_pixels INTEGER NOT NULL,
    valid_slope_fraction DOUBLE PRECISION NOT NULL,
    valid_aspect_pixels INTEGER NOT NULL,
    flat_pixel_count INTEGER NOT NULL,
    undefined_aspect_pixels INTEGER NOT NULL,
    valid_aspect_fraction DOUBLE PRECISION NOT NULL,
    elev_min_m DOUBLE PRECISION,
    elev_max_m DOUBLE PRECISION,
    elev_mean_m DOUBLE PRECISION,
    elev_median_m DOUBLE PRECISION,
    elev_std_m DOUBLE PRECISION,
    elev_range_m DOUBLE PRECISION,
    elev_p10_m DOUBLE PRECISION,
    elev_p90_m DOUBLE PRECISION,
    slope_min_deg DOUBLE PRECISION,
    slope_max_deg DOUBLE PRECISION,
    slope_mean_deg DOUBLE PRECISION,
    slope_median_deg DOUBLE PRECISION,
    slope_std_deg DOUBLE PRECISION,
    slope_p90_deg DOUBLE PRECISION,
    flat_pixel_fraction DOUBLE PRECISION,
    aspect_circular_mean_deg DOUBLE PRECISION,
    aspect_mean_resultant_length DOUBLE PRECISION,
    aspect_mean_sin DOUBLE PRECISION,
    aspect_mean_cos DOUBLE PRECISION,
    aspect_dominant_sector VARCHAR(8),
    quality_status VARCHAR(24) NOT NULL,
    inclusion_policy VARCHAR(32) NOT NULL,
    details JSONB NOT NULL,
    computed_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_grid_terrain_summaries PRIMARY KEY (grid_id, cell_id, raster_dataset_id, algorithm_version),
    CONSTRAINT ck_grid_terrain_summaries_stats CHECK (
        quality_status IN ('AVAILABLE','PARTIAL','NO_VALID_PIXELS')
        AND expected_pixel_count >= 0
        AND valid_elevation_pixels >= 0 AND nodata_elevation_pixels >= 0
        AND valid_elevation_fraction >= 0 AND valid_elevation_fraction <= 1
        AND valid_slope_pixels >= 0
        AND valid_slope_fraction >= 0 AND valid_slope_fraction <= 1
        AND valid_aspect_pixels >= 0 AND flat_pixel_count >= 0
        AND undefined_aspect_pixels >= 0
        AND valid_aspect_fraction >= 0 AND valid_aspect_fraction <= 1
        AND (elev_std_m IS NULL OR elev_std_m >= 0)
        AND (elev_range_m IS NULL OR elev_range_m >= 0)
        AND (slope_min_deg IS NULL OR (slope_min_deg >= 0 AND slope_min_deg <= 90))
        AND (slope_max_deg IS NULL OR (slope_max_deg >= 0 AND slope_max_deg <= 90))
        AND (slope_mean_deg IS NULL OR (slope_mean_deg >= 0 AND slope_mean_deg <= 90))
        AND (slope_median_deg IS NULL OR (slope_median_deg >= 0 AND slope_median_deg <= 90))
        AND (slope_std_deg IS NULL OR slope_std_deg >= 0)
        AND (slope_p90_deg IS NULL OR (slope_p90_deg >= 0 AND slope_p90_deg <= 90))
        AND (flat_pixel_fraction IS NULL OR (flat_pixel_fraction >= 0 AND flat_pixel_fraction <= 1))
        AND (aspect_circular_mean_deg IS NULL OR (aspect_circular_mean_deg >= 0 AND aspect_circular_mean_deg < 360))
        AND (aspect_mean_resultant_length IS NULL OR (aspect_mean_resultant_length >= 0 AND aspect_mean_resultant_length <= 1))
        AND (aspect_mean_sin IS NULL OR (aspect_mean_sin >= -1 AND aspect_mean_sin <= 1))
        AND (aspect_mean_cos IS NULL OR (aspect_mean_cos >= -1 AND aspect_mean_cos <= 1))
        AND (aspect_dominant_sector IS NULL OR aspect_dominant_sector IN ('N','NE','E','SE','S','SW','W','NW'))
    ),
    CONSTRAINT fk_grid_terrain_summaries_grid_id FOREIGN KEY(grid_id) REFERENCES science.grid_manifests (grid_id),
    CONSTRAINT fk_grid_terrain_summaries_cell_id FOREIGN KEY(cell_id) REFERENCES science.grid_cell_metrics (cell_id),
    CONSTRAINT fk_grid_terrain_summaries_raster_dataset_id FOREIGN KEY(raster_dataset_id) REFERENCES science.raster_datasets (id),
    CONSTRAINT fk_grid_terrain_summaries_elevation_asset_id FOREIGN KEY(elevation_asset_id) REFERENCES science.raster_assets (id),
    CONSTRAINT fk_grid_terrain_summaries_slope_asset_id FOREIGN KEY(slope_asset_id) REFERENCES science.raster_assets (id),
    CONSTRAINT fk_grid_terrain_summaries_aspect_asset_id FOREIGN KEY(aspect_asset_id) REFERENCES science.raster_assets (id),
    CONSTRAINT fk_terrain_summary_grid_cell FOREIGN KEY(grid_id, cell_id) REFERENCES science.spatial_cells (grid_id, id),
    CONSTRAINT fk_terrain_summary_provenance FOREIGN KEY(provenance_id, source_revision_id) REFERENCES science.provenance_records (id, source_revision_id)
);

CREATE INDEX ix_grid_terrain_summaries_grid_quality ON science.grid_terrain_summaries (grid_id, quality_status);

CREATE INDEX ix_grid_terrain_summaries_cell ON science.grid_terrain_summaries (cell_id);

CREATE TRIGGER immutable_rows BEFORE UPDATE OR DELETE ON science.grid_terrain_summaries
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_truncate BEFORE TRUNCATE ON science.grid_terrain_summaries
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

GRANT SELECT ON science.grid_terrain_summaries TO afet360_app;
