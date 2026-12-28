-- EQ-3 additive immutable active fault geometry and geodesic proximity tables (science schema).

CREATE TABLE science.earthquake_fault_datasets (
    id uuid PRIMARY KEY,
    dataset_code varchar(64) NOT NULL,
    source_code varchar(32) NOT NULL,
    dataset_version varchar(64) NOT NULL,
    pinned_commit_sha varchar(64) NOT NULL,
    doi varchar(128) NOT NULL,
    license_spdx varchar(32) NOT NULL,
    license_verified boolean NOT NULL,
    share_alike_required boolean NOT NULL,
    attribution text NOT NULL,
    raw_file_sha256 varchar(64) NOT NULL,
    raw_file_bytes integer NOT NULL,
    total_global_features integer NOT NULL,
    valid_buffered_segments integer NOT NULL,
    aegean_aoi_segments integer NOT NULL,
    mugla_offshore_segments integer NOT NULL,
    invalid_features_rejected integer NOT NULL,
    duplicate_features_flagged integer NOT NULL,
    aoi_code varchar(64) NOT NULL,
    outer_buffer_policy_version varchar(32) NOT NULL,
    outer_buffer_deg double precision NOT NULL,
    outer_buffer_is_new_aoi boolean NOT NULL,
    coverage_west double precision NOT NULL,
    coverage_south double precision NOT NULL,
    coverage_east double precision NOT NULL,
    coverage_north double precision NOT NULL,
    method_version varchar(48) NOT NULL,
    retrieved_at timestamptz NOT NULL,
    as_of_eligible boolean NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_earthquake_fault_datasets_eq_fault_dataset_integrity CHECK (
        license_verified = true AND raw_file_bytes >= 0
        AND total_global_features >= 0 AND valid_buffered_segments >= 0
        AND invalid_features_rejected >= 0 AND duplicate_features_flagged >= 0
        AND outer_buffer_deg >= 0 AND outer_buffer_is_new_aoi = false
        AND coverage_west < coverage_east AND coverage_south < coverage_north
        AND raw_file_sha256 ~ '^[0-9a-f]{64}$'
        AND as_of_eligible = false AND official_warning = false
        AND official_early_warning = false
    )
);
CREATE INDEX ix_eq_fault_datasets_code
    ON science.earthquake_fault_datasets (dataset_code, retrieved_at);

CREATE TABLE science.earthquake_fault_segments (
    id uuid PRIMARY KEY,
    dataset_id uuid NOT NULL REFERENCES science.earthquake_fault_datasets(id),
    catalog_id varchar(96) NOT NULL,
    catalog_name varchar(64),
    fault_name varchar(200),
    slip_type varchar(64),
    intersects_aegean_aoi boolean NOT NULL,
    intersects_aegean_buffer boolean NOT NULL,
    intersects_mugla_offshore boolean NOT NULL,
    raw_geometry_sha256 varchar(64) NOT NULL,
    raw_geometry geometry(MULTILINESTRING, 4326) NOT NULL,
    derived_clipped_geometry geometry(MULTILINESTRING, 4326),
    geodesic_length_km double precision NOT NULL,
    bbox_west double precision NOT NULL,
    bbox_south double precision NOT NULL,
    bbox_east double precision NOT NULL,
    bbox_north double precision NOT NULL,
    uncertainty jsonb NOT NULL,
    source_reference jsonb NOT NULL,
    was_repaired boolean NOT NULL,
    repair_reason text,
    validation_status varchar(24) NOT NULL,
    is_duplicate_flagged boolean NOT NULL,
    as_of_eligible boolean NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_earthquake_fault_segments_eq_fault_segment_integrity CHECK (
        geodesic_length_km > 0
        AND raw_geometry_sha256 ~ '^[0-9a-f]{64}$'
        AND validation_status IN ('VALID','REPAIRED_VALID')
        AND as_of_eligible = false AND official_warning = false
        AND official_early_warning = false
        AND jsonb_typeof(uncertainty) = 'object'
        AND jsonb_typeof(source_reference) = 'object'
    )
);
CREATE INDEX idx_earthquake_fault_segments_raw_geometry
    ON science.earthquake_fault_segments USING gist (raw_geometry);
CREATE INDEX idx_earthquake_fault_segments_derived_clipped_geometry
    ON science.earthquake_fault_segments USING gist (derived_clipped_geometry);
CREATE INDEX ix_eq_fault_segments_dataset_catalog
    ON science.earthquake_fault_segments (dataset_id, catalog_id);
CREATE INDEX ix_eq_fault_segments_slip_type
    ON science.earthquake_fault_segments (slip_type);

CREATE TABLE science.earthquake_fault_geometry_revisions (
    id uuid PRIMARY KEY,
    segment_id uuid NOT NULL REFERENCES science.earthquake_fault_segments(id),
    geometry_role varchar(32) NOT NULL,
    crs varchar(16) NOT NULL,
    geometry_type varchar(24) NOT NULL,
    vertex_count integer NOT NULL,
    geodesic_length_km double precision NOT NULL,
    was_repaired boolean NOT NULL,
    repair_reason text,
    aoi_code varchar(64),
    outer_buffer_deg double precision,
    geometry_sha256 varchar(64) NOT NULL,
    wkt text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_earthquake_fault_geometry_revisions_eq_fault_geom_rev_integrity CHECK (
        geometry_role IN ('RAW_IMMUTABLE','DERIVED_AOI_CLIPPED')
        AND crs = 'EPSG:4326'
        AND geometry_type IN ('LineString','MultiLineString')
        AND vertex_count >= 2 AND geodesic_length_km >= 0
        AND geometry_sha256 ~ '^[0-9a-f]{64}$'
    )
);
CREATE INDEX ix_eq_fault_geom_rev_segment
    ON science.earthquake_fault_geometry_revisions (segment_id, geometry_role);

CREATE TABLE science.earthquake_fault_proximity_results (
    id uuid PRIMARY KEY,
    event_id varchar(128) NOT NULL,
    dataset_id uuid NOT NULL REFERENCES science.earthquake_fault_datasets(id),
    event_latitude double precision NOT NULL,
    event_longitude double precision NOT NULL,
    event_depth_km double precision,
    nearest_segment_id uuid REFERENCES science.earthquake_fault_segments(id),
    nearest_catalog_id varchar(96),
    nearest_slip_type varchar(64),
    nearest_point_latitude double precision,
    nearest_point_longitude double precision,
    distance_m double precision,
    distance_km double precision,
    distance_metric varchar(48) NOT NULL,
    is_3d_fault_plane_distance boolean NOT NULL,
    distance_to_coverage_boundary_km double precision,
    coverage_status varchar(32) NOT NULL,
    boundary_warning text,
    fault_association_confirmed boolean NOT NULL,
    causal_attribution varchar(32) NOT NULL,
    official_warning boolean NOT NULL,
    official_early_warning boolean NOT NULL,
    as_of_eligible boolean NOT NULL,
    method_version varchar(48) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_earthquake_fault_proximity_results_eq_fault_proximity_integrity CHECK (
        event_latitude BETWEEN -90 AND 90 AND event_longitude BETWEEN -180 AND 180
        AND (distance_m IS NULL OR distance_m >= 0)
        AND (distance_km IS NULL OR distance_km >= 0)
        AND is_3d_fault_plane_distance = false
        AND coverage_status IN ('OK','BOUNDARY_LIMITED','INSUFFICIENT_FAULT_COVERAGE')
        AND fault_association_confirmed = false
        AND causal_attribution = 'NOT_ESTABLISHED'
        AND official_warning = false AND official_early_warning = false
        AND as_of_eligible = false
    )
);
CREATE INDEX ix_eq_fault_proximity_event
    ON science.earthquake_fault_proximity_results (event_id, dataset_id);

-- Immutable append-only guards (8 triggers: 2 per table).
CREATE TRIGGER immutable_earthquake_fault_datasets_row
    BEFORE UPDATE OR DELETE ON science.earthquake_fault_datasets
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_fault_datasets_truncate
    BEFORE TRUNCATE ON science.earthquake_fault_datasets
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_fault_segments_row
    BEFORE UPDATE OR DELETE ON science.earthquake_fault_segments
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_fault_segments_truncate
    BEFORE TRUNCATE ON science.earthquake_fault_segments
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_fault_geometry_revisions_row
    BEFORE UPDATE OR DELETE ON science.earthquake_fault_geometry_revisions
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_fault_geometry_revisions_truncate
    BEFORE TRUNCATE ON science.earthquake_fault_geometry_revisions
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_fault_proximity_results_row
    BEFORE UPDATE OR DELETE ON science.earthquake_fault_proximity_results
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_fault_proximity_results_truncate
    BEFORE TRUNCATE ON science.earthquake_fault_proximity_results
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

-- Least-privilege role grants.
GRANT SELECT ON science.earthquake_fault_datasets,
    science.earthquake_fault_segments,
    science.earthquake_fault_geometry_revisions,
    science.earthquake_fault_proximity_results TO afet360_app;
GRANT SELECT, INSERT ON science.earthquake_fault_datasets,
    science.earthquake_fault_segments,
    science.earthquake_fault_geometry_revisions,
    science.earthquake_fault_proximity_results TO afet360_ops_worker;

-- Seed GEM Global Active Faults Database (CC BY-SA 4.0) into shared science catalog tables.
INSERT INTO science.data_sources (
    id, key, name, provider, documentation_url, retrieval_method, status, verification
) VALUES (
    'e3a1f900-4b2c-5d1e-8f03-6a7b8c9d0e01',
    'gem_gaf_db',
    'GEM Global Active Faults Database (GEM GAF-DB)',
    'gem',
    'https://github.com/GEMScienceTools/gem-global-active-faults',
    'HTTPS GET pinned GitHub GeoJSON (CC-BY-SA-4.0)',
    'AVAILABLE',
    'VERIFIED'
);

INSERT INTO science.source_datasets (
    id, source_id, identifier, version, product_type, license_ref, attribution
) VALUES (
    'e3a1f900-4b2c-5d1e-8f03-6a7b8c9d0e02',
    'e3a1f900-4b2c-5d1e-8f03-6a7b8c9d0e01',
    'gem-gaf-db-harmonized-v1',
    'commit-56816508ad92',
    'ACTIVE_FAULTS_GEOJSON',
    'https://creativecommons.org/licenses/by-sa/4.0/',
    'Styron, R., & Pagani, M. (2020). The GEM Global Active Faults Database. doi:10.1177/8755293020944182 (CC BY-SA 4.0)'
);
