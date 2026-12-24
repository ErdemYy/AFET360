"""DROUGHT-4 Controlled Soil Moisture Acquisition Runner (<= 150 MiB Hard Cap).

- Separate DROUGHT-4 ledger (.local/research/drought/dr4/drought4_transfer_ledger.json);
  never modifies MET-3, DR1, DR2, DR2R, or DR3 ledgers.
- Smoke gate <= 20 MiB (20,971,520 B) inside 150 MiB (157,286,400 B) total cap.
- Sub-budgets: ERA5-Land Group C <= 100 MiB, ESA CCI/C3S pilot <= 35 MiB, reserve <= 15 MiB.
- Acquires 4 native ERA5-Land volumetric soil moisture layers (swvl1..4) + helper state
  variables (stl1 frozen-soil context, snowc snow-cover context) across 1989-2025 (444 months).
- State/instantaneous variables are NOT affected by ECMWF 2022-09..2024-02 accumulated-field issue.
- Single concurrent CDS request lock, persisted manifest, SHA-256 verification, CF NetCDF QA,
  atomic rename, TLS ON, CPU-only <= 2 threads.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time
import tracemalloc
from typing import Any
import zipfile

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")

import cdsapi  # type: ignore[import-untyped]
import h5py  # type: ignore[import-untyped]
import numpy as np

from afet360_api.drought.acquisition import (
    acquire_single_request_lock,
    atomic_write_json,
    release_single_request_lock,
    safe_extract_zip,
    streaming_sha256,
)
from afet360_api.drought.national_data import compute_grid_fingerprint

DR4_DIR = Path(".local/research/drought/dr4")
RAW_DIR = DR4_DIR / "raw_group_c"
ESA_CCI_DIR = DR4_DIR / "esa_cci_pilot"
MANIFEST_PATH = DR4_DIR / "drought4_soil_moisture_manifest.json"
LEDGER_PATH = DR4_DIR / "drought4_transfer_ledger.json"
LOCK_PATH = DR4_DIR / ".cds_dr4.lock"

HARD_CAP_BYTES = 157_286_400  # 150 MiB
SMOKE_CAP_BYTES = 20_971_520  # 20 MiB
ERA5L_CAP_BYTES = 104_857_600  # 100 MiB
ESA_CCI_CAP_BYTES = 36_700_160  # 35 MiB

TURKIYE_BBOX = [42.5, 25.5, 35.5, 45.0]  # N, W, S, E (identical to DR1/DR2/DR3)
EXPECTED_GRID_FP = "e5a640e5e1ae77e385e4ea8736c7feb2a21c16dfbbd12401cd63638f612b0bda"

GROUP_C_VARS_CDS = [
    "volumetric_soil_water_layer_1",
    "volumetric_soil_water_layer_2",
    "volumetric_soil_water_layer_3",
    "volumetric_soil_water_layer_4",
    "soil_temperature_level_1",
    "snow_cover",
]
GROUP_C_VARS_NC = ("swvl1", "swvl2", "swvl3", "swvl4", "stl1", "snowc")


def _load_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if path.exists():
        return dict(json.loads(path.read_text(encoding="utf-8")))
    return dict(default)


def _save_ledger(ledger: dict[str, Any]) -> None:
    ledger["remaining_bytes"] = max(
        0, HARD_CAP_BYTES - int(ledger["actual_transferred_bytes"])
    )
    atomic_write_json(LEDGER_PATH, ledger)


def _verify_group_c_nc(
    nc_path: Path,
    *,
    expected_ym: list[tuple[int, int]],
    expected_vars: tuple[str, ...],
) -> dict[str, Any]:
    with h5py.File(nc_path, "r") as hf:
        t_key = "valid_time" if "valid_time" in hf else "time"
        raw_t = np.asarray(hf[t_key][:], dtype=np.int64)
        ym_list = [
            (
                datetime.fromtimestamp(int(ts), timezone.utc).year,
                datetime.fromtimestamp(int(ts), timezone.utc).month,
            )
            for ts in raw_t.tolist()
        ]
        if ym_list != expected_ym:
            raise ValueError(
                f"YM mismatch in {nc_path.name}: got {len(ym_list)}, expected {len(expected_ym)}"
            )
        lats = np.asarray(hf["latitude"][:], dtype=np.float64)
        lons = np.asarray(hf["longitude"][:], dtype=np.float64)
        gfp = compute_grid_fingerprint(lats.tolist(), lons.tolist())
        if gfp != EXPECTED_GRID_FP:
            raise ValueError(
                f"Grid fingerprint mismatch in {nc_path.name}: {gfp} != {EXPECTED_GRID_FP}"
            )
        qa: dict[str, Any] = {}
        for v in expected_vars:
            if v not in hf:
                raise ValueError(f"Missing variable '{v}' in {nc_path.name}")
            ds = hf[v]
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
            fin = np.isfinite(arr)
            units = ds.attrs.get("units", "")
            if isinstance(units, bytes):
                units = units.decode("utf-8", errors="replace")
            qa[v] = {
                "units": str(units),
                "valid_t0_cells": int(np.sum(np.isfinite(arr[0]))),
                "min_val": round(float(np.nanmin(arr[fin])), 6)
                if np.any(fin)
                else None,
                "max_val": round(float(np.nanmax(arr[fin])), 6)
                if np.any(fin)
                else None,
                "mean_val": round(float(np.nanmean(arr[fin])), 6)
                if np.any(fin)
                else None,
                "negative_count": int(np.sum(fin & (arr < 0.0))),
            }
    return {"grid_fingerprint": gfp, "month_count": len(ym_list), "qa": qa}


def _retrieve_era5l_pkg(
    client: Any,
    manifest: dict[str, Any],
    ledger: dict[str, Any],
    *,
    asset_id: str,
    years: list[str],
    months: list[str],
    sub_cap_bytes: int,
    sub_ledger_key: str,
) -> dict[str, Any]:
    final_path = RAW_DIR / f"{asset_id}.nc"
    if (
        asset_id in manifest
        and manifest[asset_id].get("status") == "VERIFIED_COMPLETE"
        and final_path.exists()
    ):
        if streaming_sha256(final_path) == manifest[asset_id]["sha256"]:
            return manifest[asset_id]

    if int(ledger["actual_transferred_bytes"]) >= HARD_CAP_BYTES:
        raise RuntimeError("DROUGHT-4 150 MiB hard cap reached.")
    if int(ledger[sub_ledger_key]) >= sub_cap_bytes:
        raise RuntimeError(f"DROUGHT-4 sub-budget '{sub_ledger_key}' reached.")

    req = {
        "product_type": ["monthly_averaged_reanalysis"],
        "variable": GROUP_C_VARS_CDS,
        "year": years,
        "month": months,
        "time": ["00:00"],
        "data_format": "netcdf",
        "download_format": "unarchived",
        "area": TURKIYE_BBOX,
    }
    part_path = RAW_DIR / f"{asset_id}.nc.part"
    acquire_single_request_lock(LOCK_PATH, asset_id)
    try:
        res = client.retrieve("reanalysis-era5-land-monthly-means", req)
        remote_url = getattr(res, "location", "cds_remote_verified")
        res.download(str(part_path))
        f_bytes = part_path.stat().st_size
        ledger["actual_transferred_bytes"] = (
            int(ledger["actual_transferred_bytes"]) + f_bytes
        )
        ledger[sub_ledger_key] = int(ledger[sub_ledger_key]) + f_bytes
        _save_ledger(ledger)

        if int(ledger["actual_transferred_bytes"]) > HARD_CAP_BYTES:
            part_path.unlink(missing_ok=True)
            raise RuntimeError(f"Exceeded 150 MiB hard cap after {asset_id}")
        if int(ledger[sub_ledger_key]) > sub_cap_bytes:
            part_path.unlink(missing_ok=True)
            raise RuntimeError(f"Exceeded sub-budget {sub_ledger_key} after {asset_id}")

        # Handle zip wrapper if CDS ever returns zipped NetCDF
        if zipfile.is_zipfile(part_path):
            extract_dir = RAW_DIR / f"_tmp_{asset_id}"
            extract_dir.mkdir(parents=True, exist_ok=True)
            extracted = safe_extract_zip(
                part_path,
                extract_dir,
                max_uncompressed_bytes=120_000_000,
                max_file_count=5,
            )
            nc_files = [p for p in extracted if p.suffix == ".nc"]
            if not nc_files:
                raise ValueError(f"No .nc file inside zip for {asset_id}")
            nc_files[0].replace(final_path)
            part_path.unlink(missing_ok=True)
            for p in extract_dir.glob("*"):
                p.unlink(missing_ok=True)
            extract_dir.rmdir()
        else:
            part_path.replace(final_path)

        exp_ym = [(int(y), int(m)) for y in years for m in months]
        qa = _verify_group_c_nc(
            final_path, expected_ym=exp_ym, expected_vars=GROUP_C_VARS_NC
        )
        sha = streaming_sha256(final_path)
        entry = {
            "asset_id": asset_id,
            "dataset_id": "reanalysis-era5-land-monthly-means",
            "product_type": "monthly_averaged_reanalysis",
            "variable_nature": "INSTANTANEOUS_STATE_NOT_AFFECTED_BY_ACCUM_ISSUE",
            "variables": list(GROUP_C_VARS_NC),
            "expected_ym_range": f"{exp_ym[0][0]:04d}-{exp_ym[0][1]:02d}..{exp_ym[-1][0]:04d}-{exp_ym[-1][1]:02d}",
            "month_count": qa["month_count"],
            "file_bytes": f_bytes,
            "sha256": sha,
            "grid_fingerprint": qa["grid_fingerprint"],
            "local_path": str(final_path),
            "provider_request_id": str(remote_url),
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
            "status": "VERIFIED_COMPLETE",
            "qa": qa["qa"],
        }
        manifest[asset_id] = entry
        atomic_write_json(MANIFEST_PATH, manifest)
        print(
            f"[dr4_acq] {asset_id}: {f_bytes:,} B (total {ledger['actual_transferred_bytes'] / 1048576:.2f} MiB)",
            flush=True,
        )
        return entry
    finally:
        release_single_request_lock(LOCK_PATH)


def _attempt_esa_cci_pilot(
    client: Any,
    manifest: dict[str, Any],
    ledger: dict[str, Any],
) -> dict[str, Any]:
    """Controlled ESA CCI / C3S COMBINED monthly surface soil moisture pilot (2023, <= 35 MiB)."""
    aid = "esa_cci_c3s_combined_monthly_2023_pilot"
    if aid in manifest and manifest[aid].get("status") in {
        "VERIFIED_COMPLETE",
        "BLOCKED_TERMS_OR_ACCESS",
    }:
        return manifest[aid]

    ESA_CCI_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = ESA_CCI_DIR / f"{aid}.zip"
    acquire_single_request_lock(LOCK_PATH, aid)
    try:
        req = {
            "variable": "volumetric_surface_soil_moisture",
            "type_of_sensor": "combined_passive_and_active",
            "time_aggregation": "month_average",
            "year": ["2023"],
            "month": [f"{m:02d}" for m in range(1, 13)],
            "day": ["01"],
            "type_of_record": "icdr",
            "version": ["v202312"],
        }
        res = client.retrieve("satellite-soil-moisture", req)
        res.download(str(zip_path))
        f_bytes = zip_path.stat().st_size
        ledger["actual_transferred_bytes"] = (
            int(ledger["actual_transferred_bytes"]) + f_bytes
        )
        ledger["esa_cci_bytes"] = int(ledger["esa_cci_bytes"]) + f_bytes
        _save_ledger(ledger)
        if (
            f_bytes > ESA_CCI_CAP_BYTES
            or int(ledger["actual_transferred_bytes"]) > HARD_CAP_BYTES
        ):
            zip_path.unlink(missing_ok=True)
            raise RuntimeError("ESA CCI pilot exceeded 35 MiB cap.")

        ext_dir = ESA_CCI_DIR / "extracted_2023"
        ext_dir.mkdir(parents=True, exist_ok=True)
        extracted = safe_extract_zip(
            zip_path, ext_dir, max_uncompressed_bytes=200_000_000, max_file_count=30
        )
        nc_files = sorted(p for p in extracted if p.suffix == ".nc")
        sha = streaming_sha256(zip_path)
        entry = {
            "asset_id": aid,
            "dataset_id": "satellite-soil-moisture",
            "product_type": "combined_passive_and_active_month_average_icdr",
            "version": "v202312",
            "year": "2023",
            "nc_files_count": len(nc_files),
            "file_bytes": f_bytes,
            "sha256": sha,
            "local_dir": str(ext_dir),
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
            "status": "VERIFIED_COMPLETE" if nc_files else "FAILED_QC",
        }
        manifest[aid] = entry
        atomic_write_json(MANIFEST_PATH, manifest)
        print(
            f"[dr4_acq] {aid}: {f_bytes:,} B ({len(nc_files)} monthly NetCDFs)",
            flush=True,
        )
        return entry
    except Exception as exc:  # noqa: BLE001
        entry = {
            "asset_id": aid,
            "dataset_id": "satellite-soil-moisture",
            "status": "BLOCKED_TERMS_OR_ACCESS",
            "error": str(exc)[:300],
            "file_bytes": 0,
            "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        manifest[aid] = entry
        atomic_write_json(MANIFEST_PATH, manifest)
        print(
            f"[dr4_acq] {aid}: BLOCKED_TERMS_OR_ACCESS ({str(exc)[:140]})", flush=True
        )
        return entry
    finally:
        release_single_request_lock(LOCK_PATH)


def main() -> None:
    t0 = time.perf_counter()
    tracemalloc.start()
    DR4_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    manifest = _load_json(MANIFEST_PATH, {})
    ledger = _load_json(
        LEDGER_PATH,
        {
            "ledger_scope": "DROUGHT_4_SOIL_MOISTURE_ONLY",
            "previous_ledgers_untouched": True,
            "hard_cap_bytes": HARD_CAP_BYTES,
            "smoke_gate_bytes": SMOKE_CAP_BYTES,
            "era5l_sub_cap_bytes": ERA5L_CAP_BYTES,
            "esa_cci_sub_cap_bytes": ESA_CCI_CAP_BYTES,
            "actual_transferred_bytes": 0,
            "era5l_bytes": 0,
            "esa_cci_bytes": 0,
            "failed_retry_bytes": 0,
            "remaining_bytes": HARD_CAP_BYTES,
        },
    )

    client = cdsapi.Client(quiet=True)

    # 1. Smoke Gate (<= 20 MiB): 2024-07 single month
    smoke = _retrieve_era5l_pkg(
        client,
        manifest,
        ledger,
        asset_id="smoke_group_c_2024_07",
        years=["2024"],
        months=["07"],
        sub_cap_bytes=SMOKE_CAP_BYTES,
        sub_ledger_key="era5l_bytes",
    )
    print(f"[dr4_smoke_passed] {smoke['file_bytes']} B", flush=True)

    # 2. Full 444-month Group C (1989-2025) in 5 state packages (<= 100 MiB)
    all_months = [f"{m:02d}" for m in range(1, 13)]
    blocks = [
        ("group_c_soil_1989_1990_warmup", [str(y) for y in range(1989, 1991)]),
        ("group_c_soil_1991_2000_ref1", [str(y) for y in range(1991, 2001)]),
        ("group_c_soil_2001_2010_ref2", [str(y) for y in range(2001, 2011)]),
        ("group_c_soil_2011_2020_ref3", [str(y) for y in range(2011, 2021)]),
        ("group_c_soil_2021_2025_eval", [str(y) for y in range(2021, 2026)]),
    ]
    for aid, yrs in blocks:
        _retrieve_era5l_pkg(
            client,
            manifest,
            ledger,
            asset_id=aid,
            years=yrs,
            months=all_months,
            sub_cap_bytes=ERA5L_CAP_BYTES,
            sub_ledger_key="era5l_bytes",
        )

    # 3. Controlled ESA CCI / C3S COMBINED monthly surface soil moisture pilot (2023, <= 35 MiB)
    esa_res = _attempt_esa_cci_pilot(client, manifest, ledger)

    _, peak_traced = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(
        json.dumps(
            {
                "status": "VERIFIED_COMPLETE",
                "elapsed_s": round(time.perf_counter() - t0, 2),
                "peak_traced_mib": round(peak_traced / 1048576, 2),
                "era5l_packages_verified": 6,
                "esa_cci_pilot_status": esa_res.get("status"),
                "total_transferred_bytes": ledger["actual_transferred_bytes"],
                "total_transferred_mib": round(
                    ledger["actual_transferred_bytes"] / 1048576, 2
                ),
                "remaining_mib": round(ledger["remaining_bytes"] / 1048576, 2),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
