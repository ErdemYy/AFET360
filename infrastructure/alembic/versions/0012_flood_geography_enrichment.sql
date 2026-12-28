-- AFET360 Module 03 (Flood) — Phase FL-1 PostGIS Enrichment, Spatial Scope & Coverage Metrics
-- Additive migration preserving all fl_0001_flood_geography tables and constraints.

ALTER TABLE flood.flood_provinces
    ADD COLUMN IF NOT EXISTS name_verification_status VARCHAR(96) NOT NULL DEFAULT 'UNVERIFIED',
    ADD COLUMN IF NOT EXISTS repair_notes JSONB NOT NULL DEFAULT '[]'::jsonb;

ALTER TABLE flood.flood_basin_registry
    ADD COLUMN IF NOT EXISTS geometry_status VARCHAR(24) NOT NULL DEFAULT 'NOT_AVAILABLE'
        CHECK (geometry_status IN ('NOT_AVAILABLE', 'OFFICIAL_GEOMETRY_AVAILABLE'));

ALTER TABLE flood.flood_basins
    ADD COLUMN IF NOT EXISTS coverage_scope VARCHAR(48) NOT NULL DEFAULT 'TRANSBOUNDARY_BBOX_CONTEXT',
    ADD COLUMN IF NOT EXISTS intersects_turkey BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS within_turkey BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS geometry_quality_status VARCHAR(24) NOT NULL DEFAULT 'VALID',
    ADD COLUMN IF NOT EXISTS repair_notes JSONB NOT NULL DEFAULT '[]'::jsonb,
    ADD COLUMN IF NOT EXISTS license VARCHAR(128) NOT NULL DEFAULT 'HydroSHEDS Academic/Research Licence',
    ADD COLUMN IF NOT EXISTS bbox_wgs84 DOUBLE PRECISION[] NOT NULL DEFAULT ARRAY[0,0,0,0]::DOUBLE PRECISION[];

ALTER TABLE flood.flood_river_reaches
    ADD COLUMN IF NOT EXISTS coverage_scope VARCHAR(48) NOT NULL DEFAULT 'TURKEY_POLITICAL_BBOX_CONTEXT',
    ADD COLUMN IF NOT EXISTS intersects_turkey BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS within_turkey BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS geometry_quality_status VARCHAR(24) NOT NULL DEFAULT 'VALID',
    ADD COLUMN IF NOT EXISTS license VARCHAR(128) NOT NULL DEFAULT 'HydroSHEDS Academic/Research Licence',
    ADD COLUMN IF NOT EXISTS bbox_wgs84 DOUBLE PRECISION[] NOT NULL DEFAULT ARRAY[0,0,0,0]::DOUBLE PRECISION[];

ALTER TABLE flood.flood_terrain_assets
    ADD COLUMN IF NOT EXISTS bbox_wgs84 DOUBLE PRECISION[] NOT NULL DEFAULT ARRAY[0,0,0,0]::DOUBLE PRECISION[],
    ADD COLUMN IF NOT EXISTS scientific_disclaimer TEXT NOT NULL DEFAULT 'Copernicus DEM GLO-30 is a DSM (not bare-earth DTM); HAND and TWI are terrain indicators, not validated flood depth or probability.';

CREATE TABLE IF NOT EXISTS flood.flood_national_boundary (
    boundary_id VARCHAR(64) PRIMARY KEY,
    derivation_method VARCHAR(64) NOT NULL,
    authority_status VARCHAR(48) NOT NULL,
    source VARCHAR(128) NOT NULL,
    source_version VARCHAR(64) NOT NULL,
    license VARCHAR(128) NOT NULL,
    province_count SMALLINT NOT NULL CHECK (province_count = 81),
    area_km2_geodesic DOUBLE PRECISION NOT NULL CHECK (area_km2_geodesic > 0),
    bbox_wgs84 DOUBLE PRECISION[] NOT NULL,
    geom geometry(MultiPolygon, 4326) NOT NULL CHECK (ST_IsValid(geom)),
    checksum VARCHAR(64) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_flood_national_boundary_geom
    ON flood.flood_national_boundary USING GIST (geom);

CREATE TABLE IF NOT EXISTS flood.flood_coverage_metrics (
    dataset_key VARCHAR(64) PRIMARY KEY,
    source_name VARCHAR(160) NOT NULL,
    dataset_version VARCHAR(64) NOT NULL,
    coverage_scope_label VARCHAR(96) NOT NULL,
    total_features_in_source BIGINT NOT NULL CHECK (total_features_in_source >= 0),
    bbox_context_count BIGINT NOT NULL CHECK (bbox_context_count >= 0),
    intersects_turkey_count BIGINT NOT NULL CHECK (intersects_turkey_count >= 0),
    within_turkey_count BIGINT NOT NULL CHECK (within_turkey_count >= 0),
    clipped_to_turkey_count BIGINT NOT NULL CHECK (clipped_to_turkey_count >= 0),
    major_river_features BIGINT,
    unresolved_features BIGINT NOT NULL DEFAULT 0 CHECK (unresolved_features >= 0),
    boundary_reference_id VARCHAR(64) REFERENCES flood.flood_national_boundary (boundary_id),
    computed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    details JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_flood_basins_level_intersects
    ON flood.flood_basins (basin_level, intersects_turkey);
CREATE INDEX IF NOT EXISTS idx_flood_river_reaches_strahler_intersects
    ON flood.flood_river_reaches (strahler_order, intersects_turkey);

GRANT SELECT ON ALL TABLES IN SCHEMA flood TO afet360_app;
