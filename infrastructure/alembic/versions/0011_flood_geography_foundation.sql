-- AFET360 Module 03 (Flood) — Phase FL-1 National Geospatial & Hydrological Foundation
-- Isolated PostgreSQL/PostGIS schema `flood` with GiST spatial indexes, constraints, and read-only grants.

CREATE SCHEMA IF NOT EXISTS flood;
GRANT USAGE ON SCHEMA flood TO afet360_app;

CREATE TABLE flood.flood_geographic_ingestion_runs (
    run_id VARCHAR(64) PRIMARY KEY,
    phase VARCHAR(16) NOT NULL DEFAULT 'FL-1',
    status VARCHAR(24) NOT NULL,
    transfer_bytes BIGINT NOT NULL DEFAULT 0 CHECK (transfer_bytes >= 0),
    persistent_bytes BIGINT NOT NULL DEFAULT 0 CHECK (persistent_bytes >= 0),
    peak_temp_bytes BIGINT NOT NULL DEFAULT 0 CHECK (peak_temp_bytes >= 0),
    manifest_sha256 VARCHAR(64),
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ,
    details JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE flood.flood_provinces (
    province_id VARCHAR(32) PRIMARY KEY,
    province_code VARCHAR(8) NOT NULL UNIQUE,
    province_name_tr VARCHAR(128) NOT NULL,
    province_name_en VARCHAR(128),
    source VARCHAR(128) NOT NULL,
    source_feature_id VARCHAR(128) NOT NULL,
    source_version VARCHAR(64) NOT NULL,
    authority_status VARCHAR(48) NOT NULL,
    geom geometry(MultiPolygon, 4326) NOT NULL CHECK (ST_IsValid(geom)),
    bbox_wgs84 DOUBLE PRECISION[] NOT NULL,
    area_km2_geodesic DOUBLE PRECISION NOT NULL CHECK (area_km2_geodesic > 0),
    area_km2_laea DOUBLE PRECISION NOT NULL CHECK (area_km2_laea > 0),
    geometry_quality_status VARCHAR(24) NOT NULL,
    license VARCHAR(128) NOT NULL,
    checksum VARCHAR(64) NOT NULL,
    provenance_id VARCHAR(64) NOT NULL,
    acquired_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_flood_provinces_geom ON flood.flood_provinces USING GIST (geom);

CREATE TABLE flood.flood_basin_registry (
    basin_id VARCHAR(32) PRIMARY KEY,
    official_basin_code VARCHAR(8) NOT NULL UNIQUE,
    basin_name_tr VARCHAR(128) NOT NULL,
    basin_name_en VARCHAR(128) NOT NULL,
    authority_status VARCHAR(48) NOT NULL,
    transboundary_status VARCHAR(48) NOT NULL,
    regulated_basin BOOLEAN NOT NULL DEFAULT FALSE,
    upstream_dependencies JSONB NOT NULL DEFAULT '[]'::jsonb,
    downstream_dependencies JSONB NOT NULL DEFAULT '[]'::jsonb,
    source VARCHAR(160) NOT NULL,
    source_version VARCHAR(64) NOT NULL,
    provenance_id VARCHAR(64) NOT NULL
);

CREATE TABLE flood.flood_basins (
    hybas_id BIGINT PRIMARY KEY,
    pfaf_id BIGINT NOT NULL,
    main_bas BIGINT NOT NULL,
    next_down BIGINT NOT NULL,
    basin_level SMALLINT NOT NULL CHECK (basin_level BETWEEN 1 AND 12),
    official_basin_code VARCHAR(8) REFERENCES flood.flood_basin_registry (official_basin_code),
    authority_status VARCHAR(48) NOT NULL,
    sub_area_km2 DOUBLE PRECISION NOT NULL CHECK (sub_area_km2 >= 0),
    up_area_km2 DOUBLE PRECISION NOT NULL CHECK (up_area_km2 >= 0),
    endo SMALLINT NOT NULL DEFAULT 0,
    coast SMALLINT NOT NULL DEFAULT 0,
    is_transboundary BOOLEAN NOT NULL DEFAULT FALSE,
    geom geometry(MultiPolygon, 4326) NOT NULL CHECK (ST_IsValid(geom)),
    source VARCHAR(128) NOT NULL,
    source_version VARCHAR(64) NOT NULL,
    provenance_id VARCHAR(64) NOT NULL
);
CREATE INDEX idx_flood_basins_geom ON flood.flood_basins USING GIST (geom);
CREATE INDEX idx_flood_basins_level ON flood.flood_basins (basin_level);
CREATE INDEX idx_flood_basins_next_down ON flood.flood_basins (next_down);

CREATE TABLE flood.flood_river_reaches (
    hyriv_id BIGINT PRIMARY KEY,
    next_down BIGINT NOT NULL,
    main_riv BIGINT NOT NULL,
    hybas_id BIGINT,
    strahler_order SMALLINT NOT NULL CHECK (strahler_order >= 1),
    length_km DOUBLE PRECISION NOT NULL CHECK (length_km >= 0),
    up_area_km2 DOUBLE PRECISION NOT NULL CHECK (up_area_km2 >= 0),
    dis_av_cms DOUBLE PRECISION,
    geom geometry(MultiLineString, 4326) NOT NULL CHECK (ST_IsValid(geom)),
    source VARCHAR(128) NOT NULL,
    source_version VARCHAR(64) NOT NULL,
    provenance_id VARCHAR(64) NOT NULL
);
CREATE INDEX idx_flood_river_reaches_geom ON flood.flood_river_reaches USING GIST (geom);
CREATE INDEX idx_flood_river_reaches_strahler ON flood.flood_river_reaches (strahler_order);

CREATE TABLE flood.flood_geographic_crosswalk (
    id BIGSERIAL PRIMARY KEY,
    source_layer VARCHAR(32) NOT NULL,
    source_feature_id VARCHAR(64) NOT NULL,
    target_layer VARCHAR(32) NOT NULL,
    target_feature_id VARCHAR(64) NOT NULL,
    intersection_area_km2 DOUBLE PRECISION NOT NULL CHECK (intersection_area_km2 > 0),
    source_area_fraction DOUBLE PRECISION NOT NULL CHECK (source_area_fraction >= 0 AND source_area_fraction <= 1),
    target_area_fraction DOUBLE PRECISION NOT NULL CHECK (target_area_fraction >= 0 AND target_area_fraction <= 1),
    sliver_flag BOOLEAN NOT NULL DEFAULT FALSE,
    crosswalk_method VARCHAR(64) NOT NULL,
    crosswalk_quality VARCHAR(32) NOT NULL,
    authority_status VARCHAR(48) NOT NULL,
    provenance_id VARCHAR(64) NOT NULL,
    CONSTRAINT uq_flood_crosswalk_pair UNIQUE (source_layer, source_feature_id, target_layer, target_feature_id)
);
CREATE INDEX idx_flood_crosswalk_source ON flood.flood_geographic_crosswalk (source_layer, source_feature_id);
CREATE INDEX idx_flood_crosswalk_target ON flood.flood_geographic_crosswalk (target_layer, target_feature_id);

CREATE TABLE flood.flood_pilot_areas (
    pilot_id VARCHAR(64) PRIMARY KEY,
    name_tr VARCHAR(160) NOT NULL,
    name_en VARCHAR(160) NOT NULL,
    official_basin_codes TEXT[] NOT NULL,
    provinces_tr TEXT[] NOT NULL,
    research_role VARCHAR(64) NOT NULL,
    flood_regime VARCHAR(160) NOT NULL,
    utm_epsg VARCHAR(16) NOT NULL,
    holdout_protected BOOLEAN NOT NULL DEFAULT FALSE,
    bbox_wgs84 DOUBLE PRECISION[] NOT NULL,
    selection_rationale TEXT NOT NULL,
    capability_state VARCHAR(32) NOT NULL DEFAULT 'AVAILABLE'
);

CREATE TABLE flood.flood_terrain_assets (
    asset_id VARCHAR(96) PRIMARY KEY,
    pilot_id VARCHAR(64) NOT NULL REFERENCES flood.flood_pilot_areas (pilot_id),
    asset_role VARCHAR(32) NOT NULL,
    product_name VARCHAR(96) NOT NULL,
    product_version VARCHAR(48) NOT NULL,
    surface_type VARCHAR(16) NOT NULL CHECK (surface_type IN ('DSM', 'DTM', 'DERIVED')),
    horizontal_crs VARCHAR(32) NOT NULL,
    vertical_datum VARCHAR(32) NOT NULL,
    native_resolution_m DOUBLE PRECISION NOT NULL CHECK (native_resolution_m > 0),
    effective_resolution_m DOUBLE PRECISION NOT NULL CHECK (effective_resolution_m > 0),
    nodata_value DOUBLE PRECISION,
    object_ref VARCHAR(256) NOT NULL,
    original_checksum VARCHAR(64) NOT NULL,
    processed_checksum VARCHAR(64) NOT NULL,
    processed_size_bytes BIGINT NOT NULL CHECK (processed_size_bytes >= 0),
    algorithm_version VARCHAR(64) NOT NULL,
    license VARCHAR(128) NOT NULL,
    quality_status VARCHAR(24) NOT NULL,
    diagnostics JSONB NOT NULL DEFAULT '{}'::jsonb,
    provenance_id VARCHAR(64) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_flood_terrain_assets_pilot ON flood.flood_terrain_assets (pilot_id);

GRANT SELECT ON ALL TABLES IN SCHEMA flood TO afet360_app;
