-- TSUNAMI-2: Historical Tsunami Inventory, Field Surveys & Sea-Level Observations (6 additive tables)
-- Total tsunami tables: 24 + 6 = 30. Zero BYTEA columns. afet360_app SELECT-only.

CREATE TABLE IF NOT EXISTS tsunami.tsunami_reconciliation_candidates (
    reconciliation_id TEXT PRIMARY KEY,
    primary_event_id TEXT NOT NULL,
    secondary_source_id TEXT NOT NULL,
    secondary_record_id TEXT NOT NULL,
    match_basis TEXT NOT NULL,
    auto_merged BOOLEAN NOT NULL DEFAULT FALSE CHECK (auto_merged = FALSE),
    requires_human_scientific_review BOOLEAN NOT NULL DEFAULT TRUE,
    provenance_note TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_field_survey_records (
    survey_record_id TEXT PRIMARY KEY,
    event_reference TEXT NOT NULL,
    event_year INTEGER NOT NULL,
    citation TEXT NOT NULL,
    doi TEXT NOT NULL,
    license TEXT NOT NULL,
    license_allows_data_extraction BOOLEAN NOT NULL DEFAULT FALSE,
    extraction_level TEXT NOT NULL CHECK (
        extraction_level IN ('OPEN_LICENSE_VERIFIED_SUMMARY_TABLE', 'METADATA_REFERENCE_ONLY')
    ),
    location_name TEXT NOT NULL,
    province_code TEXT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    runup_m DOUBLE PRECISION,
    inundation_distance_m DOUBLE PRECISION,
    inundation_depth_m DOUBLE PRECISION,
    observed_arrival_min DOUBLE PRECISION,
    wave_height_m DOUBLE PRECISION,
    tide_gauge_available BOOLEAN NOT NULL DEFAULT FALSE,
    measurement_uncertainty_note TEXT NOT NULL,
    digitized_from_figure BOOLEAN NOT NULL DEFAULT FALSE CHECK (digitized_from_figure = FALSE),
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_sea_level_stations (
    station_id TEXT PRIMARY KEY,
    provider_station_id TEXT NOT NULL,
    source_id TEXT NOT NULL,
    name TEXT NOT NULL,
    country_code TEXT NOT NULL DEFAULT '',
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    sampling_resolution TEXT NOT NULL,
    sampling_interval_s DOUBLE PRECISION NOT NULL CHECK (sampling_interval_s > 0),
    sampling_resolution_sufficient_for_tsunami BOOLEAN NOT NULL DEFAULT FALSE,
    station_datum TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_sea_level_series_meta (
    series_id TEXT PRIMARY KEY,
    station_id TEXT NOT NULL REFERENCES tsunami.tsunami_sea_level_stations(station_id),
    event_id TEXT,
    start_utc TIMESTAMPTZ NOT NULL,
    end_utc TIMESTAMPTZ NOT NULL,
    sampling_interval_s DOUBLE PRECISION NOT NULL CHECK (sampling_interval_s > 0),
    sampling_resolution_sufficient_for_tsunami BOOLEAN NOT NULL DEFAULT FALSE,
    negative_withdrawals_preserved BOOLEAN NOT NULL DEFAULT TRUE CHECK (negative_withdrawals_preserved = TRUE),
    station_datum TEXT NOT NULL,
    qc_summary_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_sea_level_observations (
    observation_id TEXT PRIMARY KEY,
    series_id TEXT NOT NULL REFERENCES tsunami.tsunami_sea_level_series_meta(series_id),
    observed_at_utc TIMESTAMPTZ NOT NULL,
    raw_sea_level_m DOUBLE PRECISION,
    predicted_astronomical_tide_m DOUBLE PRECISION,
    detrended_sea_level_m DOUBLE PRECISION,
    residual_sea_level_anomaly_m DOUBLE PRECISION,
    tsunami_signal_m DOUBLE PRECISION,
    missing_observation BOOLEAN NOT NULL DEFAULT FALSE,
    quality_flag TEXT NOT NULL CHECK (quality_flag IN ('GOOD', 'SUSPECT', 'MISSING', 'UNVERIFIED_RAW')),
    station_datum TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_historical_atlas_summary (
    summary_id TEXT PRIMARY KEY,
    schema_version TEXT NOT NULL,
    total_regional_source_events INTEGER NOT NULL CHECK (total_regional_source_events >= 0),
    verified_unique_tsunami_event_count INTEGER NOT NULL CHECK (verified_unique_tsunami_event_count >= 0),
    uncertain_or_unverified_event_count INTEGER NOT NULL CHECK (uncertain_or_unverified_event_count >= 0),
    turkey_coastal_impact_verified_event_count INTEGER NOT NULL CHECK (turkey_coastal_impact_verified_event_count >= 0),
    total_regional_runup_observations INTEGER NOT NULL CHECK (total_regional_runup_observations >= 0),
    turkey_runup_observations INTEGER NOT NULL CHECK (turkey_runup_observations >= 0),
    auto_merged_count INTEGER NOT NULL DEFAULT 0 CHECK (auto_merged_count = 0),
    negative_tsunami_label_count INTEGER NOT NULL DEFAULT 0 CHECK (negative_tsunami_label_count = 0),
    earliest_event_year INTEGER,
    latest_event_year INTEGER,
    summary_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

GRANT SELECT ON
    tsunami.tsunami_reconciliation_candidates,
    tsunami.tsunami_field_survey_records,
    tsunami.tsunami_sea_level_stations,
    tsunami.tsunami_sea_level_series_meta,
    tsunami.tsunami_sea_level_observations,
    tsunami.tsunami_historical_atlas_summary
TO afet360_app;
