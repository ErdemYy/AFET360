-- AVALANCHE-7: Spatial Exposure & Potential Impact Research Schema (12 additive tables -> 92 total)
-- Strictly read-only for afet360_app; zero binary raster storage; PostGIS spatial indexes enforced.

CREATE TABLE IF NOT EXISTS avalanche.avalanche_exposure_source_revisions (
    source_revision_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL,
    provider TEXT NOT NULL,
    access_url TEXT NOT NULL,
    license TEXT NOT NULL,
    redistribution_permission TEXT NOT NULL,
    retrieval_time_utc TIMESTAMPTZ NOT NULL,
    dataset_timestamp_utc TIMESTAMPTZ,
    bbox_wgs84_json JSONB,
    wire_transfer_bytes BIGINT NOT NULL DEFAULT 0,
    artifact_sha256 TEXT NOT NULL,
    acquisition_status TEXT NOT NULL,
    completeness_note TEXT,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_exposure_buildings (
    exposure_record_id TEXT PRIMARY KEY,
    asset_id TEXT NOT NULL,
    osm_type TEXT NOT NULL,
    osm_id BIGINT NOT NULL,
    source_revision_id TEXT NOT NULL REFERENCES avalanche.avalanche_exposure_source_revisions(source_revision_id),
    pilot_id TEXT NOT NULL,
    province_code TEXT,
    scenario_id TEXT NOT NULL,
    geometry_revision TEXT NOT NULL,
    building_category TEXT NOT NULL,
    geometry_representation TEXT NOT NULL,
    intersection_type TEXT NOT NULL,
    footprint_area_m2 DOUBLE PRECISION,
    intersection_area_m2 DOUBLE PRECISION,
    coverage_status TEXT NOT NULL,
    boundary_censored BOOLEAN NOT NULL DEFAULT FALSE,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    geometry_wgs84 geometry(Geometry, 4326),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_av7_buildings_geom ON avalanche.avalanche_exposure_buildings USING GIST (geometry_wgs84);
CREATE INDEX IF NOT EXISTS idx_av7_buildings_scen ON avalanche.avalanche_exposure_buildings (scenario_id, pilot_id);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_exposure_settlements (
    exposure_record_id TEXT PRIMARY KEY,
    asset_id TEXT NOT NULL,
    osm_type TEXT NOT NULL,
    osm_id BIGINT NOT NULL,
    source_revision_id TEXT NOT NULL REFERENCES avalanche.avalanche_exposure_source_revisions(source_revision_id),
    pilot_id TEXT NOT NULL,
    province_code TEXT,
    scenario_id TEXT NOT NULL,
    geometry_revision TEXT NOT NULL,
    settlement_name TEXT,
    settlement_representation TEXT NOT NULL,
    intersection_type TEXT NOT NULL,
    intersection_area_m2 DOUBLE PRECISION,
    coverage_status TEXT NOT NULL,
    boundary_censored BOOLEAN NOT NULL DEFAULT FALSE,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    geometry_wgs84 geometry(Geometry, 4326),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_av7_settlements_geom ON avalanche.avalanche_exposure_settlements USING GIST (geometry_wgs84);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_exposure_roads (
    exposure_record_id TEXT PRIMARY KEY,
    asset_id TEXT NOT NULL,
    osm_type TEXT NOT NULL,
    osm_id BIGINT NOT NULL,
    source_revision_id TEXT NOT NULL REFERENCES avalanche.avalanche_exposure_source_revisions(source_revision_id),
    pilot_id TEXT NOT NULL,
    province_code TEXT,
    scenario_id TEXT NOT NULL,
    geometry_revision TEXT NOT NULL,
    road_name TEXT,
    transport_category TEXT NOT NULL,
    is_bridge BOOLEAN NOT NULL DEFAULT FALSE,
    is_tunnel_underground BOOLEAN NOT NULL DEFAULT FALSE,
    intersection_type TEXT NOT NULL,
    total_length_m DOUBLE PRECISION,
    intersection_length_m DOUBLE PRECISION,
    coverage_status TEXT NOT NULL,
    boundary_censored BOOLEAN NOT NULL DEFAULT FALSE,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    geometry_wgs84 geometry(Geometry, 4326),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_av7_roads_geom ON avalanche.avalanche_exposure_roads USING GIST (geometry_wgs84);
CREATE INDEX IF NOT EXISTS idx_av7_roads_scen ON avalanche.avalanche_exposure_roads (scenario_id, pilot_id);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_exposure_infrastructure (
    exposure_record_id TEXT PRIMARY KEY,
    asset_id TEXT NOT NULL,
    osm_type TEXT NOT NULL,
    osm_id BIGINT NOT NULL,
    source_revision_id TEXT NOT NULL REFERENCES avalanche.avalanche_exposure_source_revisions(source_revision_id),
    pilot_id TEXT NOT NULL,
    province_code TEXT,
    scenario_id TEXT NOT NULL,
    geometry_revision TEXT NOT NULL,
    infra_category TEXT NOT NULL,
    intersection_type TEXT NOT NULL,
    intersection_area_m2 DOUBLE PRECISION,
    intersection_length_m DOUBLE PRECISION,
    coverage_status TEXT NOT NULL,
    boundary_censored BOOLEAN NOT NULL DEFAULT FALSE,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    geometry_wgs84 geometry(Geometry, 4326),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_av7_infra_geom ON avalanche.avalanche_exposure_infrastructure USING GIST (geometry_wgs84);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_exposure_population_estimates (
    population_estimate_id TEXT PRIMARY KEY,
    pilot_id TEXT NOT NULL,
    scenario_id TEXT NOT NULL,
    starting_zone_group TEXT NOT NULL,
    source_revision_id TEXT NOT NULL REFERENCES avalanche.avalanche_exposure_source_revisions(source_revision_id),
    product_id TEXT NOT NULL,
    reference_year INTEGER NOT NULL,
    population_status TEXT NOT NULL,
    estimated_resident_population DOUBLE PRECISION,
    intersecting_positive_cells INTEGER,
    unit_label TEXT NOT NULL,
    mass_conserving_method TEXT NOT NULL,
    is_real_time_occupancy BOOLEAN NOT NULL DEFAULT FALSE,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_exposure_scenario_comparisons (
    comparison_id TEXT PRIMARY KEY,
    scenario_id TEXT NOT NULL,
    starting_zone_group TEXT NOT NULL,
    scenario_area_km2 DOUBLE PRECISION NOT NULL,
    unique_exposed_buildings INTEGER NOT NULL,
    exposed_building_footprint_area_m2 DOUBLE PRECISION NOT NULL,
    unique_exposed_settlements INTEGER NOT NULL,
    unique_exposed_roads INTEGER NOT NULL,
    exposed_road_surface_length_m DOUBLE PRECISION NOT NULL,
    exposed_road_tunnel_length_m DOUBLE PRECISION NOT NULL,
    unique_exposed_infrastructure INTEGER NOT NULL,
    estimated_resident_population DOUBLE PRECISION,
    population_status TEXT NOT NULL,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_exposure_pilot_summaries (
    pilot_summary_id TEXT PRIMARY KEY,
    pilot_id TEXT NOT NULL,
    assigned_province_code TEXT NOT NULL,
    pilot_aoi_area_km2 DOUBLE PRECISION NOT NULL,
    osm_query_bbox_area_km2 DOUBLE PRECISION NOT NULL,
    inventory_counts_json JSONB NOT NULL,
    scenario_results_json JSONB NOT NULL,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_exposure_provincial_summaries (
    provincial_summary_id TEXT PRIMARY KEY,
    province_code TEXT NOT NULL,
    province_name TEXT NOT NULL,
    assigned_pilot_id TEXT,
    exposure_status TEXT NOT NULL,
    av6r_24deg_all_area_km2 DOUBLE PRECISION,
    exposed_unique_buildings_24deg INTEGER,
    exposed_road_length_m_24deg DOUBLE PRECISION,
    exposed_unique_infrastructure_24deg INTEGER,
    details_json JSONB,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_exposure_historical_overlays (
    overlay_id TEXT PRIMARY KEY,
    canonical_event_id TEXT NOT NULL,
    event_year INTEGER,
    province_code TEXT,
    geometry_type TEXT NOT NULL,
    intersects_present_day_24deg_envelope BOOLEAN NOT NULL,
    temporal_provenance_status TEXT NOT NULL,
    strict_as_of_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    modern_osm_is_historical_stock BOOLEAN NOT NULL DEFAULT FALSE,
    scenario_intersection_equals_impact BOOLEAN NOT NULL DEFAULT FALSE,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_exposure_data_quality (
    quality_id TEXT PRIMARY KEY,
    scope_level TEXT NOT NULL,
    scope_id TEXT NOT NULL,
    av4r_terrain_support_pct DOUBLE PRECISION,
    av6r_runout_support_pct DOUBLE PRECISION,
    av7_inventory_support_pct DOUBLE PRECISION,
    quarantined_invalid_geometry_count INTEGER NOT NULL DEFAULT 0,
    building_parts_excluded_count INTEGER NOT NULL DEFAULT 0,
    relation_member_ways_deduped_count INTEGER NOT NULL DEFAULT 0,
    qa_details_json JSONB,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS avalanche.avalanche_exposure_artifacts (
    artifact_id TEXT PRIMARY KEY,
    artifact_type TEXT NOT NULL,
    artifact_sha256 TEXT NOT NULL,
    scientific_payload_sha256 TEXT NOT NULL,
    artifact_bytes BIGINT NOT NULL,
    parent_av6r_payload_sha256 TEXT NOT NULL,
    analysis_run_id TEXT NOT NULL,
    method_version TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

GRANT SELECT ON
    avalanche.avalanche_exposure_source_revisions,
    avalanche.avalanche_exposure_buildings,
    avalanche.avalanche_exposure_settlements,
    avalanche.avalanche_exposure_roads,
    avalanche.avalanche_exposure_infrastructure,
    avalanche.avalanche_exposure_population_estimates,
    avalanche.avalanche_exposure_scenario_comparisons,
    avalanche.avalanche_exposure_pilot_summaries,
    avalanche.avalanche_exposure_provincial_summaries,
    avalanche.avalanche_exposure_historical_overlays,
    avalanche.avalanche_exposure_data_quality,
    avalanche.avalanche_exposure_artifacts
TO afet360_app;
