"""TSUNAMI-3: Controlled Seismic Source Mechanism Acquisition (USGS ComCat FDSNWS),
Okada (1985) + Tanioka-Satake (1996) + Kajiura (1963) Deformation & Sensitivity Pipeline.

Budget ceiling: <= 50 MiB transfer, CPU-only <= 2 threads, Peak OS RSS <= 2 GiB, strict TLS.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from afet360_api.tsunami.acquisition import (  # noqa: E402
    GIB,
    MIB,
    TsunamiBudgetLedger,
    compute_file_sha256,
    configure_cpu_thread_limits,
    download_streaming_verified,
    get_peak_os_rss_info,
)
from afet360_api.tsunami.source_engine import (  # noqa: E402
    NONSEISMIC_SOURCE_GAP_MATRIX,
    SOURCE_ENGINE_VERSION,
    NodalPlane,
    SeismicSourceRecord,
    empirical_fault_dimensions_and_slip,
    kajiura_filter_2d,
    moment_from_mw,
    okada85_surface_displacement,
    run_okada_analytical_benchmarks,
    tanioka_satake_horizontal_contribution,
)

TS3_DIR = ROOT / ".local" / "research" / "tsunami" / "ts3"
RAW_DIR = TS3_DIR / "raw"
ART_DIR = TS3_DIR / "artifacts"

TS3_LIMITS = {
    "ts3_source_mechanisms": 50 * MIB,
    "total_transfer": 50 * MIB,
    "new_disk": 1 * GIB,
}

# USGS ComCat Public Domain FDSNWS: Regional M >= 6.0 earthquakes (1976-2026) in 33N-45N, 20E-43E
USGS_REGIONAL_M6_URL = (
    "https://earthquake.usgs.gov/fdsnws/event/1/query"
    "?format=geojson&starttime=1976-01-01&endtime=2026-12-31"
    "&minmagnitude=6.0&minlatitude=33.0&maxlatitude=45.0"
    "&minlongitude=20.0&maxlongitude=43.0&orderby=time"
)

# Priority historical tsunamigenic earthquakes with verified USGS moment tensors
PRIORITY_EVENT_IDS = (
    ("us7000c7y0", "2020-10-30 Samos-Izmir (Mw 7.0)", 1200.0),
    ("us20009ynd", "2017-07-20 Bodrum-Kos (Mw 6.6)", 600.0),
)


def _write_json(path: Path, payload: Any) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    sha, size = compute_file_sha256(path)
    return {"path": str(path), "name": path.name, "sha256": sha, "file_bytes": size}


def _extract_usgs_moment_tensor(detail: dict[str, Any]) -> dict[str, Any]:
    """Extract centroid, nodal planes, and moment tensor components from USGS detail GeoJSON."""
    props = detail.get("properties") or {}
    products = props.get("products") or {}
    mt_list = products.get("moment-tensor") or []
    if not mt_list:
        return {}
    mt_props = mt_list[0].get("properties") or {}

    def _flt(key: str) -> float | None:
        v = mt_props.get(key)
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None

    np1 = None
    if _flt("nodal-plane-1-strike") is not None and _flt("nodal-plane-1-dip") is not None and _flt("nodal-plane-1-rake") is not None:
        np1 = NodalPlane(
            plane_label="NP1",
            strike_deg=float(_flt("nodal-plane-1-strike")),  # type: ignore[arg-type]
            dip_deg=max(1.0, float(_flt("nodal-plane-1-dip"))),  # type: ignore[arg-type]
            rake_deg=float(_flt("nodal-plane-1-rake")),  # type: ignore[arg-type]
            selected_as_true_fault_plane=False,
        )
    np2 = None
    if _flt("nodal-plane-2-strike") is not None and _flt("nodal-plane-2-dip") is not None and _flt("nodal-plane-2-rake") is not None:
        np2 = NodalPlane(
            plane_label="NP2",
            strike_deg=float(_flt("nodal-plane-2-strike")),  # type: ignore[arg-type]
            dip_deg=max(1.0, float(_flt("nodal-plane-2-dip"))),  # type: ignore[arg-type]
            rake_deg=float(_flt("nodal-plane-2-rake")),  # type: ignore[arg-type]
            selected_as_true_fault_plane=False,
        )

    tensor: dict[str, float] = {}
    for k in ("tensor-mrr", "tensor-mtt", "tensor-mpp", "tensor-mrt", "tensor-mrp", "tensor-mtp"):
        val = _flt(k)
        if val is not None:
            tensor[k.replace("tensor-", "")] = val

    return {
        "centroid_lat": _flt("derived-latitude") or _flt("sourcetime-latitude"),
        "centroid_lon": _flt("derived-longitude") or _flt("sourcetime-longitude"),
        "centroid_depth_km": _flt("derived-depth") or _flt("depth"),
        "scalar_moment_nm": _flt("scalar-moment"),
        "mw": _flt("derived-magnitude"),
        "np1": np1,
        "np2": np2,
        "tensor": tensor or None,
    }


def main() -> None:
    t0 = time.perf_counter()
    configure_cpu_thread_limits(2)
    TS3_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    ART_DIR.mkdir(parents=True, exist_ok=True)

    ledger = TsunamiBudgetLedger(TS3_DIR / "budget_ledger_ts3.json", TS3_DIR, limits=TS3_LIMITS)
    print("=== TSUNAMI-3: Seismic Source Characterization & Physical Deformation Engine ===", flush=True)

    # 1. Analytical benchmarks first
    print("[1/4] Running Okada (1985), Tanioka-Satake (1996) & Kajiura (1963) analytical benchmarks...", flush=True)
    benchmarks = run_okada_analytical_benchmarks()
    assert all(b["status"] == "PASS" for b in benchmarks), f"Benchmark failed: {benchmarks}"
    print(f"  Analytical benchmarks: {len(benchmarks)}/{len(benchmarks)} PASS.", flush=True)

    # 2. Acquire USGS ComCat Regional M >= 6.0 catalog + Priority Event Moment Tensors
    print("[2/4] Acquiring USGS ComCat regional M>=6.0 catalog & priority moment tensors...", flush=True)
    cat_path = RAW_DIR / "usgs_regional_m6_1976_2026.geojson"
    download_streaming_verified(USGS_REGIONAL_M6_URL, cat_path, "ts3_source_mechanisms", ledger, timeout_s=90.0)
    cat_raw = json.loads(cat_path.read_text(encoding="utf-8"))
    features = cat_raw.get("features", [])
    print(f"  USGS regional M>=6.0 catalog acquired: {len(features)} events.", flush=True)

    priority_records: list[SeismicSourceRecord] = []
    fault_scenarios: list[dict[str, Any]] = []
    deformation_runs: list[dict[str, Any]] = []
    sensitivity_runs: list[dict[str, Any]] = []

    x_grid = np.linspace(-80_000.0, 80_000.0, 81)
    y_grid = np.linspace(-80_000.0, 80_000.0, 81)
    X, Y = np.meshgrid(x_grid, y_grid)

    for usgs_id, label, mean_depth_m in PRIORITY_EVENT_IDS:
        det_url = f"https://earthquake.usgs.gov/fdsnws/event/1/query?eventid={usgs_id}&format=geojson"
        det_path = RAW_DIR / f"usgs_detail_{usgs_id}.geojson"
        download_streaming_verified(det_url, det_path, "ts3_source_mechanisms", ledger, timeout_s=60.0)
        det = json.loads(det_path.read_text(encoding="utf-8"))
        props = det.get("properties") or {}
        coords = (det.get("geometry") or {}).get("coordinates") or [0.0, 0.0, 10.0]
        lon, lat, hypo_depth = float(coords[0]), float(coords[1]), max(0.0, float(coords[2]))
        mt = _extract_usgs_moment_tensor(det)

        mw = float(mt.get("mw") or props.get("mag") or 6.5)
        m0 = float(mt.get("scalar_moment_nm") or moment_from_mw(mw))
        scaling = empirical_fault_dimensions_and_slip(mw)
        origin_ms = props.get("time") or 0
        origin_iso = datetime.fromtimestamp(origin_ms / 1000.0, tz=timezone.utc).isoformat()

        rec = SeismicSourceRecord(
            source_event_id=f"usgs_{usgs_id}",
            provider_id="usgs_comcat_fdsn",
            provider_event_id=usgs_id,
            origin_time_utc=origin_iso,
            place=str(props.get("place") or label),
            moment_magnitude_mw=round(mw, 3),
            seismic_moment_m0_nm=m0,
            hypocenter_lat=lat,
            hypocenter_lon=lon,
            hypocenter_depth_km=round(hypo_depth, 2),
            centroid_lat=mt.get("centroid_lat"),
            centroid_lon=mt.get("centroid_lon"),
            centroid_depth_km=mt.get("centroid_depth_km"),
            hypocenter_equals_centroid_assumed=False,
            nodal_plane_1=mt.get("np1"),
            nodal_plane_2=mt.get("np2"),
            moment_tensor_nm=mt.get("tensor"),
            fault_length_km=scaling["fault_length_km"],
            fault_width_km=scaling["fault_width_km"],
            uniform_slip_m=scaling["uniform_slip_m"],
            slip_is_empirical_uniform_not_measured=True,
            mechanism_uncertainty_note=(
                "Both USGS moment-tensor nodal planes preserved separately without unverified plane selection; "
                "uniform slip scaled via Wells & Coppersmith (1994) is NOT a measured finite-fault slip model."
            ),
        )
        priority_records.append(rec)

        # Evaluate BOTH nodal planes with Okada + Tanioka-Satake + Kajiura
        for np_obj in (rec.nodal_plane_1, rec.nodal_plane_2):
            if np_obj is None:
                continue
            depth_top_km = max(1.0, (rec.centroid_depth_km or rec.hypocenter_depth_km) - 0.5 * scaling["fault_width_km"] * np.sin(np.radians(np_obj.dip_deg)))
            sc_id = f"{rec.source_event_id}_{np_obj.plane_label.lower()}_nominal"
            fault_scenarios.append(
                {
                    "scenario_id": sc_id,
                    "source_event_id": rec.source_event_id,
                    "event_label": label,
                    "nodal_plane": np_obj.plane_label,
                    "strike_deg": np_obj.strike_deg,
                    "dip_deg": np_obj.dip_deg,
                    "rake_deg": np_obj.rake_deg,
                    "depth_top_km": round(float(depth_top_km), 3),
                    "fault_length_km": scaling["fault_length_km"],
                    "fault_width_km": scaling["fault_width_km"],
                    "uniform_slip_m": scaling["uniform_slip_m"],
                    "selected_as_true_fault_plane": False,
                    "slip_is_empirical_uniform_not_measured": True,
                }
            )

            ux, uy, uz = okada85_surface_displacement(
                X,
                Y,
                length_m=scaling["fault_length_km"] * 1000.0,
                width_m=scaling["fault_width_km"] * 1000.0,
                depth_top_m=float(depth_top_km) * 1000.0,
                strike_deg=np_obj.strike_deg,
                dip_deg=np_obj.dip_deg,
                rake_deg=np_obj.rake_deg,
                slip_m=scaling["uniform_slip_m"],
            )
            # Representative 3% regional bathymetric slope sensitivity test for Tanioka-Satake
            ts_add = tanioka_satake_horizontal_contribution(ux, uy, np.full_like(ux, 0.03), np.zeros_like(uy))
            uz_total = uz + ts_add
            eta_kaj = kajiura_filter_2d(uz_total, dx_m=2000.0, dy_m=2000.0, mean_water_depth_m=mean_depth_m)

            deformation_runs.append(
                {
                    "run_id": f"def_{sc_id}",
                    "scenario_id": sc_id,
                    "engine_version": SOURCE_ENGINE_VERSION,
                    "okada_max_uplift_m": round(float(np.max(uz)), 4),
                    "okada_min_subsidence_m": round(float(np.min(uz)), 4),
                    "tanioka_satake_3pct_slope_max_abs_m": round(float(np.max(np.abs(ts_add))), 4),
                    "kajiura_water_depth_m": mean_depth_m,
                    "kajiura_max_eta_m": round(float(np.max(eta_kaj)), 4),
                    "kajiura_min_eta_m": round(float(np.min(eta_kaj)), 4),
                    "initial_potential_energy_proxy_j_per_rho_g": round(
                        float(0.5 * np.sum(eta_kaj * eta_kaj) * (2000.0 * 2000.0)), 2
                    ),
                }
            )

            # Parameter sensitivity: slip +-20% and depth +-2 km
            for sens_label, slip_mult, d_shift in (
                ("slip_minus_20pct", 0.8, 0.0),
                ("slip_plus_20pct", 1.2, 0.0),
                ("depth_minus_2km", 1.0, -2.0),
                ("depth_plus_2km", 1.0, 2.0),
            ):
                _, _, uz_s = okada85_surface_displacement(
                    X,
                    Y,
                    length_m=scaling["fault_length_km"] * 1000.0,
                    width_m=scaling["fault_width_km"] * 1000.0,
                    depth_top_m=max(0.5, float(depth_top_km) + d_shift) * 1000.0,
                    strike_deg=np_obj.strike_deg,
                    dip_deg=np_obj.dip_deg,
                    rake_deg=np_obj.rake_deg,
                    slip_m=scaling["uniform_slip_m"] * slip_mult,
                )
                eta_s = kajiura_filter_2d(uz_s, dx_m=2000.0, dy_m=2000.0, mean_water_depth_m=mean_depth_m)
                sensitivity_runs.append(
                    {
                        "sensitivity_id": f"{sc_id}_{sens_label}",
                        "scenario_id": sc_id,
                        "perturbation": sens_label,
                        "kajiura_max_eta_m": round(float(np.max(eta_s)), 4),
                        "kajiura_min_eta_m": round(float(np.min(eta_s)), 4),
                    }
                )

    print(
        f"[3/4] Computed {len(fault_scenarios)} nodal-plane fault scenarios, "
        f"{len(deformation_runs)} Okada+Tanioka-Satake+Kajiura runs & "
        f"{len(sensitivity_runs)} sensitivity perturbations.",
        flush=True,
    )

    # 4. Write TSUNAMI-3 Artifacts & Master Manifest
    print("[4/4] Writing TSUNAMI-3 artifacts & manifest...", flush=True)
    art_records = [
        _write_json(ART_DIR / "ts3_analytical_benchmarks.json", benchmarks),
        _write_json(
            ART_DIR / "ts3_priority_seismic_sources.json",
            [r.model_dump(mode="json") for r in priority_records],
        ),
        _write_json(ART_DIR / "ts3_fault_scenarios.json", fault_scenarios),
        _write_json(ART_DIR / "ts3_deformation_runs.json", deformation_runs),
        _write_json(ART_DIR / "ts3_sensitivity_runs.json", sensitivity_runs),
        _write_json(ART_DIR / "ts3_nonseismic_source_gaps.json", list(NONSEISMIC_SOURCE_GAP_MATRIX)),
    ]

    rss_info = get_peak_os_rss_info()
    elapsed_s = round(time.perf_counter() - t0, 2)
    master = {
        "schema_version": "ts3.master_manifest.v1",
        "engine_version": SOURCE_ENGINE_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed_s,
        "peak_os_rss_mib": rss_info["peak_os_rss_mib"],
        "peak_os_rss_measurement_status": rss_info["measurement_status"],
        "budget_summary": ledger.summary(),
        "usgs_regional_m6_event_count": len(features),
        "priority_moment_tensor_count": len(priority_records),
        "fault_scenario_count": len(fault_scenarios),
        "deformation_run_count": len(deformation_runs),
        "sensitivity_run_count": len(sensitivity_runs),
        "nonseismic_gap_count": len(NONSEISMIC_SOURCE_GAP_MATRIX),
        "artifacts": art_records,
    }
    master_rec = _write_json(ART_DIR / "ts3_master_artifact_manifest.json", master)
    print(
        f"TSUNAMI-3 DONE in {elapsed_s}s | Peak RSS={rss_info['peak_os_rss_mib']} MiB | "
        f"Transfer={ledger.summary()['total_transfer_mib']} MiB | "
        f"USGS M>=6={len(features)}, Priority MT={len(priority_records)}, "
        f"Deformation runs={len(deformation_runs)} | Master SHA={master_rec['sha256']}",
        flush=True,
    )


if __name__ == "__main__":
    main()
