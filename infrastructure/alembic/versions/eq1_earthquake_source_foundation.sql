-- EQ-1 additive earthquake source foundation tables (science schema).
-- Preserves existing Phase 2D operational.earthquake_revisions and 1 USGS pilot record.

CREATE TABLE science.earthquake_research_aois (
    id uuid PRIMARY KEY,
    key varchar(64) NOT NULL,
    version varchar(24) NOT NULL,
    name varchar(120) NOT NULL,
    parent_aoi_key varchar(64),
    crs varchar(16) NOT NULL,
    distance_method varchar(32) NOT NULL,
    west double precision NOT NULL,
    south double precision NOT NULL,
    east double precision NOT NULL,
    north double precision NOT NULL,
    geometry geometry(POLYGON, 4326) NOT NULL,
    valid_from timestamptz NOT NULL,
    valid_to timestamptz,
    research_purpose text NOT NULL,
    disclaimer text NOT NULL,
    provenance_ref varchar(128) NOT NULL,
    details jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_eq_research_aoi_key_version UNIQUE (key, version),
    CONSTRAINT ck_earthquake_research_aois_eq_aoi_bounds CHECK (
        crs = 'EPSG:4326' AND distance_method = 'WGS84_GEODESIC'
        AND west >= -180 AND east <= 180 AND west < east
        AND south >= -90 AND north <= 90 AND south < north
        AND (valid_to IS NULL OR valid_to > valid_from)
    )
);
CREATE INDEX idx_earthquake_research_aois_geometry
    ON science.earthquake_research_aois USING gist (geometry);

CREATE TABLE science.earthquake_acquisition_runs (
    id uuid PRIMARY KEY,
    provider varchar(16) NOT NULL,
    product_id varchar(64) NOT NULL,
    aoi_key varchar(64),
    window_start timestamptz NOT NULL,
    window_end timestamptz NOT NULL,
    cutoff_at timestamptz NOT NULL,
    retrieved_at timestamptz NOT NULL,
    http_status integer NOT NULL,
    downloaded_count integer NOT NULL,
    valid_count integer NOT NULL,
    invalid_count integer NOT NULL,
    response_bytes integer NOT NULL,
    raw_sha256 varchar(64) NOT NULL,
    normalized_sha256 varchar(64) NOT NULL,
    request_sha256 varchar(64) NOT NULL,
    license_ref varchar(256) NOT NULL,
    attribution varchar(256) NOT NULL,
    automatic_collection_enabled boolean NOT NULL,
    details jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ck_earthquake_acquisition_runs_eq_acq_integrity CHECK (
        provider IN ('usgs','emsc','isc')
        AND window_end > window_start
        AND http_status BETWEEN 200 AND 299
        AND downloaded_count >= 0 AND valid_count >= 0 AND invalid_count >= 0
        AND response_bytes >= 0
        AND raw_sha256 ~ '^[0-9a-f]{64}$'
        AND normalized_sha256 ~ '^[0-9a-f]{64}$'
        AND request_sha256 ~ '^[0-9a-f]{64}$'
        AND automatic_collection_enabled = false
    )
);
CREATE INDEX ix_eq_acq_provider_retrieved
    ON science.earthquake_acquisition_runs (provider, retrieved_at);

CREATE TABLE science.earthquake_provider_records (
    provider_revision_id uuid PRIMARY KEY,
    source_revision_id uuid NOT NULL UNIQUE REFERENCES science.source_revisions(id),
    provenance_id uuid NOT NULL,
    observation_id uuid NOT NULL UNIQUE REFERENCES science.observations(id),
    acquisition_run_id uuid NOT NULL REFERENCES science.earthquake_acquisition_runs(id),
    provider varchar(16) NOT NULL,
    product_id varchar(64) NOT NULL,
    provider_event_id varchar(100) NOT NULL,
    canonical_event_id uuid,
    origin_time timestamptz NOT NULL,
    latitude double precision NOT NULL,
    longitude double precision NOT NULL,
    depth_km double precision,
    depth_fixed boolean,
    magnitude double precision,
    magnitude_type varchar(32),
    magnitude_uncertainty double precision,
    horizontal_uncertainty_km double precision,
    vertical_uncertainty_km double precision,
    origin_time_uncertainty_s double precision,
    event_type varchar(48),
    review_status varchar(24) NOT NULL,
    station_count integer,
    azimuthal_gap_deg double precision,
    rms_residual_s double precision,
    source_agency varchar(64),
    place varchar(250),
    published_at timestamptz,
    updated_at timestamptz,
    retrieved_at timestamptz NOT NULL,
    license_ref varchar(256) NOT NULL,
    attribution varchar(256) NOT NULL,
    rights_status varchar(40) NOT NULL,
    as_of_eligible boolean NOT NULL,
    alternative_origins_count integer,
    alternative_magnitudes jsonb NOT NULL,
    raw_payload jsonb NOT NULL,
    content_sha256 varchar(64) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT fk_eq_provider_record_provenance FOREIGN KEY (provenance_id, source_revision_id)
        REFERENCES science.provenance_records(id, source_revision_id),
    CONSTRAINT ck_earthquake_provider_records_eq_provider_record_integrity CHECK (
        provider IN ('usgs','emsc','isc')
        AND latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180
        AND review_status IN ('AUTOMATIC','REVIEWED','PRELIMINARY','FINAL','DELETED','UNKNOWN')
        AND (magnitude_uncertainty IS NULL OR magnitude_uncertainty >= 0)
        AND (horizontal_uncertainty_km IS NULL OR horizontal_uncertainty_km >= 0)
        AND (vertical_uncertainty_km IS NULL OR vertical_uncertainty_km >= 0)
        AND (origin_time_uncertainty_s IS NULL OR origin_time_uncertainty_s >= 0)
        AND (station_count IS NULL OR station_count >= 0)
        AND (azimuthal_gap_deg IS NULL OR (azimuthal_gap_deg >= 0 AND azimuthal_gap_deg <= 360))
        AND (rms_residual_s IS NULL OR rms_residual_s >= 0)
        AND (updated_at IS NULL OR updated_at >= origin_time)
        AND (published_at IS NULL OR published_at >= origin_time)
        AND content_sha256 ~ '^[0-9a-f]{64}$'
        AND as_of_eligible = false
        AND jsonb_typeof(alternative_magnitudes) = 'array'
        AND jsonb_typeof(raw_payload) = 'object'
    )
);
CREATE INDEX ix_eq_provider_event_lookup
    ON science.earthquake_provider_records (provider, provider_event_id, updated_at);
CREATE INDEX ix_eq_provider_origin_time
    ON science.earthquake_provider_records (provider, origin_time);

-- Immutable append-only guards (6 triggers: 2 per table).
CREATE TRIGGER immutable_earthquake_research_aois_row
    BEFORE UPDATE OR DELETE ON science.earthquake_research_aois
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_research_aois_truncate
    BEFORE TRUNCATE ON science.earthquake_research_aois
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_acquisition_runs_row
    BEFORE UPDATE OR DELETE ON science.earthquake_acquisition_runs
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_acquisition_runs_truncate
    BEFORE TRUNCATE ON science.earthquake_acquisition_runs
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

CREATE TRIGGER immutable_earthquake_provider_records_row
    BEFORE UPDATE OR DELETE ON science.earthquake_provider_records
    FOR EACH ROW EXECUTE FUNCTION science.reject_mutation();
CREATE TRIGGER immutable_earthquake_provider_records_truncate
    BEFORE TRUNCATE ON science.earthquake_provider_records
    FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation();

-- Least-privilege role grants.
GRANT SELECT ON science.earthquake_research_aois,
    science.earthquake_acquisition_runs,
    science.earthquake_provider_records TO afet360_app;
GRANT SELECT, INSERT ON science.earthquake_acquisition_runs,
    science.earthquake_provider_records TO afet360_ops_worker;
GRANT SELECT ON science.earthquake_research_aois TO afet360_ops_worker;

-- Seed EMSC and ISC data sources & datasets (preserving existing USGS rows untouched).
INSERT INTO science.data_sources (
    id, key, name, provider, documentation_url, retrieval_method, status, verification
) VALUES
    (
        'c7e4f821-8b14-5c3a-9d12-4a8e9f2c1b01',
        'emsc_seismicportal_fdsn',
        'EMSC-CSEM SeismicPortal FDSN Event Service',
        'emsc',
        'https://www.seismicportal.eu/fdsnws/event/1/',
        'HTTPS GET FDSN GeoJSON',
        'AVAILABLE',
        'VERIFIED'
    ),
    (
        'd9a2b614-3e71-5f4c-8a23-7b5c1d9e2a01',
        'isc_fdsn_bulletin',
        'International Seismological Centre (ISC) FDSN Bulletin',
        'isc',
        'https://www.isc.ac.uk/fdsnws/event/1/',
        'HTTPS GET FDSN QuakeML XML',
        'AVAILABLE',
        'VERIFIED'
    );

INSERT INTO science.source_datasets (
    id, source_id, identifier, version, product_type, license_ref, attribution
) VALUES
    (
        'c7e4f821-8b14-5c3a-9d12-4a8e9f2c1b02',
        'c7e4f821-8b14-5c3a-9d12-4a8e9f2c1b01',
        'emsc-seismicportal-fdsn-v1',
        'fdsn-v1',
        'EARTHQUAKE_CATALOG',
        'https://creativecommons.org/licenses/by/4.0/',
        'EMSC-CSEM (CC BY 4.0)'
    ),
    (
        'd9a2b614-3e71-5f4c-8a23-7b5c1d9e2a02',
        'd9a2b614-3e71-5f4c-8a23-7b5c1d9e2a01',
        'isc-bulletin-fdsn-v1',
        'fdsn-v1',
        'EARTHQUAKE_CATALOG',
        'https://www.isc.ac.uk/iscbulletin/citing/',
        'International Seismological Centre (ISC), https://doi.org/10.31905/D808B830'
    );

-- Seed approved versioned EQ-1 research AOIs.
INSERT INTO science.earthquake_research_aois (
    id, key, version, name, parent_aoi_key, crs, distance_method,
    west, south, east, north, geometry, valid_from, valid_to,
    research_purpose, disclaimer, provenance_ref, details
) VALUES
    (
        '26411664-07fa-5338-ab55-17018086e3cc',
        'eq-aoi-aegean-v1',
        '1.0.0',
        'Aegean Region and Eastern Aegean Sea Research AOI v1',
        NULL,
        'EPSG:4326',
        'WGS84_GEODESIC',
        25.0, 35.0, 31.5, 40.5,
        ST_SetSRID(ST_MakeEnvelope(25.0, 35.0, 31.5, 40.5, 4326), 4326),
        '2026-11-27T00:00:00+00:00',
        NULL,
        'Primary earthquake research domain covering Western Anatolian graben systems, Eastern Aegean Sea offshore faults, and eastern Hellenic Arc seismicity.',
        'Research domain boundary only; not an official administrative or tectonic boundary.',
        'EQ-0-USER-APPROVAL-2026-11-27',
        '{"utm_zones_spanned":["EPSG:32635","EPSG:32636"],"wildfire_aoi_isolated":true}'::jsonb
    ),
    (
        'f81ce3c8-bb2d-5b7c-9af8-eb3b4a61912a',
        'eq-aoi-mugla-offshore-v1',
        '1.0.0',
        'Mugla and Offshore Seismic Focus Sub-Region v1',
        'eq-aoi-aegean-v1',
        'EPSG:4326',
        'WGS84_GEODESIC',
        26.5, 35.8, 30.2, 38.0,
        ST_SetSRID(ST_MakeEnvelope(26.5, 35.8, 30.2, 38.0, 4326), 4326),
        '2026-11-27T00:00:00+00:00',
        NULL,
        'Nested Mugla and adjacent offshore focus sub-region (Gulf of Gokova, Kos, Rhodes north, Fethiye-Burdur zone) independent of Wildfire Mugla AOI v1.',
        'Research domain boundary only; not an official administrative or tectonic boundary.',
        'EQ-0-USER-APPROVAL-2026-11-27',
        '{"utm_zones_spanned":["EPSG:32635","EPSG:32636"],"wildfire_aoi_isolated":true}'::jsonb
    );
