-- TSUNAMI-5: Coastal Inundation Readiness & Connected Screening (4 additive tables)
-- Total tsunami tables: 40 + 4 = 44. Zero BYTEA columns. afet360_app SELECT-only.

CREATE TABLE IF NOT EXISTS tsunami.tsunami_inundation_readiness_gates (
    gate_id TEXT PRIMARY KEY,
    required_for_physical_inundation BOOLEAN NOT NULL DEFAULT TRUE,
    satisfied BOOLEAN NOT NULL DEFAULT FALSE,
    status TEXT NOT NULL,
    detail TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_inundation_pilot_blocks (
    pilot_coast_id TEXT PRIMARY KEY,
    province_code TEXT NOT NULL,
    physical_inundation_status TEXT NOT NULL CHECK (
        physical_inundation_status IN ('INUNDATION_MODEL_BLOCKED_INPUTS', 'READY_FOR_PILOT_INUNDATION_RESEARCH')
    ),
    official_hazard_zone BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_hazard_zone = FALSE),
    official_evacuation_zone BOOLEAN NOT NULL DEFAULT FALSE CHECK (official_evacuation_zone = FALSE),
    blocking_reasons_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_connected_screening_runs (
    screening_id TEXT PRIMARY KEY,
    pilot_coast_id TEXT NOT NULL,
    province_code TEXT NOT NULL,
    dem_tile_name TEXT NOT NULL,
    dem_tile_sha256 TEXT NOT NULL,
    product_class TEXT NOT NULL,
    physical_inundation_model_status TEXT NOT NULL,
    is_hydrodynamic_inundation_model BOOLEAN NOT NULL DEFAULT FALSE CHECK (is_hydrodynamic_inundation_model = FALSE),
    is_official_hazard_zone BOOLEAN NOT NULL DEFAULT FALSE CHECK (is_official_hazard_zone = FALSE),
    is_official_evacuation_zone BOOLEAN NOT NULL DEFAULT FALSE CHECK (is_official_evacuation_zone = FALSE),
    dsm_bias_disclosed BOOLEAN NOT NULL DEFAULT TRUE CHECK (dsm_bias_disclosed = TRUE),
    vertical_datum TEXT NOT NULL,
    threshold_m DOUBLE PRECISION NOT NULL CHECK (threshold_m > 0),
    connected_low_land_cells INTEGER NOT NULL CHECK (connected_low_land_cells >= 0),
    connected_low_land_area_km2 DOUBLE PRECISION NOT NULL CHECK (connected_low_land_area_km2 >= 0),
    excluded_disconnected_inland_low_cells INTEGER NOT NULL CHECK (excluded_disconnected_inland_low_cells >= 0),
    excluded_disconnected_inland_low_area_km2 DOUBLE PRECISION NOT NULL CHECK (excluded_disconnected_inland_low_area_km2 >= 0),
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tsunami.tsunami_inundation_sensitivity_design (
    axis_id TEXT PRIMARY KEY,
    axis_name TEXT NOT NULL,
    status TEXT NOT NULL,
    required_inputs_note TEXT NOT NULL,
    created_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

GRANT SELECT ON
    tsunami.tsunami_inundation_readiness_gates,
    tsunami.tsunami_inundation_pilot_blocks,
    tsunami.tsunami_connected_screening_runs,
    tsunami.tsunami_inundation_sensitivity_design
TO afet360_app;
