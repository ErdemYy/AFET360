"""DROUGHT-2R Canonical Verified 444-Month Reader, True Parameter Artifact Builder,
and National SPI-1..24 Recomputation (Baseline Revision: ERA5_LAND_MONTHLY_PRCP_1991_2020_V2).

- Original DROUGHT-1 archives and DROUGHT-2 V1 artifacts are strictly READ-ONLY (never overwritten).
- Replaces ONLY the 18 affected months (2022-09..2024-02) with verified 00:00 UTC repair assets.
- Enforces trusted manifest SHA-256 verification, decoded UTC timestamps, CF unpacking,
  grid_fingerprint parity, and check_known_provider_issues().
- Strictly separates reference_input_manifest_sha256, fitted_parameter_artifact_sha256,
  evaluation_input_manifest_sha256, and evaluation_result_artifact_sha256.
"""

from __future__ import annotations

import calendar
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
from afet360_api.drought.meteorological_drought import (
    ERA5L_PRCP_BASELINE_V2_ID,
    SPI_METHOD_V2_VERSION,
    SPI_WINDOWS_MONTHS,
    compute_precipitation_anomalies,
    compute_rolling_precipitation_sums,
    compute_spi_series_leakage_free,
    compute_true_parameter_artifact_sha256,
    detect_spi_episodes,
    eval_spi_from_fitted_parameters_matrix,
    fit_reference_parameters_matrix_vectorized,
)
from afet360_api.drought.national_data import compute_grid_fingerprint
from afet360_api.drought.source_issues import (
    ERA5_LAND_KNOWN_ACCUMULATION_ISSUE,
    RepairEvidenceRecord,
    check_known_provider_issues,
    compute_rolling_affected_window_propagation,
)
from scripts.drought_dr2_spi_engine import (
    DR1_ERA5L_DIR,
    YEAR_BLOCKS,
    build_turkiye_cell_and_admin_mappings,
    get_os_peak_rss_bytes,
)

DR1_MANIFEST_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR1\.local\research\drought\dr1\drought1_assets_manifest.json"
)
DR2_V1_SUMMARY_PATH = Path(
    ".local/research/drought/dr2/drought2_national_spi_summary.json"
)
DR2R_DIR = Path(".local/research/drought/dr2r")
DR2R_REPAIR_MANIFEST_PATH = DR2R_DIR / "drought2r_repair_manifest.json"
DR2_WORKTREE_FALLBACK = Path(r"C:\Users\Erdem\Documents\AFET360-Drought-DR2")


def _resolve_dr2r_readonly(path: Path) -> Path:
    if path.exists():
        return path
    alt = DR2_WORKTREE_FALLBACK / path
    if alt.exists():
        return alt
    return path


REPAIR_ASSET_IDS = (
    "era5l_tp_00utc_repair_2022_09_12",
    "era5l_tp_00utc_repair_2023_01_12",
    "era5l_tp_00utc_repair_2024_01_02",
)

MGM_OFFICIAL_SUMMARY = {
    "source": "MGM 2023 Iklim Raporu & 2024 Yagis Degerlendirmesi (published official summaries)",
    "normal_1991_2020_mm": 573.4,
    "year_2022_mm": 503.8,
    "year_2023_mm": 641.5,
    "year_2023_anomaly_pct": 11.9,
    "year_2024_mm": 537.2,
}


def _read_verified_nc_tp(
    nc_path: Path,
    *,
    expected_sha256: str,
    expected_ym: list[tuple[int, int]],
    expected_grid_fp: str | None = None,
) -> dict[str, Any]:
    """Canonical verified NetCDF reader: SHA-256 + decoded UTC timestamps + CF unpack + grid parity."""
    actual_sha = streaming_sha256(nc_path)
    if actual_sha != expected_sha256:
        raise ValueError(
            f"Trusted manifest SHA-256 mismatch for {nc_path.name}: {actual_sha} != {expected_sha256}"
        )
    with h5py.File(nc_path, "r") as hf:
        t_key = "valid_time" if "valid_time" in hf else "time"
        t_ds = hf[t_key]
        t_units_raw = t_ds.attrs.get("units", b"seconds since 1970-01-01")
        t_units = (
            t_units_raw.decode("utf-8", "ignore")
            if isinstance(t_units_raw, bytes)
            else str(t_units_raw)
        )
        if "seconds since 1970-01-01" not in t_units.lower():
            raise ValueError(f"Unsupported CF time units '{t_units}' in {nc_path.name}")
        t_cal_raw = t_ds.attrs.get("calendar", b"proleptic_gregorian")
        t_cal = (
            t_cal_raw.decode("utf-8", "ignore")
            if isinstance(t_cal_raw, bytes)
            else str(t_cal_raw)
        )
        if t_cal.lower() not in {"proleptic_gregorian", "gregorian", "standard"}:
            raise ValueError(f"Unsupported CF calendar '{t_cal}' in {nc_path.name}")
        raw_t = np.asarray(t_ds[:], dtype=np.int64)
        decoded_ym = [
            (
                datetime.fromtimestamp(int(ts), timezone.utc).year,
                datetime.fromtimestamp(int(ts), timezone.utc).month,
            )
            for ts in raw_t.tolist()
        ]
        if decoded_ym != expected_ym:
            raise ValueError(
                f"Decoded UTC timestamps mismatch in {nc_path.name}: {decoded_ym[:3]}.. != {expected_ym[:3]}.."
            )
        lats = np.asarray(hf["latitude"][:], dtype=np.float64)
        lons = np.asarray(hf["longitude"][:], dtype=np.float64)
        if lats.size > 1 and not (
            bool(np.all(np.diff(lats) > 0)) or bool(np.all(np.diff(lats) < 0))
        ):
            raise ValueError(f"Non-monotonic latitude coordinate in {nc_path.name}")
        if lons.size > 1 and not (
            bool(np.all(np.diff(lons) > 0)) or bool(np.all(np.diff(lons) < 0))
        ):
            raise ValueError(f"Non-monotonic longitude coordinate in {nc_path.name}")
        grid_fp = compute_grid_fingerprint(lats.tolist(), lons.tolist())
        if expected_grid_fp is not None and grid_fp != expected_grid_fp:
            raise ValueError(
                f"Grid fingerprint mismatch in {nc_path.name}: {grid_fp} != {expected_grid_fp}"
            )
        ds = hf["tp"]
        units_raw = ds.attrs.get("units", b"")
        units = (
            units_raw.decode("utf-8", "ignore")
            if isinstance(units_raw, bytes)
            else str(units_raw)
        )
        if units != "m":
            raise ValueError(f"Unexpected tp units '{units}' in {nc_path.name}")
        arr = np.asarray(ds[:], dtype=np.float64)
        if arr.shape != (len(decoded_ym), lats.size, lons.size):
            raise ValueError(
                f"Unexpected tp shape {arr.shape} != {(len(decoded_ym), lats.size, lons.size)}"
            )
        for fill_attr in ("_FillValue", "missing_value"):
            fv = ds.attrs.get(fill_attr)
            if fv is not None:
                fv_s = float(np.asarray(fv).flat[0])
                if np.isfinite(fv_s):
                    arr = np.where(arr == fv_s, np.nan, arr)
        sf = float(np.asarray(ds.attrs.get("scale_factor", 1.0)).flat[0])
        ao = float(np.asarray(ds.attrs.get("add_offset", 0.0)).flat[0])
        arr = arr * sf + ao

    days = np.array(
        [calendar.monthrange(y, m)[1] for y, m in decoded_ym], dtype=np.float64
    )[:, None, None]
    tp_mm = np.where(np.isfinite(arr), arr * days * 1000.0, np.nan)
    return {
        "ym_list": decoded_ym,
        "lats": lats,
        "lons": lons,
        "grid_fingerprint": grid_fp,
        "tp_mm": tp_mm,
        "sha256": actual_sha,
    }


def load_canonical_444m_repaired_tp() -> dict[str, Any]:
    """Assemble verified 444-month canonical precipitation stack (426 original + 18 repaired 00 UTC)."""
    dr1_manifest = json.loads(DR1_MANIFEST_PATH.read_text(encoding="utf-8"))
    repair_manifest = json.loads(
        _resolve_dr2r_readonly(DR2R_REPAIR_MANIFEST_PATH).read_text(encoding="utf-8")
    )

    ref_grid_fp: str | None = None
    ref_lats: np.ndarray | None = None
    ref_lons: np.ndarray | None = None
    ym_all: list[tuple[int, int]] = []
    orig_by_ym: dict[tuple[int, int], tuple[np.ndarray, str]] = {}
    ref_input_sha: dict[str, str] = {}
    eval_input_sha: dict[str, str] = {}

    for blk_name, yrs in YEAR_BLOCKS:
        aid = f"era5_land_group_a_meteorological_{blk_name}"
        exp_ym = [(int(y), m) for y in yrs for m in range(1, 13)]
        nc_p = DR1_ERA5L_DIR / f"{aid}.nc"
        rec = _read_verified_nc_tp(
            nc_p,
            expected_sha256=dr1_manifest[aid]["sha256"],
            expected_ym=exp_ym,
            expected_grid_fp=ref_grid_fp,
        )
        if ref_grid_fp is None:
            ref_grid_fp = rec["grid_fingerprint"]
            ref_lats = rec["lats"]
            ref_lons = rec["lons"]
        if blk_name != "2021_2025_eval":
            ref_input_sha[aid] = rec["sha256"]
        else:
            eval_input_sha[aid] = rec["sha256"]
        for i, ym in enumerate(rec["ym_list"]):
            orig_by_ym[ym] = (rec["tp_mm"][i], aid)
        ym_all.extend(rec["ym_list"])

    assert ref_grid_fp is not None and ref_lats is not None and ref_lons is not None

    # Load 18 repaired months from 00:00 UTC repair assets
    repair_by_ym: dict[tuple[int, int], tuple[np.ndarray, str]] = {}
    for raid in REPAIR_ASSET_IDS:
        rmeta = repair_manifest[raid]
        exp_ym = [
            (int(s.split("-")[0]), int(s.split("-")[1])) for s in rmeta["expected_ym"]
        ]
        r_rec = _read_verified_nc_tp(
            _resolve_dr2r_readonly(Path(rmeta["local_path"])),
            expected_sha256=rmeta["sha256"],
            expected_ym=exp_ym,
            expected_grid_fp=ref_grid_fp,
        )
        eval_input_sha[raid] = r_rec["sha256"]
        for i, ym in enumerate(r_rec["ym_list"]):
            repair_by_ym[ym] = (r_rec["tp_mm"][i], raid)

    # Verify known-issue eligibility after repair with full RepairEvidenceRecord proof
    repair_ev_records = [
        RepairEvidenceRecord(
            provider="ECMWF / Copernicus CDS",
            dataset_id="reanalysis-era5-land-monthly-means",
            product_type="monthly_averaged_reanalysis_by_hour_of_day",
            variable_id="total_precipitation",
            ym=f"{ym[0]:04d}-{ym[1]:02d}",
            time_utc="00:00",
            sha256_hex=repair_manifest[raid]["sha256"],
            canonical_manifest_id="dr2r_canonical_444m_v1",
            grid_fingerprint=ref_grid_fp,
            qa_result="PASS",
            source_revision=ERA5_LAND_KNOWN_ACCUMULATION_ISSUE.source_revision,
        )
        for ym, (_, raid) in sorted(repair_by_ym.items())
    ]
    issue_check = check_known_provider_issues(
        dataset_id="reanalysis-era5-land-monthly-means",
        product_type="monthly_averaged_reanalysis",
        variable="total_precipitation",
        ym_list=ym_all,
        repair_evidence=repair_ev_records,
    )
    if not issue_check["eligible_for_spi_evaluation"]:
        raise RuntimeError(
            f"Unrepaired provider known issue months remain: {issue_check}"
        )

    # Assemble canonical 444-month array + virtual manifest
    canonical_slices: list[np.ndarray] = []
    orig_slices: list[np.ndarray] = []
    virtual_manifest: list[dict[str, Any]] = []
    for ym in ym_all:
        orig_arr, orig_aid = orig_by_ym[ym]
        orig_slices.append(orig_arr)
        if ym in repair_by_ym:
            rep_arr, rep_aid = repair_by_ym[ym]
            canonical_slices.append(rep_arr)
            virtual_manifest.append(
                {
                    "ym": f"{ym[0]:04d}-{ym[1]:02d}",
                    "original_asset_id": orig_aid,
                    "effective_asset_id": rep_aid,
                    "product_type": "monthly_averaged_reanalysis_by_hour_of_day_00utc",
                    "repair_applied": True,
                    "units": "mm/month",
                    "qa_result": "PASS",
                }
            )
        else:
            canonical_slices.append(orig_arr)
            virtual_manifest.append(
                {
                    "ym": f"{ym[0]:04d}-{ym[1]:02d}",
                    "original_asset_id": orig_aid,
                    "effective_asset_id": orig_aid,
                    "product_type": "monthly_averaged_reanalysis",
                    "repair_applied": False,
                    "units": "mm/month",
                    "qa_result": "PASS",
                }
            )

    return {
        "lats": ref_lats,
        "lons": ref_lons,
        "grid_fingerprint": ref_grid_fp,
        "ym_list": ym_all,
        "tp_repaired_mm": np.stack(canonical_slices, axis=0),
        "tp_original_mm": np.stack(orig_slices, axis=0),
        "reference_input_manifest_sha256": ref_input_sha,
        "evaluation_input_manifest_sha256": eval_input_sha,
        "issue_check": issue_check,
        "virtual_manifest": virtual_manifest,
        "repaired_ym_set": set(repair_by_ym.keys()),
    }


def run_recomputation() -> None:
    t0 = time.perf_counter()
    tracemalloc.start()
    DR2R_DIR.mkdir(parents=True, exist_ok=True)

    data = load_canonical_444m_repaired_tp()
    ym_list: list[tuple[int, int]] = data["ym_list"]
    tp_rep: np.ndarray = data["tp_repaired_mm"]
    tp_orig: np.ndarray = data["tp_original_mm"]
    valid_444 = np.all(np.isfinite(tp_rep) & (tp_rep >= 0.0), axis=0)

    geo = build_turkiye_cell_and_admin_mappings(data["lats"], data["lons"], valid_444)
    cells = geo["cells"]
    eligible_cells = [c for c in cells if c["eligible"]]
    excluded_cells = [c for c in cells if not c["eligible"]]
    n_cells = len(cells)
    n_months = len(ym_list)
    rows_idx = np.array([c["row_idx"] for c in cells], dtype=np.int32)
    cols_idx = np.array([c["col_idx"] for c in cells], dtype=np.int32)
    cell_areas = np.array(
        [c["turkiye_overlap_area_km2"] for c in cells], dtype=np.float64
    )

    cell_tp_rep = tp_rep[:, rows_idx, cols_idx]
    cell_tp_orig = tp_orig[:, rows_idx, cols_idx]
    elig_idx = np.array([c["cell_idx"] for c in eligible_cells], dtype=np.int32)
    elig_w = np.array(
        [c["turkiye_overlap_area_km2"] for c in eligible_cells], dtype=np.float64
    )
    elig_cell_ids = [c["cell_id"] for c in eligible_cells]

    # National area-weighted precipitation before vs after & MGM comparison
    nat_prcp_rep = np.sum(cell_tp_rep[:, elig_idx] * elig_w[None, :], axis=1) / np.sum(
        elig_w
    )
    nat_prcp_orig = np.sum(
        cell_tp_orig[:, elig_idx] * elig_w[None, :], axis=1
    ) / np.sum(elig_w)
    years_arr = np.array([y for y, _ in ym_list], dtype=np.int32)

    annual_precip: dict[str, dict[str, float]] = {}
    ref_ann_rep = [
        float(np.sum(nat_prcp_rep[years_arr == y])) for y in range(1991, 2021)
    ]
    ref_ann_orig = [
        float(np.sum(nat_prcp_orig[years_arr == y])) for y in range(1991, 2021)
    ]
    annual_precip["normal_1991_2020"] = {
        "old_mm": round(float(np.mean(ref_ann_orig)), 2),
        "repaired_mm": round(float(np.mean(ref_ann_rep)), 2),
        "mgm_official_mm": MGM_OFFICIAL_SUMMARY["normal_1991_2020_mm"],
    }
    for yr in (2022, 2023, 2024, 2025):
        o_mm = float(np.sum(nat_prcp_orig[years_arr == yr]))
        r_mm = float(np.sum(nat_prcp_rep[years_arr == yr]))
        annual_precip[str(yr)] = {
            "old_mm": round(o_mm, 2),
            "repaired_mm": round(r_mm, 2),
            "diff_mm": round(r_mm - o_mm, 2),
            "repaired_vs_normal_pct": round(
                ((r_mm - float(np.mean(ref_ann_rep))) / float(np.mean(ref_ann_rep)))
                * 100.0,
                2,
            ),
        }

    # Fit TRUE reference-only parameter artifacts (1991-2020) & evaluate (1991-2025)
    t_fit0 = time.perf_counter()
    window_params: dict[int, dict[str, Any]] = {}
    window_stats: dict[str, Any] = {}
    spi_arrays: dict[str, np.ndarray] = {}
    param_npz_payload: dict[str, Any] = {
        "eligible_cell_ids": np.array(elig_cell_ids),
        "grid_fingerprint": np.array(data["grid_fingerprint"]),
    }
    national_monthly_dry: dict[str, list[dict[str, Any]]] = {}
    affected_propagation: dict[str, dict[str, Any]] = {}

    for w in SPI_WINDOWS_MONTHS:
        rolling = compute_rolling_precipitation_sums(cell_tp_rep, w)
        fitted = fit_reference_parameters_matrix_vectorized(
            ym_list, rolling[:, elig_idx], min_valid_samples=24
        )
        evaluated = eval_spi_from_fitted_parameters_matrix(
            ym_list, rolling[:, elig_idx], fitted
        )
        window_params[w] = fitted
        for pk in (
            "shape_alpha",
            "scale_beta",
            "zero_probability_q",
            "n_total",
            "n_positive",
            "n_zero",
            "fit_converged",
            "iterations",
            "final_residual",
        ):
            param_npz_payload[f"spi{w}_{pk}"] = fitted[pk]

        spi_mat = np.full((n_months, n_cells), np.nan, dtype=np.float32)
        spi_mat[:, elig_idx] = evaluated["spi_matrix"]
        spi_arrays[f"spi_{w}"] = spi_mat

        prop = compute_rolling_affected_window_propagation(
            ym_list, data["repaired_ym_set"], w
        )
        aff_months = [p["ym"] for p in prop if p["affected_input_month_count"] > 0]
        affected_propagation[f"SPI-{w}"] = {
            "affected_rolling_months_in_archive": len(aff_months),
            "first_affected_ym": aff_months[0] if aff_months else None,
            "last_affected_ym_in_archive": aff_months[-1] if aff_months else None,
        }

        window_stats[f"SPI-{w}"] = {
            "candidate_cells": n_cells,
            "eligible_cells": len(eligible_cells),
            "excluded_cells": len(excluded_cells),
            "reference_fits_attempted": len(eligible_cells) * 12,
            "successful_fits": fitted["successful_fits"],
            "failed_fits": fitted["failed_fits"],
            "max_iter_reached_count": fitted["max_iter_reached_count"],
            "max_final_residual_converged": fitted["max_final_residual_converged"],
            "valid_reference_spi_values": evaluated["valid_reference_spi_values"],
            "valid_evaluation_spi_values": evaluated["valid_evaluation_spi_values"],
            "lower_tail_clipped": evaluated["lower_tail_clipped"],
            "upper_tail_clipped": evaluated["upper_tail_clipped"],
            "clipped_probabilities": evaluated["clipped_probabilities"],
            "nonfinite_cdf_rejected": evaluated["nonfinite_cdf_rejected"],
        }

        valid_mat = np.isfinite(spi_mat)
        valid_area_vec = valid_mat.astype(np.float64) @ cell_areas
        dry_area_vec = (valid_mat & (spi_mat <= -1.0)).astype(np.float64) @ cell_areas
        weighted_spi_vec = (
            np.where(valid_mat, spi_mat.astype(np.float64), 0.0) @ cell_areas
        )
        tot_target_a = float(geo["turkiye_total_area_km2"])
        ts_list = []
        for ti, (yr, mo) in enumerate(ym_list):
            if yr < 1991:
                continue
            va = float(valid_area_vec[ti])
            da = float(dry_area_vec[ti])
            ts_list.append(
                {
                    "ym": f"{yr:04d}-{mo:02d}",
                    "period_tag": "IN_SAMPLE_CLIMATOLOGY"
                    if yr <= 2020
                    else "OUT_OF_REFERENCE_APPLICATION",
                    "mean_cell_spi": round(float(weighted_spi_vec[ti]) / va, 4)
                    if va > 0.0
                    else None,
                    "dry_pct_total": round((da / tot_target_a) * 100.0, 4),
                    "dry_pct_valid": round((da / va) * 100.0, 4) if va > 0.0 else None,
                    "valid_area_km2": round(va, 4),
                }
            )
        national_monthly_dry[f"SPI-{w}"] = ts_list

    t_fit_eval_s = round(time.perf_counter() - t_fit0, 2)

    # Save TRUE reusable fitted parameter artifact (reference-only!)
    param_npz_path = DR2R_DIR / "era5_land_prcp_1991_2020_v2_fitted_parameters.npz"
    np.savez_compressed(param_npz_path, **param_npz_payload)
    fitted_param_sha = compute_true_parameter_artifact_sha256(
        window_params,
        cell_ids=elig_cell_ids,
        reference_input_manifest_sha256=data["reference_input_manifest_sha256"],
        grid_fingerprint=data["grid_fingerprint"],
        method_version=SPI_METHOD_V2_VERSION,
    )
    param_file_sha = streaming_sha256(param_npz_path)

    # Save repaired evaluation SPI archive (separate hash from reference parameter artifact!)
    spi_v2_path = DR2R_DIR / "era5_land_turkiye_spi_v2_repaired_1989_2025.npz"
    spi_npz_payload: dict[str, Any] = {
        "ym": np.array([f"{y:04d}-{m:02d}" for y, m in ym_list]),
        "cell_ids": np.array([c["cell_id"] for c in cells]),
        **spi_arrays,
    }
    np.savez_compressed(spi_v2_path, **spi_npz_payload)
    eval_result_sha = streaming_sha256(spi_v2_path)

    ref_manifest_hash = hashlib.sha256(
        json.dumps(data["reference_input_manifest_sha256"], sort_keys=True).encode(
            "utf-8"
        )
    ).hexdigest()
    eval_manifest_hash = hashlib.sha256(
        json.dumps(data["evaluation_input_manifest_sha256"], sort_keys=True).encode(
            "utf-8"
        )
    ).hexdigest()

    # National SPI-12 episodes & anomalies (repaired)
    nat_r12 = compute_rolling_precipitation_sums(nat_prcp_rep, 12)
    nat_spi12 = compute_spi_series_leakage_free(ym_list, nat_r12.tolist())
    nat_ep12 = detect_spi_episodes(
        ym_list,
        [s["spi"] for s in nat_spi12["series"]],
        entity_type="NATIONAL",
        entity_id="TR_NATIONAL_VALID_LAND",
        window_months=12,
        source_revision=ERA5_LAND_KNOWN_ACCUMULATION_ISSUE.source_revision,
        baseline_id=ERA5L_PRCP_BASELINE_V2_ID,
        parameter_artifact_id=fitted_param_sha[:16],
        clipped_flags=[s["was_clipped"] for s in nat_spi12["series"]],
    )
    nat_anom1 = compute_precipitation_anomalies(ym_list, nat_prcp_rep.tolist())

    # 81 provinces & 115 HydroBASINS recomputation (SPI-12)
    prov_recomputed = []
    for pmeta in geo["provinces"]:
        pid = pmeta["province_id"]
        links = geo["prov_links"].get(pid, [])
        if not links:
            continue
        p_cidx = np.array([lk[0] for lk in links], dtype=np.int32)
        p_w = np.array([lk[1] for lk in links], dtype=np.float64)
        vm = np.array([cells[k]["eligible"] for k in p_cidx], dtype=bool)
        if np.any(vm):
            reg_p = np.sum(
                cell_tp_rep[:, p_cidx[vm]] * p_w[vm][None, :], axis=1
            ) / np.sum(p_w[vm])
            reg_r12 = compute_rolling_precipitation_sums(reg_p, 12)
            reg_s12 = compute_spi_series_leakage_free(ym_list, reg_r12.tolist())
            reg_ep = detect_spi_episodes(
                ym_list,
                [s["spi"] for s in reg_s12["series"]],
                entity_type="PROVINCE",
                entity_id=pid,
                window_months=12,
                baseline_id=ERA5L_PRCP_BASELINE_V2_ID,
                clipped_flags=[s["was_clipped"] for s in reg_s12["series"]],
            )
            eval_vals = [
                s["spi"]
                for s in reg_s12["series"]
                if s["period_tag"] == "OUT_OF_REFERENCE_APPLICATION"
                and s["spi"] is not None
            ]
            prov_recomputed.append(
                {
                    "province_id": pid,
                    "province_name": pmeta["province_name"],
                    "dec_2025_aggregated_spi12": round(
                        float(reg_s12["series"][-1]["spi"]), 4
                    )
                    if reg_s12["series"][-1]["spi"] is not None
                    else None,
                    "eval_2021_2025_min_spi12": round(min(eval_vals), 4)
                    if eval_vals
                    else None,
                    "episodes_1991_2025": len(reg_ep),
                }
            )

    basin_recomputed = []
    for bmeta in geo["basins"]:
        bid = bmeta["hybas_id"]
        links = geo["basin_links"].get(bid, [])
        if not links:
            continue
        b_cidx = np.array([lk[0] for lk in links], dtype=np.int32)
        b_w = np.array([lk[1] for lk in links], dtype=np.float64)
        vm = np.array([cells[k]["eligible"] for k in b_cidx], dtype=bool)
        if np.any(vm):
            reg_p = np.sum(
                cell_tp_rep[:, b_cidx[vm]] * b_w[vm][None, :], axis=1
            ) / np.sum(b_w[vm])
            reg_r12 = compute_rolling_precipitation_sums(reg_p, 12)
            reg_s12 = compute_spi_series_leakage_free(ym_list, reg_r12.tolist())
            reg_ep = detect_spi_episodes(
                ym_list,
                [s["spi"] for s in reg_s12["series"]],
                entity_type="BASIN",
                entity_id=bid,
                window_months=12,
                baseline_id=ERA5L_PRCP_BASELINE_V2_ID,
                clipped_flags=[s["was_clipped"] for s in reg_s12["series"]],
            )
            basin_recomputed.append(
                {
                    "hybas_id": bid,
                    "dec_2025_aggregated_spi12": round(
                        float(reg_s12["series"][-1]["spi"]), 4
                    )
                    if reg_s12["series"][-1]["spi"] is not None
                    else None,
                    "episodes_1991_2025": len(reg_ep),
                }
            )

    # Save canonical 444-month virtual manifest
    atomic_write_json(
        DR2R_DIR / "drought2r_canonical_444m_manifest.json",
        {
            "manifest_version": "dr2r_canonical_444m_v1",
            "issue_id": ERA5_LAND_KNOWN_ACCUMULATION_ISSUE.issue_id,
            "total_months": len(data["virtual_manifest"]),
            "repaired_months_count": len(data["repaired_ym_set"]),
            "untouched_months_count": len(data["virtual_manifest"])
            - len(data["repaired_ym_set"]),
            "months": data["virtual_manifest"],
        },
    )

    _, peak_traced = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    dr2r_disk_bytes = sum(p.stat().st_size for p in DR2R_DIR.rglob("*") if p.is_file())

    summary_v2 = {
        "baseline_revision_id": ERA5L_PRCP_BASELINE_V2_ID,
        "supersedes_baseline_id": "ERA5_LAND_MONTHLY_PRCP_1991_2020_V1",
        "method_version": SPI_METHOD_V2_VERSION,
        "global_system_baseline_frozen": False,
        "met3_daily_era5_merged": False,
        "issue_resolution": data["issue_check"],
        "hashes": {
            "reference_input_manifest_sha256": ref_manifest_hash,
            "fitted_parameter_artifact_sha256": fitted_param_sha,
            "fitted_parameter_file_sha256": param_file_sha,
            "evaluation_input_manifest_sha256": eval_manifest_hash,
            "evaluation_result_artifact_sha256": eval_result_sha,
        },
        "annual_precipitation_before_after_vs_mgm": annual_precip,
        "mgm_official_summary": MGM_OFFICIAL_SUMMARY,
        "affected_rolling_window_propagation": affected_propagation,
        "window_stats_v2": window_stats,
        "top_dry_months_spi12_v2": sorted(
            national_monthly_dry["SPI-12"],
            key=lambda x: x["dry_pct_total"],
            reverse=True,
        )[:8],
        "top_dry_months_spi3_v2": sorted(
            national_monthly_dry["SPI-3"],
            key=lambda x: x["dry_pct_total"],
            reverse=True,
        )[:8],
        "national_spi12_episodes_v2": nat_ep12,
        "superseded_v1_episode_note": "V1 national SPI-12 2022-08..2025-12 (41m, -4.7534, 9 clipped) marked SUPERSEDED_BY_DATA_REPAIR",
        "province_count": len(prov_recomputed),
        "province_bound_count_v2": sum(
            1
            for p in prov_recomputed
            if p["eval_2021_2025_min_spi12"] is not None
            and p["eval_2021_2025_min_spi12"] <= -4.75
        ),
        "province_summaries_sample": prov_recomputed[:10],
        "basin_count": len(basin_recomputed),
        "basin_summaries_sample": basin_recomputed[:10],
        "national_anomalies_2023_repaired": [a for a in nat_anom1 if a["year"] == 2023],
        "performance": {
            "total_elapsed_s": round(time.perf_counter() - t0, 2),
            "spi_fit_and_eval_s": t_fit_eval_s,
            "os_peak_rss_mib": round(get_os_peak_rss_bytes() / (1024 * 1024), 2),
            "python_traced_peak_mib": round(peak_traced / (1024 * 1024), 2),
            "dr2r_disk_bytes": dr2r_disk_bytes,
            "dr2r_disk_mib": round(dr2r_disk_bytes / (1024 * 1024), 2),
        },
    }
    atomic_write_json(DR2R_DIR / "drought2r_recomputed_spi_v2_summary.json", summary_v2)
    print(
        json.dumps(
            {
                "baseline_revision_id": summary_v2["baseline_revision_id"],
                "hashes": summary_v2["hashes"],
                "annual_precipitation_before_after_vs_mgm": annual_precip,
                "window_stats_v2": window_stats,
                "top_dry_months_spi12_v2": summary_v2["top_dry_months_spi12_v2"][:5],
                "national_spi12_episodes_v2_count": len(nat_ep12),
                "national_spi12_episodes_v2_tail": nat_ep12[-3:],
                "province_count": len(prov_recomputed),
                "province_bound_count_v2": summary_v2["province_bound_count_v2"],
                "basin_count": len(basin_recomputed),
                "performance": summary_v2["performance"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    run_recomputation()
