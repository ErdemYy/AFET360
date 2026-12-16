-- LS-4 Spatiotemporal Research, Episode Temporal Evidence, Meteorological Assets,
-- Antecedent Trigger Features, and LS-5 Model Readiness Tables.
-- Additive revision on top of ls_0005_terrain_foundation.

CREATE TABLE landslide.landslide_rainfall_episodes (
    episode_id VARCHAR(64) NOT NULL,
    source_dataset_id VARCHAR(96) NOT NULL,
    source_revision_id UUID NOT NULL,
    data_origin VARCHAR(24) NOT NULL DEFAULT 'OBSERVED',
    province_id VARCHAR(16),
    footprint_count INTEGER NOT NULL,
    footprint_share_pct DOUBLE PRECISION NOT NULL,
    centroid_lon DOUBLE PRECISION NOT NULL,
    centroid_lat DOUBLE PRECISION NOT NULL,
    date_precision VARCHAR(24) NOT NULL,
    source_reported_start_utc TIMESTAMP WITH TIME ZONE,
    source_reported_end_utc TIMESTAMP WITH TIME ZONE,
    reference_cutoff_utc TIMESTAMP WITH TIME ZONE,
    antecedent_feature_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_rainfall_episodes PRIMARY KEY (episode_id),
    CONSTRAINT fk_ls_ep_revision_dataset FOREIGN KEY (source_revision_id, source_dataset_id)
        REFERENCES landslide.landslide_source_revisions (revision_id, dataset_id),
    CONSTRAINT fk_ls_ep_province FOREIGN KEY (province_id)
        REFERENCES landslide.landslide_provinces (province_id),
    CONSTRAINT ck_ls_ep_integrity CHECK (
        data_origin IN ('OBSERVED', 'DERIVED', 'SYNTHETIC')
        AND footprint_count > 0
        AND footprint_share_pct > 0 AND footprint_share_pct <= 100
        AND date_precision IN ('EXACT_TIMESTAMP','EXACT_DATE','MONTH','YEAR','DECADE_OR_PERIOD','UNKNOWN')
        AND (
            antecedent_feature_eligible = FALSE
            OR (
                date_precision IN ('EXACT_TIMESTAMP','EXACT_DATE')
                AND reference_cutoff_utc IS NOT NULL
                AND source_reported_start_utc IS NOT NULL
                AND reference_cutoff_utc <= source_reported_start_utc
            )
        )
        AND (
            source_reported_start_utc IS NULL
            OR source_reported_end_utc IS NULL
            OR source_reported_end_utc >= source_reported_start_utc
        )
    )
);

GRANT SELECT ON landslide.landslide_rainfall_episodes TO afet360_app;

CREATE TABLE landslide.landslide_episode_temporal_evidence (
    evidence_id VARCHAR(96) NOT NULL,
    episode_id VARCHAR(64) NOT NULL,
    evidence_classification VARCHAR(64) NOT NULL,
    evidence_doi VARCHAR(128),
    evidence_urls_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    source_timezone VARCHAR(48) NOT NULL DEFAULT 'Europe/Istanbul (UTC+3)',
    temporal_uncertainty_note TEXT NOT NULL,
    observation_mapping_note TEXT NOT NULL,
    retrieved_at_utc TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_ep_temporal_evidence PRIMARY KEY (evidence_id),
    CONSTRAINT fk_ls_ep_ev_episode FOREIGN KEY (episode_id)
        REFERENCES landslide.landslide_rainfall_episodes (episode_id),
    CONSTRAINT ck_ls_ep_ev_class CHECK (
        evidence_classification IN (
            'PEER_REVIEWED_AND_DISASTER_REPORT_CORROBORATED',
            'FILENAME_YEAR_ONLY_UNCORROBORATED_DAY',
            'OFFICIAL_BULLETIN_VERIFIED'
        )
    )
);

GRANT SELECT ON landslide.landslide_episode_temporal_evidence TO afet360_app;

CREATE TABLE landslide.landslide_meteorological_assets (
    asset_id VARCHAR(128) NOT NULL,
    episode_id VARCHAR(64) NOT NULL,
    source_dataset_id VARCHAR(96) NOT NULL,
    source_revision_id UUID NOT NULL,
    data_origin VARCHAR(24) NOT NULL DEFAULT 'DERIVED',
    source_model VARCHAR(64) NOT NULL,
    native_spatial_resolution_deg DOUBLE PRECISION NOT NULL,
    grid_cell_lat DOUBLE PRECISION NOT NULL,
    grid_cell_lon DOUBLE PRECISION NOT NULL,
    is_station_observation BOOLEAN NOT NULL DEFAULT FALSE,
    as_of_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    logical_artifact_name VARCHAR(256) NOT NULL,
    sha256_digest VARCHAR(64) NOT NULL,
    byte_size BIGINT NOT NULL,
    retrieved_at_utc TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_meteo_assets PRIMARY KEY (asset_id),
    CONSTRAINT fk_ls_masset_episode FOREIGN KEY (episode_id)
        REFERENCES landslide.landslide_rainfall_episodes (episode_id),
    CONSTRAINT fk_ls_masset_revision_dataset FOREIGN KEY (source_revision_id, source_dataset_id)
        REFERENCES landslide.landslide_source_revisions (revision_id, dataset_id),
    CONSTRAINT ck_ls_masset_integrity CHECK (
        data_origin IN ('OBSERVED', 'DERIVED', 'SYNTHETIC')
        AND native_spatial_resolution_deg > 0
        AND sha256_digest ~ '^[0-9a-f]{64}$'
        AND byte_size >= 0
        AND logical_artifact_name !~ '^(/|\\\\|[A-Za-z]:)'
    )
);

GRANT SELECT ON landslide.landslide_meteorological_assets TO afet360_app;

CREATE TABLE landslide.landslide_trigger_time_series (
    series_id VARCHAR(128) NOT NULL,
    episode_id VARCHAR(64) NOT NULL,
    asset_id VARCHAR(128) NOT NULL,
    valid_time_utc TIMESTAMP WITH TIME ZONE NOT NULL,
    period_class VARCHAR(24) NOT NULL,
    precipitation_mm DOUBLE PRECISION,
    temperature_2m_c DOUBLE PRECISION,
    snow_depth_m DOUBLE PRECISION,
    soil_moisture_0_7cm DOUBLE PRECISION,
    soil_moisture_7_28cm DOUBLE PRECISION,
    CONSTRAINT pk_landslide_trigger_ts PRIMARY KEY (series_id),
    CONSTRAINT uq_ls_trig_ts_ep_time UNIQUE (episode_id, asset_id, valid_time_utc),
    CONSTRAINT fk_ls_tts_episode FOREIGN KEY (episode_id)
        REFERENCES landslide.landslide_rainfall_episodes (episode_id),
    CONSTRAINT fk_ls_tts_asset FOREIGN KEY (asset_id)
        REFERENCES landslide.landslide_meteorological_assets (asset_id),
    CONSTRAINT ck_ls_tts_period CHECK (
        period_class IN ('PRE_EVENT_ANTECEDENT', 'EVENT_PERIOD', 'POST_EVENT_CONTEXT')
        AND (precipitation_mm IS NULL OR precipitation_mm >= 0)
    )
);

GRANT SELECT ON landslide.landslide_trigger_time_series TO afet360_app;

CREATE TABLE landslide.landslide_antecedent_features (
    feature_id VARCHAR(128) NOT NULL,
    episode_id VARCHAR(64) NOT NULL,
    asset_id VARCHAR(128) NOT NULL,
    data_origin VARCHAR(24) NOT NULL DEFAULT 'DERIVED',
    reference_cutoff_utc TIMESTAMP WITH TIME ZONE NOT NULL,
    window_label VARCHAR(24) NOT NULL,
    window_start_utc TIMESTAMP WITH TIME ZONE NOT NULL,
    window_end_utc TIMESTAMP WITH TIME ZONE NOT NULL,
    expected_hours INTEGER NOT NULL,
    valid_hours INTEGER NOT NULL,
    missing_hours INTEGER NOT NULL,
    completeness_fraction DOUBLE PRECISION NOT NULL,
    precip_sum_mm DOUBLE PRECISION,
    max_hourly_precip_mm DOUBLE PRECISION,
    window_status VARCHAR(32) NOT NULL,
    as_of_eligible BOOLEAN NOT NULL DEFAULT FALSE,
    details_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_antecedent_features PRIMARY KEY (feature_id),
    CONSTRAINT uq_ls_ant_feat_ep_win UNIQUE (episode_id, asset_id, window_label),
    CONSTRAINT fk_ls_af_episode FOREIGN KEY (episode_id)
        REFERENCES landslide.landslide_rainfall_episodes (episode_id),
    CONSTRAINT fk_ls_af_asset FOREIGN KEY (asset_id)
        REFERENCES landslide.landslide_meteorological_assets (asset_id),
    CONSTRAINT ck_ls_af_integrity CHECK (
        data_origin IN ('OBSERVED', 'DERIVED', 'SYNTHETIC')
        AND window_label IN ('24h', '72h', '7d', '30d', 'event_period')
        AND window_end_utc > window_start_utc
        AND (window_label = 'event_period' OR window_end_utc <= reference_cutoff_utc)
        AND expected_hours > 0
        AND valid_hours >= 0 AND missing_hours >= 0
        AND completeness_fraction >= 0 AND completeness_fraction <= 1
        AND window_status IN ('COMPLETE', 'PARTIAL_BELOW_THRESHOLD', 'NO_VALID_DATA')
    )
);

GRANT SELECT ON landslide.landslide_antecedent_features TO afet360_app;

CREATE TABLE landslide.landslide_spatiotemporal_analysis_runs (
    analysis_run_id VARCHAR(96) NOT NULL,
    data_origin VARCHAR(24) NOT NULL DEFAULT 'DERIVED',
    effective_episode_count INTEGER NOT NULL,
    total_footprint_count INTEGER NOT NULL,
    inferential_status VARCHAR(32) NOT NULL DEFAULT 'EXPLORATORY_NOT_VALIDATED',
    summary_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_st_runs PRIMARY KEY (analysis_run_id),
    CONSTRAINT ck_ls_st_run_integrity CHECK (
        data_origin IN ('OBSERVED', 'DERIVED', 'SYNTHETIC')
        AND effective_episode_count >= 0
        AND total_footprint_count >= 0
        AND inferential_status IN ('EXPLORATORY_NOT_VALIDATED', 'NOT_VALIDATED')
    )
);

GRANT SELECT ON landslide.landslide_spatiotemporal_analysis_runs TO afet360_app;

CREATE TABLE landslide.landslide_model_readiness_assessments (
    assessment_id VARCHAR(96) NOT NULL,
    overall_readiness VARCHAR(32) NOT NULL,
    model_status VARCHAR(32) NOT NULL DEFAULT 'MODEL_NOT_TRAINED',
    negative_label_count INTEGER NOT NULL DEFAULT 0,
    passed_dimensions INTEGER NOT NULL,
    partial_dimensions INTEGER NOT NULL,
    blocked_dimensions INTEGER NOT NULL,
    dimensions_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    assessed_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_landslide_model_readiness PRIMARY KEY (assessment_id),
    CONSTRAINT ck_ls_mready_fail_closed CHECK (
        overall_readiness IN ('NOT_MODEL_READY', 'BLOCKED')
        AND model_status = 'MODEL_NOT_TRAINED'
        AND negative_label_count = 0
        AND passed_dimensions >= 0 AND partial_dimensions >= 0 AND blocked_dimensions >= 0
    )
);

GRANT SELECT ON landslide.landslide_model_readiness_assessments TO afet360_app;
