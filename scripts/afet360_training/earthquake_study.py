"""AFET360 MODEL-02R — EQ-P1 & EQ-P2 Real Statistical Seismology Research Engine.

Strict scientific boundaries:
- Model category: STATISTICAL_BASELINE (NOT machine learning training).
- No deterministic earthquake time, magnitude, or location prediction (EQ-P5/P6 forbidden).
- No operational early warning or live alerts (forecast_active=false, official_warning=false).
- Retrospective catalog analysis ONLY (as_of_eligible=false, calibration_status=NOT_CALIBRATED).
- Evaluation window events are NEVER used for parameter estimation, initialization, or selection.
- Sequences or spatial/temporal cells with insufficient samples return INSUFFICIENT_SAMPLE
  honestly instead of force-fitting.
- Pickle-free serialization (allow_pickle=False NPZ + JSON + SHA-256) with round-trip parity.
"""

from __future__ import annotations

import json
import math
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from .contracts import ExecutionMode, ResourceUsageReport
from .engine import HazardTrainingRunner, measure_peak_rss_mib, set_deterministic_seed
from .metrics import evaluate_baseline_beat
from .security import SafeArtifactStore, compute_sha256

LOG10_E = math.log10(math.e)
LN_10 = math.log(10.0)

MIN_SAMPLE_EQ_P1 = 50
MIN_SAMPLE_EQ_P2_TRAIN = 25
ROUNDTRIP_TOLERANCE = 1e-6

MAG_FAMILY_LABELS: tuple[str, ...] = (
    "UNKNOWN",
    "MW_FAMILY",
    "ML_FAMILY",
    "MB_FAMILY",
    "MS_FAMILY",
    "MD_FAMILY",
    "OTHER",
)


# ---------------------------------------------------------------------------
# EQ-P1: Catalog Completeness (Mc), Gutenberg-Richter MLE, Bootstrap & Sensitivity
# ---------------------------------------------------------------------------


def infer_rounding_increment(magnitudes: np.ndarray[Any, Any]) -> float:
    """Infer catalog magnitude rounding increment from unique sorted values."""
    finite = magnitudes[np.isfinite(magnitudes)]
    if len(finite) < 5:
        return 0.1
    uniq = np.unique(np.round(finite, 4))
    if len(uniq) < 2:
        return 0.1
    diffs = np.round(np.diff(uniq), 4)
    small = diffs[(diffs >= 0.005) & (diffs <= 0.5)]
    if len(small) == 0:
        return 0.1
    min_step = float(np.min(small))
    if min_step >= 0.18:
        return 0.2
    if min_step >= 0.08:
        return 0.1
    if min_step >= 0.04:
        return 0.05
    return 0.01


def estimate_b_value_mle(
    magnitudes: np.ndarray[Any, Any],
    mc: float,
    delta_m: float,
) -> dict[str, Any]:
    """Compute Aki-Utsu (1965) & Tinti-Mulargia (1987) MLE b-value and Shi-Bolt (1982) SE."""
    above = magnitudes[np.isfinite(magnitudes) & (magnitudes >= mc - 1e-9)]
    n = int(len(above))
    if n < MIN_SAMPLE_EQ_P1:
        return {
            "scientific_status": "INSUFFICIENT_SAMPLE",
            "sample_count": n,
            "mc_used": round(float(mc), 4),
            "delta_m": round(float(delta_m), 4),
            "b_aki_utsu": None,
            "b_tinti_mulargia": None,
            "analytic_se_shi_bolt": None,
            "a_cumulative": None,
        }

    mean_m = float(np.mean(above))
    denom_aki = mean_m - (mc - delta_m / 2.0)
    if denom_aki <= 1e-9:
        return {
            "scientific_status": "DEGENERATE_VARIANCE",
            "sample_count": n,
            "mc_used": round(float(mc), 4),
            "delta_m": round(float(delta_m), 4),
            "b_aki_utsu": None,
            "b_tinti_mulargia": None,
            "analytic_se_shi_bolt": None,
            "a_cumulative": None,
        }

    b_aki = LOG10_E / denom_aki

    # Tinti & Mulargia (1987) exact discrete MLE for binned magnitudes
    denom_tm = mean_m - mc
    if denom_tm > 1e-9 and delta_m > 0.0:
        p_tm = 1.0 + (delta_m / denom_tm)
        b_tm = math.log10(p_tm) / delta_m
    else:
        b_tm = b_aki

    # Shi & Bolt (1982) analytic standard error
    var_sum = float(np.sum((above - mean_m) ** 2))
    if n > 1 and var_sum > 0.0:
        se_sb = 2.302585092994046 * (b_aki**2) * math.sqrt(var_sum / (n * (n - 1)))
    else:
        se_sb = b_aki / math.sqrt(max(n, 1))

    a_cum = math.log10(float(n)) + b_aki * mc
    return {
        "scientific_status": "VALID",
        "sample_count": n,
        "mc_used": round(float(mc), 4),
        "delta_m": round(float(delta_m), 4),
        "b_aki_utsu": round(float(b_aki), 6),
        "b_tinti_mulargia": round(float(b_tm), 6),
        "analytic_se_shi_bolt": round(float(se_sb), 6),
        "a_cumulative": round(float(a_cum), 6),
    }


def estimate_mc_methods(
    magnitudes: np.ndarray[Any, Any],
    bin_width: float = 0.1,
) -> dict[str, Any]:
    """Estimate Magnitude of Completeness (Mc) via MAXC, GFT-90, GFT-95, and MBS."""
    finite = magnitudes[np.isfinite(magnitudes)]
    n_total = int(len(finite))
    if n_total < MIN_SAMPLE_EQ_P1:
        return {
            "scientific_status": "INSUFFICIENT_SAMPLE",
            "sample_count": n_total,
            "acquisition_floor": float(np.min(finite)) if n_total > 0 else None,
            "maxc": None,
            "gft_90": None,
            "gft_95": None,
            "mbs": None,
            "recommended_mc": None,
            "censoring_status": "INSUFFICIENT_SAMPLE",
        }

    m_min = float(np.floor(np.min(finite) / bin_width) * bin_width)
    m_max = float(np.ceil(np.max(finite) / bin_width) * bin_width)
    centers = np.round(np.arange(m_min, m_max + bin_width * 0.5, bin_width), 4)
    edges = np.append(centers - bin_width / 2.0, centers[-1] + bin_width / 2.0)
    counts, _ = np.histogram(finite, bins=edges)

    # 1. MAXC (Wiemer & Wyss 2000) + 0.2 correction (Woessner & Wiemer 2005)
    max_idx = int(np.argmax(counts))
    mc_maxc_raw = float(centers[max_idx])
    mc_maxc = round(mc_maxc_raw + 0.2, 4)

    # 2. GFT (Goodness-of-Fit Test, Wiemer & Wyss 2000)
    gft_90: float | None = None
    gft_95: float | None = None
    delta_m = infer_rounding_increment(finite)

    for c_val in centers:
        above = finite[finite >= c_val - 1e-9]
        if len(above) < MIN_SAMPLE_EQ_P1:
            break
        gr = estimate_b_value_mle(above, float(c_val), delta_m)
        if gr["b_aki_utsu"] is None:
            continue
        b_val = float(gr["b_aki_utsu"])
        a_val = float(gr["a_cumulative"])
        sub_centers = centers[centers >= c_val - 1e-9]
        obs_cum = np.array([float(np.sum(above >= sc - 1e-9)) for sc in sub_centers])
        pred_cum = np.power(10.0, a_val - b_val * sub_centers)
        denom = float(np.sum(obs_cum))
        if denom <= 0.0:
            continue
        residual_pct = 100.0 * float(np.sum(np.abs(obs_cum - pred_cum))) / denom
        if gft_90 is None and residual_pct <= 10.0:
            gft_90 = round(float(c_val), 4)
        if gft_95 is None and residual_pct <= 5.0:
            gft_95 = round(float(c_val), 4)

    # 3. MBS (Mc by b-value stability, Cao & Gao 2002 / Woessner & Wiemer 2005)
    mbs_val: float | None = None
    b_series: list[tuple[float, float, float]] = []
    for c_val in centers:
        above = finite[finite >= c_val - 1e-9]
        if len(above) < MIN_SAMPLE_EQ_P1:
            break
        gr = estimate_b_value_mle(above, float(c_val), delta_m)
        if gr["b_aki_utsu"] is not None and gr["analytic_se_shi_bolt"] is not None:
            b_series.append((float(c_val), float(gr["b_aki_utsu"]), float(gr["analytic_se_shi_bolt"])))
    for i in range(len(b_series) - 4):
        c_i, b_i, se_i = b_series[i]
        b_ave = float(np.mean([b_series[j][1] for j in range(i, i + 5)]))
        if abs(b_ave - b_i) <= se_i:
            mbs_val = round(c_i, 4)
            break

    # Conservative selection: prefer GFT_90 if available, else MBS, else MAXC+0.2
    recommended = gft_90 if gft_90 is not None else (mbs_val if mbs_val is not None else mc_maxc)
    acq_floor = float(np.min(finite))
    censoring = "LEFT_CENSORED" if mc_maxc_raw <= acq_floor + 0.15 else "UNCENSORED"

    return {
        "scientific_status": "VALID",
        "sample_count": n_total,
        "acquisition_floor": round(acq_floor, 4),
        "inferred_delta_m": round(delta_m, 4),
        "maxc_raw": round(mc_maxc_raw, 4),
        "maxc": mc_maxc,
        "gft_90": gft_90,
        "gft_95": gft_95,
        "mbs": mbs_val,
        "recommended_mc": round(float(recommended), 4),
        "censoring_status": censoring,
    }


def run_eq_p1_catalog_analysis(
    *,
    cohort_name: str,
    aoi_code: str,
    epoch_s: np.ndarray[Any, Any],
    lats: np.ndarray[Any, Any],
    lons: np.ndarray[Any, Any],
    mags: np.ndarray[Any, Any],
    mag_family_codes: np.ndarray[Any, Any],
    grid_step_deg: float = 1.0,
    bootstrap_replicates: int = 200,
    random_seed: int = 42,
) -> dict[str, Any]:
    """Execute full EQ-P1 catalog completeness, GR MLE, bootstrap, and sensitivity analysis."""
    rng = np.random.default_rng(random_seed)
    valid_mask = np.isfinite(mags) & np.isfinite(epoch_s) & np.isfinite(lats) & np.isfinite(lons)
    ep = epoch_s[valid_mask]
    la = lats[valid_mask]
    lo = lons[valid_mask]
    mg = mags[valid_mask]
    mf = mag_family_codes[valid_mask]

    n_total = int(len(mg))
    if n_total < MIN_SAMPLE_EQ_P1:
        return {
            "cohort_name": cohort_name,
            "aoi_code": aoi_code,
            "scientific_status": "INSUFFICIENT_SAMPLE",
            "total_events": n_total,
            "as_of_eligible": False,
            "official_warning": False,
            "deterministic_earthquake_prediction": False,
        }

    obs_years = max((float(np.max(ep)) - float(np.min(ep))) / (365.25 * 86400.0), 1e-6)
    mc_res = estimate_mc_methods(mg)
    mc_rec = float(mc_res["recommended_mc"])
    delta_m = float(mc_res["inferred_delta_m"])
    gr_main = estimate_b_value_mle(mg, mc_rec, delta_m)
    if gr_main["sample_count"] > 0 and gr_main["b_aki_utsu"] is not None:
        gr_main["a_annualized"] = round(
            float(gr_main["a_cumulative"]) - math.log10(obs_years), 6
        )
        gr_main["annual_rate_above_mc"] = round(float(gr_main["sample_count"]) / obs_years, 4)

    # Nonparametric event IID bootstrap + yearly temporal block bootstrap
    above_mask = mg >= mc_rec - 1e-9
    above_mags = mg[above_mask]
    above_years = np.array(
        [datetime.fromtimestamp(float(t), tz=timezone.utc).year for t in ep[above_mask]],
        dtype=np.int32,
    )
    boot_b_iid: list[float] = []
    boot_b_tm_iid: list[float] = []
    boot_mc: list[float] = []
    for _ in range(bootstrap_replicates):
        idx = rng.integers(0, len(above_mags), size=len(above_mags))
        sample_m = above_mags[idx]
        est = estimate_b_value_mle(sample_m, mc_rec, delta_m)
        if est["b_aki_utsu"] is not None:
            boot_b_iid.append(float(est["b_aki_utsu"]))
            boot_b_tm_iid.append(float(est["b_tinti_mulargia"]))
        # Quick MAXC+0.2 bootstrap on full catalog
        idx_full = rng.integers(0, n_total, size=n_total)
        sf = mg[idx_full]
        b_edges = np.arange(
            math.floor(float(np.min(sf)) * 10) / 10.0 - 0.05,
            math.ceil(float(np.max(sf)) * 10) / 10.0 + 0.15,
            0.1,
        )
        c_hist, _ = np.histogram(sf, bins=b_edges)
        if len(c_hist) > 0:
            boot_mc.append(float(b_edges[int(np.argmax(c_hist))] + 0.05 + 0.2))

    # Temporal block bootstrap (yearly blocks to reflect aftershock clustering)
    uniq_years = np.unique(above_years)
    year_groups = [above_mags[above_years == y] for y in uniq_years]
    boot_b_block: list[float] = []
    if len(year_groups) >= 3:
        for _ in range(bootstrap_replicates):
            chosen = rng.integers(0, len(year_groups), size=len(year_groups))
            blk_m = np.concatenate([year_groups[int(c)] for c in chosen])
            est_blk = estimate_b_value_mle(blk_m, mc_rec, delta_m)
            if est_blk["b_aki_utsu"] is not None:
                boot_b_block.append(float(est_blk["b_aki_utsu"]))

    bootstrap_summary = {
        "replicates_requested": bootstrap_replicates,
        "valid_iid_replicates": len(boot_b_iid),
        "b_aki_iid_ci95": (
            [
                round(float(np.percentile(boot_b_iid, 2.5)), 6),
                round(float(np.percentile(boot_b_iid, 97.5)), 6),
            ]
            if len(boot_b_iid) >= 20
            else None
        ),
        "b_tm_iid_ci95": (
            [
                round(float(np.percentile(boot_b_tm_iid, 2.5)), 6),
                round(float(np.percentile(boot_b_tm_iid, 97.5)), 6),
            ]
            if len(boot_b_tm_iid) >= 20
            else None
        ),
        "b_aki_yearly_block_ci95": (
            [
                round(float(np.percentile(boot_b_block, 2.5)), 6),
                round(float(np.percentile(boot_b_block, 97.5)), 6),
            ]
            if len(boot_b_block) >= 20
            else None
        ),
        "mc_maxc_ci95": (
            [
                round(float(np.percentile(boot_mc, 2.5)), 4),
                round(float(np.percentile(boot_mc, 97.5)), 4),
            ]
            if len(boot_mc) >= 20
            else None
        ),
        "clustering_note": (
            "IID event bootstrap assumes independent events; yearly block bootstrap "
            "widens intervals to account for aftershock clustering."
        ),
    }

    # Mc sensitivity sweep
    mc_sensitivity: list[dict[str, Any]] = []
    for shift in (-0.2, 0.0, 0.2, 0.4):
        mc_test = round(mc_rec + shift, 4)
        gr_s = estimate_b_value_mle(mg, mc_test, delta_m)
        mc_sensitivity.append({"mc_shift": shift, **gr_s})

    # Magnitude family effect (NO empirical scale conversion!)
    mag_family_effects: dict[str, Any] = {}
    for code, fam_name in enumerate(MAG_FAMILY_LABELS):
        fam_m = mg[mf == code]
        if len(fam_m) == 0:
            continue
        if len(fam_m) < MIN_SAMPLE_EQ_P1:
            mag_family_effects[fam_name] = {
                "scientific_status": "INSUFFICIENT_SAMPLE",
                "sample_count": int(len(fam_m)),
            }
            continue
        fam_mc = estimate_mc_methods(fam_m)
        fam_gr = estimate_b_value_mle(
            fam_m, float(fam_mc["recommended_mc"]), float(fam_mc["inferred_delta_m"])
        )
        mag_family_effects[fam_name] = {
            "scientific_status": fam_gr["scientific_status"],
            "total_family_events": int(len(fam_m)),
            "mc_recommended": fam_mc["recommended_mc"],
            "b_aki_utsu": fam_gr["b_aki_utsu"],
            "b_tinti_mulargia": fam_gr["b_tinti_mulargia"],
            "sample_above_mc": fam_gr["sample_count"],
        }

    # Spatial sensitivity grid (honest INSUFFICIENT_SAMPLE where N < 50)
    lat_bins = np.arange(math.floor(float(np.min(la))), math.ceil(float(np.max(la))), grid_step_deg)
    lon_bins = np.arange(math.floor(float(np.min(lo))), math.ceil(float(np.max(lo))), grid_step_deg)
    spatial_cells: list[dict[str, Any]] = []
    sufficient_cells = 0
    insufficient_cells = 0
    for lat0 in lat_bins:
        for lon0 in lon_bins:
            cmask = (
                (la >= lat0)
                & (la < lat0 + grid_step_deg)
                & (lo >= lon0)
                & (lo < lon0 + grid_step_deg)
            )
            cmags = mg[cmask]
            n_cell = int(len(cmags))
            if n_cell == 0:
                continue
            if n_cell < MIN_SAMPLE_EQ_P1:
                insufficient_cells += 1
                spatial_cells.append(
                    {
                        "lat_min": round(float(lat0), 3),
                        "lon_min": round(float(lon0), 3),
                        "cell_deg": grid_step_deg,
                        "total_events": n_cell,
                        "scientific_status": "INSUFFICIENT_SAMPLE",
                        "mc": None,
                        "b_aki_utsu": None,
                        "b_tinti_mulargia": None,
                    }
                )
                continue
            cmc = estimate_mc_methods(cmags)
            cgr = estimate_b_value_mle(
                cmags, float(cmc["recommended_mc"]), float(cmc["inferred_delta_m"])
            )
            if cgr["scientific_status"] == "VALID":
                sufficient_cells += 1
            else:
                insufficient_cells += 1
            spatial_cells.append(
                {
                    "lat_min": round(float(lat0), 3),
                    "lon_min": round(float(lon0), 3),
                    "cell_deg": grid_step_deg,
                    "total_events": n_cell,
                    "scientific_status": cgr["scientific_status"],
                    "mc": cmc["recommended_mc"],
                    "sample_above_mc": cgr["sample_count"],
                    "b_aki_utsu": cgr["b_aki_utsu"],
                    "b_tinti_mulargia": cgr["b_tinti_mulargia"],
                }
            )

    # Temporal epoch sensitivity
    years_all = np.array(
        [datetime.fromtimestamp(float(t), tz=timezone.utc).year for t in ep], dtype=np.int32
    )
    epoch_defs = (
        ("1970-1999", 1970, 1999),
        ("2000-2009", 2000, 2009),
        ("2010-2016", 2010, 2016),
        ("2017-2026", 2017, 2026),
    )
    temporal_epochs: list[dict[str, Any]] = []
    for label, y0, y1 in epoch_defs:
        emags = mg[(years_all >= y0) & (years_all <= y1)]
        if len(emags) == 0:
            continue
        if len(emags) < MIN_SAMPLE_EQ_P1:
            temporal_epochs.append(
                {
                    "epoch": label,
                    "total_events": int(len(emags)),
                    "scientific_status": "INSUFFICIENT_SAMPLE",
                }
            )
            continue
        emc = estimate_mc_methods(emags)
        egr = estimate_b_value_mle(
            emags, float(emc["recommended_mc"]), float(emc["inferred_delta_m"])
        )
        temporal_epochs.append(
            {
                "epoch": label,
                "total_events": int(len(emags)),
                "scientific_status": egr["scientific_status"],
                "mc_recommended": emc["recommended_mc"],
                "sample_above_mc": egr["sample_count"],
                "b_aki_utsu": egr["b_aki_utsu"],
                "b_tinti_mulargia": egr["b_tinti_mulargia"],
            }
        )

    return {
        "cohort_name": cohort_name,
        "aoi_code": aoi_code,
        "scientific_status": gr_main["scientific_status"],
        "total_events": n_total,
        "observation_years": round(obs_years, 4),
        "completeness": mc_res,
        "gutenberg_richter": gr_main,
        "bootstrap": bootstrap_summary,
        "mc_sensitivity": mc_sensitivity,
        "magnitude_family_effects": mag_family_effects,
        "spatial_sensitivity": {
            "grid_step_deg": grid_step_deg,
            "sufficient_cells": sufficient_cells,
            "insufficient_sample_cells": insufficient_cells,
            "cells": spatial_cells,
        },
        "temporal_sensitivity": temporal_epochs,
        "disclaimer": (
            "Gutenberg-Richter b-value and Mc are retrospective statistical catalog descriptors; "
            "they are NOT deterministic earthquake predictions or official warnings."
        ),
        "as_of_eligible": False,
        "official_warning": False,
        "forecast_active": False,
        "deterministic_earthquake_prediction": False,
    }


# ---------------------------------------------------------------------------
# EQ-P2: Homogeneous Poisson, Modified Omori-Utsu & Temporal ETAS Modeling
# ---------------------------------------------------------------------------


def _omori_integral(t_a: float, t_b: float, c: float, p: float) -> float:
    """Analytical integral of (t + c)^(-p) dt from t_a to t_b."""
    if t_b <= t_a:
        return 0.0
    if abs(p - 1.0) < 1e-6:
        return math.log((t_b + c) / (t_a + c))
    return float(((t_b + c) ** (1.0 - p) - (t_a + c) ** (1.0 - p)) / (1.0 - p))


def _bounded_nelder_mead(
    func: Any,
    x0: np.ndarray[Any, Any],
    bounds: list[tuple[float, float]],
    *,
    max_iter: int = 400,
    tol: float = 1e-8,
) -> tuple[np.ndarray[Any, Any], float, bool]:
    """Deterministic pure-NumPy bounded Nelder-Mead simplex minimizer (zero scipy dependency)."""
    dim = len(x0)
    lo = np.array([b[0] for b in bounds], dtype=np.float64)
    hi = np.array([b[1] for b in bounds], dtype=np.float64)

    def _eval(x: np.ndarray[Any, Any]) -> float:
        xc = np.clip(x, lo, hi)
        val = float(func(xc))
        return val if math.isfinite(val) else 1e18

    simplex = np.zeros((dim + 1, dim), dtype=np.float64)
    simplex[0] = np.clip(x0.astype(np.float64), lo, hi)
    for j in range(dim):
        step = 0.08 * (hi[j] - lo[j])
        pt = simplex[0].copy()
        pt[j] = min(pt[j] + step, hi[j]) if pt[j] + step <= hi[j] else max(pt[j] - step, lo[j])
        simplex[j + 1] = pt

    fvals = np.array([_eval(simplex[i]) for i in range(dim + 1)], dtype=np.float64)
    converged = False
    for _ in range(max_iter):
        order = np.argsort(fvals)
        simplex = simplex[order]
        fvals = fvals[order]
        if float(fvals[-1] - fvals[0]) <= tol and float(np.max(np.abs(simplex[1:] - simplex[0]))) <= 1e-6:
            converged = True
            break
        centroid = np.mean(simplex[:-1], axis=0)
        xr = np.clip(centroid + 1.0 * (centroid - simplex[-1]), lo, hi)
        fr = _eval(xr)
        if fvals[0] <= fr < fvals[-2]:
            simplex[-1] = xr
            fvals[-1] = fr
            continue
        if fr < fvals[0]:
            xe = np.clip(centroid + 2.0 * (xr - centroid), lo, hi)
            fe = _eval(xe)
            if fe < fr:
                simplex[-1] = xe
                fvals[-1] = fe
            else:
                simplex[-1] = xr
                fvals[-1] = fr
            continue
        xc = np.clip(centroid + 0.5 * (simplex[-1] - centroid), lo, hi)
        fc = _eval(xc)
        if fc < fvals[-1]:
            simplex[-1] = xc
            fvals[-1] = fc
            continue
        for i in range(1, dim + 1):
            simplex[i] = np.clip(simplex[0] + 0.5 * (simplex[i] - simplex[0]), lo, hi)
            fvals[i] = _eval(simplex[i])

    order = np.argsort(fvals)
    return simplex[order[0]], float(fvals[order[0]]), converged


def _uniform_ks_statistic(samples_01: np.ndarray[Any, Any]) -> float:
    """Exact one-sample Kolmogorov-Smirnov D statistic against Uniform(0, 1)."""
    u = np.sort(np.clip(samples_01, 0.0, 1.0))
    n = len(u)
    if n == 0:
        return 1.0
    ecdf_hi = np.arange(1, n + 1, dtype=np.float64) / float(n)
    ecdf_lo = np.arange(0, n, dtype=np.float64) / float(n)
    return float(max(float(np.max(np.abs(ecdf_hi - u))), float(np.max(np.abs(u - ecdf_lo)))))


def _poisson_cdf(k: int, lam: float) -> float:
    """Exact Poisson CDF P(X <= k) using log-space pmf for numerical stability."""
    if k < 0:
        return 0.0
    if lam <= 0.0:
        return 1.0
    # For very large lambda and k far in tail, use normal approximation with continuity correction
    if lam > 1000.0:
        z = (float(k) + 0.5 - lam) / math.sqrt(lam)
        return float(0.5 * (1.0 + math.erf(z / math.sqrt(2.0))))
    log_lam = math.log(lam)
    total = 0.0
    for i in range(0, k + 1):
        log_p = -lam + i * log_lam - math.lgamma(i + 1.0)
        if log_p > -745.0:
            total += math.exp(log_p)
    return min(max(total, 0.0), 1.0)


def fit_modified_omori_utsu(
    t_train: np.ndarray[Any, Any],
    t_start: float,
    t_end: float,
) -> dict[str, Any]:
    """Fit Modified Omori-Utsu rate(t) = K / (t + c)^p via bounded profile MLE on [t_start, t_end]."""
    t_tr = np.sort(t_train[(t_train >= t_start) & (t_train <= t_end)])
    n = int(len(t_tr))
    if n < MIN_SAMPLE_EQ_P2_TRAIN:
        return {
            "scientific_status": "INSUFFICIENT_SAMPLE",
            "train_count": n,
            "converged": False,
        }

    c_bounds = (1e-4, 10.0)
    p_bounds = (0.3, 2.5)
    nm_bounds = [(math.log(c_bounds[0]), math.log(c_bounds[1])), p_bounds]

    def neg_profile_ll(params: np.ndarray[Any, Any]) -> float:
        c_val = float(math.exp(params[0]))
        p_val = float(params[1])
        if not (c_bounds[0] <= c_val <= c_bounds[1] and p_bounds[0] <= p_val <= p_bounds[1]):
            return 1e18
        integ = _omori_integral(t_start, t_end, c_val, p_val)
        if not math.isfinite(integ) or integ <= 1e-12:
            return 1e18
        k_val = n / integ
        ll = n * math.log(max(k_val, 1e-30)) - p_val * float(np.sum(np.log(t_tr + c_val))) - n
        return -ll if math.isfinite(ll) else 1e18

    best_x: np.ndarray[Any, Any] | None = None
    best_fun = 1e18
    best_conv = False
    for c0 in (0.005, 0.05, 0.2, 1.0):
        for p0 in (0.8, 1.05, 1.3):
            x_opt, f_opt, conv = _bounded_nelder_mead(
                neg_profile_ll,
                np.array([math.log(c0), p0], dtype=np.float64),
                nm_bounds,
                max_iter=350,
                tol=1e-9,
            )
            if f_opt < best_fun:
                best_x = x_opt
                best_fun = f_opt
                best_conv = conv

    if best_x is None or not math.isfinite(best_fun) or best_fun >= 1e17:
        return {
            "scientific_status": "CONVERGENCE_FAILED",
            "train_count": n,
            "converged": False,
        }

    c_opt = float(math.exp(best_x[0]))
    p_opt = float(best_x[1])
    integ_opt = _omori_integral(t_start, t_end, c_opt, p_opt)
    k_opt = n / max(integ_opt, 1e-12)
    train_ll = -best_fun
    aic = 2.0 * 3.0 - 2.0 * train_ll

    at_boundary = bool(
        c_opt <= c_bounds[0] * 1.05
        or c_opt >= c_bounds[1] * 0.95
        or p_opt <= p_bounds[0] + 1e-3
        or p_opt >= p_bounds[1] - 1e-3
    )

    # Time-rescaling KS statistic on training window
    tau = np.array([k_opt * _omori_integral(t_start, float(ti), c_opt, p_opt) for ti in t_tr])
    ks_stat = _uniform_ks_statistic(tau / max(float(n), 1.0))

    status = (
        "BOUNDARY_SOLUTION"
        if at_boundary
        else ("VALID" if best_conv else "CONVERGENCE_FAILED")
    )
    return {
        "scientific_status": status,
        "train_count": n,
        "converged": best_conv,
        "at_boundary": at_boundary,
        "k": round(k_opt, 6),
        "c": round(c_opt, 6),
        "p": round(p_opt, 6),
        "train_log_likelihood": round(train_ll, 6),
        "aic": round(aic, 6),
        "ks_residual_statistic": round(ks_stat, 6),
    }


def _omori_integral_vec(
    t_a: np.ndarray[Any, Any], t_b: np.ndarray[Any, Any], c: float, p: float
) -> np.ndarray[Any, Any]:
    """Vectorized analytical integral of (t + c)^(-p) dt from t_a to t_b."""
    if abs(p - 1.0) < 1e-6:
        return np.log((t_b + c) / (t_a + c))
    return (np.power(t_b + c, 1.0 - p) - np.power(t_a + c, 1.0 - p)) / (1.0 - p)


def _etas_log_likelihood(
    params: np.ndarray[Any, Any],
    t_hist: np.ndarray[Any, Any],
    m_hist: np.ndarray[Any, Any],
    t_start: float,
    t_end: float,
    m0: float,
) -> tuple[float, float, int]:
    """Compute exact temporal ETAS point-process log-likelihood on [t_start, t_end].

    Parameterization (Ogata 1988):
      lambda(t | H_t) = mu + sum_{t_i < t} K * exp(alpha * (M_i - M_0)) / (t - t_i + c)^p
    Uses memory-bounded chunked vectorization (block size 256) for fast, exact O(N^2) evaluation.
    """
    mu, k_val, alpha, c_val, p_val = (
        float(params[0]),
        float(params[1]),
        float(params[2]),
        float(params[3]),
        float(params[4]),
    )
    if mu <= 0.0 or k_val < 0.0 or c_val <= 0.0 or p_val <= 0.2:
        return -1e18, float("inf"), 0

    upto_mask = t_hist <= t_end
    t_u = t_hist[upto_mask]
    m_u = m_hist[upto_mask]
    prod_u = k_val * np.exp(np.clip(alpha * (m_u - m0), -30.0, 30.0))

    in_win_mask = t_u >= t_start
    t_win = t_u[in_win_mask]
    n_win = int(len(t_win))

    # Vectorized chunked event intensity log-sum (bounded memory <= 2 MiB)
    sum_log_lam = 0.0
    block = 256
    for b0 in range(0, n_win, block):
        tb = t_win[b0 : b0 + block]
        # Only events strictly before the max time in this block can trigger events in this block
        hi_idx = int(np.searchsorted(t_u, float(tb[-1]), side="left"))
        if hi_idx == 0:
            lam_b = np.full(len(tb), mu, dtype=np.float64)
        else:
            t_prior = t_u[:hi_idx]
            p_prior = prod_u[:hi_idx]
            dt = tb[:, None] - t_prior[None, :]
            strict_mask = dt > 0.0
            safe_dt = np.where(strict_mask, dt + c_val, 1.0)
            contrib = np.where(strict_mask, p_prior[None, :] * np.power(safe_dt, -p_val), 0.0)
            lam_b = mu + np.sum(contrib, axis=1)
        if np.any(lam_b <= 1e-30) or not np.all(np.isfinite(lam_b)):
            return -1e18, float("inf"), n_win
        sum_log_lam += float(np.sum(np.log(lam_b)))

    # Vectorized compensator integral over [t_start, t_end]
    a_lo = np.maximum(t_start - t_u, 0.0)
    b_hi = t_end - t_u
    pos_mask = b_hi > a_lo
    comp = mu * (t_end - t_start)
    if np.any(pos_mask):
        comp += float(
            np.sum(prod_u[pos_mask] * _omori_integral_vec(a_lo[pos_mask], b_hi[pos_mask], c_val, p_val))
        )

    ll = sum_log_lam - comp
    if not math.isfinite(ll):
        return -1e18, float("inf"), n_win
    return float(ll), float(comp), n_win


def fit_temporal_etas(
    t_all_train: np.ndarray[Any, Any],
    m_all_train: np.ndarray[Any, Any],
    t_start: float,
    t_end: float,
    m0: float,
    b_assumed: float = 1.0,
) -> dict[str, Any]:
    """Fit Temporal ETAS via bounded MLE strictly on events <= t_end (zero eval leakage)."""
    # Strict prehistory + training slice (NEVER touches t > t_end)
    mask_le = (t_all_train >= 0.0) & (t_all_train <= t_end) & np.isfinite(m_all_train)
    t_h = t_all_train[mask_le]
    m_h = m_all_train[mask_le]
    order = np.argsort(t_h)
    t_h = t_h[order]
    m_h = m_h[order]

    n_win = int(np.sum((t_h >= t_start) & (t_h <= t_end)))
    if n_win < MIN_SAMPLE_EQ_P2_TRAIN:
        return {
            "scientific_status": "INSUFFICIENT_SAMPLE",
            "train_count": n_win,
            "converged": False,
            "is_subcritical": False,
        }

    # Log-transform positive parameters (mu, K, c); linear (alpha, p)
    # Bounds: mu in [1e-5, 20], K in [1e-5, 10], alpha in [0.0, 2.3], c in [1e-4, 5.0], p in [0.5, 2.5]
    bounds = [
        (math.log(1e-5), math.log(20.0)),
        (math.log(1e-5), math.log(10.0)),
        (0.0, 2.3),
        (math.log(1e-4), math.log(5.0)),
        (0.5, 2.5),
    ]

    def neg_ll(u: np.ndarray[Any, Any]) -> float:
        p_vec = np.array(
            [math.exp(u[0]), math.exp(u[1]), float(u[2]), math.exp(u[3]), float(u[4])],
            dtype=np.float64,
        )
        ll, _, _ = _etas_log_likelihood(p_vec, t_h, m_h, t_start, t_end, m0)
        return -ll if math.isfinite(ll) else 1e18

    base_rate = max(n_win / max(t_end - t_start, 1e-6), 1e-3)
    if n_win > 1000:
        starts = [
            [math.log(base_rate * 0.1), math.log(0.05), 0.8, math.log(0.05), 1.1],
            [math.log(base_rate * 0.2), math.log(0.02), 0.5, math.log(0.1), 1.15],
        ]
        nm_max_iter = 140
        nm_tol = 1e-4
    else:
        starts = [
            [math.log(base_rate * 0.1), math.log(0.05), 0.8, math.log(0.05), 1.1],
            [math.log(base_rate * 0.25), math.log(0.15), 1.2, math.log(0.02), 1.2],
            [math.log(base_rate * 0.05), math.log(0.02), 0.5, math.log(0.1), 1.05],
        ]
        nm_max_iter = 350
        nm_tol = 1e-5

    best_x: np.ndarray[Any, Any] | None = None
    best_fun = 1e18
    best_conv = False
    for x0 in starts:
        x0_clipped = [
            min(max(x0[j], bounds[j][0] + 1e-4), bounds[j][1] - 1e-4) for j in range(5)
        ]
        x_opt, f_opt, conv = _bounded_nelder_mead(
            neg_ll,
            np.array(x0_clipped, dtype=np.float64),
            bounds,
            max_iter=nm_max_iter,
            tol=nm_tol,
        )
        if f_opt < best_fun:
            best_x = x_opt
            best_fun = f_opt
            best_conv = conv

    if best_x is None or not math.isfinite(best_fun) or best_fun >= 1e17:
        return {
            "scientific_status": "CONVERGENCE_FAILED",
            "train_count": n_win,
            "converged": False,
            "is_subcritical": False,
        }

    mu_opt = float(math.exp(best_x[0]))
    k_opt = float(math.exp(best_x[1]))
    alpha_opt = float(best_x[2])
    c_opt = float(math.exp(best_x[3]))
    p_opt = float(best_x[4])
    train_ll = -best_fun
    aic = 2.0 * 5.0 - 2.0 * train_ll

    # Branching ratio (finite window & asymptotic for GR beta = b * ln(10))
    beta_gr = b_assumed * LN_10
    win_len = max(t_end - t_start, 1.0)
    int_finite = _omori_integral(0.0, win_len, c_opt, p_opt)
    if alpha_opt < beta_gr - 1e-6:
        # Expected exp(alpha * (M - M0)) under untruncated GR(beta) is beta / (beta - alpha)
        e_prod = beta_gr / (beta_gr - alpha_opt)
        n_branch_finite = k_opt * e_prod * int_finite
        if p_opt > 1.0:
            n_branch_asymp: float | None = k_opt * e_prod * (c_opt ** (1.0 - p_opt)) / (p_opt - 1.0)
        else:
            n_branch_asymp = None
    else:
        n_branch_finite = float("inf")
        n_branch_asymp = float("inf")

    is_subcritical = bool(
        math.isfinite(n_branch_finite)
        and n_branch_finite < 1.0
        and (n_branch_asymp is None or (math.isfinite(n_branch_asymp) and n_branch_asymp < 1.0))
    )

    at_boundary = bool(
        any(
            abs(float(best_x[j]) - bounds[j][0]) < 1e-3
            or abs(float(best_x[j]) - bounds[j][1]) < 1e-3
            for j in range(5)
        )
    )

    if not is_subcritical:
        status = "REJECTED_SUPERCRITICAL"
    elif at_boundary:
        status = "BOUNDARY_SOLUTION"
    elif best_conv:
        status = "VALID_SUBCRITICAL"
    else:
        status = "CONVERGENCE_FAILED"

    return {
        "scientific_status": status,
        "train_count": n_win,
        "converged": best_conv,
        "at_boundary": at_boundary,
        "is_subcritical": is_subcritical,
        "mu": round(mu_opt, 6),
        "k": round(k_opt, 6),
        "alpha": round(alpha_opt, 6),
        "c": round(c_opt, 6),
        "p": round(p_opt, 6),
        "branching_ratio_finite_window": (
            round(n_branch_finite, 6) if math.isfinite(n_branch_finite) else None
        ),
        "branching_ratio_asymptotic": (
            round(n_branch_asymp, 6)
            if (n_branch_asymp is not None and math.isfinite(n_branch_asymp))
            else None
        ),
        "train_log_likelihood": round(train_ll, 6),
        "aic": round(aic, 6),
    }


def _poisson_n_test(expected_n: float, observed_n: int) -> dict[str, Any]:
    """CSEP-style Poisson N-test quantiles delta_1 = P(N >= obs), delta_2 = P(N <= obs)."""
    lam = max(float(expected_n), 1e-12)
    delta_2 = _poisson_cdf(observed_n, lam)
    delta_1 = (1.0 - _poisson_cdf(observed_n - 1, lam)) if observed_n > 0 else 1.0
    passed = bool(delta_1 >= 0.025 and delta_2 >= 0.025)
    return {
        "expected_n": round(expected_n, 4),
        "observed_n": int(observed_n),
        "delta_1_upper_tail": round(delta_1, 6),
        "delta_2_lower_tail": round(delta_2, 6),
        "passed_95pct": passed,
    }


def _daily_occurrence_brier(
    daily_expected_counts: np.ndarray[Any, Any],
    daily_observed_counts: np.ndarray[Any, Any],
) -> float:
    """Brier score for daily >=1 event occurrence probability: p_d = 1 - exp(-lambda_d)."""
    p_occ = 1.0 - np.exp(-np.maximum(daily_expected_counts, 0.0))
    y_occ = (daily_observed_counts >= 1).astype(np.float64)
    return round(float(np.mean((p_occ - y_occ) ** 2)), 6)


def evaluate_aftershock_sequence(
    *,
    sequence_key: str,
    snapshot_label: str,
    aoi_code: str,
    mainshock_mag: float,
    mc_threshold: float,
    aftershock_dt_days: np.ndarray[Any, Any],
    aftershock_mags: np.ndarray[Any, Any],
    t_train_start: float = 0.1,
    t_cutoff: float = 30.0,
    t_eval_end: float = 90.0,
    b_assumed: float = 1.0,
) -> dict[str, Any]:
    """Chronologically fit Poisson, Omori-Utsu, and ETAS on [t_train_start, t_cutoff]
    and evaluate strictly out-of-sample on (t_cutoff, t_eval_end].
    """
    if not (0.0 <= t_train_start < t_cutoff < t_eval_end):
        raise ValueError("Require 0 <= t_train_start < t_cutoff < t_eval_end.")

    dt = np.asarray(aftershock_dt_days, dtype=np.float64)
    mg = np.asarray(aftershock_mags, dtype=np.float64)
    valid = np.isfinite(dt) & np.isfinite(mg) & (dt > 0.0) & (mg >= mc_threshold - 1e-9)
    dt = dt[valid]
    mg = mg[valid]
    order = np.argsort(dt)
    dt = dt[order]
    mg = mg[order]

    # Strict chronological split — eval events are NEVER passed to fitters!
    train_mask = (dt >= t_train_start) & (dt <= t_cutoff)
    pre_and_train_mask = dt <= t_cutoff
    eval_mask = (dt > t_cutoff) & (dt <= t_eval_end)

    t_train = dt[train_mask]
    t_eval = dt[eval_mask]
    n_train = int(len(t_train))
    n_eval = int(len(t_eval))

    if n_train < MIN_SAMPLE_EQ_P2_TRAIN:
        return {
            "sequence_key": sequence_key,
            "snapshot_label": snapshot_label,
            "aoi_code": aoi_code,
            "mainshock_mag": mainshock_mag,
            "mc_threshold": mc_threshold,
            "train_window_days": [t_train_start, t_cutoff],
            "eval_window_days": [t_cutoff, t_eval_end],
            "train_count": n_train,
            "eval_count": n_eval,
            "scientific_status": "INSUFFICIENT_SAMPLE",
            "reason": f"train_count={n_train} < {MIN_SAMPLE_EQ_P2_TRAIN}; refusing to force-fit.",
            "selected_model_by_train_aic": None,
            "as_of_eligible": False,
            "official_warning": False,
            "deterministic_earthquake_prediction": False,
        }

    # Include mainshock at t=0 as fixed prehistory for ETAS ONLY (strictly <= t_cutoff)
    t_pre_train = np.concatenate([np.array([0.0], dtype=np.float64), dt[pre_and_train_mask]])
    m_pre_train = np.concatenate([np.array([mainshock_mag], dtype=np.float64), mg[pre_and_train_mask]])

    # 1. Homogeneous Poisson baseline
    train_dur = t_cutoff - t_train_start
    eval_dur = t_eval_end - t_cutoff
    rate_pois = n_train / train_dur
    pred_n_pois = rate_pois * eval_dur
    ll_train_pois = n_train * math.log(max(rate_pois, 1e-30)) - n_train
    ll_eval_pois = n_eval * math.log(max(rate_pois, 1e-30)) - pred_n_pois
    aic_pois = 2.0 * 1.0 - 2.0 * ll_train_pois

    # Daily bins in eval window for Brier score
    n_eval_days = max(int(round(eval_dur)), 1)
    day_edges = np.linspace(t_cutoff, t_eval_end, n_eval_days + 1)
    obs_daily, _ = np.histogram(t_eval, bins=day_edges)
    pois_daily_exp = np.full(n_eval_days, rate_pois * (eval_dur / n_eval_days), dtype=np.float64)
    brier_pois = _daily_occurrence_brier(pois_daily_exp, obs_daily)

    poisson_res: dict[str, Any] = {
        "scientific_status": "VALID",
        "rate_per_day": round(rate_pois, 6),
        "train_log_likelihood": round(ll_train_pois, 6),
        "aic": round(aic_pois, 6),
        "eval_log_likelihood": round(ll_eval_pois, 6),
        "n_test": _poisson_n_test(pred_n_pois, n_eval),
        "daily_brier_score": brier_pois,
    }

    # 2. Modified Omori-Utsu
    omori_fit = fit_modified_omori_utsu(t_train, t_train_start, t_cutoff)
    if omori_fit.get("k") is not None:
        k_o = float(omori_fit["k"])
        c_o = float(omori_fit["c"])
        p_o = float(omori_fit["p"])
        pred_n_omori = k_o * _omori_integral(t_cutoff, t_eval_end, c_o, p_o)
        ll_eval_omori = (
            float(np.sum(np.log(np.maximum(k_o / np.power(t_eval + c_o, p_o), 1e-30))))
            - pred_n_omori
            if n_eval > 0
            else -pred_n_omori
        )
        omori_daily_exp = np.array(
            [
                k_o * _omori_integral(float(day_edges[d]), float(day_edges[d + 1]), c_o, p_o)
                for d in range(n_eval_days)
            ],
            dtype=np.float64,
        )
        igpe_omori = (ll_eval_omori - ll_eval_pois) / max(n_eval, 1)
        omori_fit["eval_log_likelihood"] = round(ll_eval_omori, 6)
        omori_fit["igpe_vs_poisson"] = round(igpe_omori, 6)
        omori_fit["n_test"] = _poisson_n_test(pred_n_omori, n_eval)
        omori_fit["daily_brier_score"] = _daily_occurrence_brier(omori_daily_exp, obs_daily)

    # 3. Temporal ETAS (fitted ONLY on <= t_cutoff)
    etas_fit = fit_temporal_etas(
        t_pre_train, m_pre_train, t_train_start, t_cutoff, m0=mc_threshold, b_assumed=b_assumed
    )
    if etas_fit.get("mu") is not None:
        p_etas = np.array(
            [
                float(etas_fit["mu"]),
                float(etas_fit["k"]),
                float(etas_fit["alpha"]),
                float(etas_fit["c"]),
                float(etas_fit["p"]),
            ],
            dtype=np.float64,
        )
        # Conditional sequential one-step evaluation on (t_cutoff, t_eval_end]
        t_full = np.concatenate([np.array([0.0], dtype=np.float64), dt[dt <= t_eval_end]])
        m_full = np.concatenate([np.array([mainshock_mag], dtype=np.float64), mg[dt <= t_eval_end]])
        ll_eval_etas, comp_eval_etas, _ = _etas_log_likelihood(
            p_etas, t_full, m_full, t_cutoff, t_eval_end, mc_threshold
        )
        igpe_etas = (ll_eval_etas - ll_eval_pois) / max(n_eval, 1)
        etas_fit["eval_protocol"] = "CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD"
        etas_fit["eval_log_likelihood"] = round(ll_eval_etas, 6)
        etas_fit["igpe_vs_poisson"] = round(igpe_etas, 6)
        etas_fit["n_test"] = _poisson_n_test(comp_eval_etas, n_eval)

    # Model selection strictly on TRAINING AIC among scientifically valid (subcritical) models
    # NEVER uses evaluation window metrics for selection!
    candidates: list[tuple[str, float]] = [("homogeneous_poisson", float(poisson_res["aic"]))]
    if omori_fit.get("scientific_status") in {"VALID", "BOUNDARY_SOLUTION"} and omori_fit.get("aic") is not None:
        candidates.append(("omori_utsu", float(omori_fit["aic"])))
    if etas_fit.get("scientific_status") == "VALID_SUBCRITICAL" and etas_fit.get("aic") is not None:
        candidates.append(("temporal_etas", float(etas_fit["aic"])))

    selected_model = min(candidates, key=lambda item: item[1])[0]

    return {
        "sequence_key": sequence_key,
        "snapshot_label": snapshot_label,
        "aoi_code": aoi_code,
        "mainshock_mag": mainshock_mag,
        "mc_threshold": mc_threshold,
        "train_window_days": [t_train_start, t_cutoff],
        "eval_window_days": [t_cutoff, t_eval_end],
        "train_count": n_train,
        "eval_count": n_eval,
        "scientific_status": "EVALUATED",
        "selection_criterion": "MIN_TRAINING_AIC_SUBCRITICAL_ONLY_ZERO_EVAL_LEAKAGE",
        "selected_model_by_train_aic": selected_model,
        "models": {
            "homogeneous_poisson": poisson_res,
            "omori_utsu": omori_fit,
            "temporal_etas": etas_fit,
        },
        "as_of_eligible": False,
        "official_warning": False,
        "forecast_active": False,
        "deterministic_earthquake_prediction": False,
    }


def _verify_eq_model_roundtrip(
    model_path: Path,
    expected_arrays: dict[str, np.ndarray[Any, Any]],
) -> dict[str, Any]:
    """Reload saved allow_pickle=False NPZ and verify numerical parity <= 1e-6."""
    with np.load(str(model_path), allow_pickle=False) as loaded:
        max_diff = 0.0
        for key, orig in expected_arrays.items():
            if key not in loaded.files:
                raise RuntimeError(f"Round-trip missing array key: {key}")
            reloaded = loaded[key]
            if np.issubdtype(orig.dtype, np.number):
                diff = float(np.max(np.abs(np.nan_to_num(orig) - np.nan_to_num(reloaded)))) if orig.size > 0 else 0.0
                max_diff = max(max_diff, diff)
    if max_diff > ROUNDTRIP_TOLERANCE:
        raise RuntimeError(f"EQ model round-trip parity failed: max_abs_diff={max_diff:.3e}")
    return {"passed": True, "max_abs_diff": max_diff, "allow_pickle": False}


def run_eq_p1_p2_real_study(
    *,
    work_dir: Path,
    package_path: Path,
    expected_package_sha256: str | None = None,
    execution_mode: ExecutionMode = ExecutionMode.PRECHECK_ONLY,
    bootstrap_replicates: int = 200,
    random_seed: int = 42,
    is_test_fixture: bool = False,
) -> dict[str, Any]:
    """Execute full EQ-P1 & EQ-P2 real statistical seismology study from compact NPZ package."""
    t0 = time.monotonic()
    runner = HazardTrainingRunner(work_dir)
    precheck = runner.precheck("EQ-P1_P2", execution_mode=execution_mode, random_seed=random_seed)
    if not precheck["can_execute_training"]:
        return {"status": "PRECHECK_ONLY_NO_EXECUTION", "precheck": precheck}

    if not package_path.is_file():
        raise FileNotFoundError(f"EQ-P1/P2 compact package not found: {package_path}")

    actual_sha = compute_sha256(package_path)
    if expected_package_sha256 and actual_sha.lower() != expected_package_sha256.lower():
        raise ValueError(
            f"EQ-P1/P2 package SHA-256 mismatch: {actual_sha} != {expected_package_sha256}"
        )

    set_deterministic_seed(random_seed)
    run_id = str(precheck["run_id"])

    with np.load(str(package_path), allow_pickle=False) as d:
        aegean_res = run_eq_p1_catalog_analysis(
            cohort_name="eq2-aegean-v1",
            aoi_code="eq-aoi-aegean-v1",
            epoch_s=d["aegean_epoch_s"],
            lats=d["aegean_lat"],
            lons=d["aegean_lon"],
            mags=d["aegean_mag"],
            mag_family_codes=d["aegean_mag_family_code"],
            grid_step_deg=1.0,
            bootstrap_replicates=bootstrap_replicates,
            random_seed=random_seed,
        )
        mugla_res = run_eq_p1_catalog_analysis(
            cohort_name="eq4-mugla-offshore-lowmag-v2",
            aoi_code="eq-aoi-mugla-offshore-v1",
            epoch_s=d["mugla_epoch_s"],
            lats=d["mugla_lat"],
            lons=d["mugla_lon"],
            mags=d["mugla_mag"],
            mag_family_codes=d["mugla_mag_family_code"],
            grid_step_deg=0.5,
            bootstrap_replicates=bootstrap_replicates,
            random_seed=random_seed + 1,
        )

        seq_keys = [str(x) for x in d["seq_keys"]]
        seq_snapshots = [str(x) for x in d["seq_snapshots"]]
        seq_aois = [str(x) for x in d["seq_aoi_codes"]]
        seq_ms_mag = d["seq_mainshock_mag"]
        seq_mc = d["seq_mc_threshold"]
        seq_offsets = d["seq_offsets"]
        all_dt = d["seq_aftershock_dt_days"]
        all_mg = d["seq_aftershock_mag"]

        provenance_raw = str(d["provenance_json"][0]) if "provenance_json" in d.files else "{}"

    eq_p2_results: list[dict[str, Any]] = []
    omori_eval_lls: list[float] = []
    poisson_eval_lls: list[float] = []
    param_rows: list[list[float]] = []

    for i, skey in enumerate(seq_keys):
        lo_i = int(seq_offsets[i])
        hi_i = int(seq_offsets[i + 1])
        dt_i = all_dt[lo_i:hi_i]
        mg_i = all_mg[lo_i:hi_i]

        b_ref = float(
            (mugla_res["gutenberg_richter"].get("b_aki_utsu") or 1.0)
            if seq_snapshots[i] == "eq4-mugla-offshore-lowmag-v2"
            else (aegean_res["gutenberg_richter"].get("b_aki_utsu") or 1.0)
        )
        seq_eval = evaluate_aftershock_sequence(
            sequence_key=skey,
            snapshot_label=seq_snapshots[i],
            aoi_code=seq_aois[i],
            mainshock_mag=float(seq_ms_mag[i]),
            mc_threshold=float(seq_mc[i]),
            aftershock_dt_days=dt_i,
            aftershock_mags=mg_i,
            b_assumed=b_ref,
        )
        eq_p2_results.append(seq_eval)

        if seq_eval["scientific_status"] == "EVALUATED":
            p_ll = float(seq_eval["models"]["homogeneous_poisson"]["eval_log_likelihood"])
            om = seq_eval["models"]["omori_utsu"]
            et = seq_eval["models"]["temporal_etas"]
            if om.get("eval_log_likelihood") is not None:
                poisson_eval_lls.append(p_ll)
                omori_eval_lls.append(float(om["eval_log_likelihood"]))
            param_rows.append(
                [
                    float(seq_eval["models"]["homogeneous_poisson"]["rate_per_day"]),
                    float(om.get("k") if om.get("k") is not None else np.nan),
                    float(om.get("c") if om.get("c") is not None else np.nan),
                    float(om.get("p") if om.get("p") is not None else np.nan),
                    float(et.get("mu") if et.get("mu") is not None else np.nan),
                    float(et.get("k") if et.get("k") is not None else np.nan),
                    float(et.get("alpha") if et.get("alpha") is not None else np.nan),
                    float(et.get("c") if et.get("c") is not None else np.nan),
                    float(et.get("p") if et.get("p") is not None else np.nan),
                ]
            )
        else:
            param_rows.append([float("nan")] * 9)

    sum_pois_ll = float(np.sum(poisson_eval_lls)) if poisson_eval_lls else 0.0
    sum_omori_ll = float(np.sum(omori_eval_lls)) if omori_eval_lls else 0.0
    beat = evaluate_baseline_beat(
        metric_name="total_eval_log_likelihood_omori_vs_poisson",
        baseline_value=sum_pois_ll,
        candidate_value=sum_omori_ll,
        higher_is_better=True,
    )

    metrics_summary = {
        "aegean_mc_recommended": float(aegean_res["completeness"]["recommended_mc"] or 0.0),
        "aegean_b_aki_utsu": float(aegean_res["gutenberg_richter"]["b_aki_utsu"] or 0.0),
        "aegean_b_tinti_mulargia": float(aegean_res["gutenberg_richter"]["b_tinti_mulargia"] or 0.0),
        "mugla_v2_mc_recommended": float(mugla_res["completeness"]["recommended_mc"] or 0.0),
        "mugla_v2_b_aki_utsu": float(mugla_res["gutenberg_richter"]["b_aki_utsu"] or 0.0),
        "mugla_v2_b_tinti_mulargia": float(mugla_res["gutenberg_richter"]["b_tinti_mulargia"] or 0.0),
        "evaluated_sequences": float(
            sum(1 for r in eq_p2_results if r["scientific_status"] == "EVALUATED")
        ),
        "insufficient_sample_sequences": float(
            sum(1 for r in eq_p2_results if r["scientific_status"] == "INSUFFICIENT_SAMPLE")
        ),
        "total_eval_ll_poisson": round(sum_pois_ll, 6),
        "total_eval_ll_omori_utsu": round(sum_omori_ll, 6),
    }

    model_arrays: dict[str, np.ndarray[Any, Any]] = {
        "eq_p1_aegean_mc_b_aki_tm": np.array(
            [
                metrics_summary["aegean_mc_recommended"],
                metrics_summary["aegean_b_aki_utsu"],
                metrics_summary["aegean_b_tinti_mulargia"],
            ],
            dtype=np.float64,
        ),
        "eq_p1_mugla_mc_b_aki_tm": np.array(
            [
                metrics_summary["mugla_v2_mc_recommended"],
                metrics_summary["mugla_v2_b_aki_utsu"],
                metrics_summary["mugla_v2_b_tinti_mulargia"],
            ],
            dtype=np.float64,
        ),
        "eq_p2_sequence_keys": np.array(seq_keys, dtype="U64"),
        "eq_p2_model_params_matrix": np.array(param_rows, dtype=np.float64),
    }

    models_root = work_dir / ("test_fixtures" if is_test_fixture else "models") / "earthquake" / run_id
    models_root.mkdir(parents=True, exist_ok=True)
    model_npz_path = models_root / "eq_p1_p2_statistical_models.npz"
    model_sha = SafeArtifactStore.save_npz(model_arrays, model_npz_path)
    roundtrip = _verify_eq_model_roundtrip(model_npz_path, model_arrays)

    study_report = {
        "run_id": run_id,
        "product_id": "EQ-P1_P2",
        "model_category": "STATISTICAL_BASELINE",
        "input_package_sha256": actual_sha,
        "model_artifact_sha256": model_sha,
        "roundtrip_verification": roundtrip,
        "scientific_boundaries": {
            "forecast_active": False,
            "official_warning": False,
            "as_of_eligible": False,
            "calibration_status": "NOT_CALIBRATED",
            "deterministic_earthquake_prediction": False,
        },
        "provenance": json.loads(provenance_raw),
        "eq_p1": {
            "aegean_v1": aegean_res,
            "mugla_v2": mugla_res,
        },
        "eq_p2": {
            "sequences": eq_p2_results,
            "baseline_beat_omori_vs_poisson": {
                "metric": beat.metric_name,
                "poisson_total_eval_ll": round(sum_pois_ll, 6),
                "omori_total_eval_ll": round(sum_omori_ll, 6),
                "passed": beat.passed,
            },
        },
    }
    report_path = models_root / "eq_p1_p2_study_results.json"
    SafeArtifactStore.save_json(study_report, report_path)

    peak_rss = measure_peak_rss_mib()
    usage = ResourceUsageReport(
        wall_time_seconds=round(time.monotonic() - t0, 3),
        peak_rss_mib=peak_rss,
        cpu_count=os.cpu_count() or 1,
        gpu_used=False,
    )
    manifest, _ = runner.register_experiment_result(
        run_id=run_id,
        product_id="EQ-P1_P2",
        algorithm_name="eq_p1_gr_mle_and_eq_p2_omori_etas",
        input_manifest_id=f"eq_p1_p2_compact_catalog_v1:{actual_sha[:12]}",
        random_seed=random_seed,
        model_arrays=model_arrays,
        metrics=metrics_summary,
        baseline_beat=beat,
        resource_usage=usage,
        is_test_fixture=is_test_fixture,
        existing_model_path=model_npz_path,
        existing_model_sha256=model_sha,
    )
    return {
        "status": "COMPLETED_TEST_FIXTURE" if is_test_fixture else "COMPLETED_RESEARCH_RUN",
        "run_id": run_id,
        "precheck": precheck,
        "metrics": metrics_summary,
        "baseline_beat_passed": beat.passed,
        "model_artifact_sha256": model_sha,
        "roundtrip_verification": roundtrip,
        "peak_rss_mib": peak_rss,
        "wall_time_seconds": usage.wall_time_seconds,
        "manifest_path": manifest.artifact_path,
        "study_report_path": str(report_path),
        "study_report": study_report,
    }
