"""DROUGHT-4 National Soil Moisture (L1-L4, Root-Zone 0-100 cm), Climatology,
Percentiles, Empirical SSMI-1/3/6/12, Lag-Response & Agricultural Drought Runner.

- Reuses verified DROUGHT-4 Group C NetCDFs (swvl1..4, stl1, snowc; 1989-2025, 444 months)
  + DROUGHT-2R V2 SPI + DROUGHT-3R V2 SPEI + ESA CCI pilot (if acquired).
- Zero reference/evaluation leakage: reference masks and 1991-2020 empirical ranks NEVER depend
  on 2021-2025 data.
- CPU-only <= 2 threads, Peak OS RSS <= 2 GiB, New Disk <= 2 GiB.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import time
import tracemalloc
from typing import Any

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")

import h5py  # type: ignore[import-untyped]
import numpy as np

from afet360_api.drought.acquisition import atomic_write_json, streaming_sha256
from afet360_api.drought.meteorological_drought import detect_spi_episodes
from afet360_api.drought.soil_moisture import (
    SSMI_BASELINE_DEEP_L4_ID,
    SSMI_BASELINE_ROOT_ZONE_ID,
    SSMI_BASELINE_SURFACE_L1_ID,
    SSMI_METHOD_EMPIRICAL_GRINGORTEN,
    SSMI_WINDOWS_MONTHS,
    compute_day_weighted_rolling_mean,
    compute_lag_response_correlation,
    compute_root_zone_soil_moisture,
    compute_soil_moisture_anomalies,
    compute_soil_moisture_climatology_1991_2020,
    compute_ssmi_method_artifact_fingerprint,
    compute_true_ssmi_parameter_artifact_sha256,
    eval_ssmi_empirical_matrix,
    fit_ssmi_empirical_reference,
    qc_soil_moisture_layer,
)
from scripts.drought_dr2_spi_engine import (
    build_turkiye_cell_and_admin_mappings,
    get_os_peak_rss_bytes,
)
from scripts.drought_dr3_spei_engine import _expand_ym_range, _read_verified_nc_vars

DR4_DIR = Path(".local/research/drought/dr4")
DR4_MANIFEST_PATH = DR4_DIR / "drought4_soil_moisture_manifest.json"
EXPECTED_GRID_FP = "e5a640e5e1ae77e385e4ea8736c7feb2a21c16dfbbd12401cd63638f612b0bda"

DR2R_SPI_V2_NPZ = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR2\.local\research\drought\dr2r\era5_land_turkiye_spi_v2_repaired_1989_2025.npz"
)
DR3R_SPEI_V2_NPZ = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR3\.local\research\drought\dr3\era5_land_turkiye_spei_fao56_approx_v2_1989_2025.npz"
)


def _load_verified_group_c_444m() -> dict[str, Any]:
    manifest = json.loads(DR4_MANIFEST_PATH.read_text(encoding="utf-8"))
    aids = [
        "group_c_soil_1989_1990_warmup",
        "group_c_soil_1991_2000_ref1",
        "group_c_soil_2001_2010_ref2",
        "group_c_soil_2011_2020_ref3",
        "group_c_soil_2021_2025_eval",
    ]
    var_names = ("swvl1", "swvl2", "swvl3", "swvl4", "stl1", "snowc")
    by_var: dict[str, list[np.ndarray]] = {v: [] for v in var_names}
    ym_all: list[tuple[int, int]] = []
    ref_sha: dict[str, str] = {}
    eval_sha: dict[str, str] = {}
    lats: np.ndarray | None = None
    lons: np.ndarray | None = None

    for aid in aids:
        meta = manifest[aid]
        exp_ym = _expand_ym_range(meta["expected_ym_range"])
        nc_p = Path(meta["local_path"])
        rec = _read_verified_nc_vars(
            nc_p,
            var_names=var_names,
            expected_sha256=meta["sha256"],
            expected_ym=exp_ym,
            expected_grid_fp=EXPECTED_GRID_FP,
            product_type="monthly_averaged_reanalysis",
        )
        if lats is None:
            with h5py.File(nc_p, "r") as hf:
                lats = np.asarray(hf["latitude"][:], dtype=np.float64)
                lons = np.asarray(hf["longitude"][:], dtype=np.float64)
        if "2021_2025" in aid:
            eval_sha[aid] = rec["sha256"]
        else:
            ref_sha[aid] = rec["sha256"]
        ym_all.extend(rec["ym_list"])
        for v in var_names:
            by_var[v].append(rec["vars"][v])

    assert lats is not None and lons is not None
    return {
        "ym_list": ym_all,
        "lats": lats,
        "lons": lons,
        "grid_fingerprint": EXPECTED_GRID_FP,
        "ref_sha": ref_sha,
        "eval_sha": eval_sha,
        "esa_cci_manifest": manifest.get("esa_cci_c3s_combined_monthly_2023_pilot"),
        **{v: np.concatenate(chunks, axis=0) for v, chunks in by_var.items()},
    }


def _evaluate_esa_cci_pilot(
    esa_meta: dict[str, Any] | None,
    swvl1_3d: np.ndarray,
    lats: np.ndarray,
    lons: np.ndarray,
    ym_list: list[tuple[int, int]],
) -> dict[str, Any]:
    """Compare ESA CCI/C3S COMBINED surface soil moisture (2023) against ERA5-Land swvl1 (0-7 cm)."""
    if not esa_meta or esa_meta.get("status") != "VERIFIED_COMPLETE":
        return {
            "status": esa_meta.get("status", "NOT_ACQUIRED")
            if esa_meta
            else "NOT_ACQUIRED",
            "note": esa_meta.get("error", "ESA CCI pilot not acquired.")
            if esa_meta
            else "Not acquired.",
            "common_samples": 0,
        }
    ext_dir = Path(esa_meta["local_dir"])
    nc_files = sorted(ext_dir.glob("*.nc"))
    if not nc_files:
        return {"status": "FAILED_QC", "common_samples": 0}

    ym_to_idx = {ym: i for i, ym in enumerate(ym_list)}
    era_vals: list[float] = []
    cci_vals: list[float] = []
    months_matched = 0
    for f in nc_files:
        # Extract YYYYMM from filename (e.g. C3S-SOILMOISTURE-L3S-SSMV-COMBINED-MONTHLY-20230101000000-ICDR-v202312.nc)
        stem = f.stem
        yr_m = None
        for token in stem.split("-"):
            if len(token) >= 6 and token[:4] == "2023" and token[4:6].isdigit():
                yr_m = (2023, int(token[4:6]))
                break
        if yr_m is None or yr_m not in ym_to_idx:
            continue
        t_idx = ym_to_idx[yr_m]
        with h5py.File(f, "r") as hf:
            sm_key = (
                "sm" if "sm" in hf else next(k for k in hf.keys() if "sm" in k.lower())
            )
            c_lat = np.asarray(hf["lat"][:], dtype=np.float64)
            c_lon = np.asarray(hf["lon"][:], dtype=np.float64)
            lat_sel = np.where((c_lat >= 35.5) & (c_lat <= 42.5))[0]
            lon_sel = np.where((c_lon >= 25.5) & (c_lon <= 45.0))[0]
            ds = hf[sm_key]
            raw = np.asarray(
                ds[0, lat_sel[0] : lat_sel[-1] + 1, lon_sel[0] : lon_sel[-1] + 1],
                dtype=np.float64,
            )
            for fk in ("_FillValue", "missing_value"):
                if fk in ds.attrs:
                    fv = float(np.asarray(ds.attrs[fk]).flat[0])
                    if np.isfinite(fv):
                        raw = np.where(raw == fv, np.nan, raw)
            if "scale_factor" in ds.attrs:
                raw = raw * float(np.asarray(ds.attrs["scale_factor"]).flat[0])
            if "add_offset" in ds.attrs:
                raw = raw + float(np.asarray(ds.attrs["add_offset"]).flat[0])
            # Match each valid ESA CCI 0.25 deg cell to nearest ERA5-Land 0.10 deg cell
            sub_lats = c_lat[lat_sel]
            sub_lons = c_lon[lon_sel]
            era_slice = swvl1_3d[t_idx]
            matched_this_m = False
            for ri, clat in enumerate(sub_lats):
                el_i = int(np.argmin(np.abs(lats - clat)))
                for ci, clon in enumerate(sub_lons):
                    cv = float(raw[ri, ci])
                    if not (np.isfinite(cv) and 0.0 <= cv <= 1.0):
                        continue
                    el_j = int(np.argmin(np.abs(lons - clon)))
                    ev = float(era_slice[el_i, el_j])
                    if np.isfinite(ev) and 0.0 <= ev <= 1.0:
                        cci_vals.append(cv)
                        era_vals.append(ev)
                        matched_this_m = True
            if matched_this_m:
                months_matched += 1

    if len(cci_vals) < 30:
        return {
            "status": "INSUFFICIENT_COMMON_SAMPLES",
            "common_samples": len(cci_vals),
        }
    x = np.array(era_vals, dtype=np.float64)
    y = np.array(cci_vals, dtype=np.float64)
    diff = x - y
    bias = float(np.mean(diff))
    mae = float(np.mean(np.abs(diff)))
    rmse = float(np.sqrt(np.mean(diff**2)))
    ubrmse = float(np.sqrt(max(0.0, rmse**2 - bias**2)))
    pr = float(np.corrcoef(x, y)[0, 1])
    rx = np.argsort(np.argsort(x)).astype(np.float64)
    ry = np.argsort(np.argsort(y)).astype(np.float64)
    sr = float(np.corrcoef(rx, ry)[0, 1])
    return {
        "status": "COMPARED_PILOT_2023",
        "months_matched": months_matched,
        "common_samples": len(cci_vals),
        "era5l_l1_mean_m3_m3": round(float(np.mean(x)), 4),
        "esa_cci_combined_mean_m3_m3": round(float(np.mean(y)), 4),
        "bias_era5l_minus_cci_m3_m3": round(bias, 4),
        "mae_m3_m3": round(mae, 4),
        "rmse_m3_m3": round(rmse, 4),
        "ubrmse_m3_m3": round(ubrmse, 4),
        "pearson_r": round(pr, 4),
        "spearman_r": round(sr, 4),
        "depth_mismatch_note": "ESA CCI COMBINED senses top ~2-5 cm surface; ERA5-Land swvl1 is 0-7 cm (NOT 0-100 cm root zone).",
        "rescaling_limitation": "ESA CCI COMBINED rescales satellite retrievals to GLDAS-Noah climatology; not purely independent absolute ground truth.",
    }


def run_dr4_national() -> None:
    t0 = time.perf_counter()
    tracemalloc.start()
    DR4_DIR.mkdir(parents=True, exist_ok=True)

    gc = _load_verified_group_c_444m()
    ym_list: list[tuple[int, int]] = gc["ym_list"]
    ym_strs = [f"{y:04d}-{m:02d}" for y, m in ym_list]
    years_arr = np.array([y for y, _ in ym_list], dtype=np.int32)
    warmup_ref_rows = years_arr <= 2020
    ref_rows = (years_arr >= 1991) & (years_arr <= 2020)
    eval_rows = (years_arr >= 2021) & (years_arr <= 2025)
    grid_fp = gc["grid_fingerprint"]

    # 1. Per-layer physical QC + zero-leakage reference mask (1989-2020 ONLY!)
    layer_qc: dict[str, Any] = {}
    cleaned_3d: dict[str, np.ndarray] = {}
    for lk in ("swvl1", "swvl2", "swvl3", "swvl4"):
        q = qc_soil_moisture_layer(
            gc[lk], stl1_k=gc["stl1"], snow_cover_frac=gc["snowc"]
        )
        cleaned_3d[lk] = q["cleaned_m3_m3"]
        layer_qc[lk] = q["qc_summary"]

    rz_3d_res = compute_root_zone_soil_moisture(
        cleaned_3d["swvl1"], cleaned_3d["swvl2"], cleaned_3d["swvl3"]
    )
    cleaned_3d["root_zone_0_100cm"] = rz_3d_res["root_zone_m3_m3"]

    # Strict 1989-2020 reference eligibility mask for root-zone (NEVER looks at 2021-2025!)
    rz_ref_valid_2d = np.all(
        np.isfinite(cleaned_3d["root_zone_0_100cm"][warmup_ref_rows]), axis=0
    )
    geo = build_turkiye_cell_and_admin_mappings(gc["lats"], gc["lons"], rz_ref_valid_2d)
    cells = geo["cells"]
    eligible_cells = [c for c in cells if c["eligible"]]
    excluded_cells = [c for c in cells if not c["eligible"]]
    n_cells = len(cells)
    n_months = len(ym_list)
    rows_idx = np.array([c["row_idx"] for c in cells], dtype=np.int32)
    cols_idx = np.array([c["col_idx"] for c in cells], dtype=np.int32)
    elig_idx = np.array([c["cell_idx"] for c in eligible_cells], dtype=np.int32)
    elig_w = np.array(
        [c["turkiye_overlap_area_km2"] for c in eligible_cells], dtype=np.float64
    )
    elig_cell_ids = [c["cell_id"] for c in eligible_cells]
    all_cell_ids = [c["cell_id"] for c in cells]

    per_layer_valid_cells: dict[str, dict[str, int]] = {}
    for lk, arr3 in cleaned_3d.items():
        sub = arr3[:, rows_idx, cols_idx]
        per_layer_valid_cells[lk] = {
            "ref_1989_2020_valid_cells": int(
                np.sum(np.all(np.isfinite(sub[warmup_ref_rows]), axis=0))
            ),
            "eval_2021_2025_valid_cells": int(
                np.sum(np.all(np.isfinite(sub[eval_rows]), axis=0))
            ),
        }

    # Extract (444, 8613) cell matrices
    sm_mat = {lk: arr3[:, rows_idx, cols_idx] for lk, arr3 in cleaned_3d.items()}
    rz_mm_mat = rz_3d_res["root_zone_total_water_mm"][:, rows_idx, cols_idx]

    # 2. 1991-2020 Climatology & Anomalies for all 5 layers
    layer_clim_summary: dict[str, Any] = {}
    for lk in ("swvl1", "swvl2", "swvl3", "swvl4", "root_zone_0_100cm"):
        cl = compute_soil_moisture_climatology_1991_2020(
            ym_list, sm_mat[lk][:, elig_idx]
        )
        an = compute_soil_moisture_anomalies(ym_list, sm_mat[lk][:, elig_idx], cl)
        nat_series = np.sum(sm_mat[lk][:, elig_idx] * elig_w[None, :], axis=1) / np.sum(
            elig_w
        )
        layer_clim_summary[lk] = {
            "ref_1991_2020_annual_mean_m3_m3": round(
                float(np.mean(nat_series[ref_rows])), 4
            ),
            "eval_2021_2025_annual_mean_m3_m3": round(
                float(np.mean(nat_series[eval_rows])), 4
            ),
            "eval_mean_anomaly_m3_m3": round(
                float(np.nanmean(an["absolute_anomaly_m3_m3"][eval_rows])), 4
            ),
            "eval_mean_zscore": round(
                float(np.nanmean(an["standardized_zscore"][eval_rows])), 4
            ),
            "valid_clim_cell_months": cl["valid_cell_months"],
        }

    nat_rz_mm = np.sum(rz_mm_mat[:, elig_idx] * elig_w[None, :], axis=1) / np.sum(
        elig_w
    )
    root_zone_water_summary = {
        "ref_1991_2020_mean_total_water_mm": round(
            float(np.mean(nat_rz_mm[ref_rows])), 2
        ),
        "eval_2021_2025_mean_total_water_mm": round(
            float(np.mean(nat_rz_mm[eval_rows])), 2
        ),
        "year_2023_mean_total_water_mm": round(
            float(np.mean(nat_rz_mm[years_arr == 2023])), 2
        ),
        "year_2025_mean_total_water_mm": round(
            float(np.mean(nat_rz_mm[years_arr == 2025])), 2
        ),
        "is_plant_available_water": False,
        "l4_excluded": True,
    }

    # 3. Empirical Tie-Aware SSMI-1/3/6/12 for Root-Zone (primary), Surface L1, and Deep L4
    t_ssmi0 = time.perf_counter()
    rz_window_refs: dict[int, dict[str, Any]] = {}
    rz_window_stats: dict[str, Any] = {}
    rz_ssmi_arrays: dict[str, np.ndarray] = {}
    rz_eval_only_arrays: dict[str, np.ndarray] = {}
    rz_pct_arrays: dict[str, np.ndarray] = {}
    param_npz_payload: dict[str, Any] = {
        "eligible_cell_ids": np.array(elig_cell_ids),
        "grid_fingerprint": np.array(grid_fp),
    }

    severity_area_dec_2025: dict[str, Any] = {}
    total_elig_area = float(np.sum(elig_w))

    for w in SSMI_WINDOWS_MONTHS:
        roll_rz = compute_day_weighted_rolling_mean(
            sm_mat["root_zone_0_100cm"], ym_list, w
        )
        f_ref = fit_ssmi_empirical_reference(
            ym_list, roll_rz[:, elig_idx], min_valid_samples=24
        )
        ev = eval_ssmi_empirical_matrix(ym_list, roll_rz[:, elig_idx], f_ref)
        rz_window_refs[w] = f_ref
        param_npz_payload[f"ssmi{w}_ref_sorted"] = f_ref["ref_sorted"].astype(
            np.float32
        )
        param_npz_payload[f"ssmi{w}_n_valid"] = f_ref["n_valid"]
        param_npz_payload[f"ssmi{w}_fit_valid"] = f_ref["fit_valid"]

        full_s = np.full((n_months, n_cells), np.nan, dtype=np.float32)
        full_p = np.full((n_months, n_cells), np.nan, dtype=np.float32)
        full_s[:, elig_idx] = ev["ssmi_matrix"]
        full_p[:, elig_idx] = ev["percentile_matrix"]
        rz_ssmi_arrays[f"ssmi_rz_{w}"] = full_s
        rz_eval_only_arrays[f"ssmi_rz_{w}_eval_2021_2025"] = full_s[eval_rows, :]
        rz_pct_arrays[f"pct_rz_{w}"] = full_p

        rz_window_stats[f"SSMI-{w}"] = {
            "candidate_cells": n_cells,
            "eligible_cells": len(eligible_cells),
            "excluded_cells": len(excluded_cells),
            "successful_fits": f_ref["successful_fits"],
            "failed_fits": f_ref["failed_fits"],
            "constant_rejected": f_ref["constant_rejected"],
            "valid_reference_values": ev["valid_reference_values"],
            "valid_evaluation_values": ev["valid_evaluation_values"],
            "below_ref_min_eval_count": ev["below_ref_min_eval_count"],
            "above_ref_max_eval_count": ev["above_ref_max_eval_count"],
        }

        # Severity area fractions on Dec 2025 (dual denominators)
        p_dec = ev["percentile_matrix"][-1, :]
        fin_d = np.isfinite(p_dec)
        valid_a = float(np.sum(elig_w[fin_d]))
        severity_area_dec_2025[f"SSMI-{w}"] = {
            "ym": "2025-12",
            "valid_data_area_km2": round(valid_a, 2),
            "pct_area_below_p20": round(
                100.0 * float(np.sum(elig_w[fin_d & (p_dec < 20.0)])) / total_elig_area,
                2,
            ),
            "pct_area_below_p10": round(
                100.0 * float(np.sum(elig_w[fin_d & (p_dec < 10.0)])) / total_elig_area,
                2,
            ),
            "pct_area_below_p05": round(
                100.0 * float(np.sum(elig_w[fin_d & (p_dec < 5.0)])) / total_elig_area,
                2,
            ),
        }

    # Surface L1 SSMI-1 & Deep L4 SSMI-12
    l1_roll1 = compute_day_weighted_rolling_mean(sm_mat["swvl1"], ym_list, 1)
    l1_fit1 = fit_ssmi_empirical_reference(ym_list, l1_roll1[:, elig_idx])
    l1_ev1 = eval_ssmi_empirical_matrix(ym_list, l1_roll1[:, elig_idx], l1_fit1)

    l4_roll12 = compute_day_weighted_rolling_mean(sm_mat["swvl4"], ym_list, 12)
    l4_fit12 = fit_ssmi_empirical_reference(ym_list, l4_roll12[:, elig_idx])
    l4_ev12 = eval_ssmi_empirical_matrix(ym_list, l4_roll12[:, elig_idx], l4_fit12)

    t_ssmi_s = round(time.perf_counter() - t_ssmi0, 2)

    # 4. Save Reference-Only Parameter Artifact + Eval-Only + Combined Archives (6 separate hashes)
    method_fp = compute_ssmi_method_artifact_fingerprint(
        method_id=SSMI_METHOD_EMPIRICAL_GRINGORTEN,
        layer_id="root_zone_0_100cm",
        grid_fingerprint=grid_fp,
    )
    param_npz_path = DR4_DIR / "era5_land_ssmi_rootzone_1991_2020_v1_params.npz"
    np.savez_compressed(param_npz_path, **param_npz_payload)
    canonical_param_sha = compute_true_ssmi_parameter_artifact_sha256(
        rz_window_refs,
        cell_ids=elig_cell_ids,
        layer_id="root_zone_0_100cm",
        reference_input_manifest_sha256=gc["ref_sha"],
        grid_fingerprint=grid_fp,
    )
    eval_npz_path = DR4_DIR / "era5_land_turkiye_ssmi_rootzone_eval_2021_2025.npz"
    np.savez_compressed(
        eval_npz_path,
        ym=np.array([ym_strs[i] for i in np.where(eval_rows)[0]]),
        cell_ids=np.array(all_cell_ids),
        **rz_eval_only_arrays,
    )
    combined_npz_path = DR4_DIR / "era5_land_turkiye_ssmi_rootzone_1989_2025.npz"
    np.savez_compressed(
        combined_npz_path,
        ym=np.array(ym_strs),
        cell_ids=np.array(all_cell_ids),
        grid_fingerprint=np.array(grid_fp),
        **rz_ssmi_arrays,
    )

    hashes = {
        "reference_input_manifest_sha256": hashlib.sha256(
            json.dumps(gc["ref_sha"], sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "evaluation_input_manifest_sha256": hashlib.sha256(
            json.dumps(gc["eval_sha"], sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "method_artifact_sha256": method_fp["method_artifact_sha256"],
        "canonical_parameter_content_sha256": canonical_param_sha,
        "fitted_parameter_npz_file_sha256": streaming_sha256(param_npz_path),
        "evaluation_result_only_sha256": streaming_sha256(eval_npz_path),
        "combined_archive_sha256": streaming_sha256(combined_npz_path),
    }

    # 5. SPI V2 - SPEI V2 - SSMI Comparison & 0-12m Lag-Response (Ref vs Eval)
    spi_npz = np.load(DR2R_SPI_V2_NPZ)
    spei_npz = np.load(DR3R_SPEI_V2_NPZ)
    assert [str(x) for x in spi_npz["ym"].tolist()] == ym_strs
    assert [str(x) for x in spei_npz["ym"].tolist()] == ym_strs
    assert [str(x) for x in spi_npz["cell_ids"].tolist()] == all_cell_ids
    assert [str(x) for x in spei_npz["cell_ids"].tolist()] == all_cell_ids

    def _nat_wmean(mat: np.ndarray) -> np.ndarray:
        sub = mat[:, elig_idx].astype(np.float64)
        fin = np.isfinite(sub)
        ws = np.sum(np.where(fin, elig_w[None, :], 0.0), axis=1)
        return np.where(
            ws > 0.0,
            np.sum(np.where(fin, sub * elig_w[None, :], 0.0), axis=1)
            / np.where(ws > 0.0, ws, 1.0),
            np.nan,
        )

    nat_spi1 = _nat_wmean(spi_npz["spi_1"])
    nat_spi3 = _nat_wmean(spi_npz["spi_3"])
    nat_spi6 = _nat_wmean(spi_npz["spi_6"])
    nat_spei3 = _nat_wmean(spei_npz["spei_3"])
    nat_spei6 = _nat_wmean(spei_npz["spei_6"])
    nat_spei12 = _nat_wmean(spei_npz["spei_12"])

    def _nat_wmean_elig(sub_mat: np.ndarray) -> np.ndarray:
        sub = sub_mat.astype(np.float64)
        fin = np.isfinite(sub)
        ws = np.sum(np.where(fin, elig_w[None, :], 0.0), axis=1)
        return np.where(
            ws > 0.0,
            np.sum(np.where(fin, sub * elig_w[None, :], 0.0), axis=1)
            / np.where(ws > 0.0, ws, 1.0),
            np.nan,
        )

    nat_l1_ssmi1 = _nat_wmean_elig(l1_ev1["ssmi_matrix"])
    nat_rz_ssmi3 = _nat_wmean(rz_ssmi_arrays["ssmi_rz_3"])
    nat_rz_ssmi6 = _nat_wmean(rz_ssmi_arrays["ssmi_rz_6"])
    nat_rz_ssmi12 = _nat_wmean(rz_ssmi_arrays["ssmi_rz_12"])
    nat_l4_ssmi12 = _nat_wmean_elig(l4_ev12["ssmi_matrix"])

    lag_pairs = {
        "SPI1_vs_L1_SSMI1": (nat_spi1, nat_l1_ssmi1),
        "SPI3_vs_RZ_SSMI3": (nat_spi3, nat_rz_ssmi3),
        "SPI6_vs_RZ_SSMI6": (nat_spi6, nat_rz_ssmi6),
        "SPEI3_vs_RZ_SSMI3": (nat_spei3, nat_rz_ssmi3),
        "SPEI6_vs_RZ_SSMI6": (nat_spei6, nat_rz_ssmi6),
        "SPEI12_vs_RZ_SSMI12": (nat_spei12, nat_rz_ssmi12),
        "SPEI12_vs_L4_SSMI12": (nat_spei12, nat_l4_ssmi12),
    }
    spi_spei_ssmi_lag: dict[str, Any] = {}
    for pname, (drv, resp) in lag_pairs.items():
        spi_spei_ssmi_lag[pname] = {
            "reference_1991_2020": compute_lag_response_correlation(
                drv[ref_rows], resp[ref_rows], max_lag_months=12
            ),
            "evaluation_2021_2025": compute_lag_response_correlation(
                drv[eval_rows], resp[eval_rows], max_lag_months=12
            ),
        }

    # 6. Historical Period Analysis (1999-2001, 2006-2009, 2013-2014, 2020-2022, 2023, 2024-2025)
    hist_periods = {
        "1999_2001": (1999, 2001),
        "2006_2009": (2006, 2009),
        "2013_2014": (2013, 2014),
        "2020_2022": (2020, 2022),
        "2023_repaired_wet_check": (2023, 2023),
        "2024_2025": (2024, 2025),
    }
    historical_analysis: dict[str, Any] = {}
    for pk, (y0, y1) in hist_periods.items():
        pm = (years_arr >= y0) & (years_arr <= y1)
        historical_analysis[pk] = {
            "mean_rz_ssmi12": round(float(np.nanmean(nat_rz_ssmi12[pm])), 4),
            "min_rz_ssmi12": round(float(np.nanmin(nat_rz_ssmi12[pm])), 4),
            "mean_l1_ssmi1": round(float(np.nanmean(nat_l1_ssmi1[pm])), 4),
            "mean_l4_ssmi12": round(float(np.nanmean(nat_l4_ssmi12[pm])), 4),
        }

    # 7. Soil Moisture Drought Episodes (Surface L1, Root-Zone 0-100cm, Deep L4)
    ep_rz12 = detect_spi_episodes(
        ym_list,
        [float(v) if np.isfinite(v) else None for v in nat_rz_ssmi12],
        entity_type="NATIONAL",
        entity_id="TR_NATIONAL_ROOT_ZONE_0_100CM",
        window_months=12,
        indicator_id="SSMI",
        source_revision="cds_era5_land_dr4_group_c_v1",
        baseline_id=SSMI_BASELINE_ROOT_ZONE_ID,
        parameter_artifact_id=canonical_param_sha[:16],
    )
    ep_l1 = detect_spi_episodes(
        ym_list,
        [float(v) if np.isfinite(v) else None for v in nat_l1_ssmi1],
        entity_type="NATIONAL",
        entity_id="TR_NATIONAL_SURFACE_L1",
        window_months=1,
        indicator_id="SSMI",
        source_revision="cds_era5_land_dr4_group_c_v1",
        baseline_id=SSMI_BASELINE_SURFACE_L1_ID,
        parameter_artifact_id=canonical_param_sha[:16],
    )
    ep_l4 = detect_spi_episodes(
        ym_list,
        [float(v) if np.isfinite(v) else None for v in nat_l4_ssmi12],
        entity_type="NATIONAL",
        entity_id="TR_NATIONAL_DEEP_L4",
        window_months=12,
        indicator_id="SSMI",
        source_revision="cds_era5_land_dr4_group_c_v1",
        baseline_id=SSMI_BASELINE_DEEP_L4_ID,
        parameter_artifact_id=canonical_param_sha[:16],
    )

    # 8. Dual Spatial Aggregation (81 Provinces & 115 HydroBASINS EU L6)
    prov_dual: list[dict[str, Any]] = []
    for pmeta in geo["provinces"]:
        pid = pmeta["province_id"]
        links = geo["prov_links"].get(pid, [])
        if not links:
            continue
        p_cidx = np.array([lk[0] for lk in links], dtype=np.int32)
        p_w = np.array([lk[1] for lk in links], dtype=np.float64)
        tot_a = float(np.sum(p_w))
        vm = np.array([cells[k]["eligible"] for k in p_cidx], dtype=bool)
        if not np.any(vm):
            continue
        val_a = float(np.sum(p_w[vm]))
        w_v = p_w[vm][None, :]
        # Method A: CELL_INDEX_AREA_WEIGHTED_SUMMARY
        cs12 = rz_ssmi_arrays["ssmi_rz_12"][:, p_cidx[vm]].astype(np.float64)
        fin = np.isfinite(cs12)
        ws = np.sum(np.where(fin, w_v, 0.0), axis=1)
        m_a = np.where(
            ws > 0.0,
            np.sum(np.where(fin, cs12 * w_v, 0.0), axis=1)
            / np.where(ws > 0.0, ws, 1.0),
            np.nan,
        )
        # Method B: AGGREGATED_SOIL_MOISTURE_INDEX
        reg_rz = (
            np.sum(sm_mat["root_zone_0_100cm"][:, p_cidx[vm]] * w_v, axis=1) / val_a
        )
        reg_r12 = compute_day_weighted_rolling_mean(reg_rz[:, None], ym_list, 12)
        rf = fit_ssmi_empirical_reference(ym_list, reg_r12)
        re_ = eval_ssmi_empirical_matrix(ym_list, reg_r12, rf)
        m_b = re_["ssmi_matrix"][:, 0].astype(np.float64)
        prov_dual.append(
            {
                "province_id": pid,
                "province_name": pmeta["province_name"],
                "total_target_area_km2": round(tot_a, 2),
                "valid_data_area_km2": round(val_a, 2),
                "cell_weighted_dec_2025_ssmi12": round(float(m_a[-1]), 4)
                if np.isfinite(m_a[-1])
                else None,
                "agg_sm_dec_2025_ssmi12": round(float(m_b[-1]), 4)
                if np.isfinite(m_b[-1])
                else None,
            }
        )

    basin_dual: list[dict[str, Any]] = []
    for bmeta in geo["basins"]:
        bid = bmeta["hybas_id"]
        links = geo["basin_links"].get(bid, [])
        if not links:
            continue
        b_cidx = np.array([lk[0] for lk in links], dtype=np.int32)
        b_w = np.array([lk[1] for lk in links], dtype=np.float64)
        tot_a = float(np.sum(b_w))
        vm = np.array([cells[k]["eligible"] for k in b_cidx], dtype=bool)
        if not np.any(vm):
            continue
        val_a = float(np.sum(b_w[vm]))
        w_v = b_w[vm][None, :]
        cs12 = rz_ssmi_arrays["ssmi_rz_12"][:, b_cidx[vm]].astype(np.float64)
        fin = np.isfinite(cs12)
        ws = np.sum(np.where(fin, w_v, 0.0), axis=1)
        m_a = np.where(
            ws > 0.0,
            np.sum(np.where(fin, cs12 * w_v, 0.0), axis=1)
            / np.where(ws > 0.0, ws, 1.0),
            np.nan,
        )
        reg_rz = (
            np.sum(sm_mat["root_zone_0_100cm"][:, b_cidx[vm]] * w_v, axis=1) / val_a
        )
        reg_r12 = compute_day_weighted_rolling_mean(reg_rz[:, None], ym_list, 12)
        rf = fit_ssmi_empirical_reference(ym_list, reg_r12)
        re_ = eval_ssmi_empirical_matrix(ym_list, reg_r12, rf)
        m_b = re_["ssmi_matrix"][:, 0].astype(np.float64)
        basin_dual.append(
            {
                "hybas_id": bid,
                "total_target_area_km2": round(tot_a, 2),
                "valid_data_area_km2": round(val_a, 2),
                "cell_weighted_dec_2025_ssmi12": round(float(m_a[-1]), 4)
                if np.isfinite(m_a[-1])
                else None,
                "agg_sm_dec_2025_ssmi12": round(float(m_b[-1]), 4)
                if np.isfinite(m_b[-1])
                else None,
            }
        )

    # 9. ESA CCI Pilot Comparison (if acquired)
    esa_cci_cmp = _evaluate_esa_cci_pilot(
        gc["esa_cci_manifest"], cleaned_3d["swvl1"], gc["lats"], gc["lons"], ym_list
    )

    _, peak_traced = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    disk_bytes = sum(p.stat().st_size for p in DR4_DIR.rglob("*") if p.is_file())

    summary = {
        "ssmi_baseline_root_zone_id": SSMI_BASELINE_ROOT_ZONE_ID,
        "ssmi_method_id": SSMI_METHOD_EMPIRICAL_GRINGORTEN,
        "global_system_baseline_frozen": False,
        "hashes": hashes,
        "per_layer_valid_cells_out_of_8613": per_layer_valid_cells,
        "layer_qc_summaries": layer_qc,
        "layer_climatology_summary": layer_clim_summary,
        "root_zone_total_water_summary": root_zone_water_summary,
        "root_zone_ssmi_window_stats": rz_window_stats,
        "severity_area_dec_2025": severity_area_dec_2025,
        "spi_spei_ssmi_lag_response": spi_spei_ssmi_lag,
        "historical_period_analysis": historical_analysis,
        "episodes_summary": {
            "root_zone_ssmi12_count": len(ep_rz12),
            "root_zone_ssmi12_tail": ep_rz12[-3:],
            "surface_l1_ssmi1_count": len(ep_l1),
            "deep_l4_ssmi12_count": len(ep_l4),
            "deep_l4_ssmi12_tail": ep_l4[-2:],
        },
        "province_count": len(prov_dual),
        "province_sample": prov_dual[:10],
        "basin_count": len(basin_dual),
        "basin_sample": basin_dual[:8],
        "esa_cci_pilot_comparison": esa_cci_cmp,
        "smap_pilot_status": "AUTH_REQUIRED_NOT_ACQUIRED (NASA Earthdata credentials not configured locally; zero credentials fabricated)",
        "performance": {
            "total_elapsed_s": round(time.perf_counter() - t0, 2),
            "ssmi_fit_and_eval_s": t_ssmi_s,
            "os_peak_rss_mib": round(get_os_peak_rss_bytes() / (1024 * 1024), 2),
            "python_traced_peak_mib": round(peak_traced / (1024 * 1024), 2),
            "dr4_disk_bytes": disk_bytes,
            "dr4_disk_mib": round(disk_bytes / (1024 * 1024), 2),
        },
    }
    atomic_write_json(DR4_DIR / "drought4_national_soil_moisture_summary.json", summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    run_dr4_national()
