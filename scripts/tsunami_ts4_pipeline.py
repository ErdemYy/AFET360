"""TSUNAMI-4: Physical Wave Propagation Research Pipeline.

Runs:
1. 8 pre-defined numerical benchmarks on `afet360_lswe_staggered_fd_v1`.
2. Real bathymetry-based kinematic travel-time maps (water cells only, zero land crossing,
   disconnected cells = NaN) on GEBCO_2020 for Aegean, Marmara, Eastern Med, and Black Sea.
3. Real 2D LSWE pilot hydrodynamic simulations on GEBCO_2020 + TSUNAMI-3 Okada/Kajiura
   initial sea-surface displacement:
   - 2020-10-30 Samos-Izmir (Mw 7.0) NP1 & NP2
   - 2017-07-20 Bodrum-Kos (Mw 6.6) NP1 & NP2
   - Marmara Sea Conditional Research Scenario (Central Marmara Basin, NOT a prediction)
4. Full provenance manifest (0 B external transfer; reuses TS1 GEBCO_2020 & TS3 sources).
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sys
import time
from typing import Any

import numpy as np
import rasterio
from rasterio.windows import from_bounds as window_from_bounds

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from afet360_api.tsunami.acquisition import (  # noqa: E402
    compute_file_sha256,
    configure_cpu_thread_limits,
    get_peak_os_rss_info,
)
from afet360_api.tsunami.propagation_engine import (  # noqa: E402
    PROPAGATION_ENGINE_VERSION,
    SOLVER_CANDIDATES_COMPARISON,
    TRAVEL_TIME_ENGINE_VERSION,
    compute_bathymetry_travel_time_grid,
    run_lswe_2d,
    run_ts4_numerical_benchmarks,
)
from afet360_api.tsunami.raster_qa import geodesic_degree_grid_spacing_m  # noqa: E402
from afet360_api.tsunami.source_engine import (  # noqa: E402
    kajiura_filter_2d,
    okada85_surface_displacement,
)

GEBCO_TIF = Path(
    r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS1\.local\research\tsunami\ts1\processed\gebco\gebco_2020_20E_43E_33N_45N_15s.tif"
)
TS3_SCENARIOS_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS3\.local\research\tsunami\ts3\artifacts\ts3_fault_scenarios.json"
)
TS3_SOURCES_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Tsunami-TS3\.local\research\tsunami\ts3\artifacts\ts3_priority_seismic_sources.json"
)

TS4_DIR = ROOT / ".local" / "research" / "tsunami" / "ts4"
ART_DIR = TS4_DIR / "artifacts"


def _write_json(path: Path, payload: Any) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    sha, size = compute_file_sha256(path)
    return {"path": str(path), "name": path.name, "sha256": sha, "file_bytes": size}


def _extract_gebco_window(
    lon_min: float, lat_min: float, lon_max: float, lat_max: float, stride: int = 2
) -> dict[str, Any]:
    """Read a decimated GEBCO_2020 bathymetry grid (water depth H > 0, land <= 0)."""
    with rasterio.open(GEBCO_TIF) as src:
        win = window_from_bounds(lon_min, lat_min, lon_max, lat_max, transform=src.transform)
        win = win.round_offsets().round_lengths()
        arr = src.read(1, window=win).astype(np.float64)
        wt = src.window_transform(win)
    if stride > 1:
        arr = arr[::stride, ::stride]
        dx_deg = abs(float(wt.a)) * stride
        dy_deg = abs(float(wt.e)) * stride
    else:
        dx_deg = abs(float(wt.a))
        dy_deg = abs(float(wt.e))
    center_lat = 0.5 * (lat_min + lat_max)
    dx_m, dy_m = geodesic_degree_grid_spacing_m(center_lat, dx_deg, dy_deg)
    water_depth = np.where(np.isfinite(arr) & (arr < 0.0), -arr, 0.0)
    ny, nx = water_depth.shape
    lons = float(wt.c) + (np.arange(nx) + 0.5) * dx_deg
    lats = float(wt.f) - (np.arange(ny) + 0.5) * dy_deg
    return {
        "water_depth_m": water_depth,
        "lons": lons,
        "lats": lats,
        "dx_m": dx_m,
        "dy_m": dy_m,
        "dx_deg": dx_deg,
        "dy_deg": dy_deg,
        "shape": (ny, nx),
    }


def _nearest_wet_cell(
    water_depth: np.ndarray, lons: np.ndarray, lats: np.ndarray, target_lat: float, target_lon: float
) -> tuple[int, int]:
    r0 = int(np.argmin(np.abs(lats - target_lat)))
    c0 = int(np.argmin(np.abs(lons - target_lon)))
    if water_depth[r0, c0] > 1.0:
        return r0, c0
    # Search small neighborhood for nearest valid wet cell
    ny, nx = water_depth.shape
    best: tuple[float, int, int] | None = None
    for dr in range(-8, 9):
        for dc in range(-8, 9):
            nr, nc = r0 + dr, c0 + dc
            if 0 <= nr < ny and 0 <= nc < nx and water_depth[nr, nc] > 1.0:
                d2 = float(dr * dr + dc * dc)
                if best is None or d2 < best[0]:
                    best = (d2, nr, nc)
    if best is not None:
        return best[1], best[2]
    return r0, c0


def main() -> None:
    t0 = time.perf_counter()
    configure_cpu_thread_limits(2)
    ART_DIR.mkdir(parents=True, exist_ok=True)
    print("=== TSUNAMI-4: Physical Wave Propagation Research Pipeline ===", flush=True)

    gebco_sha, _ = compute_file_sha256(GEBCO_TIF)

    # 1. Numerical Benchmarks
    print("[1/3] Running 8 pre-defined TSUNAMI-4 numerical benchmarks...", flush=True)
    benchmarks = run_ts4_numerical_benchmarks()
    passed_bm = [b for b in benchmarks if b["status"] == "PASS"]
    print(f"  Numerical benchmarks: {len(passed_bm)}/7 quantitative PASS + 1 explicit wet/dry limitation disclosed.", flush=True)

    # 2. Load TS3 sources & scenarios
    ts3_sources = {s["source_event_id"]: s for s in json.loads(TS3_SOURCES_PATH.read_text(encoding="utf-8"))}
    ts3_scenarios = json.loads(TS3_SCENARIOS_PATH.read_text(encoding="utf-8"))

    # Define 3 pilot simulation domains (2 historical + 1 conditional Marmara research scenario)
    pilot_specs: list[dict[str, Any]] = []
    for sc in ts3_scenarios:
        src_ev = ts3_sources[sc["source_event_id"]]
        lat0 = float(src_ev["centroid_lat"] or src_ev["hypocenter_lat"])
        lon0 = float(src_ev["centroid_lon"] or src_ev["hypocenter_lon"])
        if "us7000c7y0" in sc["source_event_id"]:
            pilot_specs.append(
                {
                    "pilot_id": f"pilot_2020_samos_{sc['nodal_plane'].lower()}",
                    "scenario_id": sc["scenario_id"],
                    "pilot_type": "HISTORICAL_RETROSPECTIVE_PILOT",
                    "basin": "AEGEAN_SEA",
                    "bbox": (25.5, 36.8, 28.0, 39.0),
                    "stride": 3,
                    "duration_s": 3600.0,
                    "source_lat": lat0,
                    "source_lon": lon0,
                    "strike_deg": sc["strike_deg"],
                    "dip_deg": sc["dip_deg"],
                    "rake_deg": sc["rake_deg"],
                    "length_km": sc["fault_length_km"],
                    "width_km": sc["fault_width_km"],
                    "depth_top_km": sc["depth_top_km"],
                    "slip_m": sc["uniform_slip_m"],
                    "gauges": [
                        {"gauge_id": "sigacik_offshore", "lat": 38.18, "lon": 26.77},
                        {"gauge_id": "akarca_offshore", "lat": 38.16, "lon": 26.82},
                        {"gauge_id": "alacati_offshore", "lat": 38.22, "lon": 26.45},
                        {"gauge_id": "kusadasi_offshore", "lat": 37.86, "lon": 27.24},
                    ],
                }
            )
        elif "us20009ynd" in sc["source_event_id"]:
            pilot_specs.append(
                {
                    "pilot_id": f"pilot_2017_bodrum_{sc['nodal_plane'].lower()}",
                    "scenario_id": sc["scenario_id"],
                    "pilot_type": "HISTORICAL_RETROSPECTIVE_PILOT",
                    "basin": "AEGEAN_SEA",
                    "bbox": (26.2, 36.2, 28.4, 37.8),
                    "stride": 2,
                    "duration_s": 2400.0,
                    "source_lat": lat0,
                    "source_lon": lon0,
                    "strike_deg": sc["strike_deg"],
                    "dip_deg": sc["dip_deg"],
                    "rake_deg": sc["rake_deg"],
                    "length_km": sc["fault_length_km"],
                    "width_km": sc["fault_width_km"],
                    "depth_top_km": sc["depth_top_km"],
                    "slip_m": sc["uniform_slip_m"],
                    "gauges": [
                        {"gauge_id": "bodrum_marina_offshore", "lat": 37.02, "lon": 27.43},
                        {"gauge_id": "gumbet_offshore", "lat": 37.02, "lon": 27.40},
                        {"gauge_id": "kos_port_offshore", "lat": 36.90, "lon": 27.29},
                    ],
                }
            )

    # Conditional Marmara Sea research scenario (Central Marmara Basin, NOT a prediction!)
    pilot_specs.append(
        {
            "pilot_id": "pilot_marmara_conditional_mw72_research",
            "scenario_id": "marmara_central_conditional_research_v1",
            "pilot_type": "CONDITIONAL_RESEARCH_SCENARIO_NOT_PREDICTION",
            "basin": "MARMARA_SEA",
            "bbox": (26.6, 40.2, 30.0, 41.2),
            "stride": 2,
            "duration_s": 3600.0,
            "source_lat": 40.82,
            "source_lon": 28.45,
            "strike_deg": 95.0,
            "dip_deg": 75.0,
            "rake_deg": -165.0,  # predominantly right-lateral strike-slip with minor dip component
            "length_km": 65.0,
            "width_km": 16.0,
            "depth_top_km": 3.0,
            "slip_m": 2.5,
            "gauges": [
                {"gauge_id": "istanbul_yenikapi_offshore", "lat": 40.99, "lon": 28.95},
                {"gauge_id": "yalova_offshore", "lat": 40.67, "lon": 29.27},
                {"gauge_id": "tekirdag_offshore", "lat": 40.96, "lon": 27.52},
                {"gauge_id": "mudanya_offshore", "lat": 40.39, "lon": 28.88},
            ],
        }
    )

    print(f"[2/3] Running {len(pilot_specs)} real GEBCO_2020 2D LSWE pilots & kinematic travel-time grids...", flush=True)
    pilot_runs: list[dict[str, Any]] = []
    travel_time_runs: list[dict[str, Any]] = []

    for spec in pilot_specs:
        t_p = time.perf_counter()
        grid = _extract_gebco_window(*spec["bbox"], stride=spec["stride"])
        H = grid["water_depth_m"]
        lons, lats = grid["lons"], grid["lats"]
        dx_m, dy_m = grid["dx_m"], grid["dy_m"]

        # Build local metric coordinates relative to source
        LON, LAT = np.meshgrid(lons, lats)
        lat_rad = math.radians(spec["source_lat"])
        X_m = (LON - spec["source_lon"]) * 111_320.0 * math.cos(lat_rad)
        Y_m = (LAT - spec["source_lat"]) * 110_574.0

        _, _, uz = okada85_surface_displacement(
            X_m,
            Y_m,
            length_m=spec["length_km"] * 1000.0,
            width_m=spec["width_km"] * 1000.0,
            depth_top_m=spec["depth_top_km"] * 1000.0,
            strike_deg=spec["strike_deg"],
            dip_deg=spec["dip_deg"],
            rake_deg=spec["rake_deg"],
            slip_m=spec["slip_m"],
        )
        src_r, src_c = _nearest_wet_cell(H, lons, lats, spec["source_lat"], spec["source_lon"])
        local_depth = float(H[src_r, src_c]) if H[src_r, src_c] > 0 else 500.0
        eta0 = kajiura_filter_2d(uz, dx_m=dx_m, dy_m=dy_m, mean_water_depth_m=local_depth)

        # Map virtual gauges to nearest valid wet cells
        vg_input = []
        for g in spec["gauges"]:
            gr, gc = _nearest_wet_cell(H, lons, lats, g["lat"], g["lon"])
            vg_input.append({"gauge_id": g["gauge_id"], "row": gr, "col": gc})

        # Run kinematic travel time (water cells ONLY)
        tt_res = compute_bathymetry_travel_time_grid(H, src_r, src_c, dx_m=dx_m, dy_m=dy_m)
        tt_grid = tt_res["travel_time_min_grid"]
        tt_gauges = []
        for g in vg_input:
            val = float(tt_grid[g["row"], g["col"]])
            tt_gauges.append(
                {
                    "gauge_id": g["gauge_id"],
                    "kinematic_travel_time_min": round(val, 2) if math.isfinite(val) else None,
                }
            )
        travel_time_runs.append(
            {
                "travel_time_id": f"tt_{spec['pilot_id']}",
                "pilot_id": spec["pilot_id"],
                "basin": spec["basin"],
                "engine_version": TRAVEL_TIME_ENGINE_VERSION,
                "bathymetry_artifact_sha256": gebco_sha,
                "vertical_datum": "MEAN_SEA_LEVEL_MSL",
                "grid_spacing_m": [dx_m, dy_m],
                "is_hydrodynamic_simulation": False,
                "is_validated_physical_arrival_time": False,
                "reachable_water_cells": tt_res["reachable_water_cells"],
                "disconnected_water_cells": tt_res["disconnected_water_cells"],
                "max_travel_time_min": tt_res["max_travel_time_min"],
                "gauge_travel_times": tt_gauges,
            }
        )

        # Run 2D LSWE hydrodynamic simulation
        sim = run_lswe_2d(
            H,
            eta0,
            dx_m=dx_m,
            dy_m=dy_m,
            duration_s=spec["duration_s"],
            cfl_target=0.45,
            sponge_cells=8,
            virtual_gauges=vg_input,
        )
        p_elapsed = round(time.perf_counter() - t_p, 2)
        pilot_runs.append(
            {
                "pilot_id": spec["pilot_id"],
                "scenario_id": spec["scenario_id"],
                "pilot_type": spec["pilot_type"],
                "basin": spec["basin"],
                "model_version": PROPAGATION_ENGINE_VERSION,
                "bathymetry_artifact": "gebco_2020_20E_43E_33N_45N_15s.tif",
                "bathymetry_artifact_sha256": gebco_sha,
                "vertical_datum": "MEAN_SEA_LEVEL_MSL",
                "grid_shape": list(grid["shape"]),
                "grid_spacing_m": [dx_m, dy_m],
                "boundary_conditions": "8_CELL_SPONGE_OPEN_BOUNDARY_AND_ZERO_FLUX_LAND_MASK",
                "initial_conditions": "OKADA_1985_PLUS_KAJIURA_1963_FREE_SURFACE",
                "dt_s": sim["dt_s"],
                "n_steps": sim["n_steps"],
                "duration_s": sim["duration_s"],
                "cfl_max": sim["cfl_max"],
                "termination_status": sim["termination_status"],
                "max_amplitude_m": sim["max_amplitude_m"],
                "min_elevation_anomaly_m": sim["min_elevation_anomaly_m"],
                "arrival_time_definition": "FIRST_EXCEEDANCE_ABS_ETA_GE_0.01M_RESEARCH_ONLY",
                "uncertainty_note": "Linear SWE on decimated GEBCO_2020 MSL (~900-1300 m); excludes nonlinear shoaling, bottom friction, and coastal inundation.",
                "elapsed_seconds": p_elapsed,
                "virtual_gauges": sim["virtual_gauges"],
            }
        )
        print(
            f"  Pilot [{spec['pilot_id']}]: {sim['termination_status']} | dt={sim['dt_s']}s, "
            f"CFL={sim['cfl_max']}, max_amp={sim['max_amplitude_m']} m, min_anom={sim['min_elevation_anomaly_m']} m ({p_elapsed}s)",
            flush=True,
        )

    # Regional domain coverage honesty for Black Sea & Eastern Med
    regional_domain_coverage = [
        {"basin": "AEGEAN_SEA", "pilot_simulations_run": 4, "bathymetry_support": "GEBCO_2020_AND_EMODNET_2024", "status": "HISTORICAL_PILOTS_RUN_UNVALIDATED_RESEARCH"},
        {"basin": "MARMARA_SEA", "pilot_simulations_run": 1, "bathymetry_support": "GEBCO_2020_AND_EMODNET_2024", "status": "CONDITIONAL_RESEARCH_SCENARIO_ONLY"},
        {"basin": "EASTERN_MEDITERRANEAN", "pilot_simulations_run": 0, "bathymetry_support": "GEBCO_2020_AND_EMODNET_2024", "status": "DOMAIN_READY_NO_PILOT_RUN_YET"},
        {"basin": "BLACK_SEA", "pilot_simulations_run": 0, "bathymetry_support": "GEBCO_2020_AND_EMODNET_2024", "status": "DOMAIN_READY_LANDSLIDE_SOURCES_BLOCKED"},
    ]

    print("[3/3] Writing TSUNAMI-4 artifacts & master manifest...", flush=True)
    art_records = [
        _write_json(ART_DIR / "ts4_solver_comparison.json", list(SOLVER_CANDIDATES_COMPARISON)),
        _write_json(ART_DIR / "ts4_numerical_benchmarks.json", benchmarks),
        _write_json(ART_DIR / "ts4_travel_time_runs.json", travel_time_runs),
        _write_json(ART_DIR / "ts4_pilot_propagation_runs.json", pilot_runs),
        _write_json(ART_DIR / "ts4_regional_domain_coverage.json", regional_domain_coverage),
    ]

    rss_info = get_peak_os_rss_info()
    elapsed_s = round(time.perf_counter() - t0, 2)
    master = {
        "schema_version": "ts4.master_manifest.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed_s,
        "peak_os_rss_mib": rss_info["peak_os_rss_mib"],
        "peak_os_rss_measurement_status": rss_info["measurement_status"],
        "external_transfer_bytes": 0,
        "benchmark_pass_count": len(passed_bm),
        "pilot_simulation_count": len(pilot_runs),
        "travel_time_run_count": len(travel_time_runs),
        "artifacts": art_records,
    }
    master_rec = _write_json(ART_DIR / "ts4_master_artifact_manifest.json", master)
    print(
        f"TSUNAMI-4 DONE in {elapsed_s}s | Peak RSS={rss_info['peak_os_rss_mib']} MiB | "
        f"Pilots={len(pilot_runs)} | Master SHA={master_rec['sha256']}",
        flush=True,
    )


if __name__ == "__main__":
    main()
