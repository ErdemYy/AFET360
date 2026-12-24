"""DROUGHT-3R Hardened National Evapotranspiration, Climatic Water Balance & SPEI-1..24 Runner.

DROUGHT-3R QA Hardening:
- Strict reference/evaluation leakage isolation: reference fitting mask is derived ONLY from
  static geography + 1989-2020 inputs for the specific method (FAO-56 8 inputs vs Thornthwaite 2 inputs).
  2021-2025 availability and auxiliary variables (e, pev, ssr) NEVER alter reference fitting cells/params/hashes.
- Hardened CF NetCDF reader for t2m and all Group B files (SHA-256, CF time units/calendar, UTC timestamps,
  scale_factor/add_offset, _FillValue/missing_value, dimension order, lat/lon monotonicity, grid_fingerprint,
  duplicate/missing month, and provider known-issue verification).
- True t2m SHA-256 included in reference/evaluation input manifests; genuine ET0 method artifact SHA-256;
  separate fitted_parameter_npz_file_sha256, canonical_parameter_content_sha256,
  evaluation_result_only_sha256, and combined_archive_sha256. V1 artifacts preserved untouched (V2 emitted).
- Explicit cell_id, grid_fingerprint, and YYYY-MM parity assertion before SPI V2 vs SPEI comparison.
- Full 8-category Out-of-Support & tail breakdown + seasonal & province geographic OOS distribution.
- Dual independent regional aggregation for all 81 provinces & 115 HydroBASINS EU L6:
  (A) CELL_SPEI_AREA_WEIGHTED_SUMMARY and (B) AGGREGATED_WATER_BALANCE_SPEI,
  with full 444-month SPEI-12 time series + 6-window regional summaries persisted.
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
    SPEI_BASELINE_FAO56_APPROX_V2_ID,
    SPEI_WINDOWS_MONTHS,
    compare_spi_vs_spei,
    compute_climatic_water_balance,
    compute_et0_method_artifact_fingerprint,
    compute_fao56_et0_monthly_approx_matrix,
    compute_rolling_water_balance_sums,
    compute_true_spei_parameter_artifact_sha256,
    eval_spei_from_fitted_parameters_matrix,
    fit_loglogistic_pwm_matrix_vectorized,
)
from afet360_api.drought.meteorological_drought import detect_spi_episodes
from afet360_api.drought.national_data import compute_grid_fingerprint
from afet360_api.drought.source_issues import (
    RepairEvidenceRecord,
    check_known_provider_issues,
)
from scripts.drought_dr2_spi_engine import (
    DR1_ERA5L_DIR,
    YEAR_BLOCKS,
    build_turkiye_cell_and_admin_mappings,
    get_os_peak_rss_bytes,
)
from scripts.drought_dr2r_recompute import (
    DR1_MANIFEST_PATH,
    load_canonical_444m_repaired_tp,
)

DR3_DIR = Path(".local/research/drought/dr3")
DR3_MANIFEST_PATH = DR3_DIR / "drought3_group_b_manifest.json"
DR2R_SPI_V2_NPZ = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR2\.local\research\drought\dr2r\era5_land_turkiye_spi_v2_repaired_1989_2025.npz"
)


def _decode_attr_str(val: Any) -> str:
    if isinstance(val, bytes):
        return val.decode("utf-8", errors="replace")
    return str(val)


def _read_verified_nc_vars(
    nc_path: Path,
    *,
    var_names: tuple[str, ...],
    expected_sha256: str,
    expected_ym: list[tuple[int, int]],
    expected_grid_fp: str,
    product_type: str,
) -> dict[str, Any]:
    """Hardened CF NetCDF reader: SHA-256, CF time/calendar, UTC, scale/offset, FillValue, dims, grid parity."""
    actual_sha = streaming_sha256(nc_path)
    if actual_sha != expected_sha256:
        raise ValueError(
            f"SHA-256 mismatch for {nc_path.name}: {actual_sha} != {expected_sha256}"
        )

    out_vars: dict[str, np.ndarray] = {}
    with h5py.File(nc_path, "r") as hf:
        t_key = "valid_time" if "valid_time" in hf else "time"
        if t_key not in hf:
            raise ValueError(f"Missing time coordinate in {nc_path.name}")
        t_ds = hf[t_key]
        t_units = _decode_attr_str(t_ds.attrs.get("units", "seconds since 1970-01-01"))
        t_cal = _decode_attr_str(t_ds.attrs.get("calendar", "proleptic_gregorian"))
        if "1970-01-01" not in t_units or "second" not in t_units.lower():
            raise ValueError(f"Unsupported CF time units in {nc_path.name}: {t_units}")
        if t_cal.lower() not in {"proleptic_gregorian", "standard", "gregorian"}:
            raise ValueError(f"Unsupported CF calendar in {nc_path.name}: {t_cal}")

        raw_t = np.asarray(t_ds[:], dtype=np.int64)
        ym_list = [
            (
                datetime.fromtimestamp(int(ts), timezone.utc).year,
                datetime.fromtimestamp(int(ts), timezone.utc).month,
            )
            for ts in raw_t.tolist()
        ]
        if len(set(ym_list)) != len(ym_list):
            raise ValueError(f"Duplicate timestamps in {nc_path.name}")
        if ym_list != expected_ym:
            raise ValueError(
                f"Decoded UTC YYYY-MM mismatch in {nc_path.name}: got {len(ym_list)} months, expected {len(expected_ym)}"
            )

        lats = np.asarray(hf["latitude"][:], dtype=np.float64)
        lons = np.asarray(hf["longitude"][:], dtype=np.float64)
        if not (np.all(np.diff(lats) < 0) or np.all(np.diff(lats) > 0)):
            raise ValueError(f"Non-monotonic latitude in {nc_path.name}")
        if not np.all(np.diff(lons) > 0):
            raise ValueError(f"Non-monotonic longitude in {nc_path.name}")

        grid_fp = compute_grid_fingerprint(lats.tolist(), lons.tolist())
        if grid_fp != expected_grid_fp:
            raise ValueError(
                f"Grid fingerprint mismatch in {nc_path.name}: {grid_fp} != {expected_grid_fp}"
            )

        expected_shape = (len(expected_ym), lats.size, lons.size)
        for v in var_names:
            if v not in hf:
                raise ValueError(f"Missing variable '{v}' in {nc_path.name}")
            ds = hf[v]
            if tuple(ds.shape) != expected_shape:
                raise ValueError(
                    f"Shape mismatch for '{v}' in {nc_path.name}: {ds.shape} != {expected_shape}"
                )
            arr = np.asarray(ds[:], dtype=np.float64)
            for fk in ("_FillValue", "missing_value"):
                if fk in ds.attrs:
                    fv = float(np.asarray(ds.attrs[fk]).flat[0])
                    if np.isfinite(fv):
                        arr = np.where(arr == fv, np.nan, arr)
            if "scale_factor" in ds.attrs:
                arr = arr * float(np.asarray(ds.attrs["scale_factor"]).flat[0])
            if "add_offset" in ds.attrs:
                arr = arr + float(np.asarray(ds.attrs["add_offset"]).flat[0])
            out_vars[v] = arr

    return {
        "sha256": actual_sha,
        "ym_list": ym_list,
        "grid_fingerprint": grid_fp,
        "product_type": product_type,
        "vars": out_vars,
    }


def _load_verified_t2m_444m(
    expected_grid_fp: str,
) -> tuple[np.ndarray, dict[str, str], dict[str, str]]:
    """Load and CF-verify Group A t2m with real DR1 manifest SHA-256 split into ref vs eval."""
    dr1_manifest = json.loads(DR1_MANIFEST_PATH.read_text(encoding="utf-8"))
    chunks: list[np.ndarray] = []
    ref_sha: dict[str, str] = {}
    eval_sha: dict[str, str] = {}
    for blk_name, yrs in YEAR_BLOCKS:
        aid = f"era5_land_group_a_meteorological_{blk_name}"
        exp_ym = [(int(y), m) for y in yrs for m in range(1, 13)]
        nc_p = DR1_ERA5L_DIR / f"{aid}.nc"
        rec = _read_verified_nc_vars(
            nc_p,
            var_names=("t2m",),
            expected_sha256=dr1_manifest[aid]["sha256"],
            expected_ym=exp_ym,
            expected_grid_fp=expected_grid_fp,
            product_type="monthly_averaged_reanalysis",
        )
        chunks.append(rec["vars"]["t2m"] - 273.15)
        if blk_name != "2021_2025_eval":
            ref_sha[f"{aid}::t2m"] = rec["sha256"]
        else:
            eval_sha[f"{aid}::t2m"] = rec["sha256"]
    return np.concatenate(chunks, axis=0), ref_sha, eval_sha


def _expand_ym_range(ym_range: str) -> list[tuple[int, int]]:
    s_part, e_part = ym_range.split("..")
    sy, sm = int(s_part.split("-")[0]), int(s_part.split("-")[1])
    ey, em = int(e_part.split("-")[0]), int(e_part.split("-")[1])
    res: list[tuple[int, int]] = []
    y, m = sy, sm
    while (y, m) <= (ey, em):
        res.append((y, m))
        m += 1
        if m > 12:
            m = 1
            y += 1
    return res


def _load_verified_group_b_444m(
    ym_expected: list[tuple[int, int]],
    expected_grid_fp: str,
) -> dict[str, Any]:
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
        repair_ev_by_var: dict[str, list[RepairEvidenceRecord]] = {
            v: [] for v in var_names
        }
        for aid in aids:
            meta = manifest[aid]
            exp_ym = _expand_ym_range(meta["expected_ym_range"])
            rec = _read_verified_nc_vars(
                Path(meta["local_path"]),
                var_names=var_names,
                expected_sha256=meta["sha256"],
                expected_ym=exp_ym,
                expected_grid_fp=expected_grid_fp,
                product_type=meta["product_type"],
            )
            if "1989" in aid or "1991" in aid or "2001" in aid or "2011" in aid:
                ref_sha[aid] = rec["sha256"]
            else:
                eval_sha[aid] = rec["sha256"]
            got_ym.extend(rec["ym_list"])
            for v in var_names:
                by_var[v].append(rec["vars"][v])
                if meta["product_type"] == "monthly_averaged_reanalysis_by_hour_of_day":
                    for y, m in rec["ym_list"]:
                        repair_ev_by_var[v].append(
                            RepairEvidenceRecord(
                                provider="ECMWF / Copernicus CDS",
                                dataset_id="reanalysis-era5-land-monthly-means",
                                product_type="monthly_averaged_reanalysis_by_hour_of_day",
                                variable_id=v,
                                ym=f"{y:04d}-{m:02d}",
                                time_utc="00:00",
                                sha256_hex=rec["sha256"],
                                canonical_manifest_id="drought3_group_b_manifest_v1",
                                grid_fingerprint=expected_grid_fp,
                                qa_result="PASS",
                                source_revision=aid,
                            )
                        )
        if got_ym != ym_expected:
            raise ValueError(
                f"Assembled Group B YM mismatch: {len(got_ym)} vs {len(ym_expected)}"
            )
        # Verify ECMWF known-issue eligibility for accumulated fluxes
        if "ssrd" in var_names:
            for v in var_names:
                ki = check_known_provider_issues(
                    dataset_id="reanalysis-era5-land-monthly-means",
                    product_type="monthly_averaged_reanalysis",
                    variable=v,
                    ym_list=got_ym,
                    repair_evidence=repair_ev_by_var[v],
                )
                if not ki["eligible_for_spi_evaluation"]:
                    raise ValueError(
                        f"Known provider issue guard failed for Group B '{v}': {ki}"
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


def run_dr3r_national() -> None:
    t0 = time.perf_counter()
    tracemalloc.start()
    DR3_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load & CF-verify V2 precipitation + Group A t2m + Group B (9 vars)
    prcp_data = load_canonical_444m_repaired_tp()
    ym_list: list[tuple[int, int]] = prcp_data["ym_list"]
    ym_strs = [f"{y:04d}-{m:02d}" for y, m in ym_list]
    grid_fp: str = prcp_data["grid_fingerprint"]
    tp_mm: np.ndarray = prcp_data["tp_repaired_mm"]
    t2m_c, t2m_ref_sha, t2m_eval_sha = _load_verified_t2m_444m(grid_fp)
    gb = _load_verified_group_b_444m(ym_list, grid_fp)

    years_arr = np.array([y for y, _ in ym_list], dtype=np.int32)
    months_arr = np.array([m for _, m in ym_list], dtype=np.int32)
    warmup_ref_rows = years_arr <= 2020
    ref_rows = (years_arr >= 1991) & (years_arr <= 2020)
    eval_rows = (years_arr >= 2021) & (years_arr <= 2025)

    # 2. STRICT ZERO-LEAKAGE MASK SEPARATION (Section 4)
    # FAO-56 SPEI reference mask depends ONLY on 1989-2020 and ONLY on the 8 FAO-56 inputs (NEVER e/pev/ssr, NEVER 2021-2025!)
    fao56_vars_3d = {
        "tp_repaired": tp_mm,
        "t2m": t2m_c,
        "d2m": gb["d2m"] - 273.15,
        "sp": gb["sp"],
        "u10": gb["u10"],
        "v10": gb["v10"],
        "ssrd": gb["ssrd"],
        "str": gb["str"],
    }
    aux_vars_3d = {
        "ssr": gb["ssr"],
        "e": gb["e"],
        "pev": gb["pev"],
    }

    fao56_ref_valid_2d = np.ones(tp_mm.shape[1:], dtype=bool)
    for arr in fao56_vars_3d.values():
        fao56_ref_valid_2d &= np.all(np.isfinite(arr[warmup_ref_rows]), axis=0)

    fao56_eval_valid_2d = np.ones(tp_mm.shape[1:], dtype=bool)
    for arr in fao56_vars_3d.values():
        fao56_eval_valid_2d &= np.all(np.isfinite(arr[eval_rows]), axis=0)

    tw_ref_valid_2d = np.all(np.isfinite(tp_mm[warmup_ref_rows]), axis=0) & np.all(
        np.isfinite(t2m_c[warmup_ref_rows]), axis=0
    )

    geo = build_turkiye_cell_and_admin_mappings(
        prcp_data["lats"], prcp_data["lons"], fao56_ref_valid_2d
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
    all_cell_ids = [c["cell_id"] for c in cells]

    mask_separation_summary = {
        "static_intersecting_cells": n_cells,
        "fao56_warmup_ref_1989_2020_eligible_cells": len(eligible_cells),
        "fao56_warmup_ref_excluded_cells": len(excluded_cells),
        "fao56_eval_2021_2025_available_cells": int(
            np.sum(fao56_eval_valid_2d[rows_idx, cols_idx])
        ),
        "thornthwaite_warmup_ref_eligible_cells": int(
            np.sum(tw_ref_valid_2d[rows_idx, cols_idx])
        ),
        "aux_pev_e_ssr_excluded_from_spei_ref_mask": True,
        "eval_2021_2025_excluded_from_spei_ref_mask": True,
    }

    per_var_valid_cells: dict[str, dict[str, int]] = {}
    for vn, arr in {**fao56_vars_3d, **aux_vars_3d}.items():
        sub = arr[:, rows_idx, cols_idx]
        per_var_valid_cells[vn] = {
            "ref_1989_2020_valid_cells": int(
                np.sum(np.all(np.isfinite(sub[warmup_ref_rows]), axis=0))
            ),
            "eval_2021_2025_valid_cells": int(
                np.sum(np.all(np.isfinite(sub[eval_rows]), axis=0))
            ),
        }

    # Extract (444, 8613) cell matrices
    tp_c = tp_mm[:, rows_idx, cols_idx]
    t2m_m = t2m_c[:, rows_idx, cols_idx]
    d2m_m = (gb["d2m"] - 273.15)[:, rows_idx, cols_idx]
    sp_m = gb["sp"][:, rows_idx, cols_idx]
    u10_m = gb["u10"][:, rows_idx, cols_idx]
    v10_m = gb["v10"][:, rows_idx, cols_idx]
    ssrd_m = gb["ssrd"][:, rows_idx, cols_idx]
    str_m = gb["str"][:, rows_idx, cols_idx]

    # 3. Compute Hardened ET0 (with QC flags)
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
    d_fao56 = compute_climatic_water_balance(tp_c, et0_mm)

    # 4. SPI V2 Parity Verification BEFORE comparison (Section 6)
    spi_v2_npz = np.load(DR2R_SPI_V2_NPZ)
    spi_ym = [str(x) for x in spi_v2_npz["ym"].tolist()]
    spi_cids = [str(x) for x in spi_v2_npz["cell_ids"].tolist()]
    if spi_ym != ym_strs:
        raise ValueError("SPI V2 vs SPEI YYYY-MM parity mismatch!")
    if spi_cids != all_cell_ids:
        raise ValueError("SPI V2 vs SPEI cell_id ordering parity mismatch!")
    if "grid_fingerprint" in spi_v2_npz:
        spi_gfp = str(spi_v2_npz["grid_fingerprint"].item())
        if spi_gfp != grid_fp:
            raise ValueError(f"SPI V2 vs SPEI grid_fingerprint mismatch: {spi_gfp}")
    spi_parity_verified = {
        "ym_parity_pass": True,
        "cell_id_order_parity_pass": True,
        "grid_fingerprint": grid_fp,
        "common_cell_count": len(all_cell_ids),
        "common_month_count": len(ym_strs),
    }

    # 5. National SPEI-1..24 + 8-category OOS breakdown + Geographic & Seasonal OOS
    t_spei0 = time.perf_counter()
    window_params: dict[int, dict[str, Any]] = {}
    window_stats: dict[str, Any] = {}
    spi_spei_cmp: dict[str, Any] = {}
    spei_arrays: dict[str, np.ndarray] = {}
    spei_eval_only_arrays: dict[str, np.ndarray] = {}
    param_npz_payload: dict[str, Any] = {
        "eligible_cell_ids": np.array(elig_cell_ids),
        "grid_fingerprint": np.array(grid_fp),
    }

    # Build seasonal + province lookup for OOS distribution
    oos_by_season: dict[str, int] = {"DJF": 0, "MAM": 0, "JJA": 0, "SON": 0}
    season_map = {
        12: "DJF",
        1: "DJF",
        2: "DJF",
        3: "MAM",
        4: "MAM",
        5: "MAM",
        6: "JJA",
        7: "JJA",
        8: "JJA",
        9: "SON",
        10: "SON",
        11: "SON",
    }
    elig_oos_per_cell = np.zeros(len(eligible_cells), dtype=np.int64)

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
        spei_eval_only_arrays[f"spei_{w}_eval_2021_2025"] = spei_mat[eval_rows, :]

        # Accumulate seasonal and spatial OOS counts
        oos_m = evaluated["oos_mask"]
        elig_oos_per_cell += np.sum(oos_m, axis=0)
        for mi_idx, mo_num in enumerate(months_arr.tolist()):
            c_oos = int(np.sum(oos_m[mi_idx]))
            if c_oos > 0:
                oos_by_season[season_map[mo_num]] += c_oos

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
            "ref_lower_out_of_support": evaluated["ref_lower_out_of_support"],
            "ref_upper_out_of_support": evaluated["ref_upper_out_of_support"],
            "eval_lower_out_of_support": evaluated["eval_lower_out_of_support"],
            "eval_upper_out_of_support": evaluated["eval_upper_out_of_support"],
            "missing_input_count": evaluated["missing_input_count"],
            "failed_fit_withheld_count": evaluated["failed_fit_withheld_count"],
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

    # Map total OOS counts across all 6 windows to provinces
    elig_idx_to_pos = {int(ci): pos for pos, ci in enumerate(elig_idx.tolist())}
    prov_oos_counts: list[dict[str, Any]] = []
    for pmeta in geo["provinces"]:
        pid = pmeta["province_id"]
        links = geo["prov_links"].get(pid, [])
        tot_p_oos = sum(
            int(elig_oos_per_cell[elig_idx_to_pos[lk[0]]])
            for lk in links
            if lk[0] in elig_idx_to_pos
        )
        if tot_p_oos > 0:
            prov_oos_counts.append(
                {
                    "province_id": pid,
                    "province_name": pmeta["province_name"],
                    "total_oos_across_6_windows": tot_p_oos,
                }
            )
    prov_oos_counts.sort(key=lambda r: r["total_oos_across_6_windows"], reverse=True)

    # 6. Save V2 Artifacts with Full Hash Separation (V1 untouched!)
    ref_manifest_map = {
        **prcp_data["reference_input_manifest_sha256"],
        **t2m_ref_sha,
        **gb["reference_sha256"],
    }
    eval_manifest_map = {
        **prcp_data["evaluation_input_manifest_sha256"],
        **t2m_eval_sha,
        **gb["evaluation_sha256"],
    }

    et0_artifact = compute_et0_method_artifact_fingerprint(
        method_id=ET0_METHOD_FAO56_MONTHLY_APPROX,
        grid_fingerprint=grid_fp,
        input_provenance={**ref_manifest_map, **eval_manifest_map},
    )

    param_v2_path = DR3_DIR / "era5_land_spei_fao56_approx_1991_2020_v2_params.npz"
    np.savez_compressed(param_v2_path, **param_npz_payload)
    fitted_param_npz_sha = streaming_sha256(param_v2_path)
    canonical_param_sha = compute_true_spei_parameter_artifact_sha256(
        window_params,
        cell_ids=elig_cell_ids,
        reference_input_manifest_sha256=ref_manifest_map,
        et0_method_id=ET0_METHOD_FAO56_MONTHLY_APPROX,
        grid_fingerprint=grid_fp,
    )

    eval_only_v2_path = (
        DR3_DIR / "era5_land_turkiye_spei_fao56_approx_v2_eval_2021_2025.npz"
    )
    np.savez_compressed(
        eval_only_v2_path,
        ym=np.array([ym_strs[i] for i in np.where(eval_rows)[0]]),
        cell_ids=np.array(all_cell_ids),
        **spei_eval_only_arrays,
    )
    eval_only_sha = streaming_sha256(eval_only_v2_path)

    combined_v2_path = DR3_DIR / "era5_land_turkiye_spei_fao56_approx_v2_1989_2025.npz"
    np.savez_compressed(
        combined_v2_path,
        ym=np.array(ym_strs),
        cell_ids=np.array(all_cell_ids),
        grid_fingerprint=np.array(grid_fp),
        **spei_arrays,
    )
    combined_sha = streaming_sha256(combined_v2_path)

    hashes = {
        "reference_input_manifest_sha256": hashlib.sha256(
            json.dumps(ref_manifest_map, sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "et0_method_artifact_sha256": et0_artifact["et0_method_artifact_sha256"],
        "et0_implementation_code_sha256": et0_artifact["descriptor"][
            "implementation_code_sha256"
        ],
        "canonical_parameter_content_sha256": canonical_param_sha,
        "fitted_parameter_npz_file_sha256": fitted_param_npz_sha,
        "evaluation_input_manifest_sha256": hashlib.sha256(
            json.dumps(eval_manifest_map, sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "evaluation_result_only_sha256": eval_only_sha,
        "combined_archive_sha256": combined_sha,
    }

    # 7. DUAL INDEPENDENT SPATIAL AGGREGATION (Section 9)
    # Method A: CELL_SPEI_AREA_WEIGHTED_SUMMARY
    # Method B: AGGREGATED_WATER_BALANCE_SPEI (area-weighted D -> regional GLO fit)
    prov_ids = [p["province_id"] for p in geo["provinces"]]
    basin_ids = [b["hybas_id"] for b in geo["basins"]]

    prov_cell_spei12_ts = np.full((n_months, len(prov_ids)), np.nan, dtype=np.float32)
    prov_agg_spei12_ts = np.full((n_months, len(prov_ids)), np.nan, dtype=np.float32)
    basin_cell_spei12_ts = np.full((n_months, len(basin_ids)), np.nan, dtype=np.float32)
    basin_agg_spei12_ts = np.full((n_months, len(basin_ids)), np.nan, dtype=np.float32)

    prov_dual_comparison: list[dict[str, Any]] = []
    for idx_p, pmeta in enumerate(geo["provinces"]):
        pid = pmeta["province_id"]
        links = geo["prov_links"].get(pid, [])
        if not links:
            continue
        p_cidx = np.array([lk[0] for lk in links], dtype=np.int32)
        p_w = np.array([lk[1] for lk in links], dtype=np.float64)
        total_area = float(np.sum(p_w))
        vm = np.array([cells[k]["eligible"] for k in p_cidx], dtype=bool)
        valid_area = float(np.sum(p_w[vm])) if np.any(vm) else 0.0
        if not np.any(vm):
            continue

        # Method A: CELL_SPEI_AREA_WEIGHTED_SUMMARY (using cell-level SPEI-12)
        cell_s12 = spei_arrays["spei_12"][:, p_cidx[vm]].astype(np.float64)
        w_v = p_w[vm][None, :]
        fin_m = np.isfinite(cell_s12)
        w_sum = np.sum(np.where(fin_m, w_v, 0.0), axis=1)
        s_cell_mean = np.where(
            w_sum > 0.0,
            np.sum(np.where(fin_m, cell_s12 * w_v, 0.0), axis=1)
            / np.where(w_sum > 0.0, w_sum, 1.0),
            np.nan,
        )
        prov_cell_spei12_ts[:, idx_p] = s_cell_mean.astype(np.float32)

        # Method B: AGGREGATED_WATER_BALANCE_SPEI (valid-area-weighted regional D -> regional GLO fit)
        d_sub = d_fao56[:, p_cidx[vm]]
        d_fin = np.isfinite(d_sub)
        d_wsum = np.sum(np.where(d_fin, w_v, 0.0), axis=1)
        reg_d = np.where(
            d_wsum >= 0.80 * valid_area,
            np.sum(np.where(d_fin, d_sub * w_v, 0.0), axis=1)
            / np.where(d_wsum > 0.0, d_wsum, 1.0),
            np.nan,
        )
        reg_d12 = compute_rolling_water_balance_sums(reg_d[:, None], 12)
        rf = fit_loglogistic_pwm_matrix_vectorized(ym_list, reg_d12)
        re_ = eval_spei_from_fitted_parameters_matrix(ym_list, reg_d12, rf)
        s_agg = re_["spei_matrix"][:, 0].astype(np.float64)
        prov_agg_spei12_ts[:, idx_p] = s_agg.astype(np.float32)

        fin_both = np.isfinite(s_cell_mean[eval_rows]) & np.isfinite(s_agg[eval_rows])
        max_abs_diff = (
            round(
                float(
                    np.max(
                        np.abs(
                            s_cell_mean[eval_rows][fin_both]
                            - s_agg[eval_rows][fin_both]
                        )
                    )
                ),
                4,
            )
            if np.any(fin_both)
            else None
        )
        prov_dual_comparison.append(
            {
                "province_id": pid,
                "province_name": pmeta["province_name"],
                "total_target_area_km2": round(total_area, 2),
                "valid_data_area_km2": round(valid_area, 2),
                "cell_weighted_dec_2025_spei12": round(float(s_cell_mean[-1]), 4)
                if np.isfinite(s_cell_mean[-1])
                else None,
                "agg_wb_dec_2025_spei12": round(float(s_agg[-1]), 4)
                if np.isfinite(s_agg[-1])
                else None,
                "eval_2021_2025_max_abs_method_diff": max_abs_diff,
            }
        )

    for idx_b, bmeta in enumerate(geo["basins"]):
        bid = bmeta["hybas_id"]
        links = geo["basin_links"].get(bid, [])
        if not links:
            continue
        b_cidx = np.array([lk[0] for lk in links], dtype=np.int32)
        b_w = np.array([lk[1] for lk in links], dtype=np.float64)
        vm = np.array([cells[k]["eligible"] for k in b_cidx], dtype=bool)
        if not np.any(vm):
            continue
        w_v = b_w[vm][None, :]
        valid_area = float(np.sum(b_w[vm]))
        cell_s12 = spei_arrays["spei_12"][:, b_cidx[vm]].astype(np.float64)
        fin_m = np.isfinite(cell_s12)
        w_sum = np.sum(np.where(fin_m, w_v, 0.0), axis=1)
        basin_cell_spei12_ts[:, idx_b] = np.where(
            w_sum > 0.0,
            np.sum(np.where(fin_m, cell_s12 * w_v, 0.0), axis=1)
            / np.where(w_sum > 0.0, w_sum, 1.0),
            np.nan,
        ).astype(np.float32)

        d_sub = d_fao56[:, b_cidx[vm]]
        d_fin = np.isfinite(d_sub)
        d_wsum = np.sum(np.where(d_fin, w_v, 0.0), axis=1)
        reg_d = np.where(
            d_wsum >= 0.80 * valid_area,
            np.sum(np.where(d_fin, d_sub * w_v, 0.0), axis=1)
            / np.where(d_wsum > 0.0, d_wsum, 1.0),
            np.nan,
        )
        reg_d12 = compute_rolling_water_balance_sums(reg_d[:, None], 12)
        rf = fit_loglogistic_pwm_matrix_vectorized(ym_list, reg_d12)
        re_ = eval_spei_from_fitted_parameters_matrix(ym_list, reg_d12, rf)
        basin_agg_spei12_ts[:, idx_b] = re_["spei_matrix"][:, 0]

    # Persist full 444-month regional SPEI-12 time series for both methods
    regional_ts_path = DR3_DIR / "drought3r_regional_spei_timeseries.npz"
    np.savez_compressed(
        regional_ts_path,
        ym=np.array(ym_strs),
        province_ids=np.array(prov_ids),
        basin_ids=np.array(basin_ids),
        province_cell_spei_area_weighted_spei12=prov_cell_spei12_ts,
        province_aggregated_wb_spei12=prov_agg_spei12_ts,
        basin_cell_spei_area_weighted_spei12=basin_cell_spei12_ts,
        basin_aggregated_wb_spei12=basin_agg_spei12_ts,
    )
    regional_ts_sha = streaming_sha256(regional_ts_path)

    # 6-window national dual-method comparison (CELL_SPEI_AREA_WEIGHTED vs AGGREGATED_WB_SPEI)
    nat_d_sub = d_fao56[:, elig_idx]
    nat_d_fin = np.isfinite(nat_d_sub)
    nat_tot_w = float(np.sum(elig_w))
    nat_d_wsum = np.sum(np.where(nat_d_fin, elig_w[None, :], 0.0), axis=1)
    nat_d = np.where(
        nat_d_wsum >= 0.80 * nat_tot_w,
        np.sum(np.where(nat_d_fin, nat_d_sub * elig_w[None, :], 0.0), axis=1)
        / np.where(nat_d_wsum > 0.0, nat_d_wsum, 1.0),
        np.nan,
    )
    national_6w_dual: dict[str, Any] = {}
    for w in SPEI_WINDOWS_MONTHS:
        cw_mat = spei_arrays[f"spei_{w}"][:, elig_idx].astype(np.float64)
        fin_m = np.isfinite(cw_mat)
        w_sum = np.sum(np.where(fin_m, elig_w[None, :], 0.0), axis=1)
        nat_cw = np.where(
            w_sum > 0.0,
            np.sum(np.where(fin_m, cw_mat * elig_w[None, :], 0.0), axis=1)
            / np.where(w_sum > 0.0, w_sum, 1.0),
            np.nan,
        )
        nd_w = compute_rolling_water_balance_sums(nat_d[:, None], w)
        nf = fit_loglogistic_pwm_matrix_vectorized(ym_list, nd_w)
        ne = eval_spei_from_fitted_parameters_matrix(ym_list, nd_w, nf)
        nat_agg = ne["spei_matrix"][:, 0].astype(np.float64)
        national_6w_dual[f"SPEI-{w}"] = {
            "cell_weighted_dec_2025": round(float(nat_cw[-1]), 4)
            if np.isfinite(nat_cw[-1])
            else None,
            "agg_wb_dec_2025": round(float(nat_agg[-1]), 4)
            if np.isfinite(nat_agg[-1])
            else None,
            "abs_diff_dec_2025": round(float(abs(nat_cw[-1] - nat_agg[-1])), 4)
            if np.isfinite(nat_cw[-1]) and np.isfinite(nat_agg[-1])
            else None,
        }

    # National SPEI-12 episodes for BOTH methods
    nat_d12 = compute_rolling_water_balance_sums(nat_d[:, None], 12)
    nat_fit12 = fit_loglogistic_pwm_matrix_vectorized(ym_list, nat_d12)
    nat_ev12 = eval_spei_from_fitted_parameters_matrix(ym_list, nat_d12, nat_fit12)
    nat_ep12_agg = detect_spi_episodes(
        ym_list,
        [float(v) if np.isfinite(v) else None for v in nat_ev12["spei_matrix"][:, 0]],
        entity_type="NATIONAL",
        entity_id="TR_NATIONAL_AGGREGATED_WB",
        window_months=12,
        indicator_id="SPEI",
        source_revision="cds_era5_land_dr3r_v2",
        baseline_id=SPEI_BASELINE_FAO56_APPROX_V2_ID,
        parameter_artifact_id=canonical_param_sha[:16],
    )

    t_spei_s = round(time.perf_counter() - t_spei0, 2)
    _, peak_traced = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    disk_bytes = sum(p.stat().st_size for p in DR3_DIR.rglob("*") if p.is_file())

    summary = {
        "spei_baseline_id": SPEI_BASELINE_FAO56_APPROX_V2_ID,
        "superseded_v1_preserved": True,
        "global_system_baseline_frozen": False,
        "mask_separation": mask_separation_summary,
        "per_variable_valid_cells": per_var_valid_cells,
        "et0_qc_flags": et0_res["qc_flags"],
        "spi_v2_parity_verified": spi_parity_verified,
        "hashes": {**hashes, "regional_timeseries_npz_sha256": regional_ts_sha},
        "window_stats": window_stats,
        "total_oos_across_6_windows": sum(
            w["out_of_support_count"] for w in window_stats.values()
        ),
        "oos_by_season": oos_by_season,
        "oos_top_10_provinces": prov_oos_counts[:10],
        "spi_vs_spei_comparison": spi_spei_cmp,
        "national_6w_dual_aggregation": national_6w_dual,
        "province_dual_aggregation_sample": prov_dual_comparison[:10],
        "province_count": len(prov_dual_comparison),
        "basin_count": len(basin_ids),
        "national_spei12_episodes_agg_wb_count": len(nat_ep12_agg),
        "performance": {
            "total_elapsed_s": round(time.perf_counter() - t0, 2),
            "spei_fit_and_eval_s": t_spei_s,
            "os_peak_rss_mib": round(get_os_peak_rss_bytes() / (1024 * 1024), 2),
            "python_traced_peak_mib": round(peak_traced / (1024 * 1024), 2),
            "dr3_disk_bytes": disk_bytes,
            "dr3_disk_mib": round(disk_bytes / (1024 * 1024), 2),
        },
    }
    atomic_write_json(DR3_DIR / "drought3r_national_spei_summary.json", summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    run_dr3r_national()
