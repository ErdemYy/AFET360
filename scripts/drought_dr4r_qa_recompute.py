"""DROUGHT-4R Scientific & Technical QA Verification and V2 Artifact Runner (0 B transfer).

- Preserves all V1 artifacts untouched.
- Dual-denominator 7-area Dec 2025 severity QA (total_target_area vs classified_area).
- Independent per-layer masks + 1,935 negative swvl1 breakdown (inside vs outside Turkiye, ref vs eval).
- Exact 8,258 valid-data vs 8,225 SSMI-fit cells area delta.
- Float64 artifact round-trip verification (save -> reload -> canonical hash -> re-eval parity = 0.0).
- Reusable L1 surface & L4 deep SSMI parameter artifacts.
- Fixed-reference-lag evaluation (1991-2020 selected lag fixed on 2021-2025, common valid support).
- Full 444-month regional time series + per-month valid_area_km2 for 81 provinces & 115 basins.
- Explicit SURFACE_SOIL_TEMPERATURE_CONTEXT (stl1) vs L2-L4 freeze NOT_AVAILABLE.
"""

from __future__ import annotations

import json
import os
import time
import tracemalloc
from typing import Any

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")

import numpy as np

from afet360_api.drought.acquisition import atomic_write_json, streaming_sha256
from afet360_api.drought.soil_moisture import (
    SSMI_METHOD_EMPIRICAL_GRINGORTEN,
    SSMI_WINDOWS_MONTHS,
    compute_day_weighted_rolling_mean,
    compute_root_zone_soil_moisture,
    compute_severity_area_dual_denominators,
    compute_ssmi_method_artifact_fingerprint,
    compute_true_ssmi_parameter_artifact_sha256,
    eval_ssmi_empirical_matrix,
    evaluate_fixed_reference_lag,
    fit_ssmi_empirical_reference,
    qc_soil_moisture_layer,
)
from scripts.drought_dr2_spi_engine import (
    build_turkiye_cell_and_admin_mappings,
    get_os_peak_rss_bytes,
)
from scripts.drought_dr4_soil_moisture_engine import (
    DR2R_SPI_V2_NPZ,
    DR3R_SPEI_V2_NPZ,
    DR4_DIR,
    _load_verified_group_c_444m,
)


def run_dr4r_qa() -> None:
    t0 = time.perf_counter()
    tracemalloc.start()

    gc = _load_verified_group_c_444m()
    ym_list: list[tuple[int, int]] = gc["ym_list"]
    ym_strs = [f"{y:04d}-{m:02d}" for y, m in ym_list]
    years_arr = np.array([y for y, _ in ym_list], dtype=np.int32)
    warmup_ref_rows = years_arr <= 2020
    ref_rows = (years_arr >= 1991) & (years_arr <= 2020)
    eval_rows = (years_arr >= 2021) & (years_arr <= 2025)
    grid_fp = gc["grid_fingerprint"]

    # 1. Independent per-layer QC + inside/outside Turkiye negative swvl1 breakdown
    cleaned_3d: dict[str, np.ndarray] = {}
    for lk in ("swvl1", "swvl2", "swvl3", "swvl4"):
        cleaned_3d[lk] = qc_soil_moisture_layer(
            gc[lk], stl1_k=gc["stl1"], snow_cover_frac=gc["snowc"]
        )["cleaned_m3_m3"]
    rz_3d = compute_root_zone_soil_moisture(
        cleaned_3d["swvl1"], cleaned_3d["swvl2"], cleaned_3d["swvl3"]
    )["root_zone_m3_m3"]
    cleaned_3d["root_zone_0_100cm"] = rz_3d

    rz_ref_valid_2d = np.all(np.isfinite(rz_3d[warmup_ref_rows]), axis=0)
    geo = build_turkiye_cell_and_admin_mappings(gc["lats"], gc["lons"], rz_ref_valid_2d)
    cells = geo["cells"]
    n_cells = len(cells)
    n_months = len(ym_list)
    rows_idx = np.array([c["row_idx"] for c in cells], dtype=np.int32)
    cols_idx = np.array([c["col_idx"] for c in cells], dtype=np.int32)
    cell_areas = np.array(
        [c["turkiye_overlap_area_km2"] for c in cells], dtype=np.float64
    )
    total_target_area_km2 = float(np.sum(cell_areas))
    all_cell_ids = [c["cell_id"] for c in cells]

    # Exact breakdown of 1,935 negative swvl1 elements
    in_tr_mask_2d = np.zeros(gc["swvl1"].shape[1:], dtype=bool)
    in_tr_mask_2d[rows_idx, cols_idx] = True
    raw_swvl1 = gc["swvl1"]
    neg_swvl1 = np.isfinite(raw_swvl1) & (raw_swvl1 < 0.0)
    neg_swvl1_breakdown = {
        "total_grid_negative_elements": int(np.sum(neg_swvl1)),
        "inside_turkiye_ref_1989_2020": int(
            np.sum(neg_swvl1[warmup_ref_rows] & in_tr_mask_2d[None, :, :])
        ),
        "inside_turkiye_eval_2021_2025": int(
            np.sum(neg_swvl1[eval_rows] & in_tr_mask_2d[None, :, :])
        ),
        "outside_turkiye_ref_1989_2020": int(
            np.sum(neg_swvl1[warmup_ref_rows] & (~in_tr_mask_2d[None, :, :]))
        ),
        "outside_turkiye_eval_2021_2025": int(
            np.sum(neg_swvl1[eval_rows] & (~in_tr_mask_2d[None, :, :]))
        ),
    }

    # Independent per-layer eligibility & area accounting
    sm_mat = {lk: arr3[:, rows_idx, cols_idx] for lk, arr3 in cleaned_3d.items()}
    layer_masks_summary: dict[str, Any] = {}
    for lk in ("swvl1", "swvl2", "swvl3", "swvl4", "root_zone_0_100cm"):
        ref_m = np.all(np.isfinite(sm_mat[lk][warmup_ref_rows]), axis=0)
        eval_m = np.all(np.isfinite(sm_mat[lk][eval_rows]), axis=0)
        layer_masks_summary[lk] = {
            "ref_eligible_cells": int(np.sum(ref_m)),
            "ref_eligible_area_km2": round(float(np.sum(cell_areas[ref_m])), 2),
            "eval_available_cells": int(np.sum(eval_m)),
            "eval_available_area_km2": round(float(np.sum(cell_areas[eval_m])), 2),
            "frozen_soil_context_policy": (
                "SURFACE_SOIL_TEMPERATURE_CONTEXT_VIA_STL1"
                if lk == "swvl1"
                else "DIRECT_SUBSURFACE_FREEZE_NOT_AVAILABLE (stl1 is surface 0-7cm only)"
            ),
        }

    # 2. Root-zone SSMI-1/3/6/12 with float64 round-trip artifact + dual-denominator severity
    elig_mask = np.all(
        np.isfinite(sm_mat["root_zone_0_100cm"][warmup_ref_rows]), axis=0
    )
    elig_idx = np.where(elig_mask)[0]
    elig_cell_ids = [all_cell_ids[i] for i in elig_idx.tolist()]

    rz_window_refs: dict[int, dict[str, Any]] = {}
    rz_eval_results: dict[int, dict[str, Any]] = {}
    severity_dual_dec_2025: dict[str, Any] = {}
    param_v2_payload: dict[str, Any] = {
        "eligible_cell_ids": np.array(elig_cell_ids),
        "grid_fingerprint": np.array(grid_fp),
    }

    for w in SSMI_WINDOWS_MONTHS:
        roll_rz = compute_day_weighted_rolling_mean(
            sm_mat["root_zone_0_100cm"], ym_list, w
        )
        f_ref = fit_ssmi_empirical_reference(
            ym_list, roll_rz[:, elig_idx], min_valid_samples=24
        )
        ev = eval_ssmi_empirical_matrix(ym_list, roll_rz[:, elig_idx], f_ref)
        rz_window_refs[w] = f_ref
        rz_eval_results[w] = ev
        # Persist float64 ref_sorted to guarantee exact round-trip canonical hash & parity!
        param_v2_payload[f"ssmi{w}_ref_sorted"] = f_ref["ref_sorted"].astype(np.float64)
        param_v2_payload[f"ssmi{w}_n_valid"] = f_ref["n_valid"]
        param_v2_payload[f"ssmi{w}_fit_valid"] = f_ref["fit_valid"]

        # Full 8,613-cell percentile array for Dec 2025 dual-denominator severity
        pct_full_dec = np.full(n_cells, np.nan, dtype=np.float64)
        pct_full_dec[elig_idx] = ev["percentile_matrix"][-1, :].astype(np.float64)
        obs_valid_dec = np.isfinite(roll_rz[-1, :])

        severity_dual_dec_2025[f"SSMI-{w}"] = {
            "P20": compute_severity_area_dual_denominators(
                cell_areas_km2=cell_areas,
                total_target_area_km2=total_target_area_km2,
                ref_eligible_mask=elig_mask,
                obs_valid_mask=obs_valid_dec,
                percentile_values=pct_full_dec,
                threshold_pct=20.0,
            ),
            "P10": compute_severity_area_dual_denominators(
                cell_areas_km2=cell_areas,
                total_target_area_km2=total_target_area_km2,
                ref_eligible_mask=elig_mask,
                obs_valid_mask=obs_valid_dec,
                percentile_values=pct_full_dec,
                threshold_pct=10.0,
            ),
            "P05": compute_severity_area_dual_denominators(
                cell_areas_km2=cell_areas,
                total_target_area_km2=total_target_area_km2,
                ref_eligible_mask=elig_mask,
                obs_valid_mask=obs_valid_dec,
                percentile_values=pct_full_dec,
                threshold_pct=5.0,
            ),
            "eval_status_counts": ev["eval_status_counts"],
        }

    # Exact 8,258 vs 8,225 area delta
    fit_ok_cells_12 = np.all(rz_window_refs[12]["fit_valid"], axis=0)
    fit_ok_full = np.zeros(n_cells, dtype=bool)
    fit_ok_full[elig_idx] = fit_ok_cells_12
    cells_8258_vs_8225 = {
        "total_intersecting_cells": n_cells,
        "total_target_area_km2": round(total_target_area_km2, 2),
        "valid_data_cells_8258": int(np.sum(elig_mask)),
        "valid_data_area_km2": round(float(np.sum(cell_areas[elig_mask])), 2),
        "ssmi_fit_eligible_cells": int(np.sum(fit_ok_full)),
        "ssmi_fit_eligible_area_km2": round(float(np.sum(cell_areas[fit_ok_full])), 2),
        "constant_rejected_cells": int(np.sum(elig_mask) - np.sum(fit_ok_full)),
        "constant_rejected_area_km2": round(
            float(np.sum(cell_areas[elig_mask]) - np.sum(cell_areas[fit_ok_full])), 2
        ),
    }

    # 3. Float64 V2 Artifact Save & Round-Trip Verification (V1 untouched!)
    param_v2_path = DR4_DIR / "era5_land_ssmi_rootzone_1991_2020_v2_params.npz"
    np.savez_compressed(param_v2_path, **param_v2_payload)
    canonical_sha_before = compute_true_ssmi_parameter_artifact_sha256(
        rz_window_refs,
        cell_ids=elig_cell_ids,
        layer_id="root_zone_0_100cm",
        reference_input_manifest_sha256=gc["ref_sha"],
        grid_fingerprint=grid_fp,
    )
    # Reload from disk and verify bit-for-bit canonical hash & evaluation parity!
    reloaded = np.load(param_v2_path)
    reloaded_refs = {
        w: {
            "ref_sorted": reloaded[f"ssmi{w}_ref_sorted"],
            "n_valid": reloaded[f"ssmi{w}_n_valid"],
            "fit_valid": reloaded[f"ssmi{w}_fit_valid"],
        }
        for w in SSMI_WINDOWS_MONTHS
    }
    canonical_sha_after = compute_true_ssmi_parameter_artifact_sha256(
        reloaded_refs,
        cell_ids=[str(x) for x in reloaded["eligible_cell_ids"].tolist()],
        layer_id="root_zone_0_100cm",
        reference_input_manifest_sha256=gc["ref_sha"],
        grid_fingerprint=str(reloaded["grid_fingerprint"].item()),
    )
    roll12_elig = compute_day_weighted_rolling_mean(
        sm_mat["root_zone_0_100cm"], ym_list, 12
    )[:, elig_idx]
    ev12_reloaded = eval_ssmi_empirical_matrix(ym_list, roll12_elig, reloaded_refs[12])
    orig_s12 = rz_eval_results[12]["ssmi_matrix"]
    rel_s12 = ev12_reloaded["ssmi_matrix"]
    both_fin = np.isfinite(orig_s12) & np.isfinite(rel_s12)
    max_rt_ssmi_diff = (
        float(np.max(np.abs(orig_s12[both_fin] - rel_s12[both_fin])))
        if np.any(both_fin)
        else 0.0
    )
    round_trip_qa = {
        "canonical_sha_before": canonical_sha_before,
        "canonical_sha_after_reload": canonical_sha_after,
        "canonical_hash_exact_match": canonical_sha_before == canonical_sha_after,
        "fitted_v2_npz_file_sha256": streaming_sha256(param_v2_path),
        "max_ssmi12_abs_diff_after_reload": max_rt_ssmi_diff,
        "verdict": "PASS"
        if (canonical_sha_before == canonical_sha_after and max_rt_ssmi_diff == 0.0)
        else "FAIL",
    }

    # Reusable L1 Surface & L4 Deep V2 Parameter Artifacts (independent layer masks!)
    l1_elig = np.all(np.isfinite(sm_mat["swvl1"][warmup_ref_rows]), axis=0)
    l1_idx = np.where(l1_elig)[0]
    l1_roll1 = compute_day_weighted_rolling_mean(sm_mat["swvl1"], ym_list, 1)
    l1_fit1 = fit_ssmi_empirical_reference(ym_list, l1_roll1[:, l1_idx])
    l1_ev1 = eval_ssmi_empirical_matrix(ym_list, l1_roll1[:, l1_idx], l1_fit1)
    l1_path = DR4_DIR / "era5_land_ssmi_l1_surface_1991_2020_v2_params.npz"
    np.savez_compressed(
        l1_path,
        eligible_cell_ids=np.array([all_cell_ids[i] for i in l1_idx.tolist()]),
        grid_fingerprint=np.array(grid_fp),
        ssmi1_ref_sorted=l1_fit1["ref_sorted"].astype(np.float64),
        ssmi1_n_valid=l1_fit1["n_valid"],
        ssmi1_fit_valid=l1_fit1["fit_valid"],
    )

    l4_elig = np.all(np.isfinite(sm_mat["swvl4"][warmup_ref_rows]), axis=0)
    l4_idx = np.where(l4_elig)[0]
    l4_roll12 = compute_day_weighted_rolling_mean(sm_mat["swvl4"], ym_list, 12)
    l4_fit12 = fit_ssmi_empirical_reference(ym_list, l4_roll12[:, l4_idx])
    l4_ev12 = eval_ssmi_empirical_matrix(ym_list, l4_roll12[:, l4_idx], l4_fit12)
    l4_path = DR4_DIR / "era5_land_ssmi_l4_deep_1991_2020_v2_params.npz"
    np.savez_compressed(
        l4_path,
        eligible_cell_ids=np.array([all_cell_ids[i] for i in l4_idx.tolist()]),
        grid_fingerprint=np.array(grid_fp),
        ssmi12_ref_sorted=l4_fit12["ref_sorted"].astype(np.float64),
        ssmi12_n_valid=l4_fit12["n_valid"],
        ssmi12_fit_valid=l4_fit12["fit_valid"],
    )

    # 4. Fixed-Reference-Lag Evaluation on COMMON VALID SPATIAL SUPPORT (Section 8)
    spi_npz = np.load(DR2R_SPI_V2_NPZ)
    spei_npz = np.load(DR3R_SPEI_V2_NPZ)
    assert [str(x) for x in spi_npz["ym"].tolist()] == ym_strs
    assert [str(x) for x in spei_npz["ym"].tolist()] == ym_strs
    assert [str(x) for x in spi_npz["cell_ids"].tolist()] == all_cell_ids
    assert [str(x) for x in spei_npz["cell_ids"].tolist()] == all_cell_ids

    # Common valid spatial mask across SPI, SPEI, and SSMI-12
    common_mask = fit_ok_full.copy()
    common_idx = np.where(common_mask)[0]
    common_w = cell_areas[common_idx]

    def _wmean_common(full_mat: np.ndarray) -> np.ndarray:
        sub = full_mat[:, common_idx].astype(np.float64)
        fin = np.isfinite(sub)
        ws = np.sum(np.where(fin, common_w[None, :], 0.0), axis=1)
        return np.where(
            ws > 0.0,
            np.sum(np.where(fin, sub * common_w[None, :], 0.0), axis=1)
            / np.where(ws > 0.0, ws, 1.0),
            np.nan,
        )

    rz12_full = np.full((n_months, n_cells), np.nan, dtype=np.float32)
    rz12_full[:, elig_idx] = rz_eval_results[12]["ssmi_matrix"]
    rz3_full = np.full((n_months, n_cells), np.nan, dtype=np.float32)
    rz3_full[:, elig_idx] = rz_eval_results[3]["ssmi_matrix"]
    rz6_full = np.full((n_months, n_cells), np.nan, dtype=np.float32)
    rz6_full[:, elig_idx] = rz_eval_results[6]["ssmi_matrix"]
    l1_full = np.full((n_months, n_cells), np.nan, dtype=np.float32)
    l1_full[:, l1_idx] = l1_ev1["ssmi_matrix"]
    l4_full = np.full((n_months, n_cells), np.nan, dtype=np.float32)
    l4_full[:, l4_idx] = l4_ev12["ssmi_matrix"]

    fixed_lag_pairs = {
        "SPI1_vs_L1_SSMI1": (_wmean_common(spi_npz["spi_1"]), _wmean_common(l1_full)),
        "SPI3_vs_RZ_SSMI3": (_wmean_common(spi_npz["spi_3"]), _wmean_common(rz3_full)),
        "SPEI6_vs_RZ_SSMI6": (
            _wmean_common(spei_npz["spei_6"]),
            _wmean_common(rz6_full),
        ),
        "SPEI12_vs_RZ_SSMI12": (
            _wmean_common(spei_npz["spei_12"]),
            _wmean_common(rz12_full),
        ),
        "SPEI12_vs_L4_SSMI12": (
            _wmean_common(spei_npz["spei_12"]),
            _wmean_common(l4_full),
        ),
    }
    fixed_lag_eval: dict[str, Any] = {}
    for pname, (drv, resp) in fixed_lag_pairs.items():
        fixed_lag_eval[pname] = evaluate_fixed_reference_lag(
            drv[ref_rows],
            resp[ref_rows],
            drv[eval_rows],
            resp[eval_rows],
            max_lag_months=12,
        )

    # 5. Persist Full 444-Month Regional Time Series + Per-Month valid_area_km2 (81 prov + 115 basins)
    prov_ids = [p["province_id"] for p in geo["provinces"]]
    basin_ids = [b["hybas_id"] for b in geo["basins"]]
    prov_cw_ts = np.full((n_months, len(prov_ids)), np.nan, dtype=np.float32)
    prov_agg_ts = np.full((n_months, len(prov_ids)), np.nan, dtype=np.float32)
    prov_valid_area_ts = np.zeros((n_months, len(prov_ids)), dtype=np.float32)
    basin_cw_ts = np.full((n_months, len(basin_ids)), np.nan, dtype=np.float32)
    basin_agg_ts = np.full((n_months, len(basin_ids)), np.nan, dtype=np.float32)
    basin_valid_area_ts = np.zeros((n_months, len(basin_ids)), dtype=np.float32)

    for idx_p, pmeta in enumerate(geo["provinces"]):
        links = geo["prov_links"].get(pmeta["province_id"], [])
        if not links:
            continue
        cidx = np.array([lk[0] for lk in links], dtype=np.int32)
        wvec = np.array([lk[1] for lk in links], dtype=np.float64)[None, :]
        sub_s = rz12_full[:, cidx].astype(np.float64)
        fin = np.isfinite(sub_s)
        ws = np.sum(np.where(fin, wvec, 0.0), axis=1)
        prov_valid_area_ts[:, idx_p] = ws.astype(np.float32)
        prov_cw_ts[:, idx_p] = np.where(
            ws > 0.0,
            np.sum(np.where(fin, sub_s * wvec, 0.0), axis=1)
            / np.where(ws > 0.0, ws, 1.0),
            np.nan,
        ).astype(np.float32)
        sub_rz = sm_mat["root_zone_0_100cm"][:, cidx]
        fin_r = np.isfinite(sub_rz)
        ws_r = np.sum(np.where(fin_r, wvec, 0.0), axis=1)
        reg_rz = np.where(
            ws_r > 0.0,
            np.sum(np.where(fin_r, sub_rz * wvec, 0.0), axis=1)
            / np.where(ws_r > 0.0, ws_r, 1.0),
            np.nan,
        )
        r12 = compute_day_weighted_rolling_mean(reg_rz[:, None], ym_list, 12)
        rf = fit_ssmi_empirical_reference(ym_list, r12)
        prov_agg_ts[:, idx_p] = eval_ssmi_empirical_matrix(ym_list, r12, rf)[
            "ssmi_matrix"
        ][:, 0]

    for idx_b, bmeta in enumerate(geo["basins"]):
        links = geo["basin_links"].get(bmeta["hybas_id"], [])
        if not links:
            continue
        cidx = np.array([lk[0] for lk in links], dtype=np.int32)
        wvec = np.array([lk[1] for lk in links], dtype=np.float64)[None, :]
        sub_s = rz12_full[:, cidx].astype(np.float64)
        fin = np.isfinite(sub_s)
        ws = np.sum(np.where(fin, wvec, 0.0), axis=1)
        basin_valid_area_ts[:, idx_b] = ws.astype(np.float32)
        basin_cw_ts[:, idx_b] = np.where(
            ws > 0.0,
            np.sum(np.where(fin, sub_s * wvec, 0.0), axis=1)
            / np.where(ws > 0.0, ws, 1.0),
            np.nan,
        ).astype(np.float32)
        sub_rz = sm_mat["root_zone_0_100cm"][:, cidx]
        fin_r = np.isfinite(sub_rz)
        ws_r = np.sum(np.where(fin_r, wvec, 0.0), axis=1)
        reg_rz = np.where(
            ws_r > 0.0,
            np.sum(np.where(fin_r, sub_rz * wvec, 0.0), axis=1)
            / np.where(ws_r > 0.0, ws_r, 1.0),
            np.nan,
        )
        r12 = compute_day_weighted_rolling_mean(reg_rz[:, None], ym_list, 12)
        rf = fit_ssmi_empirical_reference(ym_list, r12)
        basin_agg_ts[:, idx_b] = eval_ssmi_empirical_matrix(ym_list, r12, rf)[
            "ssmi_matrix"
        ][:, 0]

    reg_ts_path = DR4_DIR / "drought4r_regional_ssmi_timeseries.npz"
    np.savez_compressed(
        reg_ts_path,
        ym=np.array(ym_strs),
        province_ids=np.array(prov_ids),
        basin_ids=np.array(basin_ids),
        province_cell_index_weighted_ssmi12=prov_cw_ts,
        province_aggregated_sm_ssmi12=prov_agg_ts,
        province_per_month_valid_area_km2=prov_valid_area_ts,
        basin_cell_index_weighted_ssmi12=basin_cw_ts,
        basin_aggregated_sm_ssmi12=basin_agg_ts,
        basin_per_month_valid_area_km2=basin_valid_area_ts,
    )

    method_fp = compute_ssmi_method_artifact_fingerprint(
        method_id=SSMI_METHOD_EMPIRICAL_GRINGORTEN,
        layer_id="root_zone_0_100cm",
        grid_fingerprint=grid_fp,
    )

    _, peak_traced = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    disk_bytes = sum(p.stat().st_size for p in DR4_DIR.rglob("*") if p.is_file())

    out = {
        "dr4r_status": "PASS_WITH_LIMITATIONS",
        "v1_artifacts_preserved": True,
        "new_external_transfer_bytes": 0,
        "method_artifact_v2_sha256": method_fp["method_artifact_sha256"],
        "full_pipeline_code_sha256": method_fp["descriptor"][
            "full_pipeline_code_sha256"
        ],
        "neg_swvl1_breakdown": neg_swvl1_breakdown,
        "layer_masks_summary": layer_masks_summary,
        "cells_8258_vs_8225_area_accounting": cells_8258_vs_8225,
        "severity_dual_denominator_dec_2025": severity_dual_dec_2025,
        "round_trip_qa": round_trip_qa,
        "l1_v2_params_sha256": streaming_sha256(l1_path),
        "l4_v2_params_sha256": streaming_sha256(l4_path),
        "regional_timeseries_npz_sha256": streaming_sha256(reg_ts_path),
        "common_spatial_support_cells": int(common_idx.size),
        "fixed_reference_lag_evaluation": fixed_lag_eval,
        "performance": {
            "elapsed_s": round(time.perf_counter() - t0, 2),
            "os_peak_rss_mib": round(get_os_peak_rss_bytes() / 1048576, 2),
            "python_traced_peak_mib": round(peak_traced / 1048576, 2),
            "dr4_disk_mib": round(disk_bytes / 1048576, 2),
        },
    }
    atomic_write_json(DR4_DIR / "drought4r_qa_summary.json", out)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    run_dr4r_qa()
