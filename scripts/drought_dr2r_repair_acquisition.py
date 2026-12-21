"""DROUGHT-2R Controlled ERA5-Land 00:00 UTC Repair Acquisition & Smoke Verification.

Fixes ECMWF Known Issue DR2_ERA5L_ACCUMULATION_202209_202402:
- Product: reanalysis-era5-land-monthly-means
- Replacement product_type: monthly_averaged_reanalysis_by_hour_of_day (time="00:00")
- Variable: total_precipitation (only)
- Affected window: 2022-09 .. 2024-02 (18 calendar months)
- Separate repair ledger: max 50 MiB (52,428,800 B), smoke gate 5 MiB (5,242,880 B).
- Single concurrent CDS request, atomic .part -> final, SHA-256, grid fingerprint parity.
- Original DROUGHT-1 archives are strictly READ-ONLY and never modified or overwritten.
"""

from __future__ import annotations

import argparse
import calendar
from datetime import datetime, timezone
import json
from pathlib import Path
import time
import tracemalloc
from typing import Any

import cdsapi  # type: ignore[import-untyped]
import h5py  # type: ignore[import-untyped]
import numpy as np

from afet360_api.drought.acquisition import (
    acquire_single_request_lock,
    atomic_write_json,
    check_disk_space_available,
    quarantine_file,
    release_single_request_lock,
    streaming_sha256,
    verify_magic_signature,
)
from afet360_api.drought.national_data import compute_grid_fingerprint

DR1_EVAL_NC = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR1\.local\research\drought\dr1\raw\era5_land\era5_land_group_a_meteorological_2021_2025_eval.nc"
)
DR2R_DIR = Path(".local/research/drought/dr2r")
RAW_REPAIR_DIR = DR2R_DIR / "raw_repair"
QUARANTINE_DIR = DR2R_DIR / "quarantine"
LEDGER_PATH = DR2R_DIR / "drought2r_repair_ledger.json"
MANIFEST_PATH = DR2R_DIR / "drought2r_repair_manifest.json"
LOCK_PATH = DR2R_DIR / ".cds_repair.lock"

REPAIR_CAP_BYTES = 50 * 1024 * 1024  # 52,428,800 B
REPAIR_SMOKE_CAP_BYTES = 5 * 1024 * 1024  # 5,242,880 B
TURKIYE_BBOX = [42.5, 25.5, 35.5, 45.0]  # N, W, S, E (identical to DROUGHT-1)
DATASET_ID = "reanalysis-era5-land-monthly-means"
REPLACEMENT_PRODUCT_TYPE = "monthly_averaged_reanalysis_by_hour_of_day"

REPAIR_PACKAGES: tuple[tuple[str, int, list[str]], ...] = (
    ("era5l_tp_00utc_repair_2022_09_12", 2022, ["09", "10", "11", "12"]),
    (
        "era5l_tp_00utc_repair_2023_01_12",
        2023,
        ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12"],
    ),
    ("era5l_tp_00utc_repair_2024_01_02", 2024, ["01", "02"]),
)


def _load_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if path.exists():
        return dict(json.loads(path.read_text(encoding="utf-8")))
    return dict(default)


def _decode_nc_tp(nc_path: Path) -> dict[str, Any]:
    """Read NetCDF time, lats, lons, and CF-decoded tp (in meters) strictly."""
    with h5py.File(nc_path, "r") as hf:
        t_key = "valid_time" if "valid_time" in hf else "time"
        raw_t = np.asarray(hf[t_key][:], dtype=np.int64)
        ym_list: list[tuple[int, int]] = []
        for ts in raw_t.tolist():
            dt = datetime.fromtimestamp(int(ts), timezone.utc)
            ym_list.append((dt.year, dt.month))
        lats = np.asarray(hf["latitude"][:], dtype=np.float64)
        lons = np.asarray(hf["longitude"][:], dtype=np.float64)
        ds = hf["tp"]
        arr = np.asarray(ds[:], dtype=np.float64)
        fv = ds.attrs.get("_FillValue")
        if fv is not None:
            fv_s = float(np.asarray(fv).flat[0])
            if np.isfinite(fv_s):
                arr = np.where(arr == fv_s, np.nan, arr)
        sf = float(np.asarray(ds.attrs.get("scale_factor", 1.0)).flat[0])
        ao = float(np.asarray(ds.attrs.get("add_offset", 0.0)).flat[0])
        arr = arr * sf + ao
        units_raw = ds.attrs.get("units", b"m")
        units = (
            units_raw.decode("utf-8", "ignore")
            if isinstance(units_raw, bytes)
            else str(units_raw)
        )
    return {
        "ym_list": ym_list,
        "lats": lats,
        "lons": lons,
        "tp_m": arr,
        "units": units,
        "grid_fingerprint": compute_grid_fingerprint(lats.tolist(), lons.tolist()),
    }


def _cds_retrieve_single(
    asset_id: str,
    request_body: dict[str, Any],
    dest_path: Path,
    *,
    expected_ym: list[tuple[int, int]],
    ref_grid_fp: str,
    cap_bytes: int,
    ledger: dict[str, Any],
    manifest: dict[str, Any],
) -> dict[str, Any]:
    """Single-request, lock-protected, resumable CDS retrieval with hard post-check & SHA-256."""
    if (
        asset_id in manifest
        and manifest[asset_id].get("status") == "VERIFIED_COMPLETE"
        and dest_path.exists()
    ):
        sha = streaming_sha256(dest_path)
        if sha == manifest[asset_id].get("sha256"):
            return manifest[asset_id]

    spent = int(ledger.get("actual_transferred_bytes", 0))
    if spent >= cap_bytes:
        raise RuntimeError(f"Repair budget exhausted: {spent} >= {cap_bytes}")
    check_disk_space_available(DR2R_DIR, cap_bytes)

    RAW_REPAIR_DIR.mkdir(parents=True, exist_ok=True)
    part_path = dest_path.with_suffix(dest_path.suffix + ".part")
    acquire_single_request_lock(LOCK_PATH, asset_id)
    try:
        client = cdsapi.Client(quiet=True)
        res = client.retrieve(DATASET_ID, request_body)
        req_id = getattr(res, "reply", {}).get("request_id") or getattr(
            res, "location", "unknown"
        )
        res.download(str(part_path))
        size_b = part_path.stat().st_size
        ledger["actual_transferred_bytes"] = spent + size_b
        ledger["remaining_bytes"] = max(
            0, REPAIR_CAP_BYTES - ledger["actual_transferred_bytes"]
        )

        if ledger["actual_transferred_bytes"] > cap_bytes:
            q_path = quarantine_file(part_path, QUARANTINE_DIR, "CAP_EXCEEDED")
            ledger["failed_retry_bytes"] = (
                int(ledger.get("failed_retry_bytes", 0)) + size_b
            )
            atomic_write_json(LEDGER_PATH, ledger)
            raise RuntimeError(
                f"Cap exceeded ({ledger['actual_transferred_bytes']} > {cap_bytes}); quarantined at {q_path}"
            )

        if not (
            verify_magic_signature(part_path, "NETCDF4_HDF5")
            or verify_magic_signature(part_path, "NETCDF3")
        ):
            q_path = quarantine_file(part_path, QUARANTINE_DIR, "BAD_MAGIC")
            ledger["failed_retry_bytes"] = (
                int(ledger.get("failed_retry_bytes", 0)) + size_b
            )
            atomic_write_json(LEDGER_PATH, ledger)
            raise RuntimeError(
                f"Invalid NetCDF magic signature; quarantined at {q_path}"
            )

        decoded = _decode_nc_tp(part_path)
        if decoded["ym_list"] != expected_ym:
            q_path = quarantine_file(part_path, QUARANTINE_DIR, "YM_MISMATCH")
            atomic_write_json(LEDGER_PATH, ledger)
            raise RuntimeError(
                f"Expected {expected_ym}, got {decoded['ym_list']}; quarantined at {q_path}"
            )
        if decoded["grid_fingerprint"] != ref_grid_fp:
            q_path = quarantine_file(part_path, QUARANTINE_DIR, "GRID_MISMATCH")
            atomic_write_json(LEDGER_PATH, ledger)
            raise RuntimeError(f"Grid fingerprint mismatch; quarantined at {q_path}")
        if decoded["units"] != "m":
            q_path = quarantine_file(part_path, QUARANTINE_DIR, "UNIT_MISMATCH")
            atomic_write_json(LEDGER_PATH, ledger)
            raise RuntimeError(
                f"Unexpected units {decoded['units']}; quarantined at {q_path}"
            )

        part_path.replace(dest_path)
        sha = streaming_sha256(dest_path)
        rec = {
            "asset_id": asset_id,
            "status": "VERIFIED_COMPLETE",
            "provider": "ECMWF / Copernicus CDS",
            "dataset_id": DATASET_ID,
            "product_type": REPLACEMENT_PRODUCT_TYPE,
            "time_utc": "00:00",
            "variable": "total_precipitation",
            "units": decoded["units"],
            "provider_request_id": str(req_id),
            "expected_ym": [f"{y:04d}-{m:02d}" for y, m in expected_ym],
            "returned_ym": [f"{y:04d}-{m:02d}" for y, m in decoded["ym_list"]],
            "grid_fingerprint": decoded["grid_fingerprint"],
            "file_bytes": size_b,
            "sha256": sha,
            "license": "Copernicus C3S Licence (CC BY 4.0 compatible)",
            "qa_result": "PASS",
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
            "local_path": str(dest_path),
        }
        manifest[asset_id] = rec
        atomic_write_json(LEDGER_PATH, ledger)
        atomic_write_json(MANIFEST_PATH, manifest)
        return rec
    finally:
        release_single_request_lock(LOCK_PATH)


def run_smoke_and_repair(do_repair: bool = True) -> None:
    t0 = time.perf_counter()
    tracemalloc.start()
    DR2R_DIR.mkdir(parents=True, exist_ok=True)

    orig_eval = _decode_nc_tp(DR1_EVAL_NC)
    ref_grid_fp = orig_eval["grid_fingerprint"]
    orig_by_ym = {ym: orig_eval["tp_m"][i] for i, ym in enumerate(orig_eval["ym_list"])}

    ledger = _load_json(
        LEDGER_PATH,
        {
            "ledger_scope": "DROUGHT_2R_ERA5_LAND_00UTC_REPAIR_ONLY",
            "hard_cap_bytes": REPAIR_CAP_BYTES,
            "smoke_gate_bytes": REPAIR_SMOKE_CAP_BYTES,
            "actual_transferred_bytes": 0,
            "failed_retry_bytes": 0,
            "remaining_bytes": REPAIR_CAP_BYTES,
            "met3_dr1_dr2_ledgers_untouched": True,
        },
    )
    manifest = _load_json(MANIFEST_PATH, {})

    # 1. Smoke test: unaffected control month (2022-08) + affected month (2023-01)
    smoke_ctrl_rec = _cds_retrieve_single(
        "smoke_control_2022_08_00utc",
        {
            "product_type": [REPLACEMENT_PRODUCT_TYPE],
            "variable": ["total_precipitation"],
            "year": ["2022"],
            "month": ["08"],
            "time": ["00:00"],
            "data_format": "netcdf",
            "download_format": "unarchived",
            "area": TURKIYE_BBOX,
        },
        RAW_REPAIR_DIR / "smoke_control_2022_08_00utc.nc",
        expected_ym=[(2022, 8)],
        ref_grid_fp=ref_grid_fp,
        cap_bytes=REPAIR_SMOKE_CAP_BYTES,
        ledger=ledger,
        manifest=manifest,
    )
    smoke_aff_rec = _cds_retrieve_single(
        "smoke_affected_2023_01_00utc",
        {
            "product_type": [REPLACEMENT_PRODUCT_TYPE],
            "variable": ["total_precipitation"],
            "year": ["2023"],
            "month": ["01"],
            "time": ["00:00"],
            "data_format": "netcdf",
            "download_format": "unarchived",
            "area": TURKIYE_BBOX,
        },
        RAW_REPAIR_DIR / "smoke_affected_2023_01_00utc.nc",
        expected_ym=[(2023, 1)],
        ref_grid_fp=ref_grid_fp,
        cap_bytes=REPAIR_SMOKE_CAP_BYTES,
        ledger=ledger,
        manifest=manifest,
    )

    # Compare smoke control (2022-08) and smoke affected (2023-01) vs original monthly_averaged_reanalysis
    ctrl_new = _decode_nc_tp(Path(smoke_ctrl_rec["local_path"]))["tp_m"][0]
    ctrl_old = orig_by_ym[(2022, 8)]
    ctrl_valid = np.isfinite(ctrl_new) & np.isfinite(ctrl_old)
    ctrl_diff_mm = (ctrl_new[ctrl_valid] - ctrl_old[ctrl_valid]) * 31.0 * 1000.0

    aff_new = _decode_nc_tp(Path(smoke_aff_rec["local_path"]))["tp_m"][0]
    aff_old = orig_by_ym[(2023, 1)]
    aff_valid = np.isfinite(aff_new) & np.isfinite(aff_old)
    aff_diff_mm = (aff_new[aff_valid] - aff_old[aff_valid]) * 31.0 * 1000.0

    smoke_qa = {
        "control_2022_08": {
            "old_mean_mm": round(
                float(np.mean(ctrl_old[ctrl_valid])) * 31.0 * 1000.0, 4
            ),
            "new_00utc_mean_mm": round(
                float(np.mean(ctrl_new[ctrl_valid])) * 31.0 * 1000.0, 4
            ),
            "mean_diff_mm": round(float(np.mean(ctrl_diff_mm)), 4),
            "max_abs_diff_mm": round(float(np.max(np.abs(ctrl_diff_mm))), 4),
            "semantics_match": bool(float(np.max(np.abs(ctrl_diff_mm))) < 1e-2),
        },
        "affected_2023_01": {
            "old_mean_mm": round(float(np.mean(aff_old[aff_valid])) * 31.0 * 1000.0, 4),
            "new_00utc_mean_mm": round(
                float(np.mean(aff_new[aff_valid])) * 31.0 * 1000.0, 4
            ),
            "mean_diff_mm": round(float(np.mean(aff_diff_mm)), 4),
            "max_abs_diff_mm": round(float(np.max(np.abs(aff_diff_mm))), 4),
            "provider_bug_confirmed": bool(abs(float(np.mean(aff_diff_mm))) > 1.0),
        },
    }
    print("[smoke_qa]", json.dumps(smoke_qa, indent=2), flush=True)

    # 2. Full 18-month repair (2022-09..2024-02)
    repair_recs: list[dict[str, Any]] = []
    if do_repair:
        for aid, yr, months in REPAIR_PACKAGES:
            exp_ym = [(yr, int(m)) for m in months]
            rec = _cds_retrieve_single(
                aid,
                {
                    "product_type": [REPLACEMENT_PRODUCT_TYPE],
                    "variable": ["total_precipitation"],
                    "year": [str(yr)],
                    "month": months,
                    "time": ["00:00"],
                    "data_format": "netcdf",
                    "download_format": "unarchived",
                    "area": TURKIYE_BBOX,
                },
                RAW_REPAIR_DIR / f"{aid}.nc",
                expected_ym=exp_ym,
                ref_grid_fp=ref_grid_fp,
                cap_bytes=REPAIR_CAP_BYTES,
                ledger=ledger,
                manifest=manifest,
            )
            repair_recs.append(rec)
            print(
                f"[repair] {aid}: {rec['file_bytes']} B, sha256={rec['sha256'][:16]}...",
                flush=True,
            )

    # Build monthly before/after comparison across all 18 affected months
    monthly_compare: list[dict[str, Any]] = []
    for rec in repair_recs:
        dec = _decode_nc_tp(Path(rec["local_path"]))
        for idx, (yr, mo) in enumerate(dec["ym_list"]):
            days = calendar.monthrange(yr, mo)[1]
            new_arr = dec["tp_m"][idx]
            old_arr = orig_by_ym[(yr, mo)]
            v = np.isfinite(new_arr) & np.isfinite(old_arr)
            old_mm = float(np.mean(old_arr[v])) * days * 1000.0
            new_mm = float(np.mean(new_arr[v])) * days * 1000.0
            diff = (new_arr[v] - old_arr[v]) * days * 1000.0
            monthly_compare.append(
                {
                    "ym": f"{yr:04d}-{mo:02d}",
                    "old_bbox_mean_mm": round(old_mm, 3),
                    "new_bbox_mean_mm": round(new_mm, 3),
                    "diff_mm": round(new_mm - old_mm, 3),
                    "rel_diff_pct": round(((new_mm - old_mm) / old_mm) * 100.0, 2)
                    if old_mm > 0
                    else None,
                    "grid_min_diff_mm": round(float(np.min(diff)), 3),
                    "grid_max_diff_mm": round(float(np.max(diff)), 3),
                }
            )

    _, peak_traced = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    report = {
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "peak_traced_mib": round(peak_traced / (1024 * 1024), 2),
        "ledger": ledger,
        "smoke_qa": smoke_qa,
        "repair_packages_count": len(repair_recs),
        "repair_months_count": len(monthly_compare),
        "monthly_before_after": monthly_compare,
    }
    atomic_write_json(DR2R_DIR / "drought2r_repair_report.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke-only", action="store_true")
    args = parser.parse_args()
    run_smoke_and_repair(do_repair=not args.smoke_only)
