CREATE TABLE landslide.landslide_inventory_records (
    record_id VARCHAR(96) NOT NULL,
    source_dataset_id VARCHAR(96) NOT NULL,
    source_revision_id UUID NOT NULL,
    upstream_record_id VARCHAR(128),
    rainfall_episode_id VARCHAR(128),
    data_origin VARCHAR(24) NOT NULL,
    license_status VARCHAR(48) NOT NULL,
    movement_type VARCHAR(32) NOT NULL DEFAULT 'UNKNOWN',
    material_class VARCHAR(24) NOT NULL DEFAULT 'UNKNOWN',
    activity_state VARCHAR(24) NOT NULL DEFAULT 'UNKNOWN',
    trigger_type VARCHAR(24) NOT NULL DEFAULT 'UNKNOWN',
    occurrence_date_utc TIMESTAMP WITH TIME ZONE,
    occurrence_date_precision VARCHAR(24) NOT NULL DEFAULT 'UNKNOWN',
    occurrence_window_start_utc TIMESTAMP WITH TIME ZONE,
    occurrence_window_end_utc TIMESTAMP WITH TIME ZONE,
    mapping_date_utc TIMESTAMP WITH TIME ZONE,
    observation_date_utc TIMESTAMP WITH TIME ZONE,
    geometry_precision VARCHAR(24) NOT NULL DEFAULT 'UNKNOWN',
    province_id VARCHAR(16),
    raw_attributes JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_inventory_records PRIMARY KEY (record_id),
    CONSTRAINT fk_ls_inv_dataset FOREIGN KEY (source_dataset_id)
        REFERENCES landslide.landslide_source_registry (dataset_id),
    CONSTRAINT fk_ls_inv_revision FOREIGN KEY (source_revision_id)
        REFERENCES landslide.landslide_source_revisions (revision_id),
    CONSTRAINT fk_ls_inv_province FOREIGN KEY (province_id)
        REFERENCES landslide.landslide_provinces (province_id),
    CONSTRAINT ck_ls_inv_enums_and_time CHECK (
        data_origin IN ('OBSERVED', 'DERIVED', 'SYNTHETIC')
        AND movement_type IN ('FALL','TOPPLE','ROTATIONAL_SLIDE','TRANSLATIONAL_SLIDE','FLOW','DEBRIS_FLOW','LATERAL_SPREAD','COMPLEX','UNKNOWN')
        AND material_class IN ('ROCK','DEBRIS','EARTH','UNKNOWN')
        AND activity_state IN ('ACTIVE','SUSPENDED','REACTIVATED','DORMANT','STABILIZED','RELICT','UNKNOWN')
        AND trigger_type IN ('RAINFALL','EARTHQUAKE','SNOWMELT','HUMAN_ACTIVITY','EROSION','MULTIPLE','UNKNOWN')
        AND occurrence_date_precision IN ('EXACT_TIMESTAMP','EXACT_DATE','MONTH','YEAR','DECADE_OR_PERIOD','UNKNOWN')
        AND geometry_precision IN ('EXACT_FOOTPRINT','APPROXIMATE_POINT','COARSE_REGION','UNKNOWN')
        AND (
            (occurrence_date_precision = 'UNKNOWN' AND occurrence_date_utc IS NULL)
            OR (occurrence_date_precision <> 'UNKNOWN' AND occurrence_date_utc IS NOT NULL)
        )
        AND (
            occurrence_window_start_utc IS NULL
            OR occurrence_window_end_utc IS NULL
            OR occurrence_window_end_utc > occurrence_window_start_utc
        )
    )
);

GRANT SELECT ON landslide.landslide_inventory_records TO afet360_app;

CREATE TABLE landslide.landslide_events (
    event_id VARCHAR(96) NOT NULL,
    concept_class VARCHAR(48) NOT NULL,
    data_origin VARCHAR(24) NOT NULL,
    rainfall_episode_id VARCHAR(128),
    movement_type VARCHAR(32) NOT NULL DEFAULT 'UNKNOWN',
    material_class VARCHAR(24) NOT NULL DEFAULT 'UNKNOWN',
    activity_state VARCHAR(24) NOT NULL DEFAULT 'UNKNOWN',
    trigger_type VARCHAR(24) NOT NULL DEFAULT 'UNKNOWN',
    occurrence_date_utc TIMESTAMP WITH TIME ZONE,
    occurrence_date_precision VARCHAR(24) NOT NULL DEFAULT 'UNKNOWN',
    occurrence_window_start_utc TIMESTAMP WITH TIME ZONE,
    occurrence_window_end_utc TIMESTAMP WITH TIME ZONE,
    deduplication_method VARCHAR(64) NOT NULL DEFAULT 'UNVERIFIED_DEFAULT',
    deduplication_verified BOOLEAN NOT NULL DEFAULT FALSE,
    confirmed_independent_event BOOLEAN NOT NULL DEFAULT FALSE,
    is_negative_observation BOOLEAN NOT NULL DEFAULT FALSE,
    province_id VARCHAR(16),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_events PRIMARY KEY (event_id),
    CONSTRAINT fk_ls_evt_province FOREIGN KEY (province_id)
        REFERENCES landslide.landslide_provinces (province_id),
    CONSTRAINT ck_ls_evt_invariants CHECK (
        concept_class IN ('HISTORICAL_LANDSLIDE_OBSERVATION', 'LANDSLIDE_INVENTORY_GEOMETRY')
        AND data_origin IN ('OBSERVED', 'DERIVED', 'SYNTHETIC')
        AND is_negative_observation = FALSE
        AND occurrence_date_precision IN ('EXACT_TIMESTAMP','EXACT_DATE','MONTH','YEAR','DECADE_OR_PERIOD','UNKNOWN')
        AND (
            (occurrence_date_precision = 'UNKNOWN' AND occurrence_date_utc IS NULL)
            OR (occurrence_date_precision <> 'UNKNOWN' AND occurrence_date_utc IS NOT NULL)
        )
        AND NOT (
            concept_class = 'HISTORICAL_LANDSLIDE_OBSERVATION'
            AND occurrence_date_precision = 'UNKNOWN'
        )
        AND (
            confirmed_independent_event = FALSE
            OR (deduplication_verified = TRUE AND deduplication_method <> 'UNVERIFIED_DEFAULT')
        )
    )
);

GRANT SELECT ON landslide.landslide_events TO afet360_app;

CREATE TABLE landslide.landslide_event_source_records (
    event_id VARCHAR(96) NOT NULL,
    record_id VARCHAR(96) NOT NULL,
    link_role VARCHAR(32) NOT NULL DEFAULT 'PRIMARY_SOURCE',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_event_source_records PRIMARY KEY (event_id, record_id),
    CONSTRAINT fk_ls_esr_event FOREIGN KEY (event_id)
        REFERENCES landslide.landslide_events (event_id),
    CONSTRAINT fk_ls_esr_record FOREIGN KEY (record_id)
        REFERENCES landslide.landslide_inventory_records (record_id)
);

GRANT SELECT ON landslide.landslide_event_source_records TO afet360_app;

CREATE TABLE landslide.landslide_geometries (
    geometry_id VARCHAR(96) NOT NULL,
    record_id VARCHAR(96),
    event_id VARCHAR(96),
    geometry_role VARCHAR(32) NOT NULL,
    geometry_precision VARCHAR(24) NOT NULL,
    source_crs VARCHAR(64) NOT NULL,
    before_repair_sha256 VARCHAR(64) NOT NULL,
    after_repair_sha256 VARCHAR(64) NOT NULL,
    was_repaired BOOLEAN NOT NULL DEFAULT FALSE,
    repair_method VARCHAR(64),
    area_km2_geodesic DOUBLE PRECISION,
    area_diff_km2 DOUBLE PRECISION DEFAULT 0,
    geom geometry(Geometry, 4326) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_geometries PRIMARY KEY (geometry_id),
    CONSTRAINT fk_ls_geom_record FOREIGN KEY (record_id)
        REFERENCES landslide.landslide_inventory_records (record_id),
    CONSTRAINT fk_ls_geom_event FOREIGN KEY (event_id)
        REFERENCES landslide.landslide_events (event_id),
    CONSTRAINT ck_ls_geom_integrity CHECK (
        geometry_role IN ('LANDSLIDE_FOOTPRINT','SOURCE_SCARP','RUNOUT_AREA','APPROXIMATE_POINT','COARSE_REGION','MAPPING_COVERAGE')
        AND geometry_precision IN ('EXACT_FOOTPRINT','APPROXIMATE_POINT','COARSE_REGION','UNKNOWN')
        AND before_repair_sha256 ~ '^[0-9a-f]{64}$'
        AND after_repair_sha256 ~ '^[0-9a-f]{64}$'
        AND ST_IsValid(geom)
        AND NOT (geometry_role = 'MAPPING_COVERAGE' AND geometry_precision = 'EXACT_FOOTPRINT')
    )
);

CREATE INDEX idx_landslide_geometries_geom
    ON landslide.landslide_geometries USING GIST (geom);

GRANT SELECT ON landslide.landslide_geometries TO afet360_app;

CREATE TABLE landslide.landslide_duplicate_relations (
    relation_id VARCHAR(96) NOT NULL,
    record_id_a VARCHAR(96) NOT NULL,
    record_id_b VARCHAR(96) NOT NULL,
    decision_status VARCHAR(24) NOT NULL,
    spatial_overlap_ratio DOUBLE PRECISION,
    temporal_overlap BOOLEAN,
    evidence_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_duplicate_relations PRIMARY KEY (relation_id),
    CONSTRAINT fk_ls_dup_a FOREIGN KEY (record_id_a)
        REFERENCES landslide.landslide_inventory_records (record_id),
    CONSTRAINT fk_ls_dup_b FOREIGN KEY (record_id_b)
        REFERENCES landslide.landslide_inventory_records (record_id),
    CONSTRAINT ck_ls_dup_status CHECK (
        record_id_a <> record_id_b
        AND decision_status IN ('DISTINCT','POSSIBLE_DUPLICATE','MANUAL_REVIEW','CONFIRMED_DUPLICATE')
    )
);

GRANT SELECT ON landslide.landslide_duplicate_relations TO afet360_app;

CREATE TABLE landslide.landslide_trigger_evidence (
    evidence_id VARCHAR(96) NOT NULL,
    event_id VARCHAR(96) NOT NULL,
    trigger_type VARCHAR(24) NOT NULL,
    rainfall_episode_id VARCHAR(128),
    evidence_class VARCHAR(32) NOT NULL,
    temporal_ordering VARCHAR(128) NOT NULL,
    causal_claim_allowed BOOLEAN NOT NULL DEFAULT FALSE,
    details_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_trigger_evidence PRIMARY KEY (evidence_id),
    CONSTRAINT fk_ls_trig_event FOREIGN KEY (event_id)
        REFERENCES landslide.landslide_events (event_id),
    CONSTRAINT ck_ls_trig_integrity CHECK (
        trigger_type IN ('RAINFALL','EARTHQUAKE','SNOWMELT','HUMAN_ACTIVITY','EROSION','MULTIPLE','UNKNOWN')
        AND causal_claim_allowed = FALSE
    )
);

GRANT SELECT ON landslide.landslide_trigger_evidence TO afet360_app;

CREATE TABLE landslide.landslide_mapping_coverage (
    coverage_id VARCHAR(96) NOT NULL,
    source_dataset_id VARCHAR(96) NOT NULL,
    source_revision_id UUID NOT NULL,
    coverage_scope VARCHAR(64) NOT NULL,
    mapping_method VARCHAR(128) NOT NULL,
    period_start_utc TIMESTAMP WITH TIME ZONE,
    period_end_utc TIMESTAMP WITH TIME ZONE,
    negative_label_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    bias_notes TEXT NOT NULL,
    geom geometry(MultiPolygon, 4326),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_mapping_coverage PRIMARY KEY (coverage_id),
    CONSTRAINT fk_ls_cov_dataset FOREIGN KEY (source_dataset_id)
        REFERENCES landslide.landslide_source_registry (dataset_id),
    CONSTRAINT fk_ls_cov_revision FOREIGN KEY (source_revision_id)
        REFERENCES landslide.landslide_source_revisions (revision_id),
    CONSTRAINT ck_ls_cov_integrity CHECK (
        negative_label_eligible = FALSE
        AND (geom IS NULL OR ST_IsValid(geom))
    )
);

CREATE INDEX idx_landslide_mapping_coverage_geom
    ON landslide.landslide_mapping_coverage USING GIST (geom);

GRANT SELECT ON landslide.landslide_mapping_coverage TO afet360_app;

CREATE TABLE landslide.landslide_data_quality (
    quality_id VARCHAR(96) NOT NULL,
    source_dataset_id VARCHAR(96) NOT NULL,
    source_revision_id UUID NOT NULL,
    check_name VARCHAR(64) NOT NULL,
    status VARCHAR(24) NOT NULL,
    acquired_count INTEGER NOT NULL DEFAULT 0,
    parsed_count INTEGER NOT NULL DEFAULT 0,
    accepted_count INTEGER NOT NULL DEFAULT 0,
    rejected_count INTEGER NOT NULL DEFAULT 0,
    excluded_count INTEGER NOT NULL DEFAULT 0,
    unresolved_count INTEGER NOT NULL DEFAULT 0,
    quarantine_reasons JSONB NOT NULL DEFAULT '{}'::jsonb,
    assessed_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_data_quality PRIMARY KEY (quality_id),
    CONSTRAINT fk_ls_dq_dataset FOREIGN KEY (source_dataset_id)
        REFERENCES landslide.landslide_source_registry (dataset_id),
    CONSTRAINT fk_ls_dq_revision FOREIGN KEY (source_revision_id)
        REFERENCES landslide.landslide_source_revisions (revision_id),
    CONSTRAINT ck_ls_dq_integrity CHECK (
        status IN ('PASS','CONFLICTS_FOUND','FAIL','NOT_ASSESSED','NOT_APPLICABLE')
        AND acquired_count >= 0 AND parsed_count >= 0 AND accepted_count >= 0
        AND rejected_count >= 0 AND excluded_count >= 0 AND unresolved_count >= 0
    )
);

GRANT SELECT ON landslide.landslide_data_quality TO afet360_app;
