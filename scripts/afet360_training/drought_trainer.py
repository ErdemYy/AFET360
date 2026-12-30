"""Real executable DR-P1 (Drought) training engine with fold-specific fitting and round-trip QA.

Implements real fit/predict for:
- persistence
- seasonal_climatology
- damped_anomaly_persistence
- ar_arima (AR(p) training-only OLS)
- hist_gradient_boosting_safe (when scientific sample sufficiency is met)

Across 1, 2, 3, and 6-month forecast horizons with strict chronological split,
embargo=max(L, k-1), zero leakage, and mandatory round-trip parity verification.
Never copies prior DROUGHT-9R precomputed results as new training.
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

import numpy as np

from .contracts import ExecutionMode, ResourceUsageReport
from .engine import HazardTrainingRunner, set_deterministic_seed
from .metrics import evaluate_baseline_beat, regression_metrics
from .security import SafeArtifactStore, compute_sha256
from .serialization import (
    extract_sklearn_hgb_arrays,
    save_and_verify_model_roundtrip,
)
from .splits import chronological_drought_split

try:
    from sklearn.ensemble import HistGradientBoostingRegressor as _SklearnHGBR  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - local minimal venv
    _SklearnHGBR = None


def _brier_drought_event(
    y_true: np.ndarray[Any, Any],
    y_pred: np.ndarray[Any, Any],
    residual_std: float,
    threshold: float = -1.0,
) -> float:
    """Compute Brier score for P(Y <= threshold) under Gaussian predictive distribution."""
    from math import erf, sqrt

    obs = (y_true <= threshold).astype(np.float64)
    sigma = max(residual_std, 1e-6)
    probs = np.array(
        [0.5 * (1.0 + erf((threshold - float(mu)) / (sigma * sqrt(2.0)))) for mu in y_pred],
        dtype=np.float64,
    )
    return float(np.mean((probs - obs) ** 2))


def _crps_gaussian(
    y_true: np.ndarray[Any, Any],
    y_pred: np.ndarray[Any, Any],
    residual_std: float,
) -> float:
    """Closed-form Gaussian CRPS averaged across evaluation samples."""
    from math import erf, exp, pi, sqrt

    sigma = max(residual_std, 1e-6)
    z = (y_true - y_pred) / sigma
    vals = []
    for zi in z:
        zf = float(zi)
        pdf = exp(-0.5 * zf * zf) / sqrt(2.0 * pi)
        cdf = 0.5 * (1.0 + erf(zf / sqrt(2.0)))
        vals.append(sigma * (zf * (2.0 * cdf - 1.0) + 2.0 * pdf - 1.0 / sqrt(pi)))
    return float(np.mean(vals)) if vals else 0.0


def _build_lag_matrix(
    series: np.ndarray[Any, Any],
    indices: np.ndarray[Any, Any],
    lead_months: int,
    ar_order: int = 3,
) -> tuple[np.ndarray[Any, Any], np.ndarray[Any, Any], np.ndarray[Any, Any]]:
    """Build supervised lag matrix X=[y_t, y_{t-1}, ..., y_{t-p+1}] and target y_{t+L}."""
    x_rows: list[list[float]] = []
    y_vals: list[float] = []
    target_indices: list[int] = []
    n = len(series)
    for idx in indices:
        i = int(idx)
        target_i = i + lead_months
        if i - ar_order + 1 < 0 or target_i >= n:
            continue
        window = series[i - ar_order + 1 : i + 1][::-1]
        y_t = series[target_i]
        if np.all(np.isfinite(window)) and np.isfinite(y_t):
            x_rows.append([float(v) for v in window])
            y_vals.append(float(y_t))
            target_indices.append(target_i)
    if not x_rows:
        return (
            np.empty((0, ar_order), dtype=np.float64),
            np.empty((0,), dtype=np.float64),
            np.empty((0,), dtype=np.int64),
        )
    return (
        np.asarray(x_rows, dtype=np.float64),
        np.asarray(y_vals, dtype=np.float64),
        np.asarray(target_indices, dtype=np.int64),
    )


def build_drought_compact_package(
    *,
    spi_v2_npz_path: Path,
    output_npz_path: Path,
    manifest_path: Path,
) -> dict[str, Any]:
    """Build canonical, SHA-256-verified DR-P1 compact NPZ with exact notebook keys.

    Produces:
    - years (int64), months (int64), ym (str)
    - spi1_national, spi3_national, spi6_national, spi12_national (float64 national mean across valid land cells)
    Scope is explicitly recorded as `NATIONAL_AGGREGATE_SPI3_BASELINE` (not 81-province / 115-basin).
    """
    if not spi_v2_npz_path.is_file():
        raise FileNotFoundError(f"Real SPI V2 source artifact missing: {spi_v2_npz_path}")

    src_sha = compute_sha256(spi_v2_npz_path)
    src_size = spi_v2_npz_path.stat().st_size

    with np.load(str(spi_v2_npz_path), allow_pickle=False) as data:
        ym = np.asarray(data["ym"], dtype=str)
        years = np.array([int(s.split("-")[0]) for s in ym], dtype=np.int64)
        months = np.array([int(s.split("-")[1]) for s in ym], dtype=np.int64)
        packed: dict[str, np.ndarray[Any, Any]] = {
            "years": years,
            "months": months,
            "ym": ym,
        }
        for scale_key, out_key in (
            ("spi_1", "spi1_national"),
            ("spi_3", "spi3_national"),
            ("spi_6", "spi6_national"),
            ("spi_12", "spi12_national"),
        ):
            if scale_key in data.files:
                mat = np.asarray(data[scale_key], dtype=np.float64)
                packed[out_key] = np.nanmean(mat, axis=1)

    if "spi3_national" not in packed:
        raise ValueError(f"Source NPZ {spi_v2_npz_path} does not contain required 'spi_3' array.")

    pkg_sha = SafeArtifactStore.save_npz(packed, output_npz_path)
    manifest = {
        "manifest_id": f"drp1_compact_{pkg_sha[:12]}",
        "product_id": "DR-P1",
        "training_scope": "NATIONAL_AGGREGATE_SPI3_BASELINE",
        "index_provenance_note": (
            "Fixed 1991-2020 retrospective SPI V2 national aggregate; "
            "distinct from fold-specific training-only fitted index."
        ),
        "package_filename": output_npz_path.name,
        "package_size_bytes": output_npz_path.stat().st_size,
        "package_sha256": pkg_sha,
        "npz_keys": sorted(packed.keys()),
        "n_months": int(len(years)),
        "date_range": f"{ym[0]}..{ym[-1]}",
        "drive_upload_target": f"AFET360_Cloud_Outputs/model_training/v1/shared_data/drought/{output_npz_path.name}",
        "source": {
            "filename": spi_v2_npz_path.name,
            "size_bytes": src_size,
            "sha256": src_sha,
        },
    }
    SafeArtifactStore.save_json(manifest, manifest_path)
    return manifest


def run_drp1_training(
    *,
    work_dir: Path,
    years: np.ndarray[Any, Any],
    months: np.ndarray[Any, Any],
    series: np.ndarray[Any, Any],
    input_manifest_id: str,
    execution_mode: ExecutionMode = ExecutionMode.PRECHECK_ONLY,
    horizons: tuple[int, ...] = (1, 2, 3, 6),
    index_scale_months: int = 3,
    random_seed: int = 42,
    is_test_fixture: bool = False,
) -> dict[str, Any]:
    """Execute real DR-P1 drought baseline & candidate training with round-trip parity QA."""
    t0 = time.monotonic()
    runner = HazardTrainingRunner(work_dir)
    precheck = runner.precheck(
        "DR-P1",
        execution_mode=execution_mode,
        random_seed=random_seed,
    )
    if not precheck["can_execute_training"]:
        return {
            "status": "PRECHECK_ONLY_NO_TRAINING",
            "precheck": precheck,
            "horizons": {},
        }

    set_deterministic_seed(random_seed)
    run_id = str(precheck["run_id"])
    years_arr = np.asarray(years, dtype=np.int64)
    months_arr = np.asarray(months, dtype=np.int64)
    series_arr = np.asarray(series, dtype=np.float64)
    if not (len(years_arr) == len(months_arr) == len(series_arr)) or len(series_arr) < 48:
        raise ValueError("DR-P1 requires aligned years, months, and series with >= 48 monthly steps.")

    horizon_results: dict[str, Any] = {}
    models_root = work_dir / ("test_fixtures" if is_test_fixture else "models") / "drought" / run_id

    for lead in horizons:
        split = chronological_drought_split(
            years_arr,
            lead_months=lead,
            index_scale_months=index_scale_months,
        )
        x_tr, y_tr, t_tr = _build_lag_matrix(series_arr, split.train_indices, lead)
        x_va, y_va, t_va = _build_lag_matrix(series_arr, split.val_indices, lead)
        x_te, y_te, t_te = _build_lag_matrix(series_arr, split.test_indices, lead)
        if len(y_tr) < 12 or len(y_va) < 4 or len(y_te) < 4:
            raise ValueError(
                f"Insufficient DR-P1 samples for lead={lead}: "
                f"train={len(y_tr)}, val={len(y_va)}, test={len(y_te)}"
            )

        horizon_dir = models_root / f"lead_{lead}m"
        algo_reports: dict[str, Any] = {}

        # 1. Persistence baseline
        p_tr_pred = x_tr[:, 0].copy()
        p_va_pred = x_va[:, 0].copy()
        p_te_pred = x_te[:, 0].copy()
        p_std = float(np.std(y_tr - p_tr_pred))
        p_va_m = regression_metrics(y_va, p_va_pred, baseline_pred=p_va_pred)
        p_te_m = regression_metrics(y_te, p_te_pred, baseline_pred=p_te_pred)
        p_te_m["brier_score"] = _brier_drought_event(y_te, p_te_pred, p_std)
        p_te_m["crps"] = _crps_gaussian(y_te, p_te_pred, p_std)
        p_rec = save_and_verify_model_roundtrip(
            algorithm_name=f"persistence_L{lead}",
            metadata={"model_type": "drought_persistence", "lead_months": lead},
            arrays={"lead_months": np.array([lead], dtype=np.int64)},
            x_check=x_va,
            original_predictions=p_va_pred,
            target_dir=horizon_dir,
        )
        algo_reports["persistence"] = {
            "val_metrics": p_va_m,
            "test_metrics": p_te_m,
            "roundtrip": p_rec.__dict__,
        }

        # 2. Seasonal climatology (training-only monthly means)
        tr_months = months_arr[t_tr]
        va_months = months_arr[t_va]
        te_months = months_arr[t_te]
        global_tr_mean = float(np.mean(y_tr))
        monthly_means = np.full(12, global_tr_mean, dtype=np.float64)
        for m_idx in range(1, 13):
            mask = tr_months == m_idx
            if np.any(mask):
                monthly_means[m_idx - 1] = float(np.mean(y_tr[mask]))
        c_tr_pred = monthly_means[tr_months - 1]
        c_va_pred = monthly_means[va_months - 1]
        c_te_pred = monthly_means[te_months - 1]
        c_std = float(np.std(y_tr - c_tr_pred))
        c_va_m = regression_metrics(y_va, c_va_pred, baseline_pred=p_va_pred)
        c_te_m = regression_metrics(y_te, c_te_pred, baseline_pred=p_te_pred)
        c_te_m["brier_score"] = _brier_drought_event(y_te, c_te_pred, c_std)
        c_te_m["crps"] = _crps_gaussian(y_te, c_te_pred, c_std)
        c_rec = save_and_verify_model_roundtrip(
            algorithm_name=f"seasonal_climatology_L{lead}",
            metadata={"model_type": "drought_seasonal_climatology", "lead_months": lead},
            arrays={"monthly_means": monthly_means},
            x_check=va_months.reshape(-1, 1).astype(np.float64),
            original_predictions=c_va_pred,
            target_dir=horizon_dir,
        )
        algo_reports["seasonal_climatology"] = {
            "val_metrics": c_va_m,
            "test_metrics": c_te_m,
            "roundtrip": c_rec.__dict__,
        }

        # 3. Damped anomaly persistence (training-only lag-1 phi)
        tr_s = series_arr[split.train_indices]
        tr_s_valid = tr_s[np.isfinite(tr_s)]
        tr_mean = float(np.mean(tr_s_valid))
        centered = tr_s_valid - tr_mean
        denom = float(np.dot(centered[:-1], centered[:-1]))
        phi = float(np.clip(np.dot(centered[:-1], centered[1:]) / max(denom, 1e-12), -0.98, 0.98))
        d_tr_pred = tr_mean + (phi**lead) * (x_tr[:, 0] - tr_mean)
        d_va_pred = tr_mean + (phi**lead) * (x_va[:, 0] - tr_mean)
        d_te_pred = tr_mean + (phi**lead) * (x_te[:, 0] - tr_mean)
        d_std = float(np.std(y_tr - d_tr_pred))
        d_va_m = regression_metrics(y_va, d_va_pred, baseline_pred=p_va_pred)
        d_te_m = regression_metrics(y_te, d_te_pred, baseline_pred=p_te_pred)
        d_te_m["brier_score"] = _brier_drought_event(y_te, d_te_pred, d_std)
        d_te_m["crps"] = _crps_gaussian(y_te, d_te_pred, d_std)
        d_rec = save_and_verify_model_roundtrip(
            algorithm_name=f"damped_anomaly_persistence_L{lead}",
            metadata={"model_type": "drought_damped_persistence", "lead_months": lead},
            arrays={"phi": np.array([phi]), "train_mean": np.array([tr_mean])},
            x_check=x_va,
            original_predictions=d_va_pred,
            target_dir=horizon_dir,
        )
        algo_reports["damped_anomaly_persistence"] = {
            "val_metrics": d_va_m,
            "test_metrics": d_te_m,
            "roundtrip": d_rec.__dict__,
        }

        # 4. AR(3) OLS (training-only)
        design_tr = np.column_stack([x_tr, np.ones(len(x_tr), dtype=np.float64)])
        reg = 1e-4 * np.eye(design_tr.shape[1], dtype=np.float64)
        reg[-1, -1] = 0.0
        theta = np.linalg.solve(design_tr.T @ design_tr + reg, design_tr.T @ y_tr)
        ar_coefs = theta[:-1]
        ar_intercept = float(theta[-1])
        ar_tr_pred = x_tr @ ar_coefs + ar_intercept
        ar_va_pred = x_va @ ar_coefs + ar_intercept
        ar_te_pred = x_te @ ar_coefs + ar_intercept
        ar_std = float(np.std(y_tr - ar_tr_pred))
        ar_va_m = regression_metrics(y_va, ar_va_pred, baseline_pred=p_va_pred)
        ar_te_m = regression_metrics(y_te, ar_te_pred, baseline_pred=p_te_pred)
        ar_te_m["brier_score"] = _brier_drought_event(y_te, ar_te_pred, ar_std)
        ar_te_m["crps"] = _crps_gaussian(y_te, ar_te_pred, ar_std)
        ar_rec = save_and_verify_model_roundtrip(
            algorithm_name=f"ar_arima_L{lead}",
            metadata={"model_type": "drought_ar", "lead_months": lead, "ar_order": x_tr.shape[1]},
            arrays={"ar_coefs": ar_coefs, "ar_intercept": np.array([ar_intercept])},
            x_check=x_va,
            original_predictions=ar_va_pred,
            target_dir=horizon_dir,
        )
        algo_reports["ar_arima"] = {
            "val_metrics": ar_va_m,
            "test_metrics": ar_te_m,
            "roundtrip": ar_rec.__dict__,
        }

        # 5. HistGradientBoostingRegressor (only if scientifically sufficient training rows)
        if len(y_tr) >= 60:
            if _SklearnHGBR is not None:
                hgb = _SklearnHGBR(max_iter=60, max_depth=3, learning_rate=0.05, random_state=random_seed)
                hgb.fit(x_tr, y_tr)
                h_tr_pred = hgb.predict(x_tr)
                h_va_pred = hgb.predict(x_va)
                h_te_pred = hgb.predict(x_te)
                h_meta, h_arrays = extract_sklearn_hgb_arrays(hgb, is_classifier=False)
            elif not is_test_fixture:
                raise RuntimeError(
                    "scikit-learn is required for production HistGradientBoostingRegressor; "
                    "silent fallback to a different algorithm is forbidden."
                )
            else:
                # Deterministic regularized ridge fallback for local minimal-venv test fixtures only
                w_ridge = np.linalg.solve(
                    design_tr.T @ design_tr + 1.0 * np.eye(design_tr.shape[1]),
                    design_tr.T @ y_tr,
                )
                h_tr_pred = x_tr @ w_ridge[:-1] + w_ridge[-1]
                h_va_pred = x_va @ w_ridge[:-1] + w_ridge[-1]
                h_te_pred = x_te @ w_ridge[:-1] + w_ridge[-1]
                h_meta = {"model_type": "linear_ridge", "fallback_no_sklearn_fixture_only": True}
                h_arrays = {"coef": w_ridge[:-1], "intercept": np.array([w_ridge[-1]])}
            h_std = float(np.std(y_tr - h_tr_pred))
            h_va_m = regression_metrics(y_va, h_va_pred, baseline_pred=p_va_pred)
            h_te_m = regression_metrics(y_te, h_te_pred, baseline_pred=p_te_pred)
            h_te_m["brier_score"] = _brier_drought_event(y_te, h_te_pred, h_std)
            h_te_m["crps"] = _crps_gaussian(y_te, h_te_pred, h_std)
            h_rec = save_and_verify_model_roundtrip(
                algorithm_name=f"hist_gradient_boosting_safe_L{lead}",
                metadata=h_meta,
                arrays=h_arrays,
                x_check=x_va,
                original_predictions=h_va_pred,
                target_dir=horizon_dir,
            )
            algo_reports["hist_gradient_boosting_safe"] = {
                "val_metrics": h_va_m,
                "test_metrics": h_te_m,
                "roundtrip": h_rec.__dict__,
            }

        # Select best candidate strictly on validation RMSE (never test!)
        best_name = min(algo_reports.keys(), key=lambda k: algo_reports[k]["val_metrics"]["rmse"])
        beat = evaluate_baseline_beat(
            metric_name="rmse",
            baseline_value=algo_reports["persistence"]["val_metrics"]["rmse"],
            candidate_value=algo_reports[best_name]["val_metrics"]["rmse"],
            higher_is_better=False,
        )
        usage = ResourceUsageReport(
            wall_time_seconds=round(time.monotonic() - t0, 3),
            peak_rss_mib=0.0,
            cpu_count=os.cpu_count() or 1,
            gpu_used=False,
        )
        best_rt = algo_reports[best_name]["roundtrip"]
        manifest, _ = runner.register_experiment_result(
            run_id=f"{run_id}_L{lead}",
            product_id="DR-P1",
            algorithm_name=best_name,
            input_manifest_id=input_manifest_id,
            random_seed=random_seed,
            model_arrays={},
            metrics=algo_reports[best_name]["test_metrics"],
            baseline_beat=beat,
            resource_usage=usage,
            is_test_fixture=is_test_fixture,
            existing_model_path=Path(best_rt["npz_path"]),
            existing_model_sha256=str(best_rt["npz_sha256"]),
        )
        horizon_results[f"lead_{lead}m"] = {
            "selected_on_val": best_name,
            "baseline_beat_passed": beat.passed,
            "n_train": int(len(y_tr)),
            "n_val": int(len(y_va)),
            "n_test": int(len(y_te)),
            "embargo_months": split.embargo_size,
            "algorithms": algo_reports,
            "manifest_path": manifest.artifact_path,
        }

    return {
        "status": "COMPLETED_TEST_FIXTURE" if is_test_fixture else "COMPLETED_RESEARCH_RUN",
        "run_id": run_id,
        "precheck": precheck,
        "horizons": horizon_results,
    }
