"""DROUGHT-2: National Meteorological Drought Engine (SPI-1/3/6/9/12/24, Gamma MLE +
Mixed Zero-Probability H(x), Gringorten Empirical Cross-Check, Leakage-Free Baseline
Freeze, Precipitation Anomalies/Deficits, Versioned Episodes, Dual-Denominator Spatial
Summaries, Multi-Source Cross-Check, & MET-5 CDD/CWD Contract).

Pure Python / NumPy implementation (zero SciPy dependency, zero new runtime packages).
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import math
from statistics import NormalDist
from typing import Any, Literal, Mapping, Sequence

import numpy as np

SPI_WINDOWS_MONTHS: tuple[int, ...] = (1, 3, 6, 9, 12, 24)
ERA5L_PRCP_BASELINE_ID = "ERA5_LAND_MONTHLY_PRCP_1991_2020_V1"
ERA5L_PRCP_BASELINE_V2_ID = "ERA5_LAND_MONTHLY_PRCP_1991_2020_V2"
SPI_METHOD_VERSION = "wmo_spi_gamma_mle_mixed_q_v1.0"
SPI_METHOD_V2_VERSION = "wmo_spi_gamma_mle_mixed_q_v2.0"
GRINGORTEN_METHOD_VERSION = "gringorten_1963_empirical_spi_v1.0"
EPISODE_METHOD_VERSION = "mckee_1993_negative_run_reaching_neg1_v1.0"
TAIL_CLIP_EPS = 1e-6

_STD_NORMAL = NormalDist(mu=0.0, sigma=1.0)
TAIL_CLIP_BOUND_SPI = abs(_STD_NORMAL.inv_cdf(TAIL_CLIP_EPS))


# ---------------------------------------------------------------------------
# 1. Pure-Python Special Functions: Digamma, Trigamma, Regularized Gamma
# ---------------------------------------------------------------------------


def _digamma(x: float) -> float:
    """Compute psi(x) = d/dx ln(Gamma(x)) for x > 0 to >1e-13 accuracy."""
    if not math.isfinite(x) or x <= 0.0:
        raise ValueError(f"digamma requires finite x > 0, got {x}")
    acc = 0.0
    while x < 8.0:
        acc -= 1.0 / x
        x += 1.0
    inv_x = 1.0 / x
    inv_x2 = inv_x * inv_x
    acc += math.log(x) - 0.5 * inv_x
    acc -= inv_x2 * (
        1.0 / 12.0 - inv_x2 * (1.0 / 120.0 - inv_x2 * (1.0 / 252.0 - inv_x2 / 240.0))
    )
    return acc


def _trigamma(x: float) -> float:
    """Compute psi'(x) = d^2/dx^2 ln(Gamma(x)) for x > 0 to >1e-13 accuracy."""
    if not math.isfinite(x) or x <= 0.0:
        raise ValueError(f"trigamma requires finite x > 0, got {x}")
    acc = 0.0
    while x < 8.0:
        acc += 1.0 / (x * x)
        x += 1.0
    inv_x = 1.0 / x
    inv_x2 = inv_x * inv_x
    acc += inv_x + 0.5 * inv_x2
    acc += (
        inv_x
        * inv_x2
        * (
            1.0 / 6.0
            - inv_x2 * (1.0 / 30.0 - inv_x2 * (1.0 / 42.0 - inv_x2 * (1.0 / 30.0)))
        )
    )
    return acc


def _gammainc_lower_scalar(a: float, x: float) -> float:
    """Regularized lower incomplete gamma P(a, x) = gamma(a, x) / Gamma(a)."""
    if x <= 0.0:
        return 0.0
    if a <= 0.0 or not (math.isfinite(a) and math.isfinite(x)):
        raise ValueError(f"Invalid gammainc inputs a={a}, x={x}")
    log_pref = a * math.log(x) - x - math.lgamma(a)
    if x < a + 1.0:
        # Series representation
        ap = a
        term = 1.0 / a
        total = term
        for _ in range(500):
            ap += 1.0
            term *= x / ap
            total += term
            if abs(term) <= abs(total) * 1e-14:
                break
        val = total * math.exp(log_pref)
        return max(0.0, min(1.0, val))

    # Lentz continued fraction for Q(a, x) = 1 - P(a, x)
    tiny = 1e-30
    b = x + 1.0 - a
    c = 1.0 / tiny
    d = 1.0 / b if abs(b) > tiny else 1.0 / tiny
    h = d
    for i in range(1, 500):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-14:
            break
    q_val = h * math.exp(log_pref)
    return max(0.0, min(1.0, 1.0 - q_val))


# ---------------------------------------------------------------------------
# 2. Gamma MLE Fitting, Mixed CDF H(x), Tail Clipping, & Gringorten Check
# ---------------------------------------------------------------------------


def fit_gamma_mle(
    positive_values: Sequence[float],
    *,
    min_positive_samples: int = 10,
    max_iter: int = 50,
) -> dict[str, Any]:
    """Fit 2-parameter Gamma (loc=0, shape alpha, scale beta) via Thom + Newton MLE."""
    arr = np.asarray(positive_values, dtype=np.float64)
    if arr.size == 0 or not np.all(np.isfinite(arr)) or np.any(arr <= 0.0):
        return {
            "status": "INVALID_POSITIVE_INPUTS",
            "converged": False,
            "shape_alpha": None,
            "scale_beta": None,
            "positive_count": int(arr.size),
        }
    n = int(arr.size)
    if n < min_positive_samples:
        return {
            "status": "INSUFFICIENT_POSITIVE_SAMPLES",
            "converged": False,
            "shape_alpha": None,
            "scale_beta": None,
            "positive_count": n,
        }
    if float(np.max(arr) - np.min(arr)) <= 1e-12:
        return {
            "status": "CONSTANT_POSITIVE_SERIES",
            "converged": False,
            "shape_alpha": None,
            "scale_beta": None,
            "positive_count": n,
        }

    mean_x = float(np.mean(arr))
    mean_log_x = float(np.mean(np.log(arr)))
    a_stat = math.log(mean_x) - mean_log_x
    if not math.isfinite(a_stat) or a_stat <= 1e-12:
        return {
            "status": "DEGENERATE_LOW_VARIANCE",
            "converged": False,
            "shape_alpha": None,
            "scale_beta": None,
            "positive_count": n,
        }

    # Thom (1958) initial guess
    alpha = (1.0 + math.sqrt(1.0 + (4.0 * a_stat) / 3.0)) / (4.0 * a_stat)
    converged = False
    iters = 0
    for it in range(1, max_iter + 1):
        iters = it
        if alpha <= 1e-9 or not math.isfinite(alpha):
            break
        f_val = math.log(alpha) - _digamma(alpha) - a_stat
        df_val = (1.0 / alpha) - _trigamma(alpha)
        if abs(df_val) < 1e-15:
            break
        step = f_val / df_val
        alpha_new = alpha - step
        if alpha_new <= 1e-9:
            alpha_new = 0.5 * alpha
        if abs(alpha_new - alpha) <= 1e-10 * max(1.0, alpha):
            alpha = alpha_new
            converged = True
            break
        alpha = alpha_new

    if not converged or not math.isfinite(alpha) or alpha <= 0.0 or alpha > 1e6:
        return {
            "status": "CONVERGENCE_FAILED",
            "converged": False,
            "shape_alpha": None,
            "scale_beta": None,
            "positive_count": n,
            "iterations": iters,
        }
    beta = mean_x / alpha
    if not math.isfinite(beta) or beta <= 0.0:
        return {
            "status": "INVALID_SCALE_BETA",
            "converged": False,
            "shape_alpha": None,
            "scale_beta": None,
            "positive_count": n,
            "iterations": iters,
        }
    log_lik = float(
        np.sum(
            (alpha - 1.0) * np.log(arr)
            - (arr / beta)
            - alpha * math.log(beta)
            - math.lgamma(alpha)
        )
    )
    return {
        "status": "CONVERGED",
        "converged": True,
        "shape_alpha": round(alpha, 10),
        "scale_beta": round(beta, 10),
        "positive_count": n,
        "iterations": iters,
        "log_likelihood": round(log_lik, 6),
        "estimator": "THOM_1958_NEWTON_MLE_LOC0",
    }


def fit_calendar_month_gamma_params(
    reference_values: Sequence[float | None],
    *,
    min_valid_samples: int = 24,
    min_positive_samples: int = 10,
) -> dict[str, Any]:
    """Fit mixed zero-precip + Gamma MLE parameters for a single calendar month."""
    valid = [
        float(v) for v in reference_values if v is not None and math.isfinite(float(v))
    ]
    n_total = len(valid)
    if n_total < min_valid_samples:
        return {
            "status": "INSUFFICIENT_REFERENCE_SAMPLES",
            "fit_valid": False,
            "n_total": n_total,
            "n_zero": 0,
            "n_positive": 0,
            "zero_probability_q": None,
            "shape_alpha": None,
            "scale_beta": None,
        }
    if any(v < 0.0 for v in valid):
        return {
            "status": "NEGATIVE_PRECIP_IN_REFERENCE",
            "fit_valid": False,
            "n_total": n_total,
            "n_zero": 0,
            "n_positive": 0,
            "zero_probability_q": None,
            "shape_alpha": None,
            "scale_beta": None,
        }
    zeros = [v for v in valid if v == 0.0]
    positives = [v for v in valid if v > 0.0]
    n_zero = len(zeros)
    n_pos = len(positives)
    q = n_zero / n_total

    if n_pos == 0:
        return {
            "status": "ALL_ZERO_SERIES",
            "fit_valid": False,
            "n_total": n_total,
            "n_zero": n_zero,
            "n_positive": 0,
            "zero_probability_q": round(q, 10),
            "shape_alpha": None,
            "scale_beta": None,
        }

    mle = fit_gamma_mle(positives, min_positive_samples=min_positive_samples)
    if not mle["converged"]:
        return {
            "status": mle["status"],
            "fit_valid": False,
            "n_total": n_total,
            "n_zero": n_zero,
            "n_positive": n_pos,
            "zero_probability_q": round(q, 10),
            "shape_alpha": None,
            "scale_beta": None,
        }

    return {
        "status": "CONVERGED",
        "fit_valid": True,
        "n_total": n_total,
        "n_zero": n_zero,
        "n_positive": n_pos,
        "zero_probability_q": round(q, 10),
        "shape_alpha": mle["shape_alpha"],
        "scale_beta": mle["scale_beta"],
        "log_likelihood": mle["log_likelihood"],
        "estimator": mle["estimator"],
    }


def compute_spi_from_params(
    value: float | None,
    params: Mapping[str, Any],
    *,
    tail_clip_eps: float = TAIL_CLIP_EPS,
) -> dict[str, Any]:
    """Evaluate mixed Gamma CDF H(x) = q + (1 - q)*G(x) and inverse normal SPI."""
    if value is None or not math.isfinite(float(value)):
        return {
            "spi": None,
            "status": "MISSING_INPUT",
            "unclipped_h": None,
            "clipped_h": None,
            "was_clipped": False,
        }
    x = float(value)
    if x < 0.0:
        return {
            "spi": None,
            "status": "NEGATIVE_PRECIP_QC_REJECTED",
            "unclipped_h": None,
            "clipped_h": None,
            "was_clipped": False,
        }
    if not params.get("fit_valid"):
        return {
            "spi": None,
            "status": "WITHHELD_INVALID_FIT",
            "unclipped_h": None,
            "clipped_h": None,
            "was_clipped": False,
        }
    q = float(params["zero_probability_q"])
    alpha = float(params["shape_alpha"])
    beta = float(params["scale_beta"])

    if x == 0.0:
        h_raw = q
    else:
        g_val = _gammainc_lower_scalar(alpha, x / beta)
        h_raw = q + (1.0 - q) * g_val

    was_clipped = h_raw <= tail_clip_eps or h_raw >= (1.0 - tail_clip_eps)
    h_clipped = max(tail_clip_eps, min(1.0 - tail_clip_eps, h_raw))
    spi_val = float(_STD_NORMAL.inv_cdf(h_clipped))
    return {
        "spi": spi_val,
        "status": "VALID",
        "unclipped_h": h_raw,
        "clipped_h": h_clipped,
        "was_clipped": was_clipped,
    }


def gringorten_plotting_positions(values: Sequence[float]) -> list[float]:
    """Gringorten (1963) empirical CDF p_i = (mid_rank_i - 0.44) / (N + 0.12) with deterministic tie mid-ranks."""
    n = len(values)
    if n == 0:
        return []
    indexed = sorted(enumerate(values), key=lambda kv: (float(kv[1]), kv[0]))
    probs = [0.0] * n
    i = 0
    while i < n:
        j = i + 1
        while j < n and indexed[j][1] == indexed[i][1]:
            j += 1
        # 1-based average rank for ties across [i, j)
        mid_rank = 0.5 * ((i + 1) + j)
        p_val = max(
            TAIL_CLIP_EPS, min(1.0 - TAIL_CLIP_EPS, (mid_rank - 0.44) / (n + 0.12))
        )
        for k in range(i, j):
            probs[indexed[k][0]] = p_val
        i = j
    return probs


def compute_empirical_gringorten_spi(reference_values: Sequence[float]) -> list[float]:
    """Non-parametric Gringorten SPI over a complete reference sample (separate method version)."""
    probs = gringorten_plotting_positions(reference_values)
    return [float(_STD_NORMAL.inv_cdf(p)) for p in probs]


def evaluate_gamma_fit_qa(
    reference_values: Sequence[float],
    params: Mapping[str, Any],
) -> dict[str, Any]:
    """Compute empirical-vs-fitted CDF diagnostics (KS max deviation, RMSE, lower-tail deviation)."""
    if not params.get("fit_valid"):
        return {
            "qa_status": "INVALID_FIT",
            "ks_max_deviation": None,
            "cdf_rmse": None,
            "lower_tail_max_deviation": None,
            "sample_size": len(reference_values),
            "parameter_estimation_affects_ks_pvalue": True,
        }
    emp_probs = gringorten_plotting_positions(reference_values)
    q = float(params["zero_probability_q"])
    alpha = float(params["shape_alpha"])
    beta = float(params["scale_beta"])

    diffs: list[float] = []
    lower_diffs: list[float] = []
    for x, p_emp in zip(reference_values, emp_probs):
        h_fit = (
            q if x == 0.0 else q + (1.0 - q) * _gammainc_lower_scalar(alpha, x / beta)
        )
        d = abs(h_fit - p_emp)
        diffs.append(d)
        if p_emp <= 0.15:
            lower_diffs.append(d)

    ks_dev = max(diffs) if diffs else 0.0
    rmse = math.sqrt(sum(d * d for d in diffs) / len(diffs)) if diffs else 0.0
    lower_dev = max(lower_diffs) if lower_diffs else None
    return {
        "qa_status": "PASS" if ks_dev <= 0.25 else "HIGH_DEVIATION_REVIEW",
        "ks_max_deviation": round(ks_dev, 6),
        "cdf_rmse": round(rmse, 6),
        "lower_tail_max_deviation": round(lower_dev, 6)
        if lower_dev is not None
        else None,
        "sample_size": len(reference_values),
        "parameter_estimation_affects_ks_pvalue": True,
        "note": "Standard analytical KS p-values are invalid when parameters are estimated from the same 30-year sample.",
    }


# ---------------------------------------------------------------------------
# 3. SPI Severity Classification, Rolling Sums & Leakage-Free Baseline Freeze
# ---------------------------------------------------------------------------


def classify_spi_severity(spi_value: float | None) -> str:
    """WMO-No. 1090 / McKee et al. (1993) mutually-exclusive SPI research severity class."""
    if spi_value is None or not math.isfinite(float(spi_value)):
        return "UNCLASSIFIED_INSUFFICIENT_DATA"
    v = float(spi_value)
    if v >= 2.0:
        return "EXTREMELY_WET"
    if v >= 1.5:
        return "SEVERELY_WET"
    if v >= 1.0:
        return "MODERATELY_WET"
    if v > -1.0:
        return "NEAR_NORMAL"
    if v > -1.5:
        return "MODERATELY_DRY"
    if v > -2.0:
        return "SEVERELY_DRY"
    return "EXTREMELY_DRY"


def compute_rolling_precipitation_sums(
    monthly_precip: np.ndarray,
    window_months: int,
) -> np.ndarray:
    """Compute contiguous complete rolling sums along axis=0 without zero-filling missing months.

    monthly_precip: shape (T, ...) in mm/month (negative or non-finite treated as NaN).
    Returns array of same shape where indices < window_months - 1 or windows containing
    any missing/negative month are NaN.
    """
    if window_months <= 0:
        raise ValueError(f"window_months must be positive, got {window_months}")
    arr = np.asarray(monthly_precip, dtype=np.float64)
    clean = np.where(np.isfinite(arr) & (arr >= 0.0), arr, np.nan)
    if window_months == 1:
        return clean
    out = np.full_like(clean, np.nan)
    t_len = clean.shape[0]
    if t_len < window_months:
        return out
    for t in range(window_months - 1, t_len):
        window_slice = clean[t - window_months + 1 : t + 1]
        valid_mask = np.all(np.isfinite(window_slice), axis=0)
        summed = np.sum(np.where(valid_mask, window_slice, 0.0), axis=0)
        out[t] = np.where(valid_mask, summed, np.nan)
    return out


def build_frozen_baseline_artifact(
    *,
    baseline_id: str = ERA5L_PRCP_BASELINE_ID,
    source_product_id: str = "ecmwf_cds_era5_land_monthly_averaged",
    source_revision: str,
    file_manifest_sha256: Mapping[str, str],
    grid_fingerprint: str,
    eligible_cells_count: int,
    excluded_cells_count: int,
    parameter_payload: Mapping[str, Any],
    windows: Sequence[int] = SPI_WINDOWS_MONTHS,
) -> dict[str, Any]:
    """Create immutable baseline freeze metadata ONLY for verified eligible ERA5-Land PRCP."""
    if eligible_cells_count <= 0:
        raise ValueError("Cannot freeze baseline with zero eligible cells.")
    param_bytes = json.dumps(
        parameter_payload, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    param_sha = hashlib.sha256(param_bytes).hexdigest()
    return {
        "baseline_id": baseline_id,
        "scope": "ERA5_LAND_MONTHLY_PRCP_RESEARCH_ONLY",
        "source_product_id": source_product_id,
        "source_revision": source_revision,
        "file_manifest_sha256": dict(file_manifest_sha256),
        "grid_fingerprint": grid_fingerprint,
        "warmup_dates": "1989-01..1990-12",
        "reference_dates": "1991-01..2020-12",
        "evaluation_dates": "2021-01..2025-12",
        "canonical_units": "mm/month",
        "missing_data_policy": "NO_ZERO_FILL_STRICT_COMPLETE_WINDOWS_ONLY",
        "qc_policy": "NEGATIVE_AND_NONFINITE_REJECTED",
        "fitting_algorithm": "THOM_1958_NEWTON_MLE_GAMMA_MIXED_ZERO_Q",
        "method_version": SPI_METHOD_VERSION,
        "windows_months": list(windows),
        "eligible_cells_count": eligible_cells_count,
        "excluded_cells_count": excluded_cells_count,
        "parameter_artifact_sha256": param_sha,
        "baseline_frozen": True,
        "global_system_baseline_frozen": False,
        "met3_daily_era5_merged": False,
        "freeze_timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }


def compute_spi_series_leakage_free(
    ym_list: Sequence[tuple[int, int]],
    rolling_precip: Sequence[float | None],
    *,
    reference_start_year: int = 1991,
    reference_end_year: int = 2020,
    eval_start_year: int = 2021,
    eval_end_year: int = 2025,
    min_reference_years: int = 24,
) -> dict[str, Any]:
    """Fit 12 calendar-month Gamma parameters strictly on 1991-2020 and apply out-of-reference to 2021-2025."""
    if len(ym_list) != len(rolling_precip):
        raise ValueError("ym_list and rolling_precip length mismatch.")
    cal_params: dict[int, dict[str, Any]] = {}
    cal_fit_qa: dict[int, dict[str, Any]] = {}

    for m in range(1, 13):
        ref_vals_m = [
            val
            for (yr, mo), val in zip(ym_list, rolling_precip)
            if mo == m and reference_start_year <= yr <= reference_end_year
        ]
        params_m = fit_calendar_month_gamma_params(
            ref_vals_m, min_valid_samples=min_reference_years
        )
        cal_params[m] = params_m
        clean_ref = [
            float(v)
            for v in ref_vals_m
            if v is not None and math.isfinite(float(v)) and float(v) >= 0.0
        ]
        cal_fit_qa[m] = evaluate_gamma_fit_qa(clean_ref, params_m)

    results: list[dict[str, Any]] = []
    clipped_count = 0
    for (yr, mo), val in zip(ym_list, rolling_precip):
        if reference_start_year <= yr <= reference_end_year:
            period_tag = "IN_SAMPLE_CLIMATOLOGY"
        elif eval_start_year <= yr <= eval_end_year:
            period_tag = "OUT_OF_REFERENCE_APPLICATION"
        elif yr < reference_start_year:
            period_tag = "WARMUP_CONTEXT_ONLY"
        else:
            period_tag = "OTHER"
        eval_res = compute_spi_from_params(val, cal_params[mo])
        if period_tag == "WARMUP_CONTEXT_ONLY":
            # Warm-up months only supply rolling-window context; never evaluated as SPI.
            eval_res = {
                "spi": None,
                "status": "WARMUP_CONTEXT_NOT_EVALUATED",
                "unclipped_h": None,
                "clipped_h": None,
                "was_clipped": False,
            }
        if eval_res["was_clipped"]:
            clipped_count += 1
        results.append(
            {
                "year": yr,
                "month": mo,
                "period_tag": period_tag,
                "precip_mm": float(val)
                if val is not None and math.isfinite(float(val))
                else None,
                "spi": eval_res["spi"],
                "severity": classify_spi_severity(eval_res["spi"]),
                "status": eval_res["status"],
                "was_clipped": eval_res["was_clipped"],
            }
        )

    return {
        "calendar_month_params": cal_params,
        "calendar_month_fit_qa": cal_fit_qa,
        "clipped_count": clipped_count,
        "series": results,
    }


# ---------------------------------------------------------------------------
# 4. Precipitation Anomalies, Deficits & Empirical Percentiles
# ---------------------------------------------------------------------------


def compute_precipitation_anomalies(
    ym_list: Sequence[tuple[int, int]],
    rolling_precip: Sequence[float | None],
    *,
    reference_start_year: int = 1991,
    reference_end_year: int = 2020,
) -> list[dict[str, Any]]:
    """Compute anomalies, percent-of-normal (None when ref_mean == 0), and cumulative deficit."""
    ref_by_month: dict[int, list[float]] = {m: [] for m in range(1, 13)}
    for (yr, mo), val in zip(ym_list, rolling_precip):
        if (
            reference_start_year <= yr <= reference_end_year
            and val is not None
            and math.isfinite(float(val))
            and float(val) >= 0.0
        ):
            ref_by_month[mo].append(float(val))

    ref_stats: dict[int, tuple[float | None, float | None, list[float]]] = {}
    for m, vals in ref_by_month.items():
        if not vals:
            ref_stats[m] = (None, None, [])
        else:
            s_vals = sorted(vals)
            n = len(s_vals)
            med = (
                s_vals[n // 2]
                if n % 2 == 1
                else 0.5 * (s_vals[n // 2 - 1] + s_vals[n // 2])
            )
            ref_stats[m] = (sum(s_vals) / n, med, s_vals)

    out: list[dict[str, Any]] = []
    cum_deficit = 0.0
    for (yr, mo), val in zip(ym_list, rolling_precip):
        ref_mean, ref_med, sorted_ref = ref_stats[mo]
        if val is None or not math.isfinite(float(val)) or float(val) < 0.0:
            cum_deficit = 0.0  # missing month breaks cumulative deficit run
            out.append(
                {
                    "year": yr,
                    "month": mo,
                    "observed_mm": None,
                    "reference_mean_mm": ref_mean,
                    "reference_median_mm": ref_med,
                    "absolute_anomaly_mm": None,
                    "percent_anomaly": None,
                    "percent_of_normal": None,
                    "empirical_percentile": None,
                    "deficit_mm": None,
                    "cumulative_deficit_mm": None,
                }
            )
            continue
        obs = float(val)
        abs_anom = (obs - ref_mean) if ref_mean is not None else None
        if ref_mean is not None and ref_mean > 0.0:
            pct_anom = ((obs - ref_mean) / ref_mean) * 100.0
            pct_norm = (obs / ref_mean) * 100.0
        else:
            pct_anom = None
            pct_norm = None

        if ref_mean is not None:
            deficit = max(0.0, ref_mean - obs)
            cum_deficit = (cum_deficit + deficit) if deficit > 0.0 else 0.0
        else:
            deficit = None
            cum_deficit = 0.0

        # Empirical percentile relative to 1991-2020 reference sample
        if sorted_ref:
            below = sum(1 for rv in sorted_ref if rv < obs)
            equal = sum(1 for rv in sorted_ref if rv == obs)
            emp_pct = ((below + 0.5 * equal) / len(sorted_ref)) * 100.0
        else:
            emp_pct = None

        out.append(
            {
                "year": yr,
                "month": mo,
                "observed_mm": round(obs, 4),
                "reference_mean_mm": round(ref_mean, 4)
                if ref_mean is not None
                else None,
                "reference_median_mm": round(ref_med, 4)
                if ref_med is not None
                else None,
                "absolute_anomaly_mm": round(abs_anom, 4)
                if abs_anom is not None
                else None,
                "percent_anomaly": round(pct_anom, 3) if pct_anom is not None else None,
                "percent_of_normal": round(pct_norm, 3)
                if pct_norm is not None
                else None,
                "empirical_percentile": round(emp_pct, 2)
                if emp_pct is not None
                else None,
                "deficit_mm": round(deficit, 4) if deficit is not None else None,
                "cumulative_deficit_mm": round(cum_deficit, 4)
                if deficit is not None
                else None,
            }
        )
    return out


# ---------------------------------------------------------------------------
# 5. Versioned Meteorological Drought Episode Engine (McKee 1993 / WMO)
# ---------------------------------------------------------------------------


def detect_spi_episodes(
    ym_list: Sequence[tuple[int, int]],
    spi_values: Sequence[float | None],
    *,
    entity_type: Literal["CELL", "PROVINCE", "BASIN", "NATIONAL"],
    entity_id: str,
    window_months: int,
    indicator_id: str = "SPI",
    source_revision: str = "era5_land_monthly_v1",
    baseline_id: str = ERA5L_PRCP_BASELINE_ID,
    parameter_artifact_id: str = ERA5L_PRCP_BASELINE_ID,
    threshold_trigger: float = -1.0,
    clipped_flags: Sequence[bool] | None = None,
) -> list[dict[str, Any]]:
    """Detect versioned meteorological drought episodes with censoring & interruption tracking.

    A negative SPI run (SPI < 0) becomes a confirmed episode only if minimum SPI <= threshold_trigger (-1.0).
    Missing months interrupt the run (never assume episode continues across missing data).
    clipped_flags marks months whose CDF probability hit the tail clip (SPI is then a bound, not a magnitude).
    """
    if len(ym_list) != len(spi_values):
        raise ValueError("ym_list and spi_values length mismatch.")
    if clipped_flags is not None and len(clipped_flags) != len(spi_values):
        raise ValueError("clipped_flags and spi_values length mismatch.")

    episodes: list[dict[str, Any]] = []
    n = len(ym_list)
    i = 0
    while i < n:
        v = spi_values[i]
        if v is None or not math.isfinite(float(v)) or float(v) >= 0.0:
            i += 1
            continue

        start_idx = i
        prev_v = spi_values[start_idx - 1] if start_idx > 0 else None
        left_censored = prev_v is None or not math.isfinite(float(prev_v))
        run_vals: list[float] = []
        run_yms: list[tuple[int, int]] = []
        j = start_idx
        run_clipped = 0
        interrupted_by_missing = False
        right_censored = False
        recovery_confirmed = False

        while j < n:
            vj = spi_values[j]
            if vj is None or not math.isfinite(float(vj)):
                interrupted_by_missing = True
                right_censored = True
                break
            fv = float(vj)
            if fv >= 0.0:
                recovery_confirmed = True
                break
            run_vals.append(fv)
            run_yms.append(ym_list[j])
            if clipped_flags is not None and clipped_flags[j]:
                run_clipped += 1
            j += 1
        else:
            right_censored = True

        min_spi = min(run_vals)
        if min_spi <= threshold_trigger:
            start_ym = f"{run_yms[0][0]:04d}-{run_yms[0][1]:02d}"
            end_ym = f"{run_yms[-1][0]:04d}-{run_yms[-1][1]:02d}"
            ep_hash = hashlib.sha256(
                f"{entity_type}|{entity_id}|SPI-{window_months}|{start_ym}|{end_ym}|{EPISODE_METHOD_VERSION}".encode(
                    "utf-8"
                )
            ).hexdigest()[:16]
            episodes.append(
                {
                    "episode_id": f"ep_{entity_id}_spi{window_months}_{start_ym}_{ep_hash}",
                    "episode_category": "RESEARCH_INDICATOR_EPISODE",
                    "indicator_id": f"{indicator_id}-{window_months}",
                    "window_months": window_months,
                    "method_version": EPISODE_METHOD_VERSION,
                    "entity_type": entity_type,
                    "entity_id": entity_id,
                    "start_ym": start_ym,
                    "end_ym": end_ym,
                    "duration_months": len(run_vals),
                    "min_spi": round(min_spi, 4),
                    "peak_severity": classify_spi_severity(min_spi),
                    "cumulative_magnitude": round(sum(-x for x in run_vals), 4),
                    "threshold_exceedance_months": sum(
                        1 for x in run_vals if x <= threshold_trigger
                    ),
                    "left_censored": left_censored,
                    "tail_clipped_months": run_clipped,
                    "min_spi_is_tail_clip_bound": run_clipped > 0
                    and min_spi <= -(TAIL_CLIP_BOUND_SPI - 1e-3),
                    "right_censored": right_censored,
                    "missing_data_interrupted": interrupted_by_missing,
                    "recovery_confirmed": recovery_confirmed,
                    "source_revision": source_revision,
                    "baseline_id": baseline_id,
                    "parameter_artifact_id": parameter_artifact_id,
                }
            )
        i = j + 1 if interrupted_by_missing or recovery_confirmed else n

    return episodes


# ---------------------------------------------------------------------------
# 6. Dual-Denominator Spatial Summaries & Regional Aggregation Separation
# ---------------------------------------------------------------------------


def summarize_spatial_spi_coverage(
    cell_areas_km2: Sequence[float],
    cell_spi_values: Sequence[float | None],
    *,
    total_target_area_km2: float,
) -> dict[str, Any]:
    """Compute CELL_SPI_AREA_WEIGHTED_SUMMARY with BOTH total_target_area and valid_data_area denominators."""
    if len(cell_areas_km2) != len(cell_spi_values):
        raise ValueError("cell_areas_km2 and cell_spi_values must match in length.")
    if total_target_area_km2 <= 0.0:
        raise ValueError("total_target_area_km2 must be positive.")

    valid_area = 0.0
    missing_area = 0.0
    weighted_spi_sum = 0.0
    severity_areas: dict[str, float] = {
        "EXTREMELY_WET": 0.0,
        "SEVERELY_WET": 0.0,
        "MODERATELY_WET": 0.0,
        "NEAR_NORMAL": 0.0,
        "MODERATELY_DRY": 0.0,
        "SEVERELY_DRY": 0.0,
        "EXTREMELY_DRY": 0.0,
        "UNCLASSIFIED_INSUFFICIENT_DATA": 0.0,
    }
    for area, spi in zip(cell_areas_km2, cell_spi_values):
        a = float(area)
        sev = classify_spi_severity(spi)
        severity_areas[sev] += a
        if spi is None or not math.isfinite(float(spi)):
            missing_area += a
        else:
            valid_area += a
            weighted_spi_sum += a * float(spi)

    mean_cell_spi = (weighted_spi_sum / valid_area) if valid_area > 0.0 else None
    dry_area = (
        severity_areas["MODERATELY_DRY"]
        + severity_areas["SEVERELY_DRY"]
        + severity_areas["EXTREMELY_DRY"]
    )
    return {
        "aggregation_approach": "CELL_SPI_AREA_WEIGHTED_SUMMARY",
        "total_target_area_km2": round(total_target_area_km2, 4),
        "valid_data_area_km2": round(valid_area, 4),
        "missing_or_masked_area_km2": round(
            max(0.0, total_target_area_km2 - valid_area), 4
        ),
        "valid_coverage_fraction": round(
            min(1.0, valid_area / total_target_area_km2), 6
        ),
        "mean_cell_spi_area_weighted": round(mean_cell_spi, 4)
        if mean_cell_spi is not None
        else None,
        "dry_area_km2_spi_le_neg1": round(dry_area, 4),
        "dry_pct_of_total_target_area": round(
            (dry_area / total_target_area_km2) * 100.0, 4
        ),
        "dry_pct_of_valid_data_area": round((dry_area / valid_area) * 100.0, 4)
        if valid_area > 0.0
        else None,
        "severity_areas_km2": {k: round(v, 4) for k, v in severity_areas.items()},
    }


def evaluate_met5_cdd_integration(
    station_id: str,
    strict_complete_daily_years: int,
    required_years: int = 24,
    cdd_max_days: int | None = None,
) -> dict[str, Any]:
    """Contract linking MET-5 daily GHCN CDD/CWD without deriving daily CDD from monthly ERA5-Land."""
    if strict_complete_daily_years < required_years or cdd_max_days is None:
        return {
            "station_id": station_id,
            "status": "WITHHELD",
            "reason": "INSUFFICIENT_STRICT_COMPLETE_DAILY_WINDOWS",
            "strict_complete_daily_years": strict_complete_daily_years,
            "required_years": required_years,
            "cdd_max_days": None,
            "cdd_equals_spi": False,
        }
    return {
        "station_id": station_id,
        "status": "AVAILABLE_RESEARCH_CONTEXT",
        "strict_complete_daily_years": strict_complete_daily_years,
        "required_years": required_years,
        "cdd_max_days": cdd_max_days,
        "cdd_equals_spi": False,
    }


# ---------------------------------------------------------------------------
# 7. Vectorized Pure-NumPy Batch SPI Engine (Exact Parity with Scalar Engine)
# ---------------------------------------------------------------------------

_LGAMMA_UFUNC = np.frompyfunc(math.lgamma, 1, 1)


def _lgamma_np(a: np.ndarray) -> np.ndarray:
    return np.asarray(_LGAMMA_UFUNC(a), dtype=np.float64)


def _digamma_np(x_in: np.ndarray) -> np.ndarray:
    x = np.asarray(x_in, dtype=np.float64).copy()
    acc = np.zeros_like(x)
    for _ in range(10):
        mask = x < 8.0
        if not np.any(mask):
            break
        acc = np.where(mask, acc - 1.0 / np.where(mask, x, 1.0), acc)
        x = np.where(mask, x + 1.0, x)
    inv = 1.0 / x
    inv2 = inv * inv
    acc += np.log(x) - 0.5 * inv
    acc -= inv2 * (
        1.0 / 12.0 - inv2 * (1.0 / 120.0 - inv2 * (1.0 / 252.0 - inv2 / 240.0))
    )
    return acc


def _trigamma_np(x_in: np.ndarray) -> np.ndarray:
    x = np.asarray(x_in, dtype=np.float64).copy()
    acc = np.zeros_like(x)
    for _ in range(10):
        mask = x < 8.0
        if not np.any(mask):
            break
        xm = np.where(mask, x, 1.0)
        acc = np.where(mask, acc + 1.0 / (xm * xm), acc)
        x = np.where(mask, x + 1.0, x)
    inv = 1.0 / x
    inv2 = inv * inv
    acc += inv + 0.5 * inv2
    acc += (
        inv
        * inv2
        * (1.0 / 6.0 - inv2 * (1.0 / 30.0 - inv2 * (1.0 / 42.0 - inv2 / 30.0)))
    )
    return acc


def _gammainc_lower_np(a_in: np.ndarray, x_in: np.ndarray) -> np.ndarray:
    """Vectorized regularized lower incomplete gamma P(a, x).

    Non-finite inputs, invalid a <= 0, or non-convergent series/CF yield NaN
    (never silently coerced to 0.0).
    """
    a, x = np.broadcast_arrays(
        np.asarray(a_in, dtype=np.float64), np.asarray(x_in, dtype=np.float64)
    )
    out = np.full(a.shape, np.nan, dtype=np.float64)
    zero_x = (x == 0.0) & np.isfinite(a) & (a > 0.0)
    out[zero_x] = 0.0
    pos = (x > 0.0) & np.isfinite(x) & np.isfinite(a) & (a > 0.0)
    if not np.any(pos):
        return out

    ap_all = a[pos]
    xp_all = x[pos]
    log_pref = ap_all * np.log(xp_all) - xp_all - _lgamma_np(ap_all)
    res_pos = np.full_like(ap_all, np.nan)

    ser_mask = xp_all < (ap_all + 1.0)
    if np.any(ser_mask):
        a_s = ap_all[ser_mask]
        x_s = xp_all[ser_mask]
        lp_s = log_pref[ser_mask]
        ap_cur = a_s.copy()
        term = 1.0 / a_s
        total = term.copy()
        ser_conv = np.zeros(a_s.shape, dtype=bool)
        for _ in range(500):
            ap_cur += 1.0
            term *= x_s / ap_cur
            total += term
            ser_conv |= np.abs(term) <= np.abs(total) * 1e-14
            if np.all(ser_conv):
                break
        val_s = total * np.exp(lp_s)
        ok_s = ser_conv & np.isfinite(val_s)
        res_pos[ser_mask] = np.where(ok_s, np.clip(val_s, 0.0, 1.0), np.nan)

    cf_mask = ~ser_mask
    if np.any(cf_mask):
        a_c = ap_all[cf_mask]
        x_c = xp_all[cf_mask]
        lp_c = log_pref[cf_mask]
        tiny = 1e-30
        b = x_c + 1.0 - a_c
        c = np.full_like(a_c, 1.0 / tiny)
        d = np.where(
            np.abs(b) > tiny, 1.0 / np.where(np.abs(b) > tiny, b, 1.0), 1.0 / tiny
        )
        h = d.copy()
        cf_conv = np.zeros(a_c.shape, dtype=bool)
        for i in range(1, 500):
            an = -i * (i - a_c)
            b += 2.0
            d = an * d + b
            d = np.where(np.abs(d) < tiny, tiny, d)
            c = b + an / c
            c = np.where(np.abs(c) < tiny, tiny, c)
            d = 1.0 / d
            delta = d * c
            h *= delta
            cf_conv |= np.abs(delta - 1.0) < 1e-14
            if np.all(cf_conv):
                break
        q_val = h * np.exp(lp_c)
        ok_c = cf_conv & np.isfinite(q_val)
        res_pos[cf_mask] = np.where(ok_c, np.clip(1.0 - q_val, 0.0, 1.0), np.nan)

    out[pos] = res_pos
    return out


def _norm_ppf_np(p_in: np.ndarray) -> np.ndarray:
    """Acklam's rational inverse standard normal CDF (< 1.15e-9 max error on (0, 1))."""
    p = np.asarray(p_in, dtype=np.float64)
    a = (
        -3.969683028665376e01,
        2.209460984245205e02,
        -2.759285104469687e02,
        1.383577518672690e02,
        -3.066479806614716e01,
        2.506628277459239e00,
    )
    b = (
        -5.447609879822406e01,
        1.615858368580409e02,
        -1.556989798598866e02,
        6.680131188771972e01,
        -1.328068155288572e01,
    )
    c = (
        -7.784894002430293e-03,
        -3.223964580411365e-01,
        -2.400758277161838e00,
        -2.549732539343734e00,
        4.374664141464968e00,
        2.938163982698783e00,
    )
    d = (
        7.784695709041462e-03,
        3.224671290700398e-01,
        2.445134137142996e00,
        3.754408661907416e00,
    )
    plow = 0.02425
    phigh = 1.0 - plow
    z = np.zeros_like(p)

    low = p < plow
    if np.any(low):
        ql = np.sqrt(-2.0 * np.log(p[low]))
        z[low] = (
            ((((c[0] * ql + c[1]) * ql + c[2]) * ql + c[3]) * ql + c[4]) * ql + c[5]
        ) / ((((d[0] * ql + d[1]) * ql + d[2]) * ql + d[3]) * ql + 1.0)

    high = p > phigh
    if np.any(high):
        qh = np.sqrt(-2.0 * np.log(1.0 - p[high]))
        z[high] = -(
            ((((c[0] * qh + c[1]) * qh + c[2]) * qh + c[3]) * qh + c[4]) * qh + c[5]
        ) / ((((d[0] * qh + d[1]) * qh + d[2]) * qh + d[3]) * qh + 1.0)

    mid = (~low) & (~high)
    if np.any(mid):
        qm = p[mid] - 0.5
        r = qm * qm
        z[mid] = (
            (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * qm
        ) / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0)
    return z


def fit_reference_parameters_matrix_vectorized(
    ym_list: Sequence[tuple[int, int]],
    rolling_matrix: np.ndarray,
    *,
    reference_start_year: int = 1991,
    reference_end_year: int = 2020,
    min_valid_samples: int = 24,
    min_positive_samples: int = 10,
    max_iter: int = 50,
    rel_tol: float = 1e-10,
    residual_tol: float = 1e-8,
) -> dict[str, Any]:
    """Fit 12 calendar-month Gamma MLE + mixed-q parameters strictly on reference years.

    Tracks explicit per-cell Newton-Raphson convergence (iterations, final_residual,
    final_step_size, max_iter_reached); finite/positive alpha/beta alone is NOT convergence.
    """
    _, n_cells = rolling_matrix.shape
    years = np.array([y for y, _ in ym_list], dtype=np.int32)
    months = np.array([m for _, m in ym_list], dtype=np.int32)

    shape_alpha = np.full((12, n_cells), np.nan, dtype=np.float64)
    scale_beta = np.full((12, n_cells), np.nan, dtype=np.float64)
    zero_prob_q = np.full((12, n_cells), np.nan, dtype=np.float64)
    n_total_arr = np.zeros((12, n_cells), dtype=np.int32)
    n_pos_arr = np.zeros((12, n_cells), dtype=np.int32)
    n_zero_arr = np.zeros((12, n_cells), dtype=np.int32)
    fit_converged = np.zeros((12, n_cells), dtype=bool)
    iterations_arr = np.zeros((12, n_cells), dtype=np.int32)
    final_residual = np.full((12, n_cells), np.nan, dtype=np.float64)
    final_step_size = np.full((12, n_cells), np.nan, dtype=np.float64)
    max_iter_reached = np.zeros((12, n_cells), dtype=bool)

    for m in range(1, 13):
        mi = m - 1
        ref_idx = np.where(
            (months == m)
            & (years >= reference_start_year)
            & (years <= reference_end_year)
        )[0]
        ref_sub = rolling_matrix[ref_idx, :]
        valid_mask = np.isfinite(ref_sub) & (ref_sub >= 0.0)
        has_neg = np.any(np.isfinite(ref_sub) & (ref_sub < 0.0), axis=0)
        n_total = np.sum(valid_mask, axis=0)
        pos_mask = valid_mask & (ref_sub > 0.0)
        n_pos = np.sum(pos_mask, axis=0)
        n_zero = n_total - n_pos
        q_vec = np.where(n_total > 0, n_zero / np.maximum(n_total, 1), np.nan)

        n_total_arr[mi] = n_total
        n_pos_arr[mi] = n_pos
        n_zero_arr[mi] = n_zero
        zero_prob_q[mi] = q_vec

        pos_vals = np.where(pos_mask, ref_sub, np.nan)
        with np.errstate(all="ignore"):
            pos_max = np.nanmax(pos_vals, axis=0)
            pos_min = np.nanmin(pos_vals, axis=0)
            mean_x = np.nanmean(pos_vals, axis=0)
            mean_log_x = np.nanmean(np.log(np.where(pos_mask, ref_sub, np.nan)), axis=0)

        a_stat = np.log(np.maximum(mean_x, 1e-30)) - mean_log_x
        elig = (
            (~has_neg)
            & (n_total >= min_valid_samples)
            & (n_pos >= min_positive_samples)
            & ((pos_max - pos_min) > 1e-12)
            & np.isfinite(a_stat)
            & (a_stat > 1e-12)
        )

        alpha = np.where(
            elig,
            (1.0 + np.sqrt(1.0 + (4.0 * np.where(elig, a_stat, 1.0)) / 3.0))
            / (4.0 * np.where(elig, a_stat, 1.0)),
            np.nan,
        )
        still_active = elig.copy()
        converged_m = np.zeros(n_cells, dtype=bool)
        iters_m = np.zeros(n_cells, dtype=np.int32)
        res_m = np.full(n_cells, np.nan, dtype=np.float64)
        step_m = np.full(n_cells, np.nan, dtype=np.float64)

        for it in range(1, max_iter + 1):
            active = still_active & np.isfinite(alpha) & (alpha > 1e-9)
            if not np.any(active):
                break
            al_act = np.where(active, alpha, 1.0)
            f_val = np.log(al_act) - _digamma_np(al_act) - np.where(active, a_stat, 0.0)
            df_val = (1.0 / al_act) - _trigamma_np(al_act)
            valid_df = np.abs(df_val) >= 1e-15
            step = np.where(valid_df, f_val / np.where(valid_df, df_val, 1.0), np.nan)
            al_new = np.where(al_act - step <= 1e-9, 0.5 * al_act, al_act - step)
            delta = np.abs(al_new - al_act)
            f_after = np.where(
                np.isfinite(al_new) & (al_new > 1e-9),
                np.log(np.where(np.isfinite(al_new) & (al_new > 1e-9), al_new, 1.0))
                - _digamma_np(
                    np.where(np.isfinite(al_new) & (al_new > 1e-9), al_new, 1.0)
                )
                - np.where(active, a_stat, 0.0),
                np.nan,
            )

            iters_m = np.where(active, it, iters_m)
            res_m = np.where(active, np.abs(f_after), res_m)
            step_m = np.where(active, delta, step_m)
            alpha = np.where(active, al_new, alpha)

            hit_conv = (
                active
                & np.isfinite(al_new)
                & (al_new > 0.0)
                & (al_new <= 1e6)
                & (delta <= rel_tol * np.maximum(1.0, al_act))
                & (np.abs(f_after) <= residual_tol)
            )
            converged_m |= hit_conv
            still_active &= (~hit_conv) & valid_df & np.isfinite(al_new)

        max_iter_reached[mi] = elig & (~converged_m) & (iters_m >= max_iter)
        beta = np.where(converged_m, mean_x / np.where(converged_m, alpha, 1.0), np.nan)
        converged_m &= np.isfinite(beta) & (beta > 0.0)

        shape_alpha[mi] = np.where(converged_m, alpha, np.nan)
        scale_beta[mi] = np.where(converged_m, beta, np.nan)
        fit_converged[mi] = converged_m
        iterations_arr[mi] = iters_m
        final_residual[mi] = res_m
        final_step_size[mi] = step_m

    return {
        "shape_alpha": shape_alpha,
        "scale_beta": scale_beta,
        "zero_probability_q": zero_prob_q,
        "n_total": n_total_arr,
        "n_positive": n_pos_arr,
        "n_zero": n_zero_arr,
        "fit_converged": fit_converged,
        "iterations": iterations_arr,
        "final_residual": final_residual,
        "final_step_size": final_step_size,
        "max_iter_reached": max_iter_reached,
        "successful_fits": int(np.sum(fit_converged)),
        "failed_fits": int(fit_converged.size - np.sum(fit_converged)),
        "max_iter_reached_count": int(np.sum(max_iter_reached)),
        "max_final_residual_converged": float(np.nanmax(final_residual[fit_converged]))
        if np.any(fit_converged)
        else None,
    }


def eval_spi_from_fitted_parameters_matrix(
    ym_list: Sequence[tuple[int, int]],
    rolling_matrix: np.ndarray,
    fitted_params: Mapping[str, Any],
    *,
    reference_start_year: int = 1991,
    reference_end_year: int = 2020,
    eval_start_year: int = 2021,
    eval_end_year: int = 2025,
    tail_clip_eps: float = TAIL_CLIP_EPS,
) -> dict[str, Any]:
    """Evaluate SPI matrix strictly from reusable reference fitted_params with split tail clipping."""
    t_len, n_cells = rolling_matrix.shape
    spi_out = np.full((t_len, n_cells), np.nan, dtype=np.float32)
    years = np.array([y for y, _ in ym_list], dtype=np.int32)
    months = np.array([m for _, m in ym_list], dtype=np.int32)

    lower_clipped_total = 0
    upper_clipped_total = 0
    nonfinite_cdf_count = 0

    for m in range(1, 13):
        mi = m - 1
        conv = np.asarray(fitted_params["fit_converged"][mi], dtype=bool)
        if not np.any(conv):
            continue
        app_idx = np.where((months == m) & (years >= reference_start_year))[0]
        if app_idx.size == 0:
            continue
        sub_x = rolling_matrix[app_idx][:, conv]
        q_c = np.asarray(
            fitted_params["zero_probability_q"][mi][conv], dtype=np.float64
        )[None, :]
        al_c = np.asarray(fitted_params["shape_alpha"][mi][conv], dtype=np.float64)[
            None, :
        ]
        be_c = np.asarray(fitted_params["scale_beta"][mi][conv], dtype=np.float64)[
            None, :
        ]

        val_x = np.isfinite(sub_x) & (sub_x >= 0.0)
        g_cdf = _gammainc_lower_np(
            al_c, np.where(val_x & (sub_x > 0.0), sub_x / be_c, 0.0)
        )
        h_raw = np.where(sub_x == 0.0, q_c, q_c + (1.0 - q_c) * g_cdf)
        ok_h = val_x & np.isfinite(h_raw)
        nonfinite_cdf_count += int(np.sum(val_x & (~np.isfinite(h_raw))))

        lower_mask = ok_h & (h_raw <= tail_clip_eps)
        upper_mask = ok_h & (h_raw >= (1.0 - tail_clip_eps))
        lower_clipped_total += int(np.sum(lower_mask))
        upper_clipped_total += int(np.sum(upper_mask))

        h_clip = np.clip(np.where(ok_h, h_raw, 0.5), tail_clip_eps, 1.0 - tail_clip_eps)
        spi_sub = np.where(ok_h, _norm_ppf_np(h_clip), np.nan).astype(np.float32)

        conv_cols = np.where(conv)[0]
        spi_out[np.ix_(app_idx, conv_cols)] = spi_sub

    ref_rows = (years >= reference_start_year) & (years <= reference_end_year)
    eval_rows = (years >= eval_start_year) & (years <= eval_end_year)
    valid_ref_vals = int(np.sum(np.isfinite(spi_out[ref_rows, :])))
    valid_eval_vals = int(np.sum(np.isfinite(spi_out[eval_rows, :])))

    return {
        "spi_matrix": spi_out,
        "valid_reference_spi_values": valid_ref_vals,
        "valid_evaluation_spi_values": valid_eval_vals,
        "lower_tail_clipped": lower_clipped_total,
        "upper_tail_clipped": upper_clipped_total,
        "clipped_probabilities": lower_clipped_total + upper_clipped_total,
        "nonfinite_cdf_rejected": nonfinite_cdf_count,
    }


def compute_true_parameter_artifact_sha256(
    window_params: Mapping[int, Mapping[str, Any]],
    *,
    cell_ids: Sequence[str],
    reference_input_manifest_sha256: Mapping[str, str],
    grid_fingerprint: str,
    method_version: str = SPI_METHOD_V2_VERSION,
) -> str:
    """Compute deterministic SHA-256 over actual fitted parameter arrays (reference-only).

    Never includes 2021-2025 evaluation file hashes or evaluation results.
    """
    h = hashlib.sha256()
    header = json.dumps(
        {
            "cell_ids": list(cell_ids),
            "grid_fingerprint": grid_fingerprint,
            "method_version": method_version,
            "reference_input_manifest_sha256": dict(
                sorted(reference_input_manifest_sha256.items())
            ),
            "windows": sorted(int(w) for w in window_params.keys()),
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    h.update(header)
    for w in sorted(int(k) for k in window_params.keys()):
        p = window_params[w]
        for key in (
            "shape_alpha",
            "scale_beta",
            "zero_probability_q",
            "n_total",
            "n_positive",
            "n_zero",
            "fit_converged",
            "iterations",
        ):
            arr = np.ascontiguousarray(p[key])
            h.update(f"|w={w}:{key}:{arr.dtype}:{arr.shape}|".encode("utf-8"))
            h.update(arr.tobytes())
    return h.hexdigest()


def fit_and_eval_spi_matrix_vectorized(
    ym_list: Sequence[tuple[int, int]],
    rolling_matrix: np.ndarray,
    *,
    reference_start_year: int = 1991,
    reference_end_year: int = 2020,
    eval_start_year: int = 2021,
    eval_end_year: int = 2025,
    min_valid_samples: int = 24,
    min_positive_samples: int = 10,
    tail_clip_eps: float = TAIL_CLIP_EPS,
) -> dict[str, Any]:
    """Vectorized 12-calendar-month Gamma MLE + mixed-q SPI evaluation across (T, N_cells)."""
    fitted = fit_reference_parameters_matrix_vectorized(
        ym_list,
        rolling_matrix,
        reference_start_year=reference_start_year,
        reference_end_year=reference_end_year,
        min_valid_samples=min_valid_samples,
        min_positive_samples=min_positive_samples,
    )
    evaluated = eval_spi_from_fitted_parameters_matrix(
        ym_list,
        rolling_matrix,
        fitted,
        reference_start_year=reference_start_year,
        reference_end_year=reference_end_year,
        eval_start_year=eval_start_year,
        eval_end_year=eval_end_year,
        tail_clip_eps=tail_clip_eps,
    )
    return {
        **evaluated,
        "successful_fits": fitted["successful_fits"],
        "failed_fits": fitted["failed_fits"],
        "max_iter_reached_count": fitted["max_iter_reached_count"],
        "max_final_residual_converged": fitted["max_final_residual_converged"],
        "fitted_params": fitted,
    }
