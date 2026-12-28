-- TSUNAMI-3: Seismic & Non-Seismic Source Characterization (5 additive tables)
-- Total tsunami tables: 30 + 5 = 35. Zero BYTEA columns. afet360_app SELECT-only.

CREATE TABLE IF NOT EXISTS tsunami.tsunami_seismic_sources (
    source_event_id TEXT PRIMARY KEY,
    provider_id TEXT NOT NULL,
    provider_event_id TEXT NOT NULL,
    origin_time_utc TIMESTAMPTZ NOT NULL,
    place TEXT NOT NULL,
    mechanism_class TEXT NOT NULL CHECK (
        mechanism_class IN ('SUBMARINE_EARTHQUAKE', 'SUBMARINE_LANDSLIDE', 'VOLCANIC_TSUNAMI', 'METEOTSUNAMI')
    ),
    moment_magnitude_mw DOUBLE PRECISION NOT NULL CHECK (moment_magnitude_mw >= 0 AND moment_magnitude_mw <= 10),
    seismic_moment_m0_nm DOUBLE PRECISION NOT NULL CHECK (seismic_moment_m0_nm > 0),
    hypocenter_lat DOUBLE PRECISION NOT NULL,
    hypocenter_lon DOUBLE PRECISION NOT NULL,
    hypocenter_depth_km DOUBLE PRECISION NOT NULL CHECK (hypocenter_depth_km >= 0),
    centroid_lat DOUBLE PRECISION,
    centroid_lon DOUBLE PRECISION,
    centroid_depth_km DOUBLE PRECISION,
    nodal_plane_1_json JSONB,
    nodal_plane_2_json JSONB,
    moment_tensor_json JSONB,
    fault_length_km DOUBLE PRECISION,
    fault_width_km DOUBLE PRECISION,
    uniform_slip_m DOUBLE PRECISION,
    slip_is_empirical_uniform_not_measured BOOLEAN NOT NULL DEFAULT TRUE,
    magnitude_only_tsunami_probability_prohibited BOOLEAN NOT NULL DEFAULT TRUE CHECK (magnitude_only_tsunami_probability_prohibited = TRUE),
    mechanism_uncertainty_note TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_fault_scenarios (
    scenario_id TEXT PRIMARY KEY,
    source_event_id TEXT NOT NULL REFERENCES tsunami.tsunami_seismic_sources(source_event_id),
    event_label TEXT NOT NULL,
    nodal_plane TEXT NOT NULL CHECK (nodal_plane IN ('NP1', 'NP2')),
    strike_deg DOUBLE PRECISION NOT NULL CHECK (strike_deg >= 0 AND strike_deg <= 360),
    dip_deg DOUBLE PRECISION NOT NULL CHECK (dip_deg > 0 AND dip_deg <= 90),
    rake_deg DOUBLE PRECISION NOT NULL CHECK (rake_deg >= -180 AND rake_deg <= 180),
    depth_top_km DOUBLE PRECISION NOT NULL CHECK (depth_top_km >= 0),
    fault_length_km DOUBLE PRECISION NOT NULL CHECK (fault_length_km > 0),
    fault_width_km DOUBLE PRECISION NOT NULL CHECK (fault_width_km > 0),
    uniform_slip_m DOUBLE PRECISION NOT NULL CHECK (uniform_slip_m > 0),
    selected_as_true_fault_plane BOOLEAN NOT NULL DEFAULT FALSE,
    slip_is_empirical_uniform_not_measured BOOLEAN NOT NULL DEFAULT TRUE,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_deformation_runs (
    run_id TEXT PRIMARY KEY,
    scenario_id TEXT NOT NULL REFERENCES tsunami.tsunami_fault_scenarios(scenario_id),
    engine_version TEXT NOT NULL,
    okada_max_uplift_m DOUBLE PRECISION NOT NULL,
    okada_min_subsidence_m DOUBLE PRECISION NOT NULL,
    tanioka_satake_3pct_slope_max_abs_m DOUBLE PRECISION NOT NULL,
    kajiura_water_depth_m DOUBLE PRECISION NOT NULL CHECK (kajiura_water_depth_m >= 0),
    kajiura_max_eta_m DOUBLE PRECISION NOT NULL,
    kajiura_min_eta_m DOUBLE PRECISION NOT NULL,
    initial_potential_energy_proxy_j_per_rho_g DOUBLE PRECISION NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_source_sensitivity_runs (
    sensitivity_id TEXT PRIMARY KEY,
    scenario_id TEXT NOT NULL REFERENCES tsunami.tsunami_fault_scenarios(scenario_id),
    perturbation TEXT NOT NULL,
    kajiura_max_eta_m DOUBLE PRECISION NOT NULL,
    kajiura_min_eta_m DOUBLE PRECISION NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_nonseismic_source_gaps (
    gap_id TEXT PRIMARY KEY,
    basin TEXT NOT NULL,
    mechanism_class TEXT NOT NULL CHECK (
        mechanism_class IN ('SUBMARINE_LANDSLIDE', 'VOLCANIC_TSUNAMI', 'METEOTSUNAMI')
    ),
    open_bathymetry_available BOOLEAN NOT NULL DEFAULT FALSE,
    geotechnical_parameters_available BOOLEAN NOT NULL DEFAULT FALSE,
    physical_source_magnitude_fabricated BOOLEAN NOT NULL DEFAULT FALSE CHECK (physical_source_magnitude_fabricated = FALSE),
    readiness_status TEXT NOT NULL,
    note TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

GRANT SELECT ON
    tsunami.tsunami_seismic_sources,
    tsunami.tsunami_fault_scenarios,
    tsunami.tsunami_deformation_runs,
    tsunami.tsunami_source_sensitivity_runs,
    tsunami.tsunami_nonseismic_source_gaps
TO afet360_app;
