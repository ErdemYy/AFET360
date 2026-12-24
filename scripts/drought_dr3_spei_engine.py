"""DROUGHT-3 National Evapotranspiration, Climatic Water Balance & SPEI-1..24 Runner.

- Reuses verified DROUGHT-2R V2 repaired 444-month precipitation + DROUGHT-1 t2m + DROUGHT-3 Group B
  (with 2022-09..2024-02 accumulated fluxes sourced strictly from 00:00 UTC).
- Independently verifies per-variable valid land-cell coverage across 8,613 intersecting cells.
- Runs 7-climate-region ET0 pilot (FAO-56 Monthly Approx, Provider PEV, Actual ET, Thornthwaite).
- Computes national D = P - ET0, SPEI-1/3/6/9/12/24 (3-param GLO/Log-Logistic unbiased PWM),
  true reference-only parameter artifacts (5 separate SHA-256 hashes), SPI-SPEI comparison
  against DROUGHT-2R V2 SPI, 81 province & 115 HydroBASINS EU L6 summaries, and SPEI-12 episodes.
- CPU-only <= 2 threads, measures real OS Peak RSS, tracemalloc, elapsed time, and disk.
"""

from __future__ import annotations

from datetime import datetime, timezone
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
from afet360_api.drought.evapotranspiration_spei import (
    ET0_METHOD_FAO56_MONTHLY_APPROX,
    SPEI_BASELINE_FAO56_APPROX_ID,
    SPEI_BASELINE_THORNTHWAITE_ID,
    SPEI_METHOD_LOGLOGISTIC_PWM,
    SPEI_WINDOWS_MONTHS,
    compare_spi_vs_spei,
    compute_climatic_water_balance,
    compute_fao56_et0_daily,
    compute_fao56_et0_monthly_approx_matrix,
    compute_rolling_water_balance_sums,
    compute_thornthwaite_pet_monthly_matrix,
    compute_true_spei_parameter_artifact_sha256,
    convert_era5_land_evap_to_positive_mm_month,
    eval_spei_from_fitted_parameters_matrix,
    fit_loglogistic_pwm_matrix_vectorized,
)
from afet360_api.drought.meteorological_drought import detect_spi_episodes
from scripts.drought_dr2_spi_engine import (
    DR1_ERA5L_DIR,
    SEVEN_REGION_PILOT,
    YEAR_BLOCKS,
    build_turkiye_cell_and_admin_mappings,
    get_os_peak_rss_bytes,
)
from scripts.drought_dr2r_recompute import load_canonical_444m_repaired_tp

DR3_DIR = Path(".local/research/drought/dr3")
DR3_MANIFEST_PATH = DR3_DIR / "drought3_group_b_manifest.json"
DR2R_SPI_V2_NPZ = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR2\.local\research\drought\dr2r\era5_land_turkiye_spi_v2_repaired_1989_2025.npz"
)


def _load_t2m_444m_celsius() -> np.ndarray:
    chunks = []
    for blk_name, _ in YEAR_BLOCKS:
        nc_p = DR1_ERA5L_DIR / f"era5_land_group_a_meteorological_{blk_name}.nc"
        with h5py.File(nc_p, "r") as hf:
            arr = np.asarray(hf["t2m"][:], dtype=np.float64) - 273.15
            chunks.append(arr)
    return np.concatenate(chunks, axis=0)


def _load_group_b_444m(ym_expected: list[tuple[int, int]]) -> dict[str, Any]:
    manifest = json.loads(DR3_MANIFEST_PATH.read_text(encoding="utf-8"))
    state_aids = [
        "group_b_state_1989_1990_warmup",
        "group_b_state_1991_2000_ref1",
        "group_b_state_2001_2010_ref2",
        "group_b_state_2011_2020_ref3",
        "group_b_state_2021_2025_eval",
    ]
    accum_aids = [
        "group_b_accum_1989_1990_warmup",
        "group_b_accum_1991_2000_ref1",
        "group_b_accum_2001_2010_ref2",
        "group_b_accum_2011_2020_ref3",
        "group_b_accum_2021_eval",
        "group_b_accum_2022_01_08_eval",
        "group_b_accum_2022_09_12_00utc_clean",
        "group_b_accum_2023_01_12_00utc_clean",
        "group_b_accum_2024_01_02_00utc_clean",
        "group_b_accum_2024_03_12_eval",
        "group_b_accum_2025_eval",
    ]

    ref_sha: dict[str, str] = {}
    eval_sha: dict[str, str] = {}

    def _assemble(aids: list[str], var_names: tuple[str, ...]) -> dict[str, np.ndarray]:
        by_var: dict[str, list[np.ndarray]] = {v: [] for v in var_names}
        got_ym: list[tuple[int, int]] = []
        for aid in aids:
            meta = manifest[aid]
            nc_p = Path(meta["local_path"])
            sha = streaming_sha256(nc_p)
            if sha != meta["sha256"]:
                raise ValueError(f"SHA mismatch for {aid}")
            if "1989" in aid or "1991" in aid or "2001" in aid or "2011" in aid:
                ref_sha[aid] = sha
            else:
                eval_sha[aid] = sha
            with h5py.File(nc_p, "r") as hf:
                t_key = "valid_time" if "valid_time" in hf else "time"
                raw_t = np.asarray(hf[t_key][:], dtype=np.int64)
                for ts in raw_t.tolist():
                    dt = datetime.fromtimestamp(int(ts), timezone.utc)
                    got_ym.append((dt.year, dt.month))
                for v in var_names:
                    by_var[v].append(np.asarray(hf[v][:], dtype=np.float64))
        if got_ym != ym_expected:
            raise ValueError(
                f"Assembled Group B YM mismatch: {len(got_ym)} vs {len(ym_expected)}"
            )
        return {v: np.concatenate(chunks, axis=0) for v, chunks in by_var.items()}

    state_data = _assemble(state_aids, ("d2m", "sp", "u10", "v10"))
    accum_data = _assemble(accum_aids, ("ssrd", "ssr", "str", "e", "pev"))
    return {
        **state_data,
        **accum_data,
        "reference_sha256": ref_sha,
        "evaluation_sha256": eval_sha,
    }


def run_dr3_national() -> None:
    t0 = time.perf_counter()
    tracemalloc.start()
    DR3_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load repaired V2 precipitation (444m) + Group A t2m + Group B (9 vars)
    prcp_data = load_canonical_444m_repaired_tp()
    ym_list: list[tuple[int, int]] = prcp_data["ym_list"]
    tp_mm: np.ndarray = prcp_data["tp_repaired_mm"]
    t2m_c = _load_t2m_444m_celsius()
    gb = _load_group_b_444m(ym_list)

    # Independent per-variable 444-month valid mask verification
    all_vars_3d = {
        "tp_repaired": tp_mm,
        "t2m": t2m_c,
        "d2m": gb["d2m"] - 273.15,
        "sp": gb["sp"],
        "u10": gb["u10"],
        "v10": gb["v10"],
        "ssrd": gb["ssrd"],
        "ssr": gb["ssr"],
        "str": gb["str"],
        "e": gb["e"],
        "pev": gb["pev"],
    }
    joint_valid_444 = np.ones(tp_mm.shape[1:], dtype=bool)
    for arr in all_vars_3d.values():
        joint_valid_444 &= np.all(np.isfinite(arr), axis=0)

    geo = build_turkiye_cell_and_admin_mappings(
        prcp_data["lats"], prcp_data["lons"], joint_valid_444
    )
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
    cell_lats = np.array([c["lat"] for c in cells], dtype=np.float64)

    per_var_valid_cells: dict[str, int] = {}
    for vn, arr in all_vars_3d.items():
        v_mask = np.all(np.isfinite(arr[:, rows_idx, cols_idx]), axis=0)
        per_var_valid_cells[vn] = int(np.sum(v_mask))

    # Extract (444, 8613) cell matrices
    tp_c = tp_mm[:, rows_idx, cols_idx]
    t2m_m = t2m_c[:, rows_idx, cols_idx]
    d2m_m = (gb["d2m"] - 273.15)[:, rows_idx, cols_idx]
    sp_m = gb["sp"][:, rows_idx, cols_idx]
    u10_m = gb["u10"][:, rows_idx, cols_idx]
    v10_m = gb["v10"][:, rows_idx, cols_idx]
    ssrd_m = gb["ssrd"][:, rows_idx, cols_idx]
    str_m = gb["str"][:, rows_idx, cols_idx]
    e_pos_mm = convert_era5_land_evap_to_positive_mm_month(
        gb["e"][:, rows_idx, cols_idx], ym_list
    )
    pev_pos_mm = convert_era5_land_evap_to_positive_mm_month(
        gb["pev"][:, rows_idx, cols_idx], ym_list
    )

    # 2. Compute ET0 (FAO-56 Monthly Approx) & Exploratory Thornthwaite PET
    et0_res = compute_fao56_et0_monthly_approx_matrix(
        t2m_c=t2m_m,
        d2m_c=d2m_m,
        sp_pa=sp_m,
        u10_ms=u10_m,
        v10_ms=v10_m,
        ssrd_j_m2_day=ssrd_m,
        str_net_j_m2_day=str_m,
        ym_list=ym_list,
    )
    et0_mm = et0_res["et0_mm_month"]
    tw_res = compute_thornthwaite_pet_monthly_matrix(
        t2m_c=t2m_m, lat_deg_vec=cell_lats, ym_list=ym_list
    )
    tw_mm = tw_res["pet_mm_month"]

    # 7-region ET0 pilot (annual mean 1991-2020 mm/yr across all 4 evaporative products)
    years_arr = np.array([y for y, _ in ym_list], dtype=np.int32)
    ref_yr_mask = (years_arr >= 1991) & (years_arr <= 2020)
    pilot_7: dict[str, Any] = {}
    for reg_name, (plat, plon) in SEVEN_REGION_PILOT.items():
        best = min(
            eligible_cells,
            key=lambda c: (c["lat"] - plat) ** 2 + (c["lon"] - plon) ** 2,
        )
        ci = best["cell_idx"]
        pilot_7[reg_name] = {
            "cell_id": best["cell_id"],
            "lat": best["lat"],
            "lon": best["lon"],
            "ref_annual_precip_mm": round(
                float(np.sum(tp_c[ref_yr_mask, ci]) / 30.0), 1
            ),
            "ref_annual_fao56_approx_et0_mm": round(
                float(np.sum(et0_mm[ref_yr_mask, ci]) / 30.0), 1
            ),
            "ref_annual_thornthwaite_pet_mm": round(
                float(np.sum(tw_mm[ref_yr_mask, ci]) / 30.0), 1
            ),
            "ref_annual_era5l_open_water_pev_mm": round(
                float(np.sum(pev_pos_mm[ref_yr_mask, ci]) / 30.0), 1
            ),
            "ref_annual_era5l_actual_et_mm": round(
                float(np.sum(e_pos_mm[ref_yr_mask, ci]) / 30.0), 1
            ),
        }

    # 3. Climatic Water Balance D = P - ET0 (FAO-56 Monthly Approx)
    d_fao56 = compute_climatic_water_balance(tp_c, et0_mm)
    d_tw = compute_climatic_water_balance(tp_c, tw_mm)

    nat_p = np.sum(tp_c[:, elig_idx] * elig_w[None, :], axis=1) / np.sum(elig_w)
    nat_et0 = np.sum(et0_mm[:, elig_idx] * elig_w[None, :], axis=1) / np.sum(elig_w)
    nat_pev = np.sum(pev_pos_mm[:, elig_idx] * elig_w[None, :], axis=1) / np.sum(elig_w)
    nat_aet = np.sum(e_pos_mm[:, elig_idx] * elig_w[None, :], axis=1) / np.sum(elig_w)
    nat_tw = np.sum(tw_mm[:, elig_idx] * elig_w[None, :], axis=1) / np.sum(elig_w)
    nat_d = nat_p - nat_et0

    annual_wb: dict[str, Any] = {
        "normal_1991_2020": {
            "precip_mm": round(float(np.sum(nat_p[ref_yr_mask]) / 30.0), 2),
            "fao56_approx_et0_mm": round(float(np.sum(nat_et0[ref_yr_mask]) / 30.0), 2),
            "thornthwaite_pet_mm": round(float(np.sum(nat_tw[ref_yr_mask]) / 30.0), 2),
            "era5l_open_water_pev_mm": round(
                float(np.sum(nat_pev[ref_yr_mask]) / 30.0), 2
            ),
            "era5l_actual_et_mm": round(float(np.sum(nat_aet[ref_yr_mask]) / 30.0), 2),
            "climatic_water_balance_d_mm": round(
                float(np.sum(nat_d[ref_yr_mask]) / 30.0), 2
            ),
        }
    }
    for yr in (2021, 2022, 2023, 2024, 2025):
        ymask = years_arr == yr
        annual_wb[str(yr)] = {
            "precip_mm": round(float(np.sum(nat_p[ymask])), 2),
            "fao56_approx_et0_mm": round(float(np.sum(nat_et0[ymask])), 2),
            "climatic_water_balance_d_mm": round(float(np.sum(nat_d[ymask])), 2),
        }

    # 4. National SPEI-1/3/6/9/12/24 (FAO-56 Monthly Approx) + SPI-SPEI Comparison
    t_spei0 = time.perf_counter()
    spi_v2_npz = np.load(DR2R_SPI_V2_NPZ)
    window_params: dict[int, dict[str, Any]] = {}
    window_stats: dict[str, Any] = {}
    spi_spei_cmp: dict[str, Any] = {}
    spei_arrays: dict[str, np.ndarray] = {}
    param_npz_payload: dict[str, Any] = {
        "eligible_cell_ids": np.array(elig_cell_ids),
        "grid_fingerprint": np.array(prcp_data["grid_fingerprint"]),
    }

    ref_rows = (years_arr >= 1991) & (years_arr <= 2020)
    eval_rows = (years_arr >= 2021) & (years_arr <= 2025)

    for w in SPEI_WINDOWS_MONTHS:
        roll_d = compute_rolling_water_balance_sums(d_fao56, w)
        fitted = fit_loglogistic_pwm_matrix_vectorized(
            ym_list, roll_d[:, elig_idx], min_valid_samples=24
        )
        evaluated = eval_spei_from_fitted_parameters_matrix(
            ym_list, roll_d[:, elig_idx], fitted
        )
        window_params[w] = fitted
        for pk in ("xi", "alpha", "kappa", "n_total", "fit_valid"):
            param_npz_payload[f"spei{w}_{pk}"] = fitted[pk]

        spei_mat = np.full((n_months, n_cells), np.nan, dtype=np.float32)
        spei_mat[:, elig_idx] = evaluated["spei_matrix"]
        spei_arrays[f"spei_{w}"] = spei_mat

        window_stats[f"SPEI-{w}"] = {
            "candidate_cells": n_cells,
            "eligible_cells": len(eligible_cells),
            "excluded_cells": len(excluded_cells),
            "reference_fits_attempted": len(eligible_cells) * 12,
            "successful_fits": fitted["successful_fits"],
            "failed_fits": fitted["failed_fits"],
            "valid_reference_spei_values": evaluated["valid_reference_spei_values"],
            "valid_evaluation_spei_values": evaluated["valid_evaluation_spei_values"],
            "lower_tail_clipped": evaluated["lower_tail_clipped"],
            "upper_tail_clipped": evaluated["upper_tail_clipped"],
            "out_of_support_count": evaluated["out_of_support_count"],
        }

        spi_w = spi_v2_npz[f"spi_{w}"][:, elig_idx]
        spei_w = evaluated["spei_matrix"]
        spi_spei_cmp[f"W{w}"] = {
            "reference_1991_2020": compare_spi_vs_spei(
                spi_w[ref_rows], spei_w[ref_rows]
            ),
            "evaluation_2021_2025": compare_spi_vs_spei(
                spi_w[eval_rows], spei_w[eval_rows]
            ),
        }

    # Exploratory Thornthwaite SPEI-12 national check (separate baseline!)
    roll_d_tw12 = compute_rolling_water_balance_sums(d_tw, 12)
    tw_fit12 = fit_loglogistic_pwm_matrix_vectorized(ym_list, roll_d_tw12[:, elig_idx])
    tw_eval12 = eval_spei_from_fitted_parameters_matrix(
        ym_list, roll_d_tw12[:, elig_idx], tw_fit12
    )
    t_spei_s = round(time.perf_counter() - t_spei0, 2)

    # Save true reference-only SPEI parameter artifact + evaluation result archive (5 separate hashes)
    ref_manifest_map = {
        **prcp_data["reference_input_manifest_sha256"],
        **gb["reference_sha256"],
    }
    eval_manifest_map = {
        **prcp_data["evaluation_input_manifest_sha256"],
        **gb["evaluation_sha256"],
    }

    param_npz_path = DR3_DIR / "era5_land_spei_fao56_approx_1991_2020_v1_params.npz"
    np.savez_compressed(param_npz_path, **param_npz_payload)
    fitted_param_sha = compute_true_spei_parameter_artifact_sha256(
        window_params,
        cell_ids=elig_cell_ids,
        reference_input_manifest_sha256=ref_manifest_map,
        et0_method_id=ET0_METHOD_FAO56_MONTHLY_APPROX,
        grid_fingerprint=prcp_data["grid_fingerprint"],
    )

    spei_npz_path = DR3_DIR / "era5_land_turkiye_spei_fao56_approx_1989_2025.npz"
    np.savez_compressed(
        spei_npz_path,
        ym=np.array([f"{y:04d}-{m:02d}" for y, m in ym_list]),
        cell_ids=np.array([c["cell_id"] for c in cells]),
        **spei_arrays,
    )
    eval_res_sha = streaming_sha256(spei_npz_path)

    hashes = {
        "reference_input_manifest_sha256": hashlib.sha256(
            json.dumps(ref_manifest_map, sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "et0_method_artifact_sha256": hashlib.sha256(
            f"{ET0_METHOD_FAO56_MONTHLY_APPROX}|{prcp_data['grid_fingerprint']}".encode(
                "utf-8"
            )
        ).hexdigest(),
        "fitted_spei_parameter_artifact_sha256": fitted_param_sha,
        "evaluation_input_manifest_sha256": hashlib.sha256(
            json.dumps(eval_manifest_map, sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "evaluation_result_artifact_sha256": eval_res_sha,
    }

    # National SPEI-12 episodes (aggregated climatic water balance D = P - ET0)
    nat_d12 = compute_rolling_water_balance_sums(nat_d[:, None], 12)
    nat_fit12 = fit_loglogistic_pwm_matrix_vectorized(ym_list, nat_d12)
    nat_ev12 = eval_spei_from_fitted_parameters_matrix(ym_list, nat_d12, nat_fit12)
    nat_spei12_list = [
        float(v) if np.isfinite(v) else None for v in nat_ev12["spei_matrix"][:, 0]
    ]
    nat_ep12 = detect_spi_episodes(
        ym_list,
        nat_spei12_list,
        entity_type="NATIONAL",
        entity_id="TR_NATIONAL_VALID_LAND",
        window_months=12,
        indicator_id="SPEI",
        source_revision="cds_era5_land_dr3_group_b_v1",
        baseline_id=SPEI_BASELINE_FAO56_APPROX_ID,
        parameter_artifact_id=fitted_param_sha[:16],
    )

    # 81 provinces & 115 HydroBASINS EU L6 SPEI-12 summaries
    prov_summaries = []
    for pmeta in geo["provinces"]:
        pid = pmeta["province_id"]
        links = geo["prov_links"].get(pid, [])
        if not links:
            continue
        p_cidx = np.array([lk[0] for lk in links], dtype=np.int32)
        p_w = np.array([lk[1] for lk in links], dtype=np.float64)
        vm = np.array([cells[k]["eligible"] for k in p_cidx], dtype=bool)
        if np.any(vm):
            reg_d = np.sum(d_fao56[:, p_cidx[vm]] * p_w[vm][None, :], axis=1) / np.sum(
                p_w[vm]
            )
            reg_d12 = compute_rolling_water_balance_sums(reg_d[:, None], 12)
            rf = fit_loglogistic_pwm_matrix_vectorized(ym_list, reg_d12)
            re_ = eval_spei_from_fitted_parameters_matrix(ym_list, reg_d12, rf)
            s_vec = re_["spei_matrix"][:, 0]
            eval_v = s_vec[eval_rows]
            eval_fin = eval_v[np.isfinite(eval_v)]
            prov_summaries.append(
                {
                    "province_id": pid,
                    "province_name": pmeta["province_name"],
                    "dec_2025_spei12": round(float(s_vec[-1]), 4)
                    if np.isfinite(s_vec[-1])
                    else None,
                    "eval_2021_2025_min_spei12": round(float(np.min(eval_fin)), 4)
                    if eval_fin.size
                    else None,
                }
            )

    basin_summaries = []
    for bmeta in geo["basins"]:
        bid = bmeta["hybas_id"]
        links = geo["basin_links"].get(bid, [])
        if not links:
            continue
        b_cidx = np.array([lk[0] for lk in links], dtype=np.int32)
        b_w = np.array([lk[1] for lk in links], dtype=np.float64)
        vm = np.array([cells[k]["eligible"] for k in b_cidx], dtype=bool)
        if np.any(vm):
            reg_d = np.sum(d_fao56[:, b_cidx[vm]] * b_w[vm][None, :], axis=1) / np.sum(
                b_w[vm]
            )
            reg_d12 = compute_rolling_water_balance_sums(reg_d[:, None], 12)
            rf = fit_loglogistic_pwm_matrix_vectorized(ym_list, reg_d12)
            re_ = eval_spei_from_fitted_parameters_matrix(ym_list, reg_d12, rf)
            s_vec = re_["spei_matrix"][:, 0]
            basin_summaries.append(
                {
                    "hybas_id": bid,
                    "dec_2025_spei12": round(float(s_vec[-1]), 4)
                    if np.isfinite(s_vec[-1])
                    else None,
                }
            )

    # FAO-56 Example 18 Daily benchmark check
    fao56_ex18 = compute_fao56_et0_daily(
        tmax_c=21.5,
        tmin_c=12.3,
        rh_max_pct=84.0,
        rh_min_pct=63.0,
        u10_ms=2.78,
        sunshine_hours=9.25,
        lat_deg=50.80,
        elevation_m=100.0,
        doy=187,
    )

    _, peak_traced = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    disk_bytes = sum(p.stat().st_size for p in DR3_DIR.rglob("*") if p.is_file())

    summary = {
        "spei_baseline_id": SPEI_BASELINE_FAO56_APPROX_ID,
        "thornthwaite_exploratory_baseline_id": SPEI_BASELINE_THORNTHWAITE_ID,
        "et0_method_id": ET0_METHOD_FAO56_MONTHLY_APPROX,
        "spei_method_id": SPEI_METHOD_LOGLOGISTIC_PWM,
        "global_system_baseline_frozen": False,
        "hashes": hashes,
        "per_variable_valid_cells_out_of_8613": per_var_valid_cells,
        "joint_eligible_cells": len(eligible_cells),
        "joint_excluded_cells": len(excluded_cells),
        "fao56_example18_daily_check": fao56_ex18,
        "pilot_7_regions_annual_means_mm": pilot_7,
        "annual_national_water_balance_mm": annual_wb,
        "window_stats": window_stats,
        "thornthwaite_spei12_stats": {
            "successful_fits": tw_fit12["successful_fits"],
            "failed_fits": tw_fit12["failed_fits"],
            "out_of_support_count": tw_eval12["out_of_support_count"],
        },
        "spi_vs_spei_comparison": spi_spei_cmp,
        "national_spei12_episodes": nat_ep12,
        "province_count": len(prov_summaries),
        "province_sample": prov_summaries[:8],
        "basin_count": len(basin_summaries),
        "basin_sample": basin_summaries[:8],
        "performance": {
            "total_elapsed_s": round(time.perf_counter() - t0, 2),
            "spei_fit_and_eval_s": t_spei_s,
            "os_peak_rss_mib": round(get_os_peak_rss_bytes() / (1024 * 1024), 2),
            "python_traced_peak_mib": round(peak_traced / (1024 * 1024), 2),
            "dr3_disk_bytes": disk_bytes,
            "dr3_disk_mib": round(disk_bytes / (1024 * 1024), 2),
        },
    }
    atomic_write_json(DR3_DIR / "drought3_national_spei_summary.json", summary)
    print(
        json.dumps(
            {
                "spei_baseline_id": summary["spei_baseline_id"],
                "hashes": hashes,
                "joint_eligible_cells": len(eligible_cells),
                "annual_national_water_balance_mm": annual_wb,
                "window_stats": window_stats,
                "spi_vs_spei_comparison": spi_spei_cmp,
                "national_spei12_episodes_count": len(nat_ep12),
                "national_spei12_episodes_tail": nat_ep12[-3:],
                "province_count": len(prov_summaries),
                "basin_count": len(basin_summaries),
                "performance": summary["performance"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    run_dr3_national()
