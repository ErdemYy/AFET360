-- TSUNAMI-7: Sea-Level Monitoring & Early-Warning Integration Readiness (4 additive tables)
-- Total tsunami tables: 48 + 4 = 52. Zero BYTEA columns. afet360_app SELECT-only.

CREATE TABLE IF NOT EXISTS tsunami.tsunami_live_adapter_contracts (
    adapter_id TEXT PRIMARY KEY,
    stream_category TEXT NOT NULL,
    provider TEXT NOT NULL,
    license_and_redistribution TEXT NOT NULL,
    access_status TEXT NOT NULL,
    live_activation_status TEXT NOT NULL DEFAULT 'CONTRACT_ONLY_NOT_ACTIVE' CHECK (
        live_activation_status = 'CONTRACT_ONLY_NOT_ACTIVE'
    ),
    worker_running BOOLEAN NOT NULL DEFAULT FALSE CHECK (worker_running = FALSE),
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_signal_replay_runs (
    replay_id TEXT PRIMARY KEY,
    station_id TEXT NOT NULL,
    event_reference TEXT NOT NULL,
    status TEXT NOT NULL,
    median_sampling_interval_s DOUBLE PRECISION,
    max_positive_residual_m DOUBLE PRECISION,
    min_negative_residual_m DOUBLE PRECISION,
    negative_withdrawals_preserved BOOLEAN NOT NULL DEFAULT TRUE CHECK (negative_withdrawals_preserved = TRUE),
    algorithmic_candidate_is_confirmed_tsunami BOOLEAN NOT NULL DEFAULT FALSE CHECK (algorithmic_candidate_is_confirmed_tsunami = FALSE),
    false_alarm_rate_calibrated BOOLEAN NOT NULL DEFAULT FALSE CHECK (false_alarm_rate_calibrated = FALSE),
    summary_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_official_bulletins (
    message_id TEXT PRIMARY KEY,
    issuing_authority TEXT NOT NULL CHECK (STRPOS(LOWER(issuing_authority), 'afet360') = 0),
    issue_time_utc TIMESTAMPTZ NOT NULL,
    event_time_utc TIMESTAMPTZ NOT NULL,
    revision_version TEXT NOT NULL,
    update_or_cancellation TEXT NOT NULL CHECK (
        update_or_cancellation IN ('INITIAL', 'UPDATE', 'CANCELLATION', 'FINAL')
    ),
    affected_region TEXT NOT NULL,
    official_status TEXT NOT NULL CHECK (
        official_status IN ('INFORMATION', 'ADVISORY', 'WATCH', 'WARNING', 'CANCELLED')
    ),
    source_provenance TEXT NOT NULL,
    expiry_utc TIMESTAMPTZ NOT NULL,
    ingestion_latency_s DOUBLE PRECISION NOT NULL CHECK (ingestion_latency_s >= 0),
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_monitoring_readiness_status (
    readiness_id TEXT PRIMARY KEY,
    live_integration_status TEXT NOT NULL DEFAULT 'CONTRACT_ONLY_NOT_ACTIVE' CHECK (
        live_integration_status = 'CONTRACT_ONLY_NOT_ACTIVE'
    ),
    live_workers_active BOOLEAN NOT NULL DEFAULT FALSE CHECK (live_workers_active = FALSE),
    official_tsunami_warning BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_tsunami_warning = FALSE),
    notes TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

GRANT SELECT ON
    tsunami.tsunami_live_adapter_contracts,
    tsunami.tsunami_signal_replay_runs,
    tsunami.tsunami_official_bulletins,
    tsunami.tsunami_monitoring_readiness_status
TO afet360_app;
