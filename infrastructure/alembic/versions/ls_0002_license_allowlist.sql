ALTER TABLE landslide.landslide_source_registry
    ADD COLUMN IF NOT EXISTS redistribution_eligible BOOLEAN NOT NULL DEFAULT FALSE;

ALTER TABLE landslide.landslide_source_registry
    DROP CONSTRAINT IF EXISTS ck_landslide_source_fail_closed;

ALTER TABLE landslide.landslide_source_registry
    ADD CONSTRAINT ck_landslide_source_allowlist CHECK (
        scope IN ('TURKEY_NATIONAL', 'TURKEY_REGIONAL', 'INTERNATIONAL')
        AND turkey_coverage IN ('NATIONAL', 'REGIONAL_ONLY', 'PARTIAL_GLOBAL', 'NONE')
        AND license_status IN (
            'OPEN_VERIFIED',
            'OPEN_WITH_ATTRIBUTION',
            'OPEN_NON_COMMERCIAL_OR_RESTRICTED',
            'LICENSE_REVIEW_REQUIRED',
            'PURCHASE_REQUIRED',
            'RESTRICTED_INSTITUTIONAL'
        )
        AND acquisition_status IN (
            'NOT_STARTED_LS0_POLICY',
            'METADATA_PROBED_ONLY',
            'AUTH_REQUIRED',
            'LICENSE_REVIEW_REQUIRED',
            'PURCHASE_REQUIRED',
            'NO_TURKEY_COVERAGE',
            'REUSED_FROM_CORE_PLATFORM'
        )
        AND (
            production_ingestion_eligible = FALSE
            OR (
                turkey_coverage IN ('NATIONAL', 'REGIONAL_ONLY', 'PARTIAL_GLOBAL')
                AND license_status IN (
                    'OPEN_VERIFIED',
                    'OPEN_WITH_ATTRIBUTION',
                    'OPEN_NON_COMMERCIAL_OR_RESTRICTED'
                )
                AND acquisition_status IN (
                    'NOT_STARTED_LS0_POLICY',
                    'METADATA_PROBED_ONLY',
                    'REUSED_FROM_CORE_PLATFORM'
                )
            )
        )
        AND (
            redistribution_eligible = FALSE
            OR (
                production_ingestion_eligible = TRUE
                AND license_status IN ('OPEN_VERIFIED', 'OPEN_WITH_ATTRIBUTION')
            )
        )
    );
