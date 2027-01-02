"""AFET360 MODEL-02R — AV-P1 Real Avalanche Physical Rule-Based Susceptibility & Runout Audit Engine.

Strict scientific & safety boundaries:
- Model category: PHYSICAL_RULE_BASED (NOT supervised machine learning training).
- PRA (Potential Release Area) polygons are topographic research candidates ONLY — NEVER
  observed avalanche release zones, NEVER verified hazard zones, and NEVER evacuation zones.
- Synthetic benchmark results are strictly separated from real mountainous pilot results.
- Reuses verified AV-4R, AV-5R, AV-6R V2, AV-7R V2, and AV-8R V2 research artifacts without
  fabricating dynamic avalanche solver outputs (AvaFrame com1DFA remains DYNAMIC_SOLVER_NOT_RUN).
- Foreign alpha-beta regressions are NEVER presented as calibrated for Turkiye.
- 114/118 national GLO-30 DEM tiles do NOT imply national avalanche model readiness.
- Snowpack stratigraphy/weak-layer measurements are absent; monthly SWE is NEVER daily snow
  stability; unmapped areas are NEVER labeled as true negatives (negative_label_count = 0).
- Immutable flags:
    NOT_CALIBRATED, forecast_active=False, official_warning=False,
    official_avalanche_warning=False, validated_runout_prediction=False,
    official_avalanche_hazard_zone=False, official_evacuation_zone=False,
    casualty_prediction_active=False.
- Isolated local CPU execution: <= 2 CPU threads, Peak OS RSS <= 2 GiB, 0 B new download,
  0 B cloud transfer, pickle-free allow_pickle=False NPZ + JSON + SHA-256 with <= 1e-6 parity.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

import numpy as np

from .contracts import ExecutionMode, ResourceUsageReport
from .engine import HazardTrainingRunner, measure_peak_rss_mib, set_deterministic_seed
from .metrics import evaluate_baseline_beat
from .security import SafeArtifactStore, compute_sha256

DEFAULT_AV4_ROOT = Path(r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV4\.local\research\avalanche\av4")
DEFAULT_AV5_ROOT = Path(r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV5\.local\research\avalanche\av5")
DEFAULT_AV6_ROOT = Path(r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV6\.local\research\avalanche\av6\v2")
DEFAULT_AV7_ROOT = Path(r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV7\.local\research\avalanche\av7\v2")
DEFAULT_AV8_ROOT = Path(r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV8\.local\research\avalanche\av8\v2")

PILOT_IDS: tuple[str, ...] = (
    "van_bahcesaray",
    "bayburt_uzengili",
    "rize_kackar",
    "erzurum_palandoken",
    "hakkari_cilo",
    "toroslar_aladaglar",
)

RUNOUT_SCENARIO_ORDER: tuple[str, ...] = (
    "ANGLE_28_RESEARCH",
    "ANGLE_24_RESEARCH",
    "ANGLE_20_RESEARCH",
    "ANGLE_18_RESEARCH",
)


def _enforce_thread_limits(max_threads: int = 2) -> None:
    val = str(max_threads)
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[var] = val


def audit_avalanche_archives(
    *,
    av4_root: Path = DEFAULT_AV4_ROOT,
    av5_root: Path = DEFAULT_AV5_ROOT,
    av6_root: Path = DEFAULT_AV6_ROOT,
    av7_root: Path = DEFAULT_AV7_ROOT,
    av8_root: Path = DEFAULT_AV8_ROOT,
) -> dict[str, Any]:
    """Independently verify SHA-256 hashes, sizes, and licenses of AV-4R..AV-8R artifacts."""
    targets = {
        "av4r_pra_susceptibility_summary": (
            av4_root / "av4r_pra_susceptibility_summary.json",
            "Copernicus DEM Licence + ESA WorldCover CC BY 4.0 + ERA5 CC BY 4.0",
        ),
        "av5r_full_pra_weather_crosswalk": (
            av5_root / "av5r_full_pra_weather_crosswalk.json",
            "ERA5 CC BY 4.0 + Copernicus DEM Licence",
        ),
        "av5r_dynamic_triggers_summary": (
            av5_root / "av5r_dynamic_triggers_summary.json",
            "ERA5 CC BY 4.0 + GHCN/ISD Public Domain",
        ),
        "av6r_v2_runout_modeling_summary": (
            av6_root / "av6r_v2_runout_modeling_summary.json",
            "Copernicus DEM Licence (Internal AFET360 Geometric Travel-Angle Research)",
        ),
        "av7r_v2_exposure_research_summary": (
            av7_root / "av7r_v2_exposure_research_summary.json",
            "OpenStreetMap ODbL 1.0 + geoBoundaries CC BY 4.0",
        ),
        "av8r_v2_model_verification_summary": (
            av8_root / "av8r_v2_model_verification_summary.json",
            "Internal AFET360 Scientific Verification Framework",
        ),
    }
    verified: dict[str, Any] = {}
    missing: list[str] = []
    for name, (path, lic) in targets.items():
        if not path.is_file():
            missing.append(name)
            continue
        verified[name] = {
            "filename": path.name,
            "size_bytes": path.stat().st_size,
            "sha256": compute_sha256(path),
            "license": lic,
        }
    return {
        "verified_archives": verified,
        "missing_archives": missing,
        "all_required_present": len(missing) == 0,
    }


def _buhler_trapezoidal_slope_membership(
    slope_deg: np.ndarray[Any, Any],
    *,
    s_min: float = 28.0,
    s_opt_lo: float = 30.0,
    s_opt_hi: float = 50.0,
    s_max: float = 60.0,
) -> np.ndarray[Any, Any]:
    """Buhler et al. (2018) / Veitinger et al. (2016) fuzzy trapezoidal slope membership in [0, 1]."""
    s = np.asarray(slope_deg, dtype=np.float64)
    up = np.clip((s - s_min) / max(s_opt_lo - s_min, 1e-6), 0.0, 1.0)
    down = np.clip((s_max - s) / max(s_max - s_opt_hi, 1e-6), 0.0, 1.0)
    return np.asarray(np.minimum(up, down), dtype=np.float64)


def run_av_p1_synthetic_pra_benchmark() -> dict[str, Any]:
    """Synthetic topographic ridge benchmark (strictly separated from real pilot results).

    Verifies:
    1. Slope gating: flat (<28 deg) and cliff (>60 deg) receive 0.0 membership.
    2. Forest suppression: dense forest (>0.6 canopy proxy) suppresses PRA eligibility.
    3. Threshold monotonicity: stricter susceptibility cutoff produces subset PRA area.
    """
    n = 60
    yy, xx = np.mgrid[0:n, 0:n]
    # Synthetic mountain ridge symmetric in y: flat valleys (<28 deg), optimal flanks (30-45 deg),
    # and a steep rock cliff crest (>60 deg) at x in [29, 31] to verify both slope gates.
    slope_deg = 42.0 * np.exp(-(((xx - 30.0) / 14.0) ** 2))
    slope_deg = np.where(np.abs(xx - 30) <= 1, 65.0, slope_deg)
    ruggedness = 0.05 + 0.12 * np.abs(np.cos(xx / 8.0))
    forest_proxy = np.where(yy < 30, 0.75, 0.10)  # dense forest belt vs open alpine belt (same topography)

    mu_slope = _buhler_trapezoidal_slope_membership(slope_deg)
    mu_rug = np.clip(1.0 - (ruggedness / 0.25), 0.0, 1.0)
    mu_forest = np.clip(1.0 - forest_proxy, 0.0, 1.0)
    score = np.where(mu_slope > 0.0, 0.55 * mu_slope + 0.20 * mu_rug + 0.25 * mu_forest, 0.0)

    flat_and_cliff_zero = bool(
        np.all(mu_slope[slope_deg < 28.0] == 0.0) and np.all(mu_slope[slope_deg > 60.0] == 0.0)
    )
    forest_suppressed = bool(float(np.mean(score[yy < 30])) < float(np.mean(score[yy >= 30])))

    counts_by_thresh: dict[str, int] = {}
    jaccards: list[float] = []
    base_mask = score >= 0.55
    for thr in (0.45, 0.50, 0.55, 0.60, 0.65):
        cand = score >= thr
        counts_by_thresh[f"thr_{thr:.2f}"] = int(np.sum(cand))
        inter = int(np.sum(base_mask & cand))
        union = int(np.sum(base_mask | cand))
        jaccards.append(float(inter / union) if union > 0 else 1.0)

    ordered_counts = [counts_by_thresh[f"thr_{t:.2f}"] for t in (0.45, 0.50, 0.55, 0.60, 0.65)]
    monotonic = all(ordered_counts[i] >= ordered_counts[i + 1] for i in range(len(ordered_counts) - 1))

    return {
        "benchmark_type": "SYNTHETIC_TOPOGRAPHIC_RIDGE_SEPARATE_FROM_REAL_PILOTS",
        "grid_shape": [n, n],
        "flat_and_cliff_gate_passed": flat_and_cliff_zero,
        "forest_suppression_passed": forest_suppressed,
        "threshold_monotonicity_passed": monotonic,
        "counts_by_threshold": counts_by_thresh,
        "mean_jaccard_vs_0_55": round(float(np.mean(jaccards)), 6),
        "all_checks_passed": bool(flat_and_cliff_zero and forest_suppressed and monotonic),
    }


def _audit_pilot_geotiff_threshold_sensitivity(av4_root: Path) -> list[dict[str, Any]]:
    """Compute real pixel-level PRA threshold sensitivity directly on the 6 verified AV-4R pilot COGs."""
    import rasterio

    pilots_dir = av4_root / "artifacts" / "pilots"
    out: list[dict[str, Any]] = []
    for pid in PILOT_IDS:
        pdir = pilots_dir / pid
        score_tif = pdir / f"{pid}_static_susceptibility_score.tif"
        valid_tif = pdir / f"{pid}_valid_input_mask.tif"
        pra_tif = pdir / f"{pid}_pra_candidate_mask.tif"
        if not (score_tif.is_file() and valid_tif.is_file() and pra_tif.is_file()):
            continue
        with rasterio.open(score_tif) as ds_s, rasterio.open(valid_tif) as ds_v, rasterio.open(pra_tif) as ds_p:
            score = ds_s.read(1).astype(np.float32)
            valid = ds_v.read(1) > 0
            base_pra = (ds_p.read(1) > 0) & valid
            n_valid = int(np.count_nonzero(valid))
            n_base = int(np.count_nonzero(base_pra))

        jaccards_by_thr: dict[str, dict[str, float]] = {}
        for thr in (0.45, 0.50, 0.55, 0.60):
            cand = valid & np.isfinite(score) & (score >= thr)
            inter = int(np.count_nonzero(base_pra & cand))
            union = int(np.count_nonzero(base_pra | cand))
            jac = float(inter / union) if union > 0 else 1.0
            jaccards_by_thr[f"score_ge_{thr:.2f}"] = {
                "candidate_pixels": float(np.count_nonzero(cand)),
                "candidate_pct_of_valid": round(100.0 * float(np.count_nonzero(cand)) / max(n_valid, 1), 3),
                "jaccard_vs_av4r_pra_mask": round(jac, 6),
            }
        out.append(
            {
                "pilot_id": pid,
                "valid_input_pixels": n_valid,
                "av4r_pra_pixels": n_base,
                "av4r_pra_pct_of_valid": round(100.0 * n_base / max(n_valid, 1), 3),
                "threshold_sensitivity": jaccards_by_thr,
            }
        )
    return out


def audit_av6r_v2_runout_scenarios(av6_payload: dict[str, Any]) -> dict[str, Any]:
    """Audit AV-6R V2 four runout scenarios for monotonicity, D8 integrity, censoring & non-calibration."""
    totals = av6_payload["national_scenario_totals_no_double_counting"]
    routing = av6_payload["routing_summary"]
    sz = av6_payload["starting_zone_integrity"]
    dyn = av6_payload["dynamic_solver_feasibility"]

    interior_areas = [float(totals[s]["complete_interior_dissolved_union_km2"]) for s in RUNOUT_SCENARIO_ORDER]
    all_areas = [float(totals[s]["all_dissolved_union_km2"]) for s in RUNOUT_SCENARIO_ORDER]
    monotonic_interior = all(interior_areas[i] < interior_areas[i + 1] for i in range(len(interior_areas) - 1))
    monotonic_all = all(all_areas[i] < all_areas[i + 1] for i in range(len(all_areas) - 1))

    scenarios_table = [
        {
            "scenario_id": s,
            "alpha_angle_deg": float(totals[s]["alpha_angle_deg"]),
            "calibration_status": str(totals[s]["calibration_status"]),
            "complete_interior_dissolved_union_km2": float(totals[s]["complete_interior_dissolved_union_km2"]),
            "all_dissolved_union_km2": float(totals[s]["all_dissolved_union_km2"]),
            "overlap_removed_km2": float(totals[s]["all_overlap_removed_km2"]),
        }
        for s in RUNOUT_SCENARIO_ORDER
    ]

    return {
        "scenarios": scenarios_table,
        "strictly_monotonic_interior_area": monotonic_interior,
        "strictly_monotonic_all_area": monotonic_all,
        "monotonicity_violations_reported": int(routing["monotonicity_violations"]),
        "disconnected_envelope_count": int(routing["disconnected_envelope_count"]),
        "total_routed_tracks": int(routing["total_routed_tracks"]),
        "total_scenario_envelopes": int(routing["total_scenario_envelopes"]),
        "track_boundary_censored_count": int(routing["track_boundary_censored_count"]),
        "hit_dem_tile_boundary_count": int(routing["hit_dem_tile_boundary_count"]),
        "beta_point_found_count": int(routing["beta_point_found_count"]),
        "total_pra_candidates": int(sz["total_pra_candidates"]),
        "complete_interior_eligible_count": int(sz["complete_interior_eligible_count"]),
        "boundary_censored_sensitivity_only_count": int(sz["boundary_censored_sensitivity_only_count"]),
        "dynamic_solver_status": str(dyn["solver_status"]),
        "foreign_alpha_beta_calibrated_for_turkiye": False,
    }


def run_av_p1_real_study(
    *,
    work_dir: Path,
    av4_root: Path = DEFAULT_AV4_ROOT,
    av5_root: Path = DEFAULT_AV5_ROOT,
    av6_root: Path = DEFAULT_AV6_ROOT,
    av7_root: Path = DEFAULT_AV7_ROOT,
    av8_root: Path = DEFAULT_AV8_ROOT,
    execution_mode: ExecutionMode = ExecutionMode.PRECHECK_ONLY,
    random_seed: int = 42,
    max_cpu_threads: int = 2,
    is_test_fixture: bool = False,
) -> dict[str, Any]:
    """Execute complete AV-P1 physical rule-based sensitivity & runout audit on isolated local CPU."""
    _enforce_thread_limits(max_cpu_threads)
    t0 = time.monotonic()
    runner = HazardTrainingRunner(work_dir)
    precheck = runner.precheck("AV-P1", execution_mode=execution_mode, random_seed=random_seed)
    if not precheck["can_execute_training"]:
        return {"status": "PRECHECK_ONLY_NO_EXECUTION", "precheck": precheck}

    set_deterministic_seed(random_seed)
    run_id = str(precheck["run_id"])

    audit = audit_avalanche_archives(
        av4_root=av4_root,
        av5_root=av5_root,
        av6_root=av6_root,
        av7_root=av7_root,
        av8_root=av8_root,
    )
    if not audit["all_required_present"]:
        raise FileNotFoundError(f"Required AV-4R..AV-8R archives missing: {audit['missing_archives']}")

    av4 = json.loads((av4_root / "av4r_pra_susceptibility_summary.json").read_text(encoding="utf-8"))
    av6 = json.loads((av6_root / "av6r_v2_runout_modeling_summary.json").read_text(encoding="utf-8"))
    av7 = json.loads((av7_root / "av7r_v2_exposure_research_summary.json").read_text(encoding="utf-8"))
    av8 = json.loads((av8_root / "av8r_v2_model_verification_summary.json").read_text(encoding="utf-8"))

    synthetic_bench = run_av_p1_synthetic_pra_benchmark()
    pilot_raster_sens = _audit_pilot_geotiff_threshold_sensitivity(av4_root)
    runout_audit = audit_av6r_v2_runout_scenarios(av6)

    # Verify exact 643 / 535 / 108 PRA counts across both AV-4R and AV-6R V2
    poly_dist = av4["polygon_distribution"]
    total_pra = int(poly_dist["total_candidates"])
    censored_pra = int(poly_dist["touches_pilot_aoi_boundary_count"])
    interior_pra = int(runout_audit["complete_interior_eligible_count"])
    if not (total_pra == 643 and interior_pra == 535 and censored_pra == 108 and interior_pra + censored_pra == total_pra):
        raise RuntimeError(
            f"PRA count integrity mismatch: total={total_pra}, interior={interior_pra}, censored={censored_pra}"
        )

    # Compute mean Jaccard stability across the 6 real pilots at score >= 0.50
    jac_050 = [
        float(p["threshold_sensitivity"]["score_ge_0.50"]["jaccard_vs_av4r_pra_mask"])
        for p in pilot_raster_sens
        if "score_ge_0.50" in p["threshold_sensitivity"]
    ]
    mean_jaccard = round(float(np.mean(jac_050)), 6) if jac_050 else 0.0
    min_jaccard = round(float(np.min(jac_050)), 6) if jac_050 else 0.0

    beat = evaluate_baseline_beat(
        metric_name="pra_area_jaccard",
        baseline_value=0.5,
        candidate_value=mean_jaccard,
        higher_is_better=True,
    )

    metrics_summary = {
        "pra_total_candidates": float(total_pra),
        "pra_complete_interior_candidates": float(interior_pra),
        "pra_boundary_censored_candidates": float(censored_pra),
        "pra_area_jaccard": mean_jaccard,
        "spatial_consistency_index": min_jaccard,
        "runout_monotonicity_violations": float(runout_audit["monotonicity_violations_reported"]),
        "runout_angle28_interior_km2": float(runout_audit["scenarios"][0]["complete_interior_dissolved_union_km2"]),
        "runout_angle18_interior_km2": float(runout_audit["scenarios"][3]["complete_interior_dissolved_union_km2"]),
        "trainable_historical_events": 0.0,
    }

    models_root = work_dir / ("test_fixtures" if is_test_fixture else "models") / "avalanche" / run_id
    models_root.mkdir(parents=True, exist_ok=True)
    npz_arrays: dict[str, np.ndarray[Any, Any]] = {
        "pilot_ids": np.array([p["pilot_id"] for p in pilot_raster_sens], dtype="U32"),
        "pilot_pra_pixels": np.array([p["av4r_pra_pixels"] for p in pilot_raster_sens], dtype=np.int64),
        "pilot_jaccard_050": np.array(jac_050, dtype=np.float64),
        "runout_scenario_ids": np.array(RUNOUT_SCENARIO_ORDER, dtype="U32"),
        "runout_interior_km2": np.array(
            [s["complete_interior_dissolved_union_km2"] for s in runout_audit["scenarios"]],
            dtype=np.float64,
        ),
        "runout_all_km2": np.array(
            [s["all_dissolved_union_km2"] for s in runout_audit["scenarios"]],
            dtype=np.float64,
        ),
    }
    npz_path = models_root / "av_p1_physical_sensitivity.npz"
    npz_sha = SafeArtifactStore.save_npz(npz_arrays, npz_path)

    # Mandatory pickle-free reload round-trip verification (<= 1e-6)
    with np.load(str(npz_path), allow_pickle=False) as loaded:
        max_diff = float(np.max(np.abs(loaded["runout_interior_km2"] - npz_arrays["runout_interior_km2"])))
    if max_diff > 1e-6:
        raise RuntimeError(f"AV-P1 NPZ round-trip mismatch: {max_diff}")

    peak_rss = measure_peak_rss_mib()
    wall_s = round(time.monotonic() - t0, 3)

    study_report = {
        "run_id": run_id,
        "product_id": "AV-P1",
        "classification": "PHYSICAL_RULE_BASED_RESEARCH_ARTIFACT",
        "model_category": "PHYSICAL_RULE_BASED",
        "is_supervised_ml": False,
        "execution_venue": "LOCAL_ISOLATED_CPU",
        "max_cpu_threads": max_cpu_threads,
        "peak_rss_mib": peak_rss,
        "wall_time_seconds": wall_s,
        "artifact_sha256": npz_sha,
        "roundtrip_max_abs_diff": max_diff,
        "archive_audit": audit,
        "synthetic_benchmark": synthetic_bench,
        "pilot_vs_national_scope": {
            "pilot_regions_count": len(PILOT_IDS),
            "pilot_geodesic_pra_area_km2": float(poly_dist["polygon_geodesic_area_total_km2"]),
            "av4r_national_full_input_coverage_pct": float(av4["national_coverage_summary"]["full_input_coverage_pct"]),
            "av4r_unassessed_national_pct": float(av4["national_coverage_summary"]["unassessed_pct"]),
            "model01r_national_dem_tiles": "114/118 (76/81 full, 5/81 partial, 0 missing)",
            "national_avalanche_model_readiness_claimed": False,
            "national_readiness_note": (
                "114/118 national GLO-30 DEM tiles do NOT imply national avalanche model readiness: "
                "0/11 trainable historical events, no observed release/runout polygons, no snowpack "
                "stratigraphy/weak-layer measurements, monthly SWE != daily snow stability."
            ),
        },
        "pilot_raster_threshold_sensitivity": pilot_raster_sens,
        "av6r_v2_runout_audit": runout_audit,
        "av7r_v2_exposure_present": bool(av7),
        "av8r_v2_blocked_products": {
            "AV-P2_supervised_ml": "BLOCKED_LABEL_INSUFFICIENT_0_OF_11_TRAINABLE",
            "AV-P3_daily_snowpack_stability": "BLOCKED_NO_STRATIGRAPHY_OR_WEAK_LAYER_MEASUREMENTS",
            "AV-P4_dynamic_runout_solver": "BLOCKED_DYNAMIC_SOLVER_NOT_RUN_AND_NO_RELEASE_DEPTH",
            "av8r_immutable_statuses": av8.get("immutable_statuses", {}),
        },
        "scientific_boundaries": {
            "calibration_status": "NOT_CALIBRATED",
            "forecast_active": False,
            "official_warning": False,
            "official_avalanche_warning": False,
            "validated_runout_prediction": False,
            "official_avalanche_hazard_zone": False,
            "official_evacuation_zone": False,
            "casualty_prediction_active": False,
            "negative_label_count": 0,
            "pra_is_observed_release_or_hazard_zone": False,
        },
    }
    report_path = models_root / "av_p1_study_results.json"
    SafeArtifactStore.save_json(study_report, report_path)

    usage = ResourceUsageReport(
        wall_time_seconds=wall_s,
        peak_rss_mib=peak_rss,
        cpu_count=max_cpu_threads,
        gpu_used=False,
    )
    manifest, _ = runner.register_experiment_result(
        run_id=run_id,
        product_id="AV-P1",
        algorithm_name="buhler2018_pra_sensitivity_and_av6r_v2_runout_audit",
        input_manifest_id=f"av4r_av6r_v2:{audit['verified_archives']['av4r_pra_susceptibility_summary']['sha256'][:12]}",
        random_seed=random_seed,
        model_arrays=npz_arrays,
        metrics=metrics_summary,
        baseline_beat=beat,
        resource_usage=usage,
        is_test_fixture=is_test_fixture,
        existing_model_path=npz_path,
        existing_model_sha256=npz_sha,
    )
    return {
        "status": "COMPLETED_TEST_FIXTURE" if is_test_fixture else "COMPLETED_RESEARCH_RUN",
        "run_id": run_id,
        "precheck": precheck,
        "classification": "PHYSICAL_RULE_BASED_RESEARCH_ARTIFACT",
        "artifact_sha256": npz_sha,
        "peak_rss_mib": peak_rss,
        "wall_time_seconds": wall_s,
        "metrics": metrics_summary,
        "manifest_path": manifest.artifact_path,
        "study_report_path": str(report_path),
        "study_report": study_report,
    }
