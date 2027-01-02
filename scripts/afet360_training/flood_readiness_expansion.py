"""MODEL-03D-R: National Flood Data Readiness, Label QA & 5-Model Hydrological Research Expansion.

Strictly offline (`0 B` new external downloads) reuse of verified MODEL-03D + FL-1..FL-3R archives:
- Reuses 4 GloFAS v4 pilot series (1997-2025, 10,592 valid days/pilot), EMSR868 AOI01 & AOI02
  vector packages, 239 HydroBASINS L6, 2,416 HydroBASINS L8, 49,900 HydroRIVERS, and 81 provinces.
- Prevents L6/L8 area double counting via separate hierarchical accounting + Pfafstetter 6-digit link.
- Prevents counting EMSR868 AOI01 & AOI02 as 2 independent flood events (1 activation = 1 event).
- Enforces 5-class scientific flood label contract (missing record != negative).
- Compares 5 models (Persistence, Seasonal Climatology, AR Ridge, Random Forest,
  HistGradientBoosting) across 1, 3, and 7 day horizons with horizon-aligned embargo,
  train-only preprocessing, RMSE/MAE/NSE/KGE/high-flow metrics, and reused-test disclosure.
- Keeps FL-P1..P4 strictly OPERATIONAL_BLOCKED, lightgbm_blocked=True, NOT_CALIBRATED,
  forecast_active=False, official_warning=False, validated_inundation_prediction=False.
- Never touches ERA5 run-loop/lease/checkpoint/~/.cdsapirc or Kaggle WF-P1R bundles.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import time
import zipfile
from pathlib import Path
from typing import Any

import numpy as np

from .contracts import ExecutionMode
from .engine import measure_peak_rss_mib, set_deterministic_seed
from .flood_data_acquisition import FloodLabelClass
from .security import SafeArtifactStore, compute_sha256

DEFAULT_FL1_ROOT = Path(r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1")
DEFAULT_M03D_ROOT = Path(r".local\research\model02\flood_model03d")

PILOT_L6_PROVINCE_CODES: dict[str, tuple[str, ...]] = {
    "pilot-01-western-black-sea": ("37", "74", "57"),  # Kastamonu, Bartin, Sinop
    "pilot-02-meric-ergene": ("22", "59", "39"),  # Edirne, Tekirdag, Kirklareli
    "pilot-03-western-mediterranean": ("07", "48"),  # Antalya, Mugla
    "pilot-04-lower-seyhan": ("01", "33"),  # Adana, Mersin
}


def _enforce_thread_limits(max_threads: int = 2) -> None:
    t = str(max(1, min(max_threads, 2)))
    for env_key in (
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    ):
        os.environ[env_key] = t


def compute_kge(
    y_true: np.ndarray[Any, Any], y_pred: np.ndarray[Any, Any]
) -> dict[str, float]:
    """Compute Kling-Gupta Efficiency (KGE 2009) and its three components (r, alpha, beta)."""
    yt = np.asarray(y_true, dtype=np.float64)
    yp = np.asarray(y_pred, dtype=np.float64)
    mu_t = float(np.mean(yt))
    mu_p = float(np.mean(yp))
    sd_t = float(np.std(yt))
    sd_p = float(np.std(yp))
    if sd_t < 1e-12 or sd_p < 1e-12:
        r = 0.0
    else:
        r = float(np.corrcoef(yt, yp)[0, 1])
        if not np.isfinite(r):
            r = 0.0
    alpha = sd_p / max(sd_t, 1e-12)
    beta = mu_p / max(mu_t, 1e-12) if abs(mu_t) > 1e-12 else 1.0
    kge = 1.0 - math.sqrt((r - 1.0) ** 2 + (alpha - 1.0) ** 2 + (beta - 1.0) ** 2)
    return {
        "kge": round(float(kge), 4),
        "kge_r": round(float(r), 4),
        "kge_alpha": round(float(alpha), 4),
        "kge_beta": round(float(beta), 4),
    }


def compute_hydrological_metrics(
    y_true: np.ndarray[Any, Any],
    y_pred: np.ndarray[Any, Any],
    *,
    high_flow_threshold_m3s: float,
) -> dict[str, Any]:
    """Compute RMSE, MAE, Bias, NSE, KGE, and high-flow (>= train P95) metrics."""
    yt = np.asarray(y_true, dtype=np.float64)
    yp = np.asarray(y_pred, dtype=np.float64)
    err = yp - yt
    rmse = float(np.sqrt(np.mean(err**2)))
    mae = float(np.mean(np.abs(err)))
    bias = float(np.mean(err))
    denom = float(np.sum((yt - float(np.mean(yt))) ** 2))
    nse = 1.0 - float(np.sum(err**2)) / max(denom, 1e-12)
    kge_d = compute_kge(yt, yp)

    hf_mask = yt >= high_flow_threshold_m3s
    if np.any(hf_mask):
        hf_err = yp[hf_mask] - yt[hf_mask]
        hf_rmse = float(np.sqrt(np.mean(hf_err**2)))
        hf_bias = float(np.mean(hf_err))
    else:
        hf_rmse = 0.0
        hf_bias = 0.0

    tp = int(np.sum((yp >= high_flow_threshold_m3s) & hf_mask))
    fp = int(np.sum((yp >= high_flow_threshold_m3s) & (~hf_mask)))
    fn = int(np.sum((yp < high_flow_threshold_m3s) & hf_mask))
    csi = tp / max(tp + fp + fn, 1)
    pod = tp / max(tp + fn, 1)
    far = fp / max(tp + fp, 1)

    return {
        "rmse_m3s": round(rmse, 4),
        "mae_m3s": round(mae, 4),
        "bias_m3s": round(bias, 4),
        "nse": round(nse, 4),
        **kge_d,
        "high_flow_days": int(np.sum(hf_mask)),
        "high_flow_rmse_m3s": round(hf_rmse, 4),
        "high_flow_bias_m3s": round(hf_bias, 4),
        "high_flow_p95_csi": round(float(csi), 4),
        "high_flow_p95_pod": round(float(pod), 4),
        "high_flow_p95_far": round(float(far), 4),
    }


def audit_model03dr_reused_archives(
    *,
    m03d_root: Path = DEFAULT_M03D_ROOT,
    fl1_root: Path = DEFAULT_FL1_ROOT,
) -> dict[str, Any]:
    """Independent SHA-256 and metadata audit of reused MODEL-03D & FL-1 archives (0 B downloads)."""
    files_spec = {
        "glofas_v4_pilot_smoke_npz": m03d_root / "glofas_v4_pilot_smoke" / "glofas_v4_pilot_smoke.npz",
        "emsr868_aoi01_zip": m03d_root / "cems_rapid_mapping" / "EMSR868_AOI01_DEL_PRODUCT_v1.zip",
        "emsr868_aoi02_zip": m03d_root / "cems_rapid_mapping" / "EMSR868_AOI02_DEL_PRODUCT_v2.zip",
        "model03d_manifest_json": m03d_root / "model03d_manifest.json",
        "fl1_summary_json": fl1_root / "fl1_summary.json",
        "hydrobasins_l6_index_json": fl1_root / "hydrobasins_l6_index.json",
        "hydrobasins_l8_index_json": fl1_root / "hydrobasins_l8_index.json",
        "hydrorivers_index_json": fl1_root / "hydrorivers_index.json",
        "crosswalk_province_hybas_l6_json": fl1_root / "crosswalk_province_hybas_l6.json",
        "provinces_index_json": fl1_root / "provinces_index.json",
    }
    verified: dict[str, dict[str, Any]] = {}
    missing: list[str] = []
    for key, fp in files_spec.items():
        if not fp.is_file():
            missing.append(key)
            continue
        verified[key] = {
            "filename": fp.name,
            "size_bytes": fp.stat().st_size,
            "sha256": compute_sha256(fp),
        }

    glofas_check: dict[str, Any] = {}
    npz_fp = files_spec["glofas_v4_pilot_smoke_npz"]
    if npz_fp.is_file():
        with np.load(str(npz_fp), allow_pickle=False) as d:
            pids = [str(x) for x in d["pilot_ids"].tolist()]
            dates = [str(x) for x in d["dates_iso"].tolist()]
            mat = d["river_discharge_m3s"]
            valid_per_pilot = {
                pids[i]: int(np.sum(np.isfinite(mat[i]))) for i in range(len(pids))
            }
            fin0 = np.where(np.isfinite(mat[0]))[0]
            glofas_check = {
                "pilot_count": len(pids),
                "valid_days_per_pilot": valid_per_pilot,
                "first_valid_date": dates[int(fin0[0])] if fin0.size else None,
                "last_valid_date": dates[int(fin0[-1])] if fin0.size else None,
                "all_pilots_10592_valid": all(v == 10592 for v in valid_per_pilot.values()),
            }

    return {
        "new_external_bytes_downloaded": 0,
        "all_required_present": len(missing) == 0,
        "missing_files": missing,
        "verified_files": verified,
        "glofas_verified_summary": glofas_check,
    }


def compute_national_hydrological_coverage(
    *,
    fl1_root: Path = DEFAULT_FL1_ROOT,
) -> dict[str, Any]:
    """Compute national 81-province + 239 L6 + 2,416 L8 coverage WITHOUT L6/L8 double counting."""
    provinces = json.loads((fl1_root / "provinces_index.json").read_text(encoding="utf-8"))["items"]
    hybas_l6 = json.loads((fl1_root / "hydrobasins_l6_index.json").read_text(encoding="utf-8"))["items"]
    hybas_l8 = json.loads((fl1_root / "hydrobasins_l8_index.json").read_text(encoding="utf-8"))["items"]
    crosswalk = json.loads((fl1_root / "crosswalk_province_hybas_l6.json").read_text(encoding="utf-8"))["items"]
    fl1_sum = json.loads((fl1_root / "fl1_summary.json").read_text(encoding="utf-8"))

    # Classify GloFAS 0.05 deg (~25 km2) grid cell representation adequacy separately for L6 and L8
    def _glofas_rep_summary(items: list[dict[str, Any]]) -> dict[str, Any]:
        up_areas = [max(float(x.get("up_area_km2", 0.0)), float(x.get("sub_area_km2", 0.0))) for x in items]
        sub_areas = [float(x.get("sub_area_km2", 0.0)) for x in items]
        rep = sum(1 for a in up_areas if a >= 500.0)
        marg = sum(1 for a in up_areas if 100.0 <= a < 500.0)
        subgrid = sum(1 for a in up_areas if a < 100.0)
        return {
            "basin_count": len(items),
            "sum_sub_area_km2_this_level_only": round(sum(sub_areas), 2),
            "glofas_representative_ge_500km2": rep,
            "glofas_marginal_100_to_500km2": marg,
            "glofas_subgrid_lt_100km2": subgrid,
            "glofas_representative_pct": round(100.0 * rep / max(len(items), 1), 2),
        }

    l6_summary = _glofas_rep_summary(hybas_l6)
    l8_summary = _glofas_rep_summary(hybas_l8)

    # Verify Pfafstetter hierarchy: L8 6-digit prefix maps into L6 (never sum L6 + L8 areas!)
    l6_pfafs = {str(x["pfaf_id"])[:6] for x in hybas_l6}
    l8_matched_to_l6 = sum(1 for x in hybas_l8 if str(x["pfaf_id"])[:6] in l6_pfafs)

    # Per-province coverage table (81 provinces) using non-sliver crosswalk links ONLY
    l6_by_id = {str(x["hybas_id"]): x for x in hybas_l6}
    pilot_prov_codes = {c for codes in PILOT_L6_PROVINCE_CODES.values() for c in codes}
    links_by_prov: dict[str, list[dict[str, Any]]] = {}
    for lk in crosswalk:
        if not lk.get("sliver_flag", False):
            links_by_prov.setdefault(str(lk["source_feature_id"]), []).append(lk)

    province_rows: list[dict[str, Any]] = []
    provs_with_l6 = 0
    provs_with_glofas_rep_l6 = 0
    provs_with_glofas_pilot_series = 0
    for prov in sorted(provinces, key=lambda p: str(p["province_code"])):
        pcode = str(prov["province_code"])
        plinks = links_by_prov.get(pcode, [])
        l6_ids = [str(lk["target_feature_id"]) for lk in plinks]
        max_up = max(
            (float(l6_by_id[lid]["up_area_km2"]) for lid in l6_ids if lid in l6_by_id),
            default=0.0,
        )
        has_rep = max_up >= 500.0
        has_pilot_glofas = pcode in pilot_prov_codes
        if l6_ids:
            provs_with_l6 += 1
        if has_rep:
            provs_with_glofas_rep_l6 += 1
        if has_pilot_glofas:
            provs_with_glofas_pilot_series += 1
        province_rows.append(
            {
                "province_code": pcode,
                "province_name_tr": prov["province_name_tr"],
                "area_km2_geodesic": round(float(prov["area_km2_geodesic"]), 2),
                "non_sliver_l6_basin_count": len(l6_ids),
                "max_intersecting_l6_up_area_km2": round(max_up, 2),
                "glofas_grid_representative": has_rep,
                "glofas_pilot_series_acquired": has_pilot_glofas,
                "dem_glo30_dsm_available": True,
                "monthly_era5_land_available": True,
                "daily_era5_national_complete": False,
                "dsi_gauge_observations_available": False,
                "verified_cems_footprint_available": pcode == "22",  # Edirne transboundary EMSR868
                "province_model_readiness": "NOT_READY_OBSERVATION_GAP",
            }
        )

    return {
        "province_count": len(provinces),
        "total_turkey_geodesic_area_km2": round(
            float(fl1_sum["province_validation"]["total_area_km2_geodesic"]), 2
        ),
        "double_counting_prevention": {
            "l6_and_l8_areas_never_summed": True,
            "l8_basins_nested_under_l6_pfaf6": l8_matched_to_l6,
            "l8_total_basins": len(hybas_l8),
            "explanation": "HydroBASINS L8 is a nested sub-division of L6; areas are accounted strictly per level.",
        },
        "hydrobasins_l6_coverage": l6_summary,
        "hydrobasins_l8_coverage": l8_summary,
        "hydrorivers_summary": fl1_sum["hydrorivers_summary"],
        "province_coverage_aggregates": {
            "provinces_with_non_sliver_l6_link": provs_with_l6,
            "provinces_with_glofas_representative_l6_basin": provs_with_glofas_rep_l6,
            "provinces_with_acquired_glofas_pilot_series": provs_with_glofas_pilot_series,
            "provinces_with_monthly_era5_land_reanalysis": 81,
            "provinces_with_verified_national_daily_era5": 0,  # 105/105 run-loop still in progress
            "provinces_with_dem_glo30_dsm_tiles": "114/118 national tiles (30 m DSM, NOT bare-earth DTM)",
            "provinces_with_dsi_gauge_observations": 0,
            "provinces_with_verified_cems_footprint": 1,  # Edirne (transboundary EMSR868)
            "national_81_province_model_readiness": False,
        },
        "observation_vs_reanalysis_separation": {
            "reanalysis_sources": ["ERA5-Land monthly (DR-2R..7R)", "GloFAS v4 pilot (Open-Meteo CC-BY-4.0)"],
            "independent_observation_sources": ["CEMS EMSR868 (1 transboundary event, 2 AOIs)"],
            "blocked_or_missing_observations": [
                "DSİ Akım Gözlem İstasyonları (AGİ) — kurumsal izin gerekli",
                "AFAD/DSİ ulusal taşkın ayak izi envanteri — kurumsal izin gerekli",
                "DFO 61 kayıt — lisans belirsiz ve kaba poligon (COARSE_REGION_POLYGON)",
                "Copernicus EWDS cems-glofas-historical — HTTP 403 politika onayı bekleniyor",
            ],
        },
        "province_sample_top10": province_rows[:10],
        "province_count_verified": len(province_rows),
    }


def audit_emsr868_label_quality(
    *,
    m03d_root: Path = DEFAULT_M03D_ROOT,
) -> dict[str, Any]:
    """Quality control of EMSR868 AOI01 & AOI02 flood polygons enforcing 1-event deduplication."""
    from pyproj import Geod
    from shapely.geometry import shape  # type: ignore[import-untyped]

    geod = Geod(ellps="WGS84")
    cems_dir = m03d_root / "cems_rapid_mapping"
    pkgs = [
        ("AOI01", cems_dir / "EMSR868_AOI01_DEL_PRODUCT_v1.zip"),
        ("AOI02", cems_dir / "EMSR868_AOI02_DEL_PRODUCT_v2.zip"),
    ]
    aoi_reports: list[dict[str, Any]] = []
    total_polys = 0
    total_valid = 0
    total_invalid = 0
    total_flood_km2 = 0.0
    total_aoi_km2 = 0.0
    total_no_flood_km2 = 0.0

    for aoi_tag, zp in pkgs:
        if not zp.is_file():
            raise FileNotFoundError(f"Missing EMSR868 package: {zp}")
        with zipfile.ZipFile(zp) as zf:
            obs_name = next(n for n in zf.namelist() if "observedEventA" in n and n.endswith(".json"))
            aoi_name = next(n for n in zf.namelist() if "areaOfInterestA" in n and n.endswith(".json"))
            obs_gj = json.loads(zf.read(obs_name).decode("utf-8"))
            aoi_gj = json.loads(zf.read(aoi_name).decode("utf-8"))

        areas_m2: list[float] = []
        valid_cnt = 0
        invalid_cnt = 0
        empty_cnt = 0
        for feat in obs_gj.get("features", []):
            g = shape(feat["geometry"])
            if g.is_empty:
                empty_cnt += 1
                continue
            if g.is_valid:
                valid_cnt += 1
            else:
                invalid_cnt += 1
            a_m2, _ = geod.geometry_area_perimeter(g)
            areas_m2.append(abs(float(a_m2)))

        aoi_area_km2 = 0.0
        for feat in aoi_gj.get("features", []):
            g = shape(feat["geometry"])
            if not g.is_empty:
                a_m2, _ = geod.geometry_area_perimeter(g)
                aoi_area_km2 += abs(float(a_m2)) / 1_000_000.0

        flood_km2 = sum(areas_m2) / 1_000_000.0
        no_flood_km2 = max(0.0, aoi_area_km2 - flood_km2)
        total_polys += len(areas_m2)
        total_valid += valid_cnt
        total_invalid += invalid_cnt
        total_flood_km2 += flood_km2
        total_aoi_km2 += aoi_area_km2
        total_no_flood_km2 += no_flood_km2

        aoi_reports.append(
            {
                "aoi_tag": aoi_tag,
                "zip_filename": zp.name,
                "zip_sha256": compute_sha256(zp),
                "polygon_count": len(areas_m2),
                "valid_geometry_count": valid_cnt,
                "invalid_geometry_count": invalid_cnt,
                "empty_geometry_count": empty_cnt,
                "min_polygon_area_m2": round(min(areas_m2), 2) if areas_m2 else 0.0,
                "median_polygon_area_m2": round(float(np.median(areas_m2)), 2) if areas_m2 else 0.0,
                "max_polygon_area_m2": round(max(areas_m2), 2) if areas_m2 else 0.0,
                "flood_observed_km2": round(flood_km2, 4),
                "observed_no_flood_km2": round(no_flood_km2, 4),
                "total_aoi_km2": round(aoi_area_km2, 4),
            }
        )

    return {
        "activation_code": "EMSR868",
        "independent_physical_event_count": 1,  # AOI01 + AOI02 belong to the SAME event (NEVER counted as 2!)
        "aoi_count": len(aoi_reports),
        "total_flood_polygons": total_polys,
        "valid_polygons": total_valid,
        "invalid_polygons": total_invalid,
        "total_flood_observed_km2": round(total_flood_km2, 4),
        "total_observed_no_flood_km2": round(total_no_flood_km2, 4),
        "total_verified_aoi_km2": round(total_aoi_km2, 4),
        "five_class_label_contract": [c.value for c in FloodLabelClass],
        "missing_record_is_never_negative": True,
        "aois": aoi_reports,
    }


def _build_causal_discharge_features(
    q: np.ndarray[Any, Any],
    doys: np.ndarray[Any, Any],
    doy_clim: np.ndarray[Any, Any],
    *,
    horizon: int,
) -> tuple[np.ndarray[Any, Any], np.ndarray[Any, Any], np.ndarray[Any, Any], np.ndarray[Any, Any]]:
    """Build strictly causal features (<= t) for predicting discharge at t + horizon."""
    lags = (0, 1, 2, 3, 6, 13)
    max_lag = max(lags)
    t_idx = np.arange(max_lag, len(q) - horizon, dtype=np.int64)
    y_idx = t_idx + horizon

    log_q = np.log1p(np.maximum(q, 0.0))
    cols: list[np.ndarray[Any, Any]] = [log_q[t_idx - lg] for lg in lags]
    # 3-day and 7-day causal rolling mean & max
    win3 = np.column_stack([log_q[t_idx - k] for k in range(3)])
    win7 = np.column_stack([log_q[t_idx - k] for k in range(7)])
    cols.append(np.mean(win3, axis=1))
    cols.append(np.max(win3, axis=1))
    cols.append(np.mean(win7, axis=1))
    cols.append(np.max(win7, axis=1))
    # Rising-limb / recession differences (strictly causal)
    cols.append(log_q[t_idx] - log_q[t_idx - 1])
    cols.append(log_q[t_idx] - log_q[t_idx - 3])
    # Calendar seasonality + training-only climatology at target day
    cols.append(np.sin(2.0 * math.pi * doys[t_idx] / 365.25))
    cols.append(np.cos(2.0 * math.pi * doys[t_idx] / 365.25))
    cols.append(np.log1p(np.maximum(doy_clim[doys[y_idx]], 0.0)))

    X = np.column_stack(cols)
    y_raw = q[y_idx]
    return X, y_raw, t_idx, y_idx


def run_model03dr_hydrological_study(
    *,
    glofas_npz_path: Path,
    work_dir: Path,
    execution_mode: ExecutionMode = ExecutionMode.PRECHECK_ONLY,
    random_seed: int = 42,
    max_cpu_threads: int = 2,
    is_test_fixture: bool = False,
) -> dict[str, Any]:
    """5-model (Persistence, Climatology, AR Ridge, RF, HGB) x 3-horizon (1d, 3d, 7d) GloFAS pilot study."""
    _enforce_thread_limits(max_cpu_threads)
    if execution_mode != ExecutionMode.TRAINING_APPROVED:
        return {"status": "PRECHECK_ONLY_NO_EXECUTION"}

    try:
        from sklearn.ensemble import (  # type: ignore[import-not-found]
            HistGradientBoostingRegressor,
            RandomForestRegressor,
        )

        has_sklearn = True
    except ImportError as exc:
        if not is_test_fixture:
            raise RuntimeError(
                "MODEL-03D-R 5-model hydrological study requires scikit-learn (fail-closed)."
            ) from exc
        has_sklearn = False

    t0 = time.monotonic()
    set_deterministic_seed(random_seed)
    run_id = f"fl-glofas-03dr-{dt.datetime.now(dt.UTC).strftime('%Y%m%dT%H%M%SZ')}-{abs(hash((random_seed, '03dr'))) % 0xFFFFFFFF:08x}"

    with np.load(str(glofas_npz_path), allow_pickle=False) as d:
        pilot_ids = [str(x) for x in d["pilot_ids"].tolist()]
        dates_iso = [str(x) for x in d["dates_iso"].tolist()]
        discharge = d["river_discharge_m3s"].astype(np.float64)

    years = np.array([int(s[:4]) for s in dates_iso], dtype=np.int32)
    doys = np.array([dt.date.fromisoformat(s).timetuple().tm_yday for s in dates_iso], dtype=np.int32)

    horizons = (1, 3, 7)
    alphas = (0.5, 2.0, 10.0, 50.0)
    results_table: list[dict[str, Any]] = []
    summary_arrays: dict[str, np.ndarray[Any, Any]] = {}
    max_roundtrip_diff = 0.0

    for p_idx, pid in enumerate(pilot_ids):
        q = discharge[p_idx]
        base_tr = years <= 2015
        # Training-only seasonal climatology and P95 high-flow threshold
        doy_clim = np.zeros(367, dtype=np.float64)
        global_tr_mean = float(np.nanmean(q[base_tr]))
        for d_i in range(1, 367):
            m = base_tr & (doys == d_i) & np.isfinite(q)
            doy_clim[d_i] = float(np.mean(q[m])) if np.any(m) else global_tr_mean
        q95_train = float(np.nanpercentile(q[base_tr], 95))

        for h in horizons:
            embargo_days = max(7, h)
            val_mask = (years >= 2016) & (years <= 2020)
            test_mask = years >= 2021
            val_idx_all = np.where(val_mask)[0]
            test_idx_all = np.where(test_mask)[0]
            if val_idx_all.size > embargo_days:
                val_mask[val_idx_all[:embargo_days]] = False
            if test_idx_all.size > embargo_days:
                test_mask[test_idx_all[:embargo_days]] = False

            X, y_raw, t_idx, y_idx = _build_causal_discharge_features(q, doys, doy_clim, horizon=h)
            y_log = np.log1p(np.maximum(y_raw, 0.0))

            finite_row = np.all(np.isfinite(X), axis=1) & np.isfinite(y_raw) & np.isfinite(q[t_idx])
            tr_sel = base_tr[y_idx] & base_tr[t_idx] & finite_row
            va_sel = val_mask[y_idx] & finite_row
            te_sel = test_mask[y_idx] & finite_row

            # Training-only standardization
            mu = np.mean(X[tr_sel], axis=0)
            sd = np.std(X[tr_sel], axis=0)
            sd = np.where(sd < 1e-8, 1.0, sd)
            X_tr_s = (X[tr_sel] - mu) / sd
            X_va_s = (X[va_sel] - mu) / sd
            X_te_s = (X[te_sel] - mu) / sd

            y_tr_log = y_log[tr_sel]
            y_va_raw = y_raw[va_sel]
            y_te_raw = y_raw[te_sel]

            # 1. Persistence & 2. Seasonal Climatology
            pred_va_pers = q[t_idx[va_sel]]
            pred_te_pers = q[t_idx[te_sel]]
            pred_va_clim = doy_clim[doys[y_idx[va_sel]]]
            pred_te_clim = doy_clim[doys[y_idx[te_sel]]]

            # 3. AR Ridge (alpha chosen strictly on VALIDATION)
            X_tr_b = np.column_stack([X_tr_s, np.ones(X_tr_s.shape[0])])
            X_va_b = np.column_stack([X_va_s, np.ones(X_va_s.shape[0])])
            X_te_b = np.column_stack([X_te_s, np.ones(X_te_s.shape[0])])
            eye = np.eye(X_tr_b.shape[1], dtype=np.float64)
            eye[-1, -1] = 0.0
            best_w = np.zeros(X_tr_b.shape[1], dtype=np.float64)
            best_va_rmse = math.inf
            for a in alphas:
                w = np.linalg.solve(X_tr_b.T @ X_tr_b + a * eye, X_tr_b.T @ y_tr_log)
                pv = np.expm1(np.clip(X_va_b @ w, 0.0, 15.0))
                rv = float(np.sqrt(np.mean((pv - y_va_raw) ** 2)))
                if rv < best_va_rmse:
                    best_va_rmse = rv
                    best_w = w
            pred_va_ridge = np.expm1(np.clip(X_va_b @ best_w, 0.0, 15.0))
            pred_te_ridge = np.expm1(np.clip(X_te_b @ best_w, 0.0, 15.0))

            val_preds: dict[str, np.ndarray[Any, Any]] = {
                "persistence": pred_va_pers,
                "seasonal_climatology": pred_va_clim,
                "ar_ridge": pred_va_ridge,
            }
            test_preds: dict[str, np.ndarray[Any, Any]] = {
                "persistence": pred_te_pers,
                "seasonal_climatology": pred_te_clim,
                "ar_ridge": pred_te_ridge,
            }
            non_ref_list: list[str] = ["ar_ridge"]

            if has_sklearn:
                # 4. Random Forest Regressor (CPU <= 2 threads)
                rf = RandomForestRegressor(
                    n_estimators=40 if is_test_fixture else 80,
                    max_depth=10,
                    min_samples_leaf=5,
                    n_jobs=min(max_cpu_threads, 2),
                    random_state=random_seed,
                )
                rf.fit(X[tr_sel], y_tr_log)
                val_preds["random_forest"] = np.expm1(np.clip(rf.predict(X[va_sel]), 0.0, 15.0))
                test_preds["random_forest"] = np.expm1(np.clip(rf.predict(X[te_sel]), 0.0, 15.0))

                # 5. HistGradientBoosting Regressor (LightGBM strictly blocked)
                hgb = HistGradientBoostingRegressor(
                    max_iter=60 if is_test_fixture else 120,
                    max_depth=6,
                    learning_rate=0.05,
                    random_state=random_seed,
                )
                hgb.fit(X[tr_sel], y_tr_log)
                val_preds["hist_gradient_boosting"] = np.expm1(np.clip(hgb.predict(X[va_sel]), 0.0, 15.0))
                test_preds["hist_gradient_boosting"] = np.expm1(np.clip(hgb.predict(X[te_sel]), 0.0, 15.0))
                non_ref_list.extend(["random_forest", "hist_gradient_boosting"])

            val_rmse_map = {
                m: float(np.sqrt(np.mean((pv - y_va_raw) ** 2))) for m, pv in val_preds.items()
            }
            best_ml_on_val = min(non_ref_list, key=lambda m: val_rmse_map[m])

            test_metrics = {
                m: compute_hydrological_metrics(y_te_raw, pt, high_flow_threshold_m3s=q95_train)
                for m, pt in test_preds.items()
            }
            best_ref_rmse = min(
                test_metrics["persistence"]["rmse_m3s"],
                test_metrics["seasonal_climatology"]["rmse_m3s"],
            )
            sel_rmse = test_metrics[best_ml_on_val]["rmse_m3s"]
            impr_pct = round(100.0 * (best_ref_rmse - sel_rmse) / max(best_ref_rmse, 1e-9), 2)
            beats_ref = sel_rmse < best_ref_rmse

            kp = f"{pid.replace('-', '_')}_h{h}"
            summary_arrays[f"{kp}_ridge_w"] = best_w
            summary_arrays[f"{kp}_te_x_b"] = X_te_b[:25]
            summary_arrays[f"{kp}_te_ridge_pred"] = pred_te_ridge[:25]

            results_table.append(
                {
                    "pilot_id": pid,
                    "horizon_days": h,
                    "embargo_days": embargo_days,
                    "train_samples": int(np.sum(tr_sel)),
                    "val_samples": int(np.sum(va_sel)),
                    "test_samples": int(np.sum(te_sel)),
                    "train_p95_m3s": round(q95_train, 4),
                    "val_selected_model": best_ml_on_val,
                    "val_rmse_by_model": {k: round(v, 4) for k, v in val_rmse_map.items()},
                    "test_metrics_by_model": test_metrics,
                    "best_ref_test_rmse_m3s": best_ref_rmse,
                    "selected_model_test_rmse_m3s": sel_rmse,
                    "rmse_improvement_vs_best_ref_pct": impr_pct,
                    "beats_both_baselines": beats_ref,
                    "lifecycle_status": "TRAINED_RESEARCH_PILOT_ONLY" if beats_ref else "BASELINE_NOT_BEATEN",
                }
            )

    models_root = work_dir / ("test_fixtures" if is_test_fixture else "models") / "flood_glofas_03dr" / run_id
    models_root.mkdir(parents=True, exist_ok=True)
    npz_path = models_root / "fl_glofas_03dr_pilot_summary.npz"
    npz_sha = SafeArtifactStore.save_npz(summary_arrays, npz_path)

    with np.load(str(npz_path), allow_pickle=False) as loaded:
        for pid in pilot_ids:
            for h in horizons:
                kp = f"{pid.replace('-', '_')}_h{h}"
                re_p = np.expm1(np.clip(loaded[f"{kp}_te_x_b"] @ loaded[f"{kp}_ridge_w"], 0.0, 15.0))
                diff = float(np.max(np.abs(re_p - loaded[f"{kp}_te_ridge_pred"])))
                max_roundtrip_diff = max(max_roundtrip_diff, diff)
    if max_roundtrip_diff > 1e-6:
        raise RuntimeError(f"MODEL-03D-R NPZ round-trip mismatch: {max_roundtrip_diff}")

    peak_rss = measure_peak_rss_mib()
    wall_s = round(time.monotonic() - t0, 3)

    summary = {
        "run_id": run_id,
        "product_class": "FL_GLOFAS_PILOT_HYDROLOGICAL_RESEARCH_ARTIFACT",
        "reused_test_window_disclosure": (
            "Test period 2021-2025 was previously evaluated in MODEL-03D; it is NOT a brand-new unseen test set. "
            "Model selection was performed strictly on Validation (2016-2020) with horizon-aligned embargo."
        ),
        "glofas_is_model_reanalysis_not_dsi_gauge": True,
        "not_operational_fl_p3": True,
        "calibration_status": "NOT_CALIBRATED",
        "forecast_active": False,
        "official_warning": False,
        "validated_inundation_prediction": False,
        "lightgbm_blocked": True,
        "horizons_days": list(horizons),
        "models_compared": (
            [
                "persistence",
                "seasonal_climatology",
                "ar_ridge",
                "random_forest",
                "hist_gradient_boosting",
            ]
            if has_sklearn
            else ["persistence", "seasonal_climatology", "ar_ridge"]
        ),
        "beats_both_baselines_count": sum(1 for r in results_table if r["beats_both_baselines"]),
        "total_pilot_horizons": len(results_table),
        "results_table": results_table,
        "artifact": {
            "npz_path": str(npz_path),
            "npz_size_bytes": npz_path.stat().st_size,
            "npz_sha256": npz_sha,
            "roundtrip_max_abs_diff": max_roundtrip_diff,
            "pickle_free": True,
        },
        "resources": {
            "wall_seconds": wall_s,
            "peak_os_rss_mib": round(peak_rss, 3),
            "max_cpu_threads": min(max_cpu_threads, 2),
        },
    }
    SafeArtifactStore.save_json(summary, models_root / "study_metadata.json")
    return summary
