ALTER TABLE science.spatial_cells ADD CONSTRAINT uq_cell_grid_id UNIQUE (grid_id, id);

CREATE TABLE science.reference_boundaries (
    revision_id UUID NOT NULL,
    geometry geometry(MULTIPOLYGON,4326) NOT NULL,
    details JSONB NOT NULL,
    CONSTRAINT pk_reference_boundaries PRIMARY KEY (revision_id),
    CONSTRAINT ck_reference_boundaries_geometry CHECK (NOT ST_IsEmpty(geometry) AND ST_IsValid(geometry) AND ST_NPoints(geometry) <= 20000 AND ST_XMin(geometry) >= -180 AND ST_XMax(geometry) <= 180 AND ST_YMin(geometry) >= -90 AND ST_YMax(geometry) <= 90),
    CONSTRAINT fk_reference_boundaries_revision_id FOREIGN KEY(revision_id) REFERENCES science.source_revisions (id)
);

CREATE TRIGGER immutable_rows BEFORE UPDATE OR DELETE ON science.reference_boundaries
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_truncate BEFORE TRUNCATE ON science.reference_boundaries
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

GRANT SELECT ON science.reference_boundaries TO afet360_app;

CREATE TABLE science.aoi_manifests (
    region_id UUID NOT NULL,
    boundary_revision_id UUID NOT NULL,
    provenance_id UUID NOT NULL,
    details JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_aoi_manifests PRIMARY KEY (region_id),
    CONSTRAINT fk_aoi_provenance FOREIGN KEY(provenance_id, boundary_revision_id) REFERENCES science.provenance_records (id, source_revision_id),
    CONSTRAINT fk_aoi_manifests_region_id FOREIGN KEY(region_id) REFERENCES science.spatial_regions (id),
    CONSTRAINT fk_aoi_manifests_boundary_revision_id FOREIGN KEY(boundary_revision_id) REFERENCES science.reference_boundaries (revision_id)
);

CREATE TRIGGER immutable_rows BEFORE UPDATE OR DELETE ON science.aoi_manifests
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_truncate BEFORE TRUNCATE ON science.aoi_manifests
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

GRANT SELECT ON science.aoi_manifests TO afet360_app;

CREATE TABLE science.grid_manifests (
    grid_id UUID NOT NULL,
    parent_grid_id UUID,
    details JSONB NOT NULL,
    checksum VARCHAR(64) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_grid_manifests PRIMARY KEY (grid_id),
    CONSTRAINT ck_grid_manifests_checksum CHECK (checksum ~ '^[0-9a-f]{64}$'),
    CONSTRAINT fk_grid_manifests_grid_id FOREIGN KEY(grid_id) REFERENCES science.grid_definitions (id),
    CONSTRAINT fk_grid_manifests_parent_grid_id FOREIGN KEY(parent_grid_id) REFERENCES science.grid_manifests (grid_id)
);

CREATE TRIGGER immutable_rows BEFORE UPDATE OR DELETE ON science.grid_manifests
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_truncate BEFORE TRUNCATE ON science.grid_manifests
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

GRANT SELECT ON science.grid_manifests TO afet360_app;

CREATE TABLE science.grid_cell_metrics (
    cell_id UUID NOT NULL,
    parent_cell_id UUID,
    clipped geometry(MULTIPOLYGON,32635) NOT NULL,
    clipped_area_m2 DOUBLE PRECISION NOT NULL,
    fraction DOUBLE PRECISION NOT NULL,
    CONSTRAINT pk_grid_cell_metrics PRIMARY KEY (cell_id),
    CONSTRAINT ck_grid_cell_metrics_metrics CHECK (NOT ST_IsEmpty(clipped) AND ST_IsValid(clipped) AND clipped_area_m2 > 0 AND fraction > 0 AND fraction <= 1),
    CONSTRAINT fk_grid_cell_metrics_cell_id FOREIGN KEY(cell_id) REFERENCES science.spatial_cells (id),
    CONSTRAINT fk_grid_cell_metrics_parent_cell_id FOREIGN KEY(parent_cell_id) REFERENCES science.grid_cell_metrics (cell_id)
);

CREATE TRIGGER immutable_rows BEFORE UPDATE OR DELETE ON science.grid_cell_metrics
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_truncate BEFORE TRUNCATE ON science.grid_cell_metrics
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

GRANT SELECT ON science.grid_cell_metrics TO afet360_app;

CREATE TABLE science.spatial_associations (
    grid_id UUID NOT NULL,
    record_type VARCHAR(20) NOT NULL,
    record_id UUID NOT NULL,
    algorithm_version INTEGER NOT NULL,
    source_revision_id UUID NOT NULL,
    provenance_id UUID NOT NULL,
    cell_id UUID,
    provider VARCHAR(16) NOT NULL,
    mode VARCHAR(10) NOT NULL,
    status VARCHAR(18) NOT NULL,
    coordinate_evidence VARCHAR(18) NOT NULL,
    location geometry(POINT,4326) NOT NULL,
    requested_location geometry(POINT,4326),
    distance_m DOUBLE PRECISION,
    valid_from TIMESTAMP WITH TIME ZONE NOT NULL,
    valid_to TIMESTAMP WITH TIME ZONE NOT NULL,
    details JSONB NOT NULL,
    computed_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_spatial_associations PRIMARY KEY (grid_id, record_type, record_id, algorithm_version),
    CONSTRAINT fk_association_provenance FOREIGN KEY(provenance_id, source_revision_id) REFERENCES science.provenance_records (id, source_revision_id),
    CONSTRAINT ck_spatial_associations_state CHECK (((status='ASSIGNED') = (cell_id IS NOT NULL)) AND status IN ('ASSIGNED','OUTSIDE_AOI','BOUNDARY_TIE') AND mode IN ('LIVE','HISTORICAL') AND algorithm_version > 0 AND valid_to >= valid_from),
    CONSTRAINT ck_spatial_associations_source_semantics CHECK ((record_type IN ('WEATHER','WEATHER_ARCHIVE') AND provider='open_meteo' AND coordinate_evidence='PROVIDER_RETURNED' AND requested_location IS NOT NULL AND distance_m IS NOT NULL AND distance_m >= 0 AND distance_m < 'Infinity'::float8) OR (requested_location IS NULL AND distance_m IS NULL AND coordinate_evidence='ORIGINAL_POINT' AND ((record_type='FIRMS' AND provider='nasa_firms') OR (record_type='EARTHQUAKE' AND provider='usgs')))),
    CONSTRAINT ck_spatial_associations_location CHECK (NOT ST_IsEmpty(location) AND ST_IsValid(location) AND ST_NPoints(location) <= 20000 AND ST_XMin(location) >= -180 AND ST_XMax(location) <= 180 AND ST_YMin(location) >= -90 AND ST_YMax(location) <= 90),
    CONSTRAINT ck_spatial_associations_requested_location CHECK (requested_location IS NULL OR (NOT ST_IsEmpty(requested_location) AND ST_IsValid(requested_location) AND ST_NPoints(requested_location) <= 20000 AND ST_XMin(requested_location) >= -180 AND ST_XMax(requested_location) <= 180 AND ST_YMin(requested_location) >= -90 AND ST_YMax(requested_location) <= 90)),
    CONSTRAINT fk_association_grid_cell FOREIGN KEY(grid_id, cell_id) REFERENCES science.spatial_cells (grid_id, id),
    CONSTRAINT fk_spatial_associations_grid_id FOREIGN KEY(grid_id) REFERENCES science.grid_manifests (grid_id),
    CONSTRAINT fk_spatial_associations_cell_id FOREIGN KEY(cell_id) REFERENCES science.grid_cell_metrics (cell_id)
);

CREATE INDEX ix_spatial_association_cell ON science.spatial_associations (cell_id, record_type);

CREATE INDEX ix_spatial_association_location ON science.spatial_associations USING gist (location);

CREATE INDEX ix_spatial_association_query ON science.spatial_associations (grid_id, provider, mode, valid_from);

CREATE TRIGGER immutable_rows BEFORE UPDATE OR DELETE ON science.spatial_associations
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_truncate BEFORE TRUNCATE ON science.spatial_associations
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

GRANT SELECT ON science.spatial_associations TO afet360_app;

CREATE FUNCTION science.restrict_managed_cell_insert() RETURNS trigger
    LANGUAGE plpgsql SET search_path = pg_catalog
AS $$
BEGIN
    IF current_user IN ('afet360_app', 'afet360_ops_worker')
        AND EXISTS (SELECT 1 FROM science.grid_manifests WHERE grid_id=NEW.grid_id) THEN
        RAISE EXCEPTION 'Managed grid cells require controlled generation' USING ERRCODE='42501';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER managed_grid_cells BEFORE INSERT ON science.spatial_cells
    FOR EACH ROW EXECUTE FUNCTION science.restrict_managed_cell_insert();
