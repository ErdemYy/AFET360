-- LS-2R Additive Scientific & Relational Integrity Hardening Migration
-- Preserves ls_0001..ls_0003 revision history untouched.

-- 1. Enforce composite (revision_id, dataset_id) ownership so a revision from dataset A
--    can never be attached to a record/coverage/quality row claiming dataset B.
ALTER TABLE landslide.landslide_source_revisions
    ADD CONSTRAINT uq_landslide_source_revisions_rev_dataset
    UNIQUE (revision_id, dataset_id);

ALTER TABLE landslide.landslide_inventory_records
    ADD CONSTRAINT fk_ls_inv_revision_dataset
    FOREIGN KEY (source_revision_id, source_dataset_id)
    REFERENCES landslide.landslide_source_revisions (revision_id, dataset_id);

ALTER TABLE landslide.landslide_mapping_coverage
    ADD CONSTRAINT fk_ls_cov_revision_dataset
    FOREIGN KEY (source_revision_id, source_dataset_id)
    REFERENCES landslide.landslide_source_revisions (revision_id, dataset_id);

ALTER TABLE landslide.landslide_data_quality
    ADD CONSTRAINT fk_ls_dq_revision_dataset
    FOREIGN KEY (source_revision_id, source_dataset_id)
    REFERENCES landslide.landslide_source_revisions (revision_id, dataset_id);

-- 2. Enforce inventory license_status enum allowlist matching landslide_source_registry.
ALTER TABLE landslide.landslide_inventory_records
    ADD CONSTRAINT ck_ls_inv_license_status_allowlist CHECK (
        license_status IN (
            'OPEN_VERIFIED',
            'OPEN_WITH_ATTRIBUTION',
            'OPEN_NON_COMMERCIAL_OR_RESTRICTED',
            'LICENSE_REVIEW_REQUIRED',
            'PURCHASE_REQUIRED',
            'RESTRICTED_INSTITUTIONAL'
        )
    );

-- 3. Enforce taxonomy enums and time interval integrity on landslide_events.
ALTER TABLE landslide.landslide_events
    ADD CONSTRAINT ck_ls_evt_taxonomy_and_window CHECK (
        movement_type IN ('FALL','TOPPLE','ROTATIONAL_SLIDE','TRANSLATIONAL_SLIDE','FLOW','DEBRIS_FLOW','LATERAL_SPREAD','COMPLEX','UNKNOWN')
        AND material_class IN ('ROCK','DEBRIS','EARTH','UNKNOWN')
        AND activity_state IN ('ACTIVE','SUSPENDED','REACTIVATED','DORMANT','STABILIZED','RELICT','UNKNOWN')
        AND trigger_type IN ('RAINFALL','EARTHQUAKE','SNOWMELT','HUMAN_ACTIVITY','EROSION','MULTIPLE','UNKNOWN')
        AND (
            occurrence_window_start_utc IS NULL
            OR occurrence_window_end_utc IS NULL
            OR occurrence_window_end_utc > occurrence_window_start_utc
        )
    );

-- 4. Reject empty geometries (ST_IsValid returns TRUE for EMPTY in PostGIS) and
--    enforce geometry role/precision vs geometry type + positive geodesic area.
ALTER TABLE landslide.landslide_geometries
    ADD CONSTRAINT ck_ls_geom_nonempty_and_role_type CHECK (
        NOT ST_IsEmpty(geom)
        AND (
            (
                (
                    geometry_role IN ('LANDSLIDE_FOOTPRINT','SOURCE_SCARP','RUNOUT_AREA','COARSE_REGION','MAPPING_COVERAGE')
                    OR geometry_precision = 'EXACT_FOOTPRINT'
                )
                AND GeometryType(geom) IN ('POLYGON', 'MULTIPOLYGON')
                AND ST_Area(geom::geography) > 0
            )
            OR (
                geometry_role = 'APPROXIMATE_POINT'
                AND geometry_precision <> 'EXACT_FOOTPRINT'
                AND GeometryType(geom) IN ('POINT', 'MULTIPOINT')
            )
        )
    );

ALTER TABLE landslide.landslide_mapping_coverage
    ADD CONSTRAINT ck_ls_cov_nonempty_geom CHECK (
        geom IS NULL OR (NOT ST_IsEmpty(geom) AND ST_Area(geom::geography) > 0)
    );

-- 5. Additive geometry-quality accounting columns on landslide_data_quality so
--    repair_pending is stored independently from directly_valid and repair_completed.
ALTER TABLE landslide.landslide_data_quality
    ADD COLUMN IF NOT EXISTS directly_valid_count INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS repair_completed_count INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS repair_pending_count INTEGER NOT NULL DEFAULT 0;

ALTER TABLE landslide.landslide_data_quality
    ADD CONSTRAINT ck_ls_dq_geometry_counts_nonneg CHECK (
        directly_valid_count >= 0
        AND repair_completed_count >= 0
        AND repair_pending_count >= 0
    );
