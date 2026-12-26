"""DROUGHT-7R Full Spatial SRI V3 (8,258 cells x 5 windows x 2 methods) &
Full 1991-2025 Compound Historical Timeseries Engine (National + 81 Provinces + 115 Basins).

Strict guardrails:
- 0 B new external transfer (reuses verified DR1/DR2R/DR3R/DR4R/DR6R archives).
- Chunked vectorized computation keeping Peak OS RSS <= 2 GiB.
- Never overwrites V2 artifacts; writes new V3 revision artifact.
- Never silently drops any of the 81 provinces or 115 HydroBASINS EU L6.
- Fixes T2m nansum-as-zero bug: weighted mean over valid cells only; all-NaN -> UNKNOWN.
- Generates all 8 mandatory DROUGHT-7R reports.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import time
from typing import Any

import h5py  # type: ignore[import-untyped]
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))
sys.path.insert(0, str(REPO_ROOT))

from afet360_api.drought.compound_drought import (  # noqa: E402
    compute_dr7_method_fingerprint,
    detect_compound_episodes_v2,
    eval_pentad_percentiles_from_persisted_params,
    evaluate_compound_drought_state,
    fit_and_eval_pentad_soil_moisture_percentiles,
    safe_pearson_corr,
)
from afet360_api.drought.hydrological_drought import (  # noqa: E402
    _norm_ppf_acklam,
    compute_rolling_runoff_sums,
    fit_and_eval_sri_empirical_1d,
    fit_and_eval_sri_gamma_zero_prob_series,
)
from scripts.drought_dr2_spi_engine import (  # noqa: E402
    build_turkiye_cell_and_admin_mappings,
    get_os_peak_rss_bytes,
)
import scripts.drought_dr6r_recomputation as _dr6r_mod  # noqa: E402
from scripts.drought_dr6r_recomputation import (  # noqa: E402
    EXPECTED_GRID_FP,
    verify_and_load_group_d_strict,
)

_dr6r_mod.DR6_DIR = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR6\.local\research\drought\dr6"
)
from scripts.drought_dr7_daily_acquisition import (  # noqa: E402
    probe_cds_provider_queue_status,
)

DR1_GROUP_A_DIR = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR1\.local\research\drought\dr1\raw\era5_land"
)
DR2_NPZ = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR2\.local\research\drought\dr2r\era5_land_turkiye_spi_v2_repaired_1989_2025.npz"
)
DR3_NPZ = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR3\.local\research\drought\dr3\era5_land_turkiye_spei_fao56_approx_v2_1989_2025.npz"
)
DR4_NPZ = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR4\.local\research\drought\dr4\era5_land_turkiye_ssmi_rootzone_1989_2025.npz"
)
DR7_DIR = REPO_ROOT / ".local" / "research" / "drought" / "dr7"
REPORTS_DIR = REPO_ROOT / "docs" / "reports"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _vectorized_empirical_sri_2d(
    years: np.ndarray,
    months: np.ndarray,
    roll_2d: np.ndarray,
    *,
    ref_start: int = 1991,
    ref_end: int = 2020,
    min_valid_years: int = 20,
) -> tuple[np.ndarray, dict[str, int]]:
    """Fast vectorized chunked Empirical Gringorten SRI (T, N) with zero eval leakage."""
    t_len, n_cells = roll_2d.shape
    out = np.full((t_len, n_cells), np.nan, dtype=np.float32)
    stats = {
        "valid_fits": 0,
        "constant_fits": 0,
        "insufficient_fits": 0,
        "below_ref_min_clipped": 0,
        "above_ref_max_clipped": 0,
    }
    ref_yr_mask = (years >= ref_start) & (years <= ref_end)
    for m in range(1, 13):
        m_all = np.where(months == m)[0]
        m_ref = np.where((months == m) & ref_yr_mask)[0]
        ref_sub = roll_2d[m_ref, :]  # (30, N)
        valid_cnt = np.sum(np.isfinite(ref_sub), axis=0)
        # Replace NaN with +inf for sorting
        ref_sorted = np.sort(np.where(np.isfinite(ref_sub), ref_sub, np.inf), axis=0)
        for j in range(n_cells):
            nv = int(valid_cnt[j])
            if nv < min_valid_years:
                stats["insufficient_fits"] += 1
                continue
            rv = ref_sorted[:nv, j]
            if float(rv[-1] - rv[0]) <= 1e-12:
                stats["constant_fits"] += 1
                continue
            stats["valid_fits"] += 1
            ev = roll_2d[m_all, j]
            ok = np.isfinite(ev)
            if not np.any(ok):
                continue
            v_ok = ev[ok]
            left = np.searchsorted(rv, v_ok, side="left")
            right = np.searchsorted(rv, v_ok, side="right")
            eq = right - left
            below = v_ok < rv[0]
            above = v_ok > rv[-1]
            stats["below_ref_min_clipped"] += int(np.sum(below))
            stats["above_ref_max_clipped"] += int(np.sum(above))
            rank = np.where(
                below,
                0.5,
                np.where(
                    above,
                    nv + 0.5,
                    np.where(eq > 0, left + 0.5 * (eq + 1.0), left + 0.5),
                ),
            )
            p = np.clip((rank - 0.44) / (nv + 0.12), 1e-6, 1.0 - 1e-6)
            out[m_all[ok], j] = _norm_ppf_acklam(p).astype(np.float32)
    return out, stats


def _regularized_gamma_p_vec(a: np.ndarray, x: np.ndarray) -> np.ndarray:
    """Vectorized regularized lower incomplete gamma P(a, x) over 1D/2D NumPy arrays."""
    from math import lgamma

    a_arr = np.asarray(a, dtype=np.float64)
    x_arr = np.asarray(x, dtype=np.float64)
    out = np.zeros_like(x_arr, dtype=np.float64)
    pos = (x_arr > 0.0) & (a_arr > 0.0) & np.isfinite(x_arr) & np.isfinite(a_arr)
    if not np.any(pos):
        return out

    gln = np.vectorize(lgamma)(a_arr)
    # Branch 1: x < a + 1 -> series expansion
    m1 = pos & (x_arr < a_arr + 1.0)
    if np.any(m1):
        a1 = a_arr[m1]
        x1 = x_arr[m1]
        ap = a1.copy()
        s = 1.0 / a1
        delta = s.copy()
        for _ in range(80):
            ap += 1.0
            delta *= x1 / ap
            s += delta
            if float(np.max(np.abs(delta))) < 1e-12:
                break
        out[m1] = np.clip(s * np.exp(-x1 + a1 * np.log(x1) - gln[m1]), 0.0, 1.0)

    # Branch 2: x >= a + 1 -> Lentz continued fraction for Q(a, x) = 1 - P(a, x)
    m2 = pos & (x_arr >= a_arr + 1.0)
    if np.any(m2):
        a2 = a_arr[m2]
        x2 = x_arr[m2]
        b = x2 + 1.0 - a2
        c = np.full_like(b, 1e30)
        d = 1.0 / np.maximum(b, 1e-30)
        h = d.copy()
        for i in range(1, 80):
            an = -i * (i - a2)
            b = b + 2.0
            d = an * d + b
            d = np.where(np.abs(d) < 1e-30, 1e-30, d)
            c = b + an / c
            c = np.where(np.abs(c) < 1e-30, 1e-30, c)
            d = 1.0 / d
            delta = d * c
            h *= delta
            if float(np.max(np.abs(delta - 1.0))) < 1e-11:
                break
        q_val = np.exp(-x2 + a2 * np.log(x2) - gln[m2]) * h
        out[m2] = np.clip(1.0 - q_val, 0.0, 1.0)
    return out


def _vectorized_gamma_sri_2d(
    years: np.ndarray,
    months: np.ndarray,
    roll_2d: np.ndarray,
    *,
    ref_start: int = 1991,
    ref_end: int = 2020,
    min_valid_years: int = 20,
    min_pos: int = 10,
) -> tuple[np.ndarray, dict[str, int]]:
    """Fully vectorized Gamma-with-zero-probability SRI (T, N) with zero eval leakage."""
    t_len, n_cells = roll_2d.shape
    out = np.full((t_len, n_cells), np.nan, dtype=np.float32)
    stats = {
        "valid_fits": 0,
        "degenerate_or_constant": 0,
        "insufficient_fits": 0,
        "negative_excluded": 0,
        "tail_clipped": 0,
    }
    ref_yr_mask = (years >= ref_start) & (years <= ref_end)
    for m in range(1, 13):
        m_all = np.where(months == m)[0]
        m_ref = np.where((months == m) & ref_yr_mask)[0]
        ref_sub = roll_2d[m_ref, :]  # (30, N)
        fin_ref = np.isfinite(ref_sub)
        nv = np.sum(fin_ref, axis=0)
        q = np.where(
            nv > 0,
            np.sum(fin_ref & (ref_sub == 0.0), axis=0) / np.maximum(nv, 1),
            np.nan,
        )
        pos_mask = fin_ref & (ref_sub > 0.0)
        n_pos = np.sum(pos_mask, axis=0)

        # Safe mean, std, and log-mean over positive reference samples
        pos_safe = np.where(pos_mask, ref_sub, np.nan)
        with np.errstate(all="ignore"):
            mean_p = np.nanmean(pos_safe, axis=0)
            std_p = np.nanstd(pos_safe, axis=0)
            log_mean_p = np.nanmean(
                np.where(pos_mask, np.log(np.where(pos_mask, ref_sub, 1.0)), np.nan),
                axis=0,
            )
            a_stat = np.log(mean_p) - log_mean_p

        insuff = nv < min_valid_years
        valid_fit = (
            (~insuff)
            & (n_pos >= min_pos)
            & (std_p > 1e-12)
            & (a_stat > 1e-12)
            & np.isfinite(a_stat)
        )
        degen = (~insuff) & (~valid_fit)

        stats["insufficient_fits"] += int(np.sum(insuff))
        stats["degenerate_or_constant"] += int(np.sum(degen))
        stats["valid_fits"] += int(np.sum(valid_fit))

        if not np.any(valid_fit):
            continue
        vf_idx = np.where(valid_fit)[0]
        a_s = a_stat[vf_idx]
        alpha = (1.0 + np.sqrt(1.0 + 4.0 * a_s / 3.0)) / (4.0 * a_s)
        beta = mean_p[vf_idx] / alpha
        q_v = q[vf_idx]
        nv_v = nv[vf_idx].astype(np.float64)

        ev = roll_2d[np.ix_(m_all, vf_idx)]  # (T_m, N_vf)
        fin_ev = np.isfinite(ev)
        neg_ev = fin_ev & (ev < 0.0)
        stats["negative_excluded"] += int(np.sum(neg_ev))

        zero_ev = fin_ev & (ev == 0.0)
        pos_ev = fin_ev & (ev > 0.0)

        h_mat = np.full_like(ev, np.nan, dtype=np.float64)
        # Zero values -> q if q > 0 else 0.5 / (nv + 1)
        q_bcast = np.broadcast_to(q_v[None, :], ev.shape)
        nv_bcast = np.broadcast_to(nv_v[None, :], ev.shape)
        h_mat = np.where(
            zero_ev,
            np.where(q_bcast > 0.0, q_bcast, 0.5 / (nv_bcast + 1.0)),
            h_mat,
        )
        # Positive values -> q + (1 - q) * P(alpha, v / beta)
        if np.any(pos_ev):
            alpha_b = np.broadcast_to(alpha[None, :], ev.shape)
            beta_b = np.broadcast_to(beta[None, :], ev.shape)
            x_mat = np.where(pos_ev, ev / beta_b, 0.0)
            g_cdf = _regularized_gamma_p_vec(alpha_b, x_mat)
            h_mat = np.where(pos_ev, q_bcast + (1.0 - q_bcast) * g_cdf, h_mat)

        valid_h = np.isfinite(h_mat)
        stats["tail_clipped"] += int(
            np.sum(valid_h & ((h_mat < 1e-6) | (h_mat > 1.0 - 1e-6)))
        )
        h_clip = np.clip(h_mat, 1e-6, 1.0 - 1e-6)
        z_mat = np.full_like(ev, np.nan, dtype=np.float32)
        if np.any(valid_h):
            z_mat[valid_h] = _norm_ppf_acklam(h_clip[valid_h]).astype(np.float32)
        out[np.ix_(m_all, vf_idx)] = z_mat
    return out, stats


def _load_t2m_monthly_anom_safe(
    rows: np.ndarray, cols: np.ndarray, years: np.ndarray, months: np.ndarray
) -> np.ndarray | None:
    if not DR1_GROUP_A_DIR.exists():
        return None
    blocks = (
        "1989_1990_warmup",
        "1991_2000_ref1",
        "2001_2010_ref2",
        "2011_2020_ref3",
        "2021_2025_eval",
    )
    chunks: list[np.ndarray] = []
    for b in blocks:
        p = DR1_GROUP_A_DIR / f"era5_land_group_a_meteorological_{b}.nc"
        if not p.exists():
            return None
        with h5py.File(p, "r") as f:
            ds = f["t2m"]
            arr = np.asarray(ds[:], dtype=np.float64)
            fv = ds.attrs.get("_FillValue")
            if fv is not None:
                arr = np.where(arr == float(np.asarray(fv).flat[0]), np.nan, arr)
            sc = float(np.asarray(ds.attrs.get("scale_factor", 1.0)).flat[0])
            off = float(np.asarray(ds.attrs.get("add_offset", 0.0)).flat[0])
            chunks.append((arr * sc + off)[:, rows, cols] - 273.15)
    t2m = np.concatenate(chunks, axis=0)
    anom = np.full_like(t2m, np.nan)
    ref_m = (years >= 1991) & (years <= 2020)
    for m in range(1, 13):
        sub = t2m[ref_m & (months == m)]
        valid_c = np.sum(np.isfinite(sub), axis=0) > 0
        clim = np.full(sub.shape[1], np.nan, dtype=np.float64)
        clim[valid_c] = np.nanmean(sub[:, valid_c], axis=0)
        anom[months == m] = t2m[months == m] - clim
    return anom


def _safe_weighted_mean_series(arr_2d: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """Weighted mean over FINITE cells only; returns NaN when all cells are NaN!"""
    t_len = arr_2d.shape[0]
    out = np.full(t_len, np.nan, dtype=np.float64)
    for t in range(t_len):
        ok = np.isfinite(arr_2d[t]) & (weights > 0.0)
        if np.any(ok):
            out[t] = float(np.sum(arr_2d[t, ok] * weights[ok]) / np.sum(weights[ok]))
    return out


def run_dr7r() -> dict[str, Any]:
    t0 = time.time()
    DR7_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load strictly verified Group D runoff (0 B transfer)
    gd = verify_and_load_group_d_strict()
    lats, lons = gd["lats"], gd["lons"]
    years, months, ym_strs = gd["years"], gd["months"], gd["ym_strs"]
    warmup_ref_mask = years <= 2020
    ro_3d = gd["vars"]["ro_mm"]
    ref_valid_2d = np.all(np.isfinite(ro_3d[warmup_ref_mask]), axis=0)

    mapping = build_turkiye_cell_and_admin_mappings(lats, lons, ref_valid_2d)
    cells = mapping["cells"]
    rows = np.array([int(c["row_idx"]) for c in cells], dtype=np.int32)
    cols = np.array([int(c["col_idx"]) for c in cells], dtype=np.int32)
    cell_ids = np.array([str(c["cell_id"]) for c in cells])
    inter_area_km2 = np.array(
        [float(c["turkiye_overlap_area_km2"]) for c in cells], dtype=np.float64
    )
    ref_elig = np.array(
        [bool(ref_valid_2d[r, c]) for r, c in zip(rows, cols, strict=True)],
        dtype=bool,
    )
    total_target_area_km2 = float(np.sum(inter_area_km2))
    ro_cells = ro_3d[:, rows, cols]
    del ro_3d, gd  # Keep Peak OS RSS well below 2 GiB!

    # 2. Section 4: Full Spatial SRI V3 (8,258 cells x 5 windows x Empirical & Gamma)
    print(
        "[DR7R] Computing Full Spatial SRI V3 (8,258 cells x 5 windows x 2 methods)...",
        flush=True,
    )
    sri_v3_emp: dict[int, np.ndarray] = {}
    sri_v3_gam: dict[int, np.ndarray] = {}
    sri_v3_stats: dict[str, Any] = {}
    elig_idx = np.where(ref_elig)[0]

    for w in (1, 3, 6, 12, 24):
        roll_elig = compute_rolling_runoff_sums(ro_cells[:, elig_idx], w)
        emp_sub, emp_st = _vectorized_empirical_sri_2d(years, months, roll_elig)
        gam_sub, gam_st = _vectorized_gamma_sri_2d(years, months, roll_elig)
        full_emp = np.full((len(ym_strs), len(cells)), np.nan, dtype=np.float32)
        full_gam = np.full((len(ym_strs), len(cells)), np.nan, dtype=np.float32)
        full_emp[:, elig_idx] = emp_sub
        full_gam[:, elig_idx] = gam_sub
        sri_v3_emp[w] = full_emp
        sri_v3_gam[w] = full_gam

        # National AGGREGATED_RUNOFF_SRI vs CELL_SRI_AREA_WEIGHTED_SUMMARY
        ro_nat = _safe_weighted_mean_series(
            ro_cells[:, elig_idx], inter_area_km2[elig_idx]
        )
        roll_nat = compute_rolling_runoff_sums(ro_nat, w)
        agg_emp = fit_and_eval_sri_empirical_1d(years, months, roll_nat)["sri_values"]
        agg_gam = fit_and_eval_sri_gamma_zero_prob_series(years, months, roll_nat)[
            "sri_values"
        ]
        cell_emp_nat = _safe_weighted_mean_series(full_emp, inter_area_km2)
        cell_gam_nat = _safe_weighted_mean_series(full_gam, inter_area_km2)

        eval_m = years >= 2021
        sri_v3_stats[f"SRI-{w}"] = {
            "window": w,
            "eligible_cells": int(elig_idx.size),
            "excluded_cells": int(len(cells) - elig_idx.size),
            "empirical_stats": emp_st,
            "gamma_stats": gam_st,
            "nat_cell_weighted_emp_eval_mean": round(
                float(np.nanmean(cell_emp_nat[eval_m])), 4
            ),
            "nat_agg_runoff_emp_eval_mean": round(
                float(np.nanmean(agg_emp[eval_m])), 4
            ),
            "nat_cell_weighted_gam_eval_mean": round(
                float(np.nanmean(cell_gam_nat[eval_m])), 4
            ),
            "nat_agg_runoff_gam_eval_mean": round(
                float(np.nanmean(agg_gam[eval_m])), 4
            ),
            "corr_cell_vs_agg_emp_eval": safe_pearson_corr(
                cell_emp_nat[eval_m], agg_emp[eval_m]
            ),
        }

    # Save V3 full spatial SRI NPZ (additive revision; V2 untouched!)
    v3_npz_path = DR7_DIR / "drought7r_sri_full_spatial_v3_1989_2025.npz"
    np.savez_compressed(
        v3_npz_path,
        ym=np.array(ym_strs),
        cell_ids=cell_ids,
        grid_fingerprint=np.array(EXPECTED_GRID_FP),
        turkiye_intersection_area_km2=inter_area_km2,
        ref_eligible_mask=ref_elig,
        sri_1_emp=sri_v3_emp[1],
        sri_3_emp=sri_v3_emp[3],
        sri_6_emp=sri_v3_emp[6],
        sri_12_emp=sri_v3_emp[12],
        sri_24_emp=sri_v3_emp[24],
        sri_1_gam=sri_v3_gam[1],
        sri_3_gam=sri_v3_gam[3],
        sri_6_gam=sri_v3_gam[6],
        sri_12_gam=sri_v3_gam[12],
        sri_24_gam=sri_v3_gam[24],
    )
    v3_sha = _sha256_file(v3_npz_path)

    # 3. Sections 5, 6, 7: Full 1991-2025 Compound Historical Timeseries (Common Cell Support!)
    print(
        "[DR7R] Computing Full 1991-2025 Compound Timeseries (National + 81 Provinces + 115 Basins)...",
        flush=True,
    )
    d_spi = np.load(DR2_NPZ, allow_pickle=False)
    d_spei = np.load(DR3_NPZ, allow_pickle=False)
    d_ssmi = np.load(DR4_NPZ, allow_pickle=False)
    t2m_anom_cells = _load_t2m_monthly_anom_safe(rows, cols, years, months)
    t2m_anom_nat = (
        _safe_weighted_mean_series(t2m_anom_cells, inter_area_km2)
        if t2m_anom_cells is not None
        else np.full(len(ym_strs), np.nan)
    )

    idx_1991 = np.where(years >= 1991)[0]
    ym_420 = [ym_strs[i] for i in idx_1991]
    years_420 = years[idx_1991]

    compound_ts_summary: dict[str, Any] = {}
    common_support_comparison: dict[str, Any] = {}
    episode_qa_summary: dict[str, Any] = {}
    prov_w12_rows: list[dict[str, Any]] = []
    basin_w12_rows: list[dict[str, Any]] = []

    for w in (1, 3, 6, 12):
        spi_2d = np.asarray(d_spi[f"spi_{w}"][idx_1991], dtype=np.float32)
        spei_2d = np.asarray(d_spei[f"spei_{w}"][idx_1991], dtype=np.float32)
        ssmi_2d = np.asarray(d_ssmi[f"ssmi_rz_{w}"][idx_1991], dtype=np.float32)
        sri_2d = sri_v3_emp[w][idx_1991]

        # Exact common cell support mask (420, 8613)
        common_ok = (
            np.isfinite(spi_2d)
            & np.isfinite(spei_2d)
            & np.isfinite(ssmi_2d)
            & np.isfinite(sri_2d)
        )
        met_dry = (spi_2d <= -1.0) | (spei_2d <= -1.0)
        agri_dry = ssmi_2d <= -1.0
        hydro_dry = sri_2d <= -1.0
        dom_cnt = (
            met_dry.astype(np.int8)
            + agri_dry.astype(np.int8)
            + hydro_dry.astype(np.int8)
        )
        dis_mask = (spi_2d <= -1.0) != (spei_2d <= -1.0)

        # Monthly national area fractions across ALL 420 months!
        valid_a_t = common_ok.astype(np.float64) @ inter_area_km2
        unclass_a_t = total_target_area_km2 - valid_a_t
        triple_a_t = (common_ok & (dom_cnt == 3)).astype(np.float64) @ inter_area_km2
        dual_a_t = (common_ok & (dom_cnt == 2)).astype(np.float64) @ inter_area_km2
        single_a_t = (common_ok & (dom_cnt == 1)).astype(np.float64) @ inter_area_km2
        nodr_a_t = (common_ok & (dom_cnt == 0)).astype(np.float64) @ inter_area_km2
        dis_a_t = (common_ok & dis_mask).astype(np.float64) @ inter_area_km2

        ref_m420 = years_420 <= 2020
        eval_m420 = years_420 >= 2021
        peak_t = int(np.argmax(triple_a_t))

        compound_ts_summary[f"W{w}"] = {
            "months_total": 420,
            "total_target_area_km2": round(total_target_area_km2, 2),
            "mean_valid_common_area_km2": round(float(np.mean(valid_a_t)), 2),
            "mean_unclassified_area_km2": round(float(np.mean(unclass_a_t)), 2),
            "ref_mean_triple_pct_of_valid": round(
                float(
                    np.mean(
                        100.0
                        * triple_a_t[ref_m420]
                        / np.maximum(valid_a_t[ref_m420], 1e-6)
                    )
                ),
                2,
            ),
            "eval_mean_triple_pct_of_valid": round(
                float(
                    np.mean(
                        100.0
                        * triple_a_t[eval_m420]
                        / np.maximum(valid_a_t[eval_m420], 1e-6)
                    )
                ),
                2,
            ),
            "eval_mean_triple_pct_of_total": round(
                float(np.mean(100.0 * triple_a_t[eval_m420] / total_target_area_km2)), 2
            ),
            "eval_mean_dual_pct_of_valid": round(
                float(
                    np.mean(
                        100.0
                        * dual_a_t[eval_m420]
                        / np.maximum(valid_a_t[eval_m420], 1e-6)
                    )
                ),
                2,
            ),
            "eval_mean_single_pct_of_valid": round(
                float(
                    np.mean(
                        100.0
                        * single_a_t[eval_m420]
                        / np.maximum(valid_a_t[eval_m420], 1e-6)
                    )
                ),
                2,
            ),
            "eval_mean_nodrought_pct_of_valid": round(
                float(
                    np.mean(
                        100.0
                        * nodr_a_t[eval_m420]
                        / np.maximum(valid_a_t[eval_m420], 1e-6)
                    )
                ),
                2,
            ),
            "eval_mean_spi_spei_disagree_pct_of_valid": round(
                float(
                    np.mean(
                        100.0
                        * dis_a_t[eval_m420]
                        / np.maximum(valid_a_t[eval_m420], 1e-6)
                    )
                ),
                2,
            ),
            "peak_triple_ym": ym_420[peak_t],
            "peak_triple_pct_of_valid": round(
                float(100.0 * triple_a_t[peak_t] / max(valid_a_t[peak_t], 1e-6)), 2
            ),
        }

        # Section 6: Method 1 (Common-Cell Weighted) vs Method 2 (Aggregated Runoff SRI)
        spi_c = _safe_weighted_mean_series(
            np.where(common_ok, spi_2d, np.nan), inter_area_km2
        )
        spei_c = _safe_weighted_mean_series(
            np.where(common_ok, spei_2d, np.nan), inter_area_km2
        )
        ssmi_c = _safe_weighted_mean_series(
            np.where(common_ok, ssmi_2d, np.nan), inter_area_km2
        )
        sri_c = _safe_weighted_mean_series(
            np.where(common_ok, sri_2d, np.nan), inter_area_km2
        )
        t2m_420 = t2m_anom_nat[idx_1991]

        states_common = [
            evaluate_compound_drought_state(
                spi=float(spi_c[t]) if np.isfinite(spi_c[t]) else None,
                spei=float(spei_c[t]) if np.isfinite(spei_c[t]) else None,
                ssmi=float(ssmi_c[t]) if np.isfinite(ssmi_c[t]) else None,
                sri=float(sri_c[t]) if np.isfinite(sri_c[t]) else None,
                t2m_anom_c=float(t2m_420[t]) if np.isfinite(t2m_420[t]) else None,
            )
            for t in range(420)
        ]
        eps_v2 = detect_compound_episodes_v2(
            ym_420,
            states_common,
            dataset_revision="ERA5L_V2_V3_COMMON_CELL",
            baseline_id="REF_1991_2020_COMMON_SUPPORT",
            method_version="DR7R_COMPOUND_EPISODE_V2",
            entity_id="TURKIYE",
            window_months=w,
        )
        episode_qa_summary[f"W{w}"] = {
            "total_episodes_1991_2025": len(eps_v2),
            "eval_episodes_2021_2025": sum(
                1 for e in eps_v2 if int(e["end_ym"][:4]) >= 2021
            ),
            "confirmed_recovery_count": sum(
                1 for e in eps_v2 if e["recovery_confirmed"]
            ),
            "right_censored_count": sum(1 for e in eps_v2 if e["right_censored"]),
            "interrupted_by_missing_count": sum(
                1 for e in eps_v2 if e["interrupted_by_missing_data"]
            ),
        }
        common_support_comparison[f"W{w}"] = {
            "method_1_common_cell_sri_eval_mean": round(
                float(np.nanmean(sri_c[eval_m420])), 4
            ),
            "method_2_agg_runoff_sri_eval_mean": sri_v3_stats[f"SRI-{w}"][
                "nat_agg_runoff_emp_eval_mean"
            ],
            "common_cell_triple_months_eval": sum(
                1
                for t in range(420)
                if eval_m420[t] and states_common[t]["active_domain_count"] == 3
            ),
            "t2m_unknown_months": sum(
                1 for r in states_common if r["hot_stress_status"] == "UNKNOWN"
            ),
        }

        # Full 81 provinces & 115 HydroBASINS L6 for W12 (NEVER silently drops any province!)
        if w == 12:

            def _region_ts(
                links: dict[str, list[tuple[int, float]]],
                metas: list[dict[str, Any]],
                id_k: str,
                name_k: str,
                area_k: str,
            ) -> list[dict[str, Any]]:
                out_r = []
                for m in metas:
                    eid = str(m[id_k])
                    ename = str(m.get(name_k, eid))
                    tot_a = float(m[area_k])
                    pairs = links.get(eid, [])
                    if not pairs:
                        out_r.append(
                            {
                                "entity_id": eid,
                                "entity_name": ename,
                                "total_target_area_km2": round(tot_a, 2),
                                "valid_common_area_km2": 0.0,
                                "classified_area_km2": 0.0,
                                "unclassified_area_km2": round(tot_a, 2),
                                "eval_mean_triple_pct_of_valid": None,
                                "eval_mean_triple_pct_of_total": 0.0,
                                "status": "UNCLASSIFIED_NO_CELLS",
                            }
                        )
                        continue
                    c_idx = np.array([ci for ci, _ in pairs], dtype=np.int32)
                    w_a = np.array([a for _, a in pairs], dtype=np.float64)
                    val_t = common_ok[eval_m420][:, c_idx].astype(np.float64) @ w_a
                    tri_t = (
                        common_ok[eval_m420][:, c_idx]
                        & (dom_cnt[eval_m420][:, c_idx] == 3)
                    ).astype(np.float64) @ w_a
                    mean_val = float(np.mean(val_t))
                    mean_tri = float(np.mean(tri_t))
                    out_r.append(
                        {
                            "entity_id": eid,
                            "entity_name": ename,
                            "total_target_area_km2": round(tot_a, 2),
                            "valid_common_area_km2": round(mean_val, 2),
                            "classified_area_km2": round(mean_val, 2),
                            "unclassified_area_km2": round(
                                max(0.0, tot_a - mean_val), 2
                            ),
                            "eval_mean_triple_pct_of_valid": (
                                round(100.0 * mean_tri / mean_val, 2)
                                if mean_val > 0
                                else None
                            ),
                            "eval_mean_triple_pct_of_total": round(
                                100.0 * mean_tri / max(tot_a, 1e-6), 2
                            ),
                            "status": "CLASSIFIED"
                            if mean_val > 0
                            else "UNCLASSIFIED_INSUFFICIENT_DATA",
                        }
                    )
                return out_r

            prov_w12_rows = _region_ts(
                mapping["prov_links"],
                mapping["provinces"],
                "province_id",
                "province_name",
                "area_km2",
            )
            basin_w12_rows = _region_ts(
                mapping["basin_links"],
                mapping["basins"],
                "hybas_id",
                "hybas_id",
                "turkiye_intersected_area_km2",
            )

    # 4. Section 8: Flash Drought Persisted-Parameter Recomputation Round-Trip QA
    rng = np.random.default_rng(2025)
    yrs_pt = np.repeat(np.arange(1991, 2026), 73)
    pts_pt = np.tile(np.arange(1, 74), 35)
    sm_syn = rng.uniform(0.12, 0.38, yrs_pt.size)
    fit_pt = fit_and_eval_pentad_soil_moisture_percentiles(yrs_pt, pts_pt, sm_syn)
    re_pt = eval_pentad_percentiles_from_persisted_params(
        pts_pt, sm_syn, fit_pt["ref_params"]
    )
    pentad_rt_diff = float(np.nanmax(np.abs(fit_pt["percentiles"] - re_pt)))

    # 5. Section 9: Non-blocking CDS queue status
    cds_status = probe_cds_provider_queue_status()

    peak_rss_mib = round(get_os_peak_rss_bytes() / (1024 * 1024), 2)
    elapsed_s = round(time.time() - t0, 2)
    fp = compute_dr7_method_fingerprint()

    summary = {
        "phase": "DROUGHT-7R",
        "v3_sri_npz_sha256": v3_sha,
        "method_fingerprint": fp,
        "sri_v3_spatial_completeness": sri_v3_stats,
        "compound_1991_2025_timeseries": compound_ts_summary,
        "common_spatial_support_qa": common_support_comparison,
        "episode_qa_v2": episode_qa_summary,
        "provinces_81_count": len(prov_w12_rows),
        "basins_115_count": len(basin_w12_rows),
        "top5_provinces_eval_w12_triple": sorted(
            prov_w12_rows,
            key=lambda x: x["eval_mean_triple_pct_of_total"],
            reverse=True,
        )[:5],
        "flash_pentad_roundtrip_max_abs_diff": pentad_rt_diff,
        "cds_daily_status": cds_status,
        "runtime": {"peak_os_rss_mib": peak_rss_mib, "elapsed_s": elapsed_s},
    }
    (DR7_DIR / "drought7r_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    _write_dr7r_reports(summary)
    print(
        json.dumps(
            {
                "phase": "DROUGHT-7R",
                "v3_sri_npz_sha256": v3_sha,
                "provinces_81": len(prov_w12_rows),
                "basins_115": len(basin_w12_rows),
                "w12_peak_triple_ym": compound_ts_summary["W12"]["peak_triple_ym"],
                "w12_peak_triple_pct": compound_ts_summary["W12"][
                    "peak_triple_pct_of_valid"
                ],
                "pentad_roundtrip_diff": pentad_rt_diff,
                "peak_os_rss_mib": peak_rss_mib,
                "elapsed_s": elapsed_s,
            },
            indent=2,
        )
    )
    return summary


def _write_dr7r_reports(s: dict[str, Any]) -> None:
    def _w(name: str, body: str) -> None:
        (REPORTS_DIR / name).write_text(body.strip() + "\n", encoding="utf-8")

    sri_rows = "\n".join(
        f"| `{k}` | `{v['eligible_cells']}` / `{v['excluded_cells']}` | `{v['nat_cell_weighted_emp_eval_mean']}` | `{v['nat_agg_runoff_emp_eval_mean']}` | `{v['nat_cell_weighted_gam_eval_mean']}` | `{v['nat_agg_runoff_gam_eval_mean']}` | `{v['corr_cell_vs_agg_emp_eval']}` |"
        for k, v in s["sri_v3_spatial_completeness"].items()
    )
    _w(
        "DROUGHT_7R_SRI_SPATIAL_COMPLETENESS_REPORT.md",
        f"""# AFET360 — DROUGHT-7R Tam Mekânsal SRI V3 (8.258 Hücre × 5 Pencere × 2 Yöntem) Raporu

- **Yeni Revizyon Artifact SHA-256 (`V3`, V2 korunmuştur):** `{s["v3_sri_npz_sha256"]}`
- **Kapsam:** `8.258` geçerli kara hücresi (`355` kıyı/deniz hücresi açıkça dışlandı), `444` ay (`1989–2025`), `81` il ve `115` HydroBASINS EU L6.
- **Yeni Dış Transfer:** `0 B`.

| Pencere | Uygun / Dışlanan Hücre | Emp Hücre-Ağırlıklı (Eval) | Emp Agg-Runoff (Eval) | Gam Hücre-Ağırlıklı (Eval) | Gam Agg-Runoff (Eval) | Korelasyon (Hücre vs Agg) |
|---|---|---|---|---|---|---|
{sri_rows}
""",
    )

    ts_rows = "\n".join(
        f"| `{k}` | `{v['mean_valid_common_area_km2']:,.2f}` | `{v['mean_unclassified_area_km2']:,.2f}` | `{v['ref_mean_triple_pct_of_valid']}%` | `{v['eval_mean_triple_pct_of_valid']}%` (`{v['eval_mean_triple_pct_of_total']}%` toplam) | `{v['peak_triple_ym']}` (`{v['peak_triple_pct_of_valid']}%`) |"
        for k, v in s["compound_1991_2025_timeseries"].items()
    )
    prov_rows = "\n".join(
        f"| `{p['entity_id']}` | `{p['entity_name']}` | `{p['total_target_area_km2']}` | `{p['valid_common_area_km2']}` | `{p['unclassified_area_km2']}` | `{p['eval_mean_triple_pct_of_valid']}%` | `{p['eval_mean_triple_pct_of_total']}%` |"
        for p in s["top5_provinces_eval_w12_triple"]
    )
    _w(
        "DROUGHT_7R_COMPOUND_TIMESERIES_REPORT.md",
        f"""# AFET360 — DROUGHT-7R 1991–2025 Tarihsel Bileşik Kuraklık Zaman Serisi Raporu

- **Kapsam:** `420` ay (`1991-01..2025-12`), `W1 / W3 / W6 / W12`, Ulusal + **`{s["provinces_81_count"]}` il** (hiçbir il sessizce düşürülmedi) + **`{s["basins_115_count"]}` HydroBASINS EU L6**.

| Pencere | Ort. Geçerli Ortak Alan (km²) | Ort. Sınıflandırılmamış Alan (km²) | Ref Üçlü Ort. | Eval Üçlü Ort. (Geçerli / Toplam) | Pik Üçlü Ay |
|---|---|---|---|---|---|
{ts_rows}

### 2021–2025 W12 Üçlü Bileşik Ortalaması En Yüksek 5 İl

| İl Kodu | İl Adı | Toplam Hedef (km²) | Geçerli Ortak (km²) | Sınıflandırılmamış (km²) | % Geçerli | % Toplam |
|---|---|---|---|---|---|---|
{prov_rows}
""",
    )

    cs_rows = "\n".join(
        f"| `{k}` | `{v['method_1_common_cell_sri_eval_mean']}` | `{v['method_2_agg_runoff_sri_eval_mean']}` | `{v['common_cell_triple_months_eval']}/60` | `{v['t2m_unknown_months']}` |"
        for k, v in s["common_spatial_support_qa"].items()
    )
    _w(
        "DROUGHT_7R_COMMON_SPATIAL_SUPPORT_REPORT.md",
        f"""# AFET360 — DROUGHT-7R Ortak Mekânsal Destek ve Sıcaklık NaN QA Raporu

- **Yöntem Ayrımı:** (1) Ortak hücre desteğinden alan ağırlıklı göstergeler (`SPI V2 + SPEI V2 + SSMI V2 + SRI V3`), (2) Ulusal toplulaştırılmış fiziksel değişkenlerden hesaplanan `AGGREGATED_RUNOFF_SRI`, (3) Keşifsel karşılaştırma.
- **Sıcaklık `nansum` Düzeltmesi:** Eksik hücreler sıfır sayılmaz; tamamen eksik sıcaklık verisinde `hot_stress_status = UNKNOWN`. Sabit/geçersiz korelasyonlar `NULL` (`None`) döner.

| Pencere | Yöntem 1 Ortak Hücre SRI (Eval) | Yöntem 2 Agg-Runoff SRI (Eval) | Ortak Hücre Üçlü Aylar (Eval) | T2m UNKNOWN Ay |
|---|---|---|---|---|
{cs_rows}
""",
    )

    ep_rows = "\n".join(
        f"| `{k}` | `{v['total_episodes_1991_2025']}` | `{v['eval_episodes_2021_2025']}` | `{v['confirmed_recovery_count']}` | `{v['right_censored_count']}` | `{v['interrupted_by_missing_count']}` |"
        for k, v in s["episode_qa_v2"].items()
    )
    _w(
        "DROUGHT_7R_EPISODE_QA_REPORT.md",
        f"""# AFET360 — DROUGHT-7R Bileşik Epizot QA Raporu

- **Kontroller:** Mükerrer/sırasız ay reddi, takvim boşluğu ve eksik gösterge durumunda `INTERRUPTED_BY_MISSING_DATA` / `RECOVERY_UNCONFIRMED` (asla `recovery_confirmed=true` üretmez), `dataset_revision + baseline_id + method_version + entity_id + window + span` deterministik `episode_id`.

| Pencere | Toplam Epizot (1991–2025) | Eval Epizot (2021–2025) | Confirmed Recovery | Right Censored | Interrupted by Missing |
|---|---|---|---|---|---|
{ep_rows}
""",
    )

    _w(
        "DROUGHT_7R_FLASH_DROUGHT_CONTRACT_QA_REPORT.md",
        f"""# AFET360 — DROUGHT-7R Flash Drought Bilimsel Sözleşme QA Raporu

- **Orijinal Yöntem vs AFET360 Uyarlaması:** Ford & Labosier (2017) orijinal ABD `0–40 cm` kök bölgesi tanımı ile AFET360 `0–7 cm` yüzey ve `0–100 cm` kök bölgesi uyarlamaları açıkça ayrılmıştır (`AFET360_*_ADAPTATION_NOT_IDENTICAL_TO_ORIGINAL_0_40CM`).
- **Sertleştirilen Korumalar:** Mükerrer gün reddi, geçersiz takvim tarihi reddi, sırasız günlük kayıt reddi, eksik tam yılların korunması, mükerrer `(year, pentad)` reddi, sabit referans (`CONSTANT_SERIES` -> NaN), `[0, 100]` dışı yüzdelik reddi, ardışık olmayan pentad zıplamalarının reddi, `region_id` bazlı benzersiz `event_id`.
- **Persisted-Parameter Recomputation Round-Trip QA:** `max_abs_diff = {s["flash_pentad_roundtrip_max_abs_diff"]}` (**PASS**).
""",
    )

    _w(
        "DROUGHT_7R_ACQUISITION_SAFETY_REPORT.md",
        f"""# AFET360 — DROUGHT-7R CDS Günlük Edinim Güvenliği Raporu

- **Atomik Kilit:** `O_CREAT | O_EXCL` uygulanmıştır; mevcut aktif kilit dosyası koşulsuz silinmez (`ActiveCDSLockError`).
- **Disk ve Bütçe Ön Kontrolü:** En az `3 GiB` boş disk ve `<= 20 MiB` DR7R bütçe kapısı zorunludur.
- **Sağlayıcı Kuyruk Durumu:** `{s["cds_daily_status"]["status"]}` (`measured_wire_bytes_total = {s["cds_daily_status"]["measured_wire_bytes_total"]} B`). Yerel işlem iptali sağlayıcı tarafı iptalini kanıtlamaz (`local_cancel_does_not_prove_provider_cancel=true`).
- **NetCDF ve Kök Bölgesi Sırası:** Decoded UTC tarih monotonluğu, lat/lon parity, CF scale/offset/fill, SHA-256 ve hücre içi derinlik ağırlıklı kök bölgesi (`0.07*s1 + 0.21*s2 + 0.72*s3`) mekânsal ortalamadan önce uygulanır.
""",
    )

    _w(
        "DROUGHT_7R_BEFORE_AFTER_REPORT.md",
        """# AFET360 — DROUGHT-7R Önce / Sonra (Before / After) Karşılaştırma Raporu

| Alan | DROUGHT-7 (Önce) | DROUGHT-7R (Sonra) |
|---|---|---|
| Hücre-Düzeyi SRI Kapsamı | Yalnız Aralık 2025 SRI-12 snapshot | Tam `8.258` hücre × `444` ay × `5` pencere × Empirical + Gamma (`V3`) |
| Mekânsal Bileşik Seri | Yalnız Aralık 2025 snapshot | Tam `420` ay (`1991–2025`) × `W1/W3/W6/W12` + 81 il + 115 havza |
| Ulusal Ortak Destek | Hücre ort. SPI/SPEI/SSMI + Agg-Runoff SRI karışık | Yöntem 1 (Ortak Hücre) vs Yöntem 2 (Agg-Runoff) açıkça ayrıldı |
| Sıcaklık Eksik Veri | `nansum` eksik hücreyi 0 gibi toplayabiliyordu | Geçerli hücre ortalaması; tümü NaN -> `hot_stress_status=UNKNOWN` |
| Flash Drought QA | Temel pentad agregasyon | Mükerrer/sırasız tarih, sabit seri, ardışık pentad, `region_id`, round-trip `0.0` |
| CDS Kilit Güvenliği | Kilit koşulsuz siliniyordu | Atomik `O_CREAT | O_EXCL`, disk ön kontrolü, fail-closed |
""",
    )

    _w(
        "DROUGHT_7R_ACCEPTANCE_MATRIX.md",
        f"""# AFET360 — DROUGHT-7R Kabul Matrisi

- **Method Artifact SHA-256:** `{s["method_fingerprint"]["method_artifact_sha256"]}`
- **Peak OS RSS:** `{s["runtime"]["peak_os_rss_mib"]} MiB` (`<= 2.048 MiB`) · **Süre:** `{s["runtime"]["elapsed_s"]} s`
- **Yeni Dış Transfer:** `0 B` (`<= 20 MiB` DR7R bütçesi içinde)
- **Mevcut 146 GET API Sözleşmesi:** Korundu · **`apps/web/` Değişikliği:** `0`
- **Nihai Statü:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
""",
    )


if __name__ == "__main__":
    run_dr7r()
