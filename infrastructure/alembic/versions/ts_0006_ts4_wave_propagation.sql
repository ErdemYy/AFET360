-- TSUNAMI-4: Physical Wave Propagation Research (5 additive tables)
-- Total tsunami tables: 35 + 5 = 40. Zero BYTEA columns. afet360_app SELECT-only.

CREATE TABLE IF NOT EXISTS tsunami.tsunami_numerical_benchmarks (
    benchmark_id TEXT PRIMARY KEY,
    solver_version TEXT NOT NULL,
    status TEXT NOT NULL,
    tolerance TEXT,
    metrics_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    operational_turkey_validation BOOLEAN NOT NULL DEFAULT FALSE CHECK (operational_turkey_validation = FALSE),
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_travel_time_runs (
    travel_time_id TEXT PRIMARY KEY,
    pilot_id TEXT NOT NULL,
    basin TEXT NOT NULL,
    engine_version TEXT NOT NULL,
    bathymetry_artifact_sha256 TEXT NOT NULL,
    vertical_datum TEXT NOT NULL,
    is_hydrodynamic_simulation BOOLEAN NOT NULL DEFAULT FALSE CHECK (is_hydrodynamic_simulation = FALSE),
    is_validated_physical_arrival_time BOOLEAN NOT NULL DEFAULT FALSE CHECK (is_validated_physical_arrival_time = FALSE),
    reachable_water_cells INTEGER NOT NULL CHECK (reachable_water_cells >= 0),
    disconnected_water_cells INTEGER NOT NULL CHECK (disconnected_water_cells >= 0),
    max_travel_time_min DOUBLE PRECISION,
    gauge_travel_times_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_propagation_runs (
    pilot_id TEXT PRIMARY KEY,
    scenario_id TEXT NOT NULL,
    pilot_type TEXT NOT NULL,
    basin TEXT NOT NULL,
    model_version TEXT NOT NULL,
    bathymetry_artifact TEXT NOT NULL,
    bathymetry_artifact_sha256 TEXT NOT NULL,
    vertical_datum TEXT NOT NULL,
    grid_shape_json JSONB NOT NULL,
    grid_spacing_m_json JSONB NOT NULL,
    boundary_conditions TEXT NOT NULL,
    initial_conditions TEXT NOT NULL,
    dt_s DOUBLE PRECISION NOT NULL CHECK (dt_s > 0),
    n_steps INTEGER NOT NULL CHECK (n_steps > 0),
    duration_s DOUBLE PRECISION NOT NULL CHECK (duration_s > 0),
    cfl_max DOUBLE PRECISION NOT NULL,
    termination_status TEXT NOT NULL,
    max_amplitude_m DOUBLE PRECISION NOT NULL,
    min_elevation_anomaly_m DOUBLE PRECISION NOT NULL,
    arrival_time_definition TEXT NOT NULL,
    uncertainty_note TEXT NOT NULL,
    elapsed_seconds DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_virtual_gauge_outputs (
    gauge_output_id TEXT PRIMARY KEY,
    pilot_id TEXT NOT NULL REFERENCES tsunami.tsunami_propagation_runs(pilot_id),
    gauge_id TEXT NOT NULL,
    water_depth_m DOUBLE PRECISION NOT NULL,
    max_amplitude_m DOUBLE PRECISION NOT NULL,
    min_elevation_anomaly_m DOUBLE PRECISION NOT NULL,
    first_arrival_1cm_threshold_min DOUBLE PRECISION,
    arrival_time_definition TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_regional_domain_coverage (
    basin TEXT PRIMARY KEY,
    pilot_simulations_run INTEGER NOT NULL CHECK (pilot_simulations_run >= 0),
    bathymetry_support TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

GRANT SELECT ON
    tsunami.tsunami_numerical_benchmarks,
    tsunami.tsunami_travel_time_runs,
    tsunami.tsunami_propagation_runs,
    tsunami.tsunami_virtual_gauge_outputs,
    tsunami.tsunami_regional_domain_coverage
TO afet360_app;
