CREATE SCHEMA IF NOT EXISTS landslide;

GRANT USAGE ON SCHEMA landslide TO afet360_app;

CREATE TABLE landslide.landslide_source_registry (
    dataset_id VARCHAR(96) NOT NULL,
    provider VARCHAR(160) NOT NULL,
    dataset_title VARCHAR(256) NOT NULL,
    scope VARCHAR(32) NOT NULL,
    turkey_coverage VARCHAR(32) NOT NULL,
    license_status VARCHAR(48) NOT NULL,
    acquisition_status VARCHAR(48) NOT NULL,
    production_ingestion_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    official_url VARCHAR(512) NOT NULL,
    doi VARCHAR(128),
    license_text VARCHAR(256) NOT NULL,
    attribution TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_source_registry PRIMARY KEY (dataset_id),
    CONSTRAINT ck_landslide_source_fail_closed CHECK (
        scope IN ('TURKEY_NATIONAL', 'TURKEY_REGIONAL', 'INTERNATIONAL')
        AND turkey_coverage IN ('NATIONAL', 'REGIONAL_ONLY', 'PARTIAL_GLOBAL', 'NONE')
        AND (
            production_ingestion_eligible = FALSE
            OR (
                turkey_coverage <> 'NONE'
                AND license_status NOT IN ('LICENSE_REVIEW_REQUIRED', 'PURCHASE_REQUIRED', 'RESTRICTED_INSTITUTIONAL')
                AND acquisition_status NOT IN ('LICENSE_REVIEW_REQUIRED', 'AUTH_REQUIRED', 'PURCHASE_REQUIRED', 'NO_TURKEY_COVERAGE')
            )
        )
    )
);

GRANT SELECT ON landslide.landslide_source_registry TO afet360_app;

CREATE TABLE landslide.landslide_source_revisions (
    revision_id UUID NOT NULL,
    dataset_id VARCHAR(96) NOT NULL,
    version_label VARCHAR(128) NOT NULL,
    content_sha256 VARCHAR(64) NOT NULL,
    source_published_at TIMESTAMP WITH TIME ZONE,
    retrieved_at TIMESTAMP WITH TIME ZONE NOT NULL,
    byte_size BIGINT NOT NULL,
    manifest_json JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_source_revisions PRIMARY KEY (revision_id),
    CONSTRAINT uq_landslide_source_revision_digest UNIQUE (dataset_id, version_label, content_sha256),
    CONSTRAINT fk_landslide_revisions_dataset FOREIGN KEY (dataset_id)
        REFERENCES landslide.landslide_source_registry (dataset_id),
    CONSTRAINT ck_landslide_source_revision_integrity CHECK (
        content_sha256 ~ '^[0-9a-f]{64}$'
        AND byte_size >= 0
    )
);

GRANT SELECT ON landslide.landslide_source_revisions TO afet360_app;

CREATE TABLE landslide.landslide_provinces (
    province_id VARCHAR(16) NOT NULL,
    province_code VARCHAR(2) NOT NULL,
    iso_code VARCHAR(8) NOT NULL,
    name_tr VARCHAR(64) NOT NULL,
    name_en VARCHAR(64) NOT NULL,
    region VARCHAR(32) NOT NULL,
    utm_crs VARCHAR(16) NOT NULL,
    turef_tm_crs VARCHAR(16) NOT NULL,
    pilot_role VARCHAR(48) NOT NULL,
    authority_status VARCHAR(48) NOT NULL,
    source_revision_id UUID,
    license_text VARCHAR(160) NOT NULL,
    area_km2_geodesic DOUBLE PRECISION NOT NULL,
    geom geometry(MultiPolygon, 4326),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_provinces PRIMARY KEY (province_id),
    CONSTRAINT uq_landslide_provinces_code UNIQUE (province_code),
    CONSTRAINT uq_landslide_provinces_iso UNIQUE (iso_code),
    CONSTRAINT fk_landslide_provinces_revision FOREIGN KEY (source_revision_id)
        REFERENCES landslide.landslide_source_revisions (revision_id),
    CONSTRAINT ck_landslide_provinces_integrity CHECK (
        province_code ~ '^[0-9]{2}$'
        AND area_km2_geodesic > 0
        AND (geom IS NULL OR ST_IsValid(geom))
    )
);

CREATE INDEX idx_landslide_provinces_geom
    ON landslide.landslide_provinces USING GIST (geom);

GRANT SELECT ON landslide.landslide_provinces TO afet360_app;

CREATE TABLE landslide.landslide_province_basin_crosswalk (
    province_id VARCHAR(16) NOT NULL,
    hybas_id BIGINT NOT NULL,
    hybas_level SMALLINT NOT NULL,
    overlap_area_km2 DOUBLE PRECISION NOT NULL,
    province_share_pct DOUBLE PRECISION NOT NULL,
    is_sliver BOOLEAN NOT NULL DEFAULT FALSE,
    authority_status VARCHAR(48) NOT NULL,
    source_revision_id UUID,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_province_basin_crosswalk PRIMARY KEY (province_id, hybas_id, hybas_level),
    CONSTRAINT fk_landslide_cw_province FOREIGN KEY (province_id)
        REFERENCES landslide.landslide_provinces (province_id),
    CONSTRAINT fk_landslide_cw_revision FOREIGN KEY (source_revision_id)
        REFERENCES landslide.landslide_source_revisions (revision_id),
    CONSTRAINT ck_landslide_cw_integrity CHECK (
        hybas_level IN (6, 8)
        AND overlap_area_km2 > 0
        AND province_share_pct > 0
        AND province_share_pct <= 100.0001
    )
);

GRANT SELECT ON landslide.landslide_province_basin_crosswalk TO afet360_app;
