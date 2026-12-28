-- TSUNAMI-6: Coastal Population, Buildings & Infrastructure Exposure (4 additive tables)
-- Total tsunami tables: 44 + 4 = 48. Zero BYTEA columns. afet360_app SELECT-only.

CREATE TABLE IF NOT EXISTS tsunami.tsunami_exposure_pilot_summaries (
    pilot_id TEXT PRIMARY KEY,
    province_code TEXT NOT NULL,
    name_tr TEXT NOT NULL,
    product_class TEXT NOT NULL,
    worldpop_sha256 TEXT NOT NULL,
    population_research_overlay DOUBLE PRECISION NOT NULL CHECK (population_research_overlay >= 0),
    valid_worldpop_pixels INTEGER NOT NULL CHECK (valid_worldpop_pixels >= 0),
    osm_status TEXT NOT NULL,
    building_count INTEGER,
    building_footprint_area_m2 DOUBLE PRECISION,
    road_segment_count INTEGER,
    road_intersection_length_m DOUBLE PRECISION,
    settlement_count INTEGER,
    public_infrastructure_count INTEGER,
    casualty_prediction_active BOOLEAN NOT NULL DEFAULT FALSE CHECK (casualty_prediction_active = FALSE),
    building_damage_prediction_active BOOLEAN NOT NULL DEFAULT FALSE CHECK (building_damage_prediction_active = FALSE),
    seasonal_tourist_occupancy_limitation_disclosed BOOLEAN NOT NULL DEFAULT TRUE CHECK (seasonal_tourist_occupancy_limitation_disclosed = TRUE),
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_exposure_provincial_buffers (
    buffer_exposure_id TEXT PRIMARY KEY,
    province_code TEXT NOT NULL,
    buffer_km DOUBLE PRECISION NOT NULL CHECK (buffer_km > 0),
    product_class TEXT NOT NULL,
    population_research_overlay DOUBLE PRECISION,
    casualty_prediction_active BOOLEAN NOT NULL DEFAULT FALSE CHECK (casualty_prediction_active = FALSE),
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_exposure_osm_inventory (
    inventory_id TEXT PRIMARY KEY,
    pilot_id TEXT NOT NULL REFERENCES tsunami.tsunami_exposure_pilot_summaries(pilot_id),
    category TEXT NOT NULL,
    element_count INTEGER NOT NULL CHECK (element_count >= 0),
    metric_value DOUBLE PRECISION,
    metric_unit TEXT NOT NULL,
    osm_license TEXT NOT NULL DEFAULT 'ODbL-1.0',
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_exposure_source_licenses (
    source_id TEXT PRIMARY KEY,
    dataset_revision TEXT NOT NULL,
    license TEXT NOT NULL,
    sha256 TEXT,
    usage_boundary_note TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

GRANT SELECT ON
    tsunami.tsunami_exposure_pilot_summaries,
    tsunami.tsunami_exposure_provincial_buffers,
    tsunami.tsunami_exposure_osm_inventory,
    tsunami.tsunami_exposure_source_licenses
TO afet360_app;
