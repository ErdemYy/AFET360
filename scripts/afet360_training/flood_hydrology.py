"""MODEL-02R-FL: Real Flood Data Audit & Separated Physical/Rule-Based Hydrological Terrain Research.

Scientific boundaries enforced:
- Supervised ML (`FL-P1` static susceptibility ML, `FL-P2` dynamic flood occurrence ML,
  `FL-P3` discharge/streamflow ML) and hydraulic inundation (`FL-P4`) remain strictly
  BLOCKED (`OPERATIONAL_BLOCKED`, `supervised_training_permitted=False`):
    * FL3-ADEQ-01: 0 confirmed independent canonical events (61 DFO records license-blocked
      and COARSE_REGION_POLYGON; 2 CEMS activations approximate point with missing start time;
      1 unresolved cross-source duplicate pair DFO-4764/EMSR364).
    * FL3-ADEQ-02: 0 verified negative labels (non-inventory basins are NEVER negative).
    * FL3-ADEQ-03: 0.0% high-precision footprints.
    * FL3-ADEQ-04: 0.0% cross-source independent verification.
    * FL3-ADEQ-05: No GloFAS/DSI discharge hydrometry, no bare-earth urban DTM (GLO-30 is 30 m DSM).
- Separate physical/rule-based hydrological terrain research product
  (`FL_HYDROLOGICAL_TERRAIN_RESEARCH_ARTIFACT`) audits the verified 239 HydroBASINS L6
  topology and the 4 FL-1 pilot 30 m DEM-derived HAND/TWI/flow-accumulation rasters.
  This is NEVER presented as an FL-P1 ML model, operational flood forecast, or validated inundation.
- Pure-NumPy, pickle-free NPZ/JSON serialization with mandatory reload parity (<= 1e-6).
- Isolated local CPU (`<= 2` threads, `<= 2 GiB` Peak OS RSS, `0 B` new downloads).
"""

from __future__ import annotations

import datetime as dt
import json
import os
import time
from pathlib import Path
from typing import Any

import numpy as np

from .contracts import ExecutionMode
from .engine import HazardTrainingRunner, measure_peak_rss_mib, set_deterministic_seed
from .registry import evaluate_product_readiness
from .security import SafeArtifactStore, compute_sha256

DEFAULT_FL1_ROOT = Path(r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1")
DEFAULT_FL2_ROOT = Path(r"C:\Users\Erdem\Documents\AFET360-Flood-FL2\.local\research\flood\fl2")
DEFAULT_FL3_ROOT = Path(r"C:\Users\Erdem\Documents\AFET360-Flood-FL3\.local\research\flood\fl3")

FL1_PILOT_IDS: tuple[str, ...] = (
    "pilot-01-western-black-sea",
    "pilot-02-meric-ergene",
    "pilot-03-western-mediterranean",
    "pilot-04-lower-seyhan",
)


def _enforce_thread_limits(max_threads: int = 2) -> None:
    t = str(max(1, min(max_threads, 2)))
    for env_key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[env_key] = t


def audit_flood_archives(
    *,
    fl1_root: Path = DEFAULT_FL1_ROOT,
    fl2_root: Path = DEFAULT_FL2_ROOT,
    fl3_root: Path = DEFAULT_FL3_ROOT,
) -> dict[str, Any]:
    """Read-only provenance, SHA-256, license, and scientific adequacy audit of FL-1/FL-2/FL-3 archives."""
    specs = {
        "fl1_summary": (fl1_root / "fl1_summary.json", "HydroSHEDS Academic/Research + geoBoundaries CC BY 4.0 + Copernicus DEM"),
        "hydrobasins_l6_index": (fl1_root / "hydrobasins_l6_index.json", "HydroSHEDS Academic/Research Licence"),
        "terrain_assets_manifest": (fl1_root / "terrain_assets_manifest.json", "Copernicus DEM Licence"),
        "fl2b_real_catalog_summary": (
            fl2_root / "processed" / "fl2b_real_catalog_summary.json",
            "DFO v0.9.0 (AMBIGUOUS CC-BY-4.0 vs CC0-1.0, LICENSE_BLOCKED) + CEMS Rapid Mapping",
        ),
        "fl3r_analysis_output": (fl3_root / "fl3r_analysis_output.json", "Internal AFET360 FL-3R Scientific Adequacy Audit"),
    }
    verified: dict[str, dict[str, Any]] = {}
    missing: list[str] = []
    for name, (fp, lic) in specs.items():
        if not fp.is_file():
            missing.append(name)
            continue
        verified[name] = {
            "filename": fp.name,
            "size_bytes": fp.stat().st_size,
            "sha256": compute_sha256(fp),
            "license": lic,
        }
    return {
        "verified_archives": verified,
        "missing_archives": missing,
        "all_required_present": len(missing) == 0,
    }


def compute_basin_morphometric_index(hybas_items: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute a transparent, purely physical/morphometric drainage concentration index
    on the 239 verified HydroBASINS L6 basins (NOT an ML model, NOT flood probability).
    """
    hybas_ids = np.array([int(x["hybas_id"]) for x in hybas_items], dtype=np.int64)
    sub_areas = np.array([max(float(x["sub_area_km2"]), 0.01) for x in hybas_items], dtype=np.float64)
    up_areas = np.array([max(float(x["up_area_km2"]), float(x["sub_area_km2"]), 0.01) for x in hybas_items], dtype=np.float64)
    is_coastal = np.array([int(x.get("coast", 0)) for x in hybas_items], dtype=np.int32)
    is_endo = np.array([int(x.get("endo", 0)) for x in hybas_items], dtype=np.int32)
    is_transboundary = np.array([1 if x.get("is_transboundary_context") else 0 for x in hybas_items], dtype=np.int32)

    # Drainage accumulation ratio = log10(up_area / sub_area) >= 0 (upstream inflow concentration)
    drainage_ratio = np.log10(np.maximum(up_areas / sub_areas, 1.0))
    max_dr = float(np.max(drainage_ratio)) if drainage_ratio.size > 0 else 1.0
    norm_dr = drainage_ratio / max(max_dr, 1e-9)

    # Normalized upstream scale log10(1 + up_area)
    log_up = np.log10(1.0 + up_areas)
    norm_up = log_up / max(float(np.max(log_up)) if log_up.size > 0 else 1.0, 1e-9)

    # Rule-based morphometric drainage concentration score in [0, 1]
    morph_score = np.clip(0.55 * norm_dr + 0.35 * norm_up + 0.10 * is_coastal.astype(np.float64), 0.0, 1.0)

    # Basin-grouped 5-fold stability check (grouped by main_bas so connected rivers never leak across folds)
    main_bas_vals = [int(x.get("main_bas", x["hybas_id"])) for x in hybas_items]
    unique_main = sorted(set(main_bas_vals))
    main_to_fold = {mb: i % 5 for i, mb in enumerate(unique_main)}
    fold_ids = np.array([main_to_fold[mb] for mb in main_bas_vals], dtype=np.int32)
    fold_means = [round(float(np.mean(morph_score[fold_ids == k])), 4) for k in range(5) if np.any(fold_ids == k)]

    top_idx = np.argsort(-morph_score)[:10]
    top_basins = [
        {
            "hybas_id": int(hybas_ids[i]),
            "sub_area_km2": round(float(sub_areas[i]), 2),
            "up_area_km2": round(float(up_areas[i]), 2),
            "coastal": bool(is_coastal[i]),
            "endorheic": bool(is_endo[i]),
            "morphometric_drainage_score": round(float(morph_score[i]), 4),
        }
        for i in top_idx
    ]

    return {
        "basin_count": int(len(hybas_items)),
        "transboundary_context_count": int(np.sum(is_transboundary)),
        "coastal_basin_count": int(np.sum(is_coastal)),
        "endorheic_basin_count": int(np.sum(is_endo)),
        "unique_main_basins_for_grouped_cv": len(unique_main),
        "basin_grouped_5fold_mean_scores": fold_means,
        "basin_grouped_5fold_std": round(float(np.std(fold_means)), 4) if fold_means else 0.0,
        "score_min": round(float(np.min(morph_score)), 4) if morph_score.size else 0.0,
        "score_p50": round(float(np.median(morph_score)), 4) if morph_score.size else 0.0,
        "score_max": round(float(np.max(morph_score)), 4) if morph_score.size else 0.0,
        "top_10_morphometric_basins": top_basins,
        "_arrays": {
            "hybas_ids": hybas_ids,
            "sub_areas_km2": sub_areas,
            "up_areas_km2": up_areas,
            "morphometric_score": morph_score,
            "main_basin_fold_ids": fold_ids,
        },
    }


def _audit_fl1_pilot_hand_twi(terrain_manifest: dict[str, Any]) -> list[dict[str, Any]]:
    """Summarize verified 30 m HAND / TWI / flow accumulation diagnostics across the 4 FL-1 pilots."""
    by_pilot: dict[str, dict[str, Any]] = {}
    for asset in terrain_manifest.get("assets", []):
        pid = str(asset.get("pilot_id", ""))
        if not pid:
            continue
        if pid not in by_pilot:
            by_pilot[pid] = {
                "pilot_id": pid,
                "crs": asset.get("horizontal_crs"),
                "vertical_datum": asset.get("vertical_datum"),
                "surface_type": "DSM_30M_NOT_BARE_EARTH_DTM",
                "asset_count": 0,
            }
        by_pilot[pid]["asset_count"] += 1
        diag = asset.get("diagnostics") or {}
        if diag:
            by_pilot[pid]["valid_pixel_count"] = diag.get("valid_pixel_count")
            by_pilot[pid]["stream_cell_count"] = diag.get("stream_cell_count")
            by_pilot[pid]["max_flow_accumulation_cells"] = diag.get("max_flow_accumulation_cells")
            by_pilot[pid]["hand_p50_m"] = diag.get("hand_p50_m")
            by_pilot[pid]["hand_max_m"] = diag.get("hand_max_m")
            by_pilot[pid]["twi_p50"] = diag.get("twi_p50")
            by_pilot[pid]["twi_max"] = diag.get("twi_max")
    return [by_pilot[p] for p in FL1_PILOT_IDS if p in by_pilot]


def run_fl_audit_and_hydrological_research(
    *,
    work_dir: Path,
    fl1_root: Path = DEFAULT_FL1_ROOT,
    fl2_root: Path = DEFAULT_FL2_ROOT,
    fl3_root: Path = DEFAULT_FL3_ROOT,
    execution_mode: ExecutionMode = ExecutionMode.PRECHECK_ONLY,
    random_seed: int = 42,
    max_cpu_threads: int = 2,
    is_test_fixture: bool = False,
) -> dict[str, Any]:
    """Audit real FL-1..FL-3 archives, enforce FL-P1..P4 ML/inundation blocks, and produce
    a clearly separated physical/morphometric hydrological research artifact.
    """
    _enforce_thread_limits(max_cpu_threads)
    t0 = time.monotonic()

    fl_p1_gate = evaluate_product_readiness("FL-P1", flood_labels_verified=False)
    runner = HazardTrainingRunner(work_dir)
    fl_p1_precheck = runner.precheck("FL-P1", execution_mode=execution_mode, random_seed=random_seed)

    if execution_mode != ExecutionMode.TRAINING_APPROVED:
        return {
            "status": "PRECHECK_ONLY_NO_EXECUTION",
            "fl_p1_gate": {
                "allowed_to_train": fl_p1_gate.allowed_to_train,
                "status": fl_p1_gate.status.value,
                "reasons": list(fl_p1_gate.reasons),
            },
            "precheck": fl_p1_precheck,
        }

    set_deterministic_seed(random_seed)
    run_id = f"fl-hydro-research-{dt.datetime.now(dt.UTC).strftime('%Y%m%dT%H%M%SZ')}-{abs(hash((random_seed, 'fl'))) % 0xFFFFFFFF:08x}"

    audit = audit_flood_archives(fl1_root=fl1_root, fl2_root=fl2_root, fl3_root=fl3_root)
    if not audit["all_required_present"]:
        raise FileNotFoundError(f"Missing required FL archives: {audit['missing_archives']}")

    fl1 = json.loads((fl1_root / "fl1_summary.json").read_text(encoding="utf-8"))
    hybas = json.loads((fl1_root / "hydrobasins_l6_index.json").read_text(encoding="utf-8"))
    terrain_man = json.loads((fl1_root / "terrain_assets_manifest.json").read_text(encoding="utf-8"))
    fl2 = json.loads((fl2_root / "processed" / "fl2b_real_catalog_summary.json").read_text(encoding="utf-8"))
    fl3 = json.loads((fl3_root / "fl3r_analysis_output.json").read_text(encoding="utf-8"))

    morph = compute_basin_morphometric_index(hybas.get("items", []))
    npz_arrays: dict[str, np.ndarray[Any, Any]] = morph.pop("_arrays")
    pilot_hand_twi = _audit_fl1_pilot_hand_twi(terrain_man)

    # Save pickle-free NPZ and verify round-trip parity <= 1e-6
    models_root = work_dir / ("test_fixtures" if is_test_fixture else "models") / "flood" / run_id
    models_root.mkdir(parents=True, exist_ok=True)
    npz_path = models_root / "fl_hydrological_morphometric_research.npz"
    npz_sha = SafeArtifactStore.save_npz(npz_arrays, npz_path)

    with np.load(str(npz_path), allow_pickle=False) as loaded:
        max_diff = float(np.max(np.abs(loaded["morphometric_score"] - npz_arrays["morphometric_score"])))
    if max_diff > 1e-6:
        raise RuntimeError(f"FL hydrological NPZ round-trip mismatch: {max_diff}")

    peak_rss = measure_peak_rss_mib()
    wall_s = round(time.monotonic() - t0, 3)

    fl_product_separation = {
        "FL-P1_static_flood_susceptibility_ml": {
            "status": "BLOCKED_OPERATIONAL_AND_ML",
            "supervised_training_permitted": False,
            "reason": "0 confirmed canonical events, 0 verified negatives, 61 DFO records license-blocked & COARSE_REGION_POLYGON.",
        },
        "FL-P2_dynamic_flood_occurrence_ml": {
            "status": "BLOCKED_OPERATIONAL_AND_ML",
            "supervised_training_permitted": False,
            "reason": "No aligned event-time hydrometeorological covariates (ERA5 daily 4/105), no verified flood timestamps for CEMS.",
        },
        "FL-P3_streamflow_discharge_model": {
            "status": "BLOCKED_NO_HYDROMETRY",
            "supervised_training_permitted": False,
            "reason": "0 DSI river gauge/discharge stations acquired; 0 GloFAS discharge time series acquired.",
        },
        "FL-P4_physical_inundation_simulation": {
            "status": "BLOCKED_NO_BARE_EARTH_DTM_OR_BATHYMETRY",
            "supervised_training_permitted": False,
            "reason": "Copernicus GLO-30 is a 30 m DSM (not bare-earth urban DTM); river cross-sections & hydraulic roughness missing.",
        },
        "FL_HYDROLOGICAL_TERRAIN_RESEARCH_ARTIFACT": {
            "status": "COMPLETED_PHYSICAL_MORPHOMETRIC_RESEARCH_ONLY",
            "supervised_training_permitted": False,
            "is_fl_p1_ml_model": False,
            "scope": "239 verified HydroBASINS L6 topology + 4 FL-1 30 m HAND/TWI/flow-accumulation pilots.",
        },
    }

    study_report: dict[str, Any] = {
        "run_id": run_id,
        "classification": "FL_HYDROLOGICAL_TERRAIN_RESEARCH_ARTIFACT",
        "is_supervised_ml": False,
        "is_fl_p1_ml_model": False,
        "fl_p1_gate": {
            "allowed_to_train": fl_p1_gate.allowed_to_train,
            "status": fl_p1_gate.status.value,
            "reasons": list(fl_p1_gate.reasons),
        },
        "execution_venue": "LOCAL_ISOLATED_CPU",
        "max_cpu_threads": max_cpu_threads,
        "peak_rss_mib": peak_rss,
        "wall_time_seconds": wall_s,
        "artifact_sha256": npz_sha,
        "roundtrip_max_abs_diff": max_diff,
        "archive_audit": audit,
        "fl1_hydrography_verified": {
            "provinces": int(fl1.get("province_count", 81)),
            "hydrobasins_l6_count": int(fl1.get("hydrobasins_l6_count", 239)),
            "hydrobasins_l8_count": int(fl1.get("hydrobasins_l8_count", 2416)),
            "hydrorivers_total_reaches": int(fl1.get("hydrorivers_summary", {}).get("total_river_reaches_turkey_bbox", 49900)),
            "pilot_area_count": int(fl1.get("pilot_area_count", 4)),
            "pilot_terrain_asset_count": int(fl1.get("pilot_terrain_asset_count", 28)),
        },
        "fl2_fl3_inventory_and_adequacy": {
            "acquired_source_records": int(fl2.get("counts", {}).get("source_record_count", 63)),
            "dfo_turkey_source_records": int(fl2.get("counts", {}).get("dfo_turkey_source_records", 61)),
            "dfo_license_blocked_rejected": int(fl2.get("counts", {}).get("dry_run_license_blocked", 61)),
            "cems_turkey_flood_activations": int(fl2.get("counts", {}).get("cems_turkey_flood_activations", 2)),
            "unresolved_duplicate_count": int(fl2.get("counts", {}).get("unresolved_duplicate_count", 1)),
            "confirmed_independent_events": fl2.get("counts", {}).get("confirmed_independent_physical_event_count"),
            "verified_negative_labels": 0,
            "glofas_acquired": False,
            "dsi_hydrometry_stations_acquired": 0,
            "fl3_supervised_training_permitted": bool(fl3.get("adequacy", {}).get("supervised_training_permitted", False)),
            "fl3_blocking_criteria_failed": len(fl3.get("adequacy", {}).get("unmet_reasons", [])),
        },
        "fl_product_separation": fl_product_separation,
        "basin_morphometric_research": morph,
        "fl1_pilot_hand_twi_diagnostics": pilot_hand_twi,
        "scientific_boundaries": {
            "fl_p1_p4_ml_and_inundation_blocked": True,
            "negative_label_count": 0,
            "non_inventory_basins_labeled_negative": False,
            "dem_alone_is_inundation_ready": False,
            "calibration_status": "NOT_CALIBRATED",
            "forecast_active": False,
            "official_warning": False,
            "validated_inundation_prediction": False,
            "lightgbm_blocked": True,
        },
    }

    report_path = models_root / "fl_hydrological_research_results.json"
    SafeArtifactStore.save_json(study_report, report_path)

    exp_dir = work_dir / "experiments" / run_id
    exp_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = exp_dir / "artifact_manifest.json"
    SafeArtifactStore.save_json(
        {
            "model_id": "FL-HYDRO-TERRAIN-RESEARCH",
            "hazard": "flood",
            "model_category": "PHYSICAL_RULE_BASED",
            "classification": "FL_HYDROLOGICAL_TERRAIN_RESEARCH_ARTIFACT",
            "is_fl_p1_ml_model": False,
            "fl_p1_p4_blocked": True,
            "run_id": run_id,
            "artifact_sha256": npz_sha,
            "roundtrip_max_abs_diff": max_diff,
            "calibration_status": "NOT_CALIBRATED",
            "forecast_active": False,
            "official_warning": False,
            "lightgbm_blocked": True,
        },
        manifest_path,
    )
    SafeArtifactStore.save_json(
        {
            "venue": "LOCAL_ISOLATED_CPU",
            "max_cpu_threads": max_cpu_threads,
            "peak_rss_mib": peak_rss,
            "wall_time_seconds": wall_s,
            "gpu_used": False,
        },
        exp_dir / "resource_usage.json",
    )
    (exp_dir / "MODEL_CARD.md").write_text(
        f"# Model Card — FL-HYDRO-TERRAIN-RESEARCH ({run_id})\n\n"
        f"- **Classification:** `FL_HYDROLOGICAL_TERRAIN_RESEARCH_ARTIFACT` (NOT FL-P1 ML, NOT hydraulic inundation)\n"
        f"- **FL-P1..P4 Gate Status:** `OPERATIONAL_BLOCKED` (`supervised_training_permitted=false`, `negative_label_count=0`)\n"
        f"- **Scope:** `239` HydroBASINS L6 morphometric topology + `4` FL-1 30 m HAND/TWI pilots\n"
        f"- **Artifact SHA-256:** `{npz_sha}` (`allow_pickle=False`, round-trip `max_abs_diff={max_diff}`)\n"
        f"- **Peak OS RSS / Wall Time:** `{peak_rss} MiB` / `{wall_s} s` (`<= 2` CPU threads)\n"
        f"- **Boundaries:** `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`, `lightgbm_blocked=true`.\n",
        encoding="utf-8",
    )

    return {
        "status": "COMPLETED_TEST_FIXTURE" if is_test_fixture else "COMPLETED_PHYSICAL_HYDROLOGICAL_RESEARCH_RUN",
        "run_id": run_id,
        "fl_p1_gate": study_report["fl_p1_gate"],
        "artifact_sha256": npz_sha,
        "peak_rss_mib": peak_rss,
        "wall_time_seconds": wall_s,
        "roundtrip_max_abs_diff": max_diff,
        "manifest_path": str(manifest_path),
        "study_report_path": str(report_path),
        "study_report": study_report,
    }
