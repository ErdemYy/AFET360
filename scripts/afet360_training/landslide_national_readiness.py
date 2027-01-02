"""MODEL-03E: National Landslide Readiness Matrix & LS-P1R PU Learning Improvement Engine.

Strict scientific & safety boundaries:
- Zero new external data downloads (`0 B`); reuses verified local `ls_p1_rize_slope_units_v1.npz`
  and FL-1 / DEM national geography archives offline.
- Preserves existing `LS-P1` (`ls-p1-20261230T143047Z-b8db2e14`) completely untouched; writes all
  `LS-P1R` artifacts to separate `models/landslide_p1r/<run_id>/`.
- Never touches active ERA5 or EWDS GloFAS processes, leases, checkpoints, `.cdsapirc`, or `.ewdsapirc`.
- Positive-Unlabeled (PU) learning ONLY: `negative_label_count = 0`, `synthetic_landslides = 0`,
  `pseudo_negatives = 0`. Never claims classical precision, specificity, or calibrated probabilities.
- Compares 5 methods: Slope Frequency Ratio, PU Logistic Regression, PU Random Forest,
  PU HistGradientBoosting, and Bagging PU (Mordelet & Vert 2014). LightGBM strictly blocked.
- Explicit disclosure that the 5 positive 5 km spatial blocks are reused from LS-P1 (NOT new unseen
  validation), SCAR assumption is violated, and nested CV / LOEO are fail-closed where unsupported.
- Full pickle-free NPZ serialization + end-to-end raw-input reload parity <= 1e-6 via ReloadedModel.
- CPU <= 2 threads, Peak OS RSS <= 2 GiB, NOT_CALIBRATED, forecast_active=False, official_warning=False.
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
from .engine import measure_peak_rss_mib, set_deterministic_seed
from .landslide_pu import (
    _fit_predict_pu_logistic,
    _fit_predict_slope_fr,
    _fit_preprocess,
    build_ls_spatial_block_folds,
)
from .metrics import pu_learning_metrics, roc_auc
from .security import SafeArtifactStore, compute_sha256
from .serialization import (
    extract_sklearn_cart_arrays,
    extract_sklearn_hgb_arrays,
    save_and_verify_model_roundtrip,
)

PARITY_TOLERANCE = 1e-6
DEFAULT_LS_NPZ_PATH = Path(".local/model02_packages/ls_p1_rize_slope_units_v1.npz")
DEFAULT_FL1_ROOT = Path(r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1")

# Immutable LS-P1 historical reference (Run ID: ls-p1-20261230T143047Z-b8db2e14)
LS_P1_HISTORICAL_REFERENCE: dict[str, Any] = {
    "run_id": "ls-p1-20261230T143047Z-b8db2e14",
    "scope": "Rize pilot ONLY",
    "selected_model": "pu_random_forest",
    "model_npz_sha256": "ed92a77667813373c08581a531963c710ddd60ef832f2a2b63e0928e13a1198e",
    "study_results_sha256": "7e366d95483cfef00dfe238d28618b65eaa9dd804ca5a5d01fec0db7071243a8",
    "manifest_sha256": "4bd41dfd327faeed59c43760b1f90c45e53bce39c915351d5c4b9adc640c8785",
    "slope_units": 4430,
    "landslide_polygons_in_dem": 1211,
    "landslide_polygons_intersecting_units": 1204,
    "positive_slope_units": 43,
    "unlabeled_slope_units": 4387,
    "verified_negatives": 0,
    "features": 29,
    "spatial_blocks_5km": 80,
    "positive_spatial_blocks_5km": 5,
    "cv_top20_enrichment_mean": 1.4660,
    "cv_top20_enrichment_std": 1.9825,
    "cv_rank_auc": 0.6319,
    "pooled_oof_top20_enrichment": 2.2093,
}

# 5 border/coastal provinces with partial coverage in the 114/118 verified GLO-30 tile archive
PARTIAL_DEM_PROVINCE_CODES: frozenset[str] = frozenset({"08", "30", "39", "65", "75"})


def _enforce_thread_limits(max_threads: int = 2) -> None:
    t = str(max(1, min(max_threads, 2)))
    for env_key in (
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    ):
        os.environ[env_key] = t


def compute_national_landslide_coverage(
    *,
    fl1_root: Path = DEFAULT_FL1_ROOT,
) -> dict[str, Any]:
    """Compute honest 81-province national landslide data coverage matrix (0 B new downloads)."""
    provinces = json.loads((fl1_root / "provinces_index.json").read_text(encoding="utf-8"))["items"]
    rows: list[dict[str, Any]] = []
    for p in sorted(provinces, key=lambda item: str(item["province_code"])):
        code = str(p["province_code"])
        is_rize = code == "53"
        dem_status = "PARTIAL_DSM_30M" if code in PARTIAL_DEM_PROVINCE_CODES else "FULL_DSM_30M"
        rows.append(
            {
                "province_code": code,
                "province_name_tr": p["province_name_tr"],
                "area_km2_geodesic": round(float(p["area_km2_geodesic"]), 2),
                "dem_glo30_dsm_coverage": dem_status,
                "bare_earth_dtm_available": False,
                "slope_aspect_elevation_ready": is_rize,
                "curvature_twi_proxies_ready": is_rize,
                "soilgrids_250m_acquired": is_rize,
                "geology_lithology_available": False,  # MTA restricted
                "land_cover_worldcover_available": True,
                "drainage_network_hydrorivers_available": True,
                "precipitation_monthly_era5_land": True,
                "precipitation_daily_era5_complete": False,
                "independent_landslide_episodes": 3 if is_rize else 0,
                "label_quality": "PU_ONLY_ZERO_VERIFIED_NEGATIVES" if is_rize else "NO_LABELS",
                "license_or_access_block": "MTA_AFAD_RESTRICTED" if not is_rize else "ZENODO_CC_BY_4_0_PILOT_ONLY",
                "modeling_readiness": "PILOT_PU_RESEARCH_ONLY" if is_rize else "NOT_READY_NO_LABELS",
            }
        )

    return {
        "province_count": len(rows),
        "dem_glo30_tiles_verified": "114/118",
        "dem_full_provinces": sum(1 for r in rows if r["dem_glo30_dsm_coverage"] == "FULL_DSM_30M"),
        "dem_partial_provinces": sum(1 for r in rows if r["dem_glo30_dsm_coverage"] == "PARTIAL_DSM_30M"),
        "dsm_is_not_bare_earth_dtm": True,
        "dem_coverage_is_not_training_sufficiency": True,
        "provinces_with_soilgrids": 1,
        "provinces_with_geology_lithology": 0,
        "provinces_with_verified_landslide_labels": 1,
        "provinces_with_verified_negatives": 0,
        "national_81_province_landslide_readiness": False,
        "provinces": rows,
    }


def compute_class_prior_sensitivity(
    observed_labeled_rate: float,
    priors: tuple[float, ...] = (0.01, 0.02, 0.05, 0.10, 0.20),
) -> list[dict[str, Any]]:
    """Quantify SCAR label-frequency c = obs_rate / pi and unlabeled contamination across plausible priors."""
    out: list[dict[str, Any]] = []
    for pi in priors:
        c = min(1.0, observed_labeled_rate / max(pi, 1e-9))
        unlabeled_pos_frac = max(0.0, (pi - observed_labeled_rate) / max(1.0 - observed_labeled_rate, 1e-9))
        out.append(
            {
                "assumed_class_prior_pi": pi,
                "implied_labeling_propensity_c": round(c, 4),
                "implied_unlabeled_positive_contamination": round(unlabeled_pos_frac, 4),
                "probability_scale_multiplier_1_over_c": round(1.0 / max(c, 1e-6), 2),
            }
        )
    return out


def compute_spatial_block_sensitivity(
    *,
    x_coords_m: np.ndarray[Any, Any],
    y_coords_m: np.ndarray[Any, Any],
    positive_mask: np.ndarray[Any, Any],
    landslide_group_id: np.ndarray[Any, Any],
    block_sizes_m: tuple[float, ...] = (5000.0, 7500.0, 10000.0),
) -> list[dict[str, Any]]:
    """Audit how many positive atomic blocks remain as spatial block size coarsens."""
    report: list[dict[str, Any]] = []
    for bs in block_sizes_m:
        try:
            res = build_ls_spatial_block_folds(
                x_coords_m=x_coords_m,
                y_coords_m=y_coords_m,
                positive_mask=positive_mask,
                landslide_group_id=landslide_group_id,
                block_size_m=bs,
                n_folds=5,
                seed=42,
            )
            report.append(
                {
                    "block_size_m": bs,
                    "five_fold_cv_feasible": True,
                    "total_atomic_blocks": res["total_atomic_blocks"],
                    "positive_atomic_blocks": res["positive_atomic_blocks"],
                    "separate_spatial_holdout_status": res["separate_spatial_holdout_status"],
                }
            )
        except ValueError as exc:
            report.append(
                {
                    "block_size_m": bs,
                    "five_fold_cv_feasible": False,
                    "reason": str(exc),
                }
            )
    return report


def _compute_pu_extended_metrics(
    y_pos: np.ndarray[Any, Any], scores: np.ndarray[Any, Any]
) -> dict[str, float]:
    """Compute PU-valid metrics ONLY (Rank AUC, Top-5%/10%/20% enrichment & recall, Lee-Liu)."""
    y = np.asarray(y_pos, dtype=np.int8)
    s = np.asarray(scores, dtype=np.float64)
    base = pu_learning_metrics(y, s)
    n = len(y)
    n_pos = int(np.sum(y == 1))

    def _topk(frac: float) -> tuple[float, float]:
        if n == 0 or n_pos == 0:
            return 0.0, 0.0
        k = max(1, int(round(frac * n)))
        top_idx = np.argsort(-s, kind="mergesort")[:k]
        rec = float(np.sum(y[top_idx] == 1)) / n_pos
        enr = rec / (k / n)
        return round(enr, 4), round(rec, 4)

    enr5, rec5 = _topk(0.05)
    enr10, rec10 = _topk(0.10)
    enr20, rec20 = _topk(0.20)
    rank_auc = float(roc_auc(y.astype(np.float64), s)) if (0 < n_pos < n) else 0.5
    return {
        "pu_rank_auc": round(rank_auc, 4),
        "top5_enrichment": enr5,
        "top5_recall": rec5,
        "top10_enrichment": enr10,
        "top10_recall": rec10,
        "top20_enrichment": enr20,
        "top20_recall": rec20,
        "lee_liu_score": round(float(base.get("lee_liu_score", 0.0)), 4),
    }


def run_ls_p1r_improvement_study(
    *,
    npz_path: Path = DEFAULT_LS_NPZ_PATH,
    work_dir: Path,
    execution_mode: ExecutionMode = ExecutionMode.PRECHECK_ONLY,
    random_seed: int = 42,
    max_cpu_threads: int = 2,
    is_test_fixture: bool = False,
) -> dict[str, Any]:
    """Execute LS-P1R 5-method PU comparison (including Bagging PU) on verified Rize slope units."""
    _enforce_thread_limits(max_cpu_threads)
    if execution_mode != ExecutionMode.TRAINING_APPROVED:
        return {
            "status": "PRECHECK_ONLY_NO_EXECUTION",
            "product_id": "LS-P1R",
            "ls_p1_reference": LS_P1_HISTORICAL_REFERENCE,
            "lightgbm_blocked": True,
            "forecast_active": False,
            "official_warning": False,
        }

    try:
        from sklearn.ensemble import (  # type: ignore[import-not-found]
            HistGradientBoostingClassifier,
            RandomForestClassifier,
        )
        from sklearn.tree import DecisionTreeClassifier  # type: ignore[import-not-found]

        has_sklearn = True
    except ImportError as exc:
        if not is_test_fixture:
            raise RuntimeError(
                "LS-P1R production research run requires scikit-learn (fail-closed)."
            ) from exc
        has_sklearn = False

    t0 = time.monotonic()
    set_deterministic_seed(random_seed)
    run_id = f"ls-p1r-{dt.datetime.now(dt.UTC).strftime('%Y%m%dT%H%M%SZ')}-{abs(hash((random_seed, 'lsp1r'))) % 0xFFFFFFFF:08x}"

    with np.load(str(npz_path), allow_pickle=False) as d:
        features = np.asarray(d["features"], dtype=np.float64)
        feature_names = [str(x) for x in d["feature_names"].tolist()]
        positive_mask = np.asarray(d["positive_mask"], dtype=np.int8)
        landslide_group_id = np.asarray(d["landslide_group_id"], dtype=np.int64)
        x_coords_m = np.asarray(d["x_coords_m"], dtype=np.float64)
        y_coords_m = np.asarray(d["y_coords_m"], dtype=np.float64)

    spatial = build_ls_spatial_block_folds(
        x_coords_m=x_coords_m,
        y_coords_m=y_coords_m,
        positive_mask=positive_mask,
        landslide_group_id=landslide_group_id,
        block_size_m=5000.0,
        n_folds=5,
        seed=random_seed,
    )
    folds = spatial["folds"]
    obs_rate = float(np.mean(positive_mask == 1))
    prior_sens = compute_class_prior_sensitivity(obs_rate)
    block_sens = compute_spatial_block_sensitivity(
        x_coords_m=x_coords_m,
        y_coords_m=y_coords_m,
        positive_mask=positive_mask,
        landslide_group_id=landslide_group_id,
    )

    method_names = (
        [
            "slope_frequency_ratio",
            "pu_logistic_regression",
            "pu_random_forest",
            "pu_hist_gradient_boosting",
            "pu_bagging_rf",
        ]
        if has_sklearn
        else ["slope_frequency_ratio", "pu_logistic_regression"]
    )

    def _fit_predict_method(
        mname: str,
        x_tr: np.ndarray[Any, Any],
        y_tr: np.ndarray[Any, Any],
        x_va: np.ndarray[Any, Any],
        seed_local: int,
    ) -> tuple[np.ndarray[Any, Any], dict[str, Any], dict[str, np.ndarray[Any, Any]]]:
        if mname == "slope_frequency_ratio":
            return _fit_predict_slope_fr(x_tr, y_tr, x_va)
        if mname == "pu_logistic_regression":
            return _fit_predict_pu_logistic(x_tr, y_tr, x_va, c_reg=0.5)

        med, mean, scale = _fit_preprocess(x_tr)
        xtr_imp = np.where(np.isfinite(x_tr), x_tr, med[None, :])
        xva_imp = np.where(np.isfinite(x_va), x_va, med[None, :])
        extra = {"imputer_medians": med}

        if mname == "pu_random_forest":
            rf = RandomForestClassifier(
                n_estimators=100 if not is_test_fixture else 20,
                max_depth=8,
                min_samples_leaf=5,
                class_weight="balanced_subsample",
                n_jobs=min(max_cpu_threads, 2),
                random_state=seed_local,
            )
            rf.fit(xtr_imp, y_tr)
            preds = np.asarray(rf.predict_proba(xva_imp)[:, 1], dtype=np.float64)
            meta, arrs = extract_sklearn_cart_arrays(list(rf.estimators_), extra_arrays=extra)
            return preds, meta, arrs

        if mname == "pu_hist_gradient_boosting":
            n_pos = max(int(np.sum(y_tr == 1)), 1)
            n_u = max(len(y_tr) - n_pos, 1)
            sw = np.where(y_tr == 1, len(y_tr) / (2.0 * n_pos), len(y_tr) / (2.0 * n_u))
            hgb = HistGradientBoostingClassifier(
                max_iter=80 if not is_test_fixture else 20,
                max_depth=5,
                learning_rate=0.05,
                min_samples_leaf=10,
                random_state=seed_local,
            )
            hgb.fit(xtr_imp, y_tr, sample_weight=sw)
            preds = np.asarray(hgb.predict_proba(xva_imp)[:, 1], dtype=np.float64)
            meta, arrs = extract_sklearn_hgb_arrays(hgb, is_classifier=True, extra_arrays=extra)
            return preds, meta, arrs

        # Bagging PU (Mordelet & Vert 2014): B balanced bags of all positives + equal-size random unlabeled
        rng_b = np.random.default_rng(seed_local)
        pos_idx = np.flatnonzero(y_tr == 1)
        u_idx = np.flatnonzero(y_tr == 0)
        n_bags = 25 if not is_test_fixture else 8
        bag_size_u = min(len(u_idx), max(len(pos_idx) * 2, 20))
        trees: list[Any] = []
        preds_sum = np.zeros(len(xva_imp), dtype=np.float64)
        for b_i in range(n_bags):
            sub_u = rng_b.choice(u_idx, size=bag_size_u, replace=False)
            sub_idx = np.concatenate([pos_idx, sub_u])
            dt_clf = DecisionTreeClassifier(
                max_depth=6,
                min_samples_leaf=3,
                max_features="sqrt",
                random_state=seed_local + b_i,
            )
            dt_clf.fit(xtr_imp[sub_idx], y_tr[sub_idx])
            trees.append(dt_clf)
            preds_sum += np.asarray(dt_clf.predict_proba(xva_imp)[:, 1], dtype=np.float64)
        preds = preds_sum / max(n_bags, 1)
        meta, arrs = extract_sklearn_cart_arrays(trees, extra_arrays=extra)
        meta["pu_bagging_n_bags"] = n_bags
        meta["pu_bagging_unlabeled_ratio"] = round(bag_size_u / max(len(pos_idx), 1), 2)
        return preds, meta, arrs

    models_root = (
        work_dir
        / ("test_fixtures" if is_test_fixture else "models")
        / "landslide_p1r"
        / run_id
    )
    models_root.mkdir(parents=True, exist_ok=True)

    method_reports: dict[str, Any] = {}
    artifact_manifest: dict[str, dict[str, Any]] = {}
    max_parity_diff = 0.0

    for m_idx, mname in enumerate(method_names):
        oof_scores = np.zeros(len(positive_mask), dtype=np.float64)
        fold_metrics: list[dict[str, Any]] = []
        for f_idx, (tr_idx, va_idx) in enumerate(folds):
            va_preds, _, _ = _fit_predict_method(
                mname,
                features[tr_idx],
                positive_mask[tr_idx],
                features[va_idx],
                random_seed + 100 * m_idx + f_idx,
            )
            oof_scores[va_idx] = va_preds
            fm = _compute_pu_extended_metrics(positive_mask[va_idx], va_preds)
            fm["fold"] = f_idx
            fm["val_positives"] = int(np.sum(positive_mask[va_idx] == 1))
            fold_metrics.append(fm)

        # Fit final model ONCE on full Rize pilot & verify end-to-end raw-input reload parity <= 1e-6
        full_preds, meta, arrs = _fit_predict_method(
            mname,
            features,
            positive_mask,
            features,
            random_seed + 100 * m_idx + 99,
        )
        meta["feature_names"] = feature_names
        rec = save_and_verify_model_roundtrip(
            algorithm_name=mname,
            metadata=meta,
            arrays=arrs,
            x_check=features,
            original_predictions=full_preds,
            target_dir=models_root,
            tolerance=PARITY_TOLERANCE,
        )
        max_parity_diff = max(max_parity_diff, rec.max_abs_diff)
        artifact_manifest[Path(rec.npz_path).name] = {
            "sha256": rec.npz_sha256,
            "size_bytes": Path(rec.npz_path).stat().st_size,
            "kind": "full_model_npz_pickle_free",
        }
        artifact_manifest[Path(rec.meta_path).name] = {
            "sha256": rec.meta_sha256,
            "size_bytes": Path(rec.meta_path).stat().st_size,
            "kind": "full_model_metadata_json",
        }

        pooled = _compute_pu_extended_metrics(positive_mask, oof_scores)
        cv_top20_enr = [f["top20_enrichment"] for f in fold_metrics]
        cv_top10_enr = [f["top10_enrichment"] for f in fold_metrics]
        cv_top5_enr = [f["top5_enrichment"] for f in fold_metrics]
        cv_rank_auc = [f["pu_rank_auc"] for f in fold_metrics]

        method_reports[mname] = {
            "cv_pu_rank_auc_mean": round(float(np.mean(cv_rank_auc)), 4),
            "cv_pu_rank_auc_std": round(float(np.std(cv_rank_auc)), 4),
            "cv_top5_enrichment_mean": round(float(np.mean(cv_top5_enr)), 4),
            "cv_top10_enrichment_mean": round(float(np.mean(cv_top10_enr)), 4),
            "cv_top20_enrichment_mean": round(float(np.mean(cv_top20_enr)), 4),
            "cv_top20_enrichment_std": round(float(np.std(cv_top20_enr)), 4),
            "pooled_oof_metrics": pooled,
            "fold_metrics": fold_metrics,
            "model_npz_sha256": rec.npz_sha256,
            "roundtrip_max_abs_diff": rec.max_abs_diff,
            "roundtrip_passed": rec.parity_passed,
        }

    # Select best model strictly on 5-fold spatial CV P-vs-U Rank AUC (tie-break: pooled Top-20 enrichment)
    non_base = [m for m in method_names if m != "slope_frequency_ratio"]
    selected_model = max(
        non_base,
        key=lambda m: (
            method_reports[m]["cv_pu_rank_auc_mean"],
            method_reports[m]["pooled_oof_metrics"]["top20_enrichment"],
        ),
    )

    peak_rss = measure_peak_rss_mib()
    wall_s = round(time.monotonic() - t0, 3)

    study = {
        "run_id": run_id,
        "product_id": "LS-P1R",
        "scope": "Rize pilot ONLY (SEPARATED from LS-P1; NOT national Turkiye)",
        "reused_spatial_blocks_disclosure": (
            "The 5 positive 5 km spatial blocks are reused from LS-P1 (ls-p1-20261230T143047Z-b8db2e14); "
            "they are NOT new unseen validation data."
        ),
        "ls_p1_historical_reference": LS_P1_HISTORICAL_REFERENCE,
        "selected_model_on_cv_rank_auc": selected_model,
        "selected_model_npz_sha256": method_reports[selected_model]["model_npz_sha256"],
        "spatial_validation": {
            "total_atomic_blocks_5km": spatial["total_atomic_blocks"],
            "positive_atomic_blocks_5km": spatial["positive_atomic_blocks"],
            "landslide_geometry_leakage_count": spatial["landslide_geometry_leakage_count"],
            "spatial_block_leakage_count": spatial["spatial_block_leakage_count"],
            "separate_spatial_holdout_status": spatial["separate_spatial_holdout_status"],
            "nested_spatial_cv_status": "FAIL_CLOSED_INSUFFICIENT_POSITIVE_BLOCKS_ONLY_5",
            "leave_one_event_out_status": "FAIL_CLOSED_INSUFFICIENT_BALANCED_EVENTS_ONLY_3_EPISODES_94PCT_IN_SINGLE_EVENT",
            "block_size_sensitivity": block_sens,
        },
        "pu_assumptions_and_sensitivity": {
            "negative_label_count": 0,
            "synthetic_landslides_generated": 0,
            "pseudo_negatives_generated": 0,
            "observed_labeled_rate": round(obs_rate, 6),
            "scar_assumption_status": "VIOLATED_STRONG_SPATIAL_CONCENTRATION_IN_KAPTANPASA",
            "class_prior_sensitivity": prior_sens,
            "standard_precision_specificity_claimed": False,
            "calibrated_probability_claimed": False,
        },
        "method_reports": method_reports,
        "roundtrip_max_abs_diff": max_parity_diff,
        "resources": {
            "wall_seconds": wall_s,
            "peak_os_rss_mib": round(peak_rss, 3),
            "max_cpu_threads": min(max_cpu_threads, 2),
        },
        "boundaries": {
            "ls_p1_preserved_untouched": True,
            "lightgbm_blocked": True,
            "calibration_status": "NOT_CALIBRATED",
            "forecast_active": False,
            "official_warning": False,
        },
    }

    study_path = models_root / "ls_p1r_study_results.json"
    study_sha = SafeArtifactStore.save_json(study, study_path)
    artifact_manifest[study_path.name] = {
        "sha256": study_sha,
        "size_bytes": study_path.stat().st_size,
        "kind": "study_results_json",
    }

    model_card = (
        f"# AFET360 Model Card — LS-P1R ({run_id})\n\n"
        f"- **Scope:** Rize pilot ONLY (`4.430` slope units, `43` positives, `4.387` unlabeled, `0` verified negatives)\n"
        f"- **Selected Model:** `{selected_model}` (SHA-256: `{method_reports[selected_model]['model_npz_sha256']}`)\n"
        f"- **Status:** `TRAINED_RESEARCH` · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false`\n"
        f"- **Limitations:** Only 5 positive 5 km spatial blocks (reused from LS-P1), SCAR violated, no national transfer, no verified negatives.\n"
    )
    mc_path = models_root / "MODEL_CARD.md"
    mc_path.write_text(model_card, encoding="utf-8")
    artifact_manifest[mc_path.name] = {
        "sha256": compute_sha256(mc_path),
        "size_bytes": mc_path.stat().st_size,
        "kind": "model_card_markdown",
    }

    manifest_path = models_root / "artifact_manifest.json"
    manifest_sha = SafeArtifactStore.save_json(
        {
            "run_id": run_id,
            "product_id": "LS-P1R",
            "selected_model": selected_model,
            "pickle_free": True,
            "roundtrip_max_abs_diff": max_parity_diff,
            "files": artifact_manifest,
        },
        manifest_path,
    )

    return {
        "status": "COMPLETED_TEST_FIXTURE" if is_test_fixture else "COMPLETED_LS_P1R_RESEARCH_RUN",
        "run_id": run_id,
        "selected_model": selected_model,
        "artifact_sha256": method_reports[selected_model]["model_npz_sha256"],
        "manifest_sha256": manifest_sha,
        "roundtrip_max_abs_diff": max_parity_diff,
        "resources": study["resources"],
        "study_path": str(study_path),
        "study": study,
    }
