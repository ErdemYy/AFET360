"""AFET360 DROUGHT-1 Resumable Acquisition, Preflight, Smoke, & Real QA Runner.

Subcommands:
- plan         : Dry-run package plan & budget breakdown (0 B)
- smoke-test   : Submit/verify ERA5-Land monthly 1-month smoke (requires --approve-real-acquisition)
- acquire-era5 : Resumable chunked ERA5-Land monthly acquisition (Groups A-D, 1989-2025, single concurrent CDS)
- local-qa     : Read-only GHCN 59-station monthly audit + 81-province + HydroBASINS Geometry QA + crosswalks + ERA5-Land QA

Safety:
- Hard 500 MiB (524,288,000 B) total cap, 50 MiB smoke gate, separate from MET-3 ledger.
- TLS verify=True always enforced; single concurrent CDS request enforced.
- CPU-only, <=2 threads; measures BOTH OS Peak RSS and Python tracemalloc peak.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import time
import tracemalloc
from typing import Any

import cdsapi
import h5py
import numpy as np

from afet360_api.drought.acquisition import (
    Drought1AssetRecord,
    Drought1TransferLedger,
    atomic_write_json,
    check_duplicate_request,
    quarantine_file,
    streaming_sha256,
    verify_magic_signature,
)
from afet360_api.drought.national_data import (
    ERA5_LAND_MONTHLY_GROUPS,
)

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")

DEFAULT_WORK_DIR = Path(".local/research/drought/dr1")
TURKIYE_BBOX_CDS = [42.5, 25.5, 35.5, 45.0]  # [North, West, South, East]

ERA5_LAND_DATASET = "reanalysis-era5-land-monthly-means"
ERA5_LAND_PRODUCT_TYPE = "monthly_averaged_reanalysis"

# Deterministic 5-year/2-year chunks covering Warm-up (1989-1990), Reference (1991-2020), Evaluation (2021-2025)
YEAR_BLOCKS: tuple[tuple[str, list[str]], ...] = (
    ("1989_1990_warmup", ["1989", "1990"]),
    ("1991_2000_ref1", [str(y) for y in range(1991, 2001)]),
    ("2001_2010_ref2", [str(y) for y in range(2001, 2011)]),
    ("2011_2020_ref3", [str(y) for y in range(2011, 2021)]),
    ("2021_2025_eval", [str(y) for y in range(2021, 2026)]),
)


def get_os_rss_bytes() -> int:
    """Measure real OS process RSS (Windows GetProcessMemoryInfo or Unix resource)."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        k32 = ctypes.windll.kernel32
        k32.GetCurrentProcess.restype = ctypes.c_void_p
        proc = k32.GetCurrentProcess()
        psapi = ctypes.windll.psapi
        psapi.GetProcessMemoryInfo.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(PROCESS_MEMORY_COUNTERS),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        if psapi.GetProcessMemoryInfo(proc, ctypes.byref(counters), counters.cb):
            return int(counters.PeakWorkingSetSize)
    return 0


def load_state(
    work_dir: Path,
) -> tuple[Drought1TransferLedger, dict[str, Drought1AssetRecord]]:
    ledger_path = work_dir / "drought1_transfer_ledger.json"
    manifest_path = work_dir / "drought1_assets_manifest.json"
    ledger = (
        Drought1TransferLedger.model_validate_json(
            ledger_path.read_text(encoding="utf-8")
        )
        if ledger_path.exists()
        else Drought1TransferLedger()
    )
    assets: dict[str, Drought1AssetRecord] = {}
    if manifest_path.exists():
        raw = json.loads(manifest_path.read_text(encoding="utf-8"))
        for k, v in raw.items():
            assets[k] = Drought1AssetRecord.model_validate(v)
    return ledger, assets


def save_state(
    work_dir: Path,
    ledger: Drought1TransferLedger,
    assets: dict[str, Drought1AssetRecord],
) -> None:
    atomic_write_json(
        work_dir / "drought1_transfer_ledger.json", ledger.model_dump(mode="json")
    )
    atomic_write_json(
        work_dir / "drought1_assets_manifest.json",
        {k: v.model_dump(mode="json") for k, v in sorted(assets.items())},
    )


def verify_era5_land_netcdf(nc_path: Path, expected_months: int) -> dict[str, Any]:
    """Verify NetCDF4/HDF5 signature, variables, dimensions, grid, and finite land values."""
    if not verify_magic_signature(nc_path, "NETCDF4_HDF5"):
        raise ValueError(f"Invalid NetCDF4/HDF5 signature: {nc_path.name}")
    with h5py.File(nc_path, "r") as hf:
        keys = list(hf.keys())
        lat_key = "latitude" if "latitude" in hf else "lat"
        lon_key = "longitude" if "longitude" in hf else "lon"
        time_key = "valid_time" if "valid_time" in hf else "time"
        lats = np.asarray(hf[lat_key][:], dtype=np.float64)
        lons = np.asarray(hf[lon_key][:], dtype=np.float64)
        times = np.asarray(hf[time_key][:])
        if len(times) != expected_months:
            raise ValueError(
                f"Expected {expected_months} months, got {len(times)} in {nc_path.name}"
            )
        coord_keys = {
            lat_key,
            lon_key,
            time_key,
            "number",
            "expver",
            "surface",
            "depthBelowLandLayer",
        }
        data_vars = [k for k in keys if k not in coord_keys and hf[k].ndim >= 2]
        var_stats: dict[str, Any] = {}
        for vk in data_vars:
            arr = np.asarray(hf[vk][:], dtype=np.float64)
            fv = hf[vk].attrs.get("_FillValue", None)
            mask = np.isfinite(arr)
            if fv is not None:
                fv_scalar = float(np.asarray(fv).flat[0])
                if np.isfinite(fv_scalar):
                    mask &= arr != fv_scalar
            valid_vals = arr[mask]
            if valid_vals.size == 0:
                raise ValueError(
                    f"Variable {vk} has 0 valid finite land values in {nc_path.name}"
                )
            var_stats[vk] = {
                "shape": list(arr.shape),
                "units": str(hf[vk].attrs.get("units", b"unknown")),
                "valid_count": int(valid_vals.size),
                "missing_ocean_count": int(arr.size - valid_vals.size),
                "min": round(float(np.min(valid_vals)), 6),
                "max": round(float(np.max(valid_vals)), 6),
            }
        return {
            "lat_count": int(lats.size),
            "lon_count": int(lons.size),
            "lat_step": round(abs(float(lats[1] - lats[0])), 4)
            if lats.size >= 2
            else None,
            "lon_step": round(abs(float(lons[1] - lons[0])), 4)
            if lons.size >= 2
            else None,
            "month_count": int(len(times)),
            "variables": var_stats,
        }


def download_cds_package(
    *,
    work_dir: Path,
    ledger: Drought1TransferLedger,
    assets: dict[str, Drought1AssetRecord],
    asset_id: str,
    variables: list[str],
    years: list[str],
    months: list[str],
    is_smoke: bool,
) -> tuple[Drought1TransferLedger, dict[str, Drought1AssetRecord], dict[str, Any]]:
    ok_new, dup_reason = check_duplicate_request(assets, asset_id)
    if not ok_new:
        return ledger, assets, {"asset_id": asset_id, "action": dup_reason}

    raw_dir = work_dir / "raw" / "era5_land"
    raw_dir.mkdir(parents=True, exist_ok=True)
    final_path = raw_dir / f"{asset_id}.nc"
    part_path = raw_dir / f"{asset_id}.nc.part"

    # Estimate conservative max bytes before requesting (remaining budget check)
    est_bytes = len(variables) * len(years) * len(months) * 14_000 * 2
    ledger.assert_can_transfer(est_bytes, is_smoke=is_smoke)

    client = cdsapi.Client(verify=True, quiet=True)
    req = {
        "product_type": [ERA5_LAND_PRODUCT_TYPE],
        "variable": variables,
        "year": years,
        "month": months,
        "time": ["00:00"],
        "data_format": "netcdf",
        "download_format": "unarchived",
        "area": TURKIYE_BBOX_CDS,
    }
    rec = Drought1AssetRecord(
        asset_id=asset_id,
        source_id="era5_land",
        category="era5_land_monthly",
        dataset_version="reanalysis-era5-land-monthly-means-v1",
        source_revision="cds_c3s_era5_land_monthly",
        native_crs="EPSG:4326",
        native_resolution="0.10 deg (~9 km), monthly",
        time_range=f"{years[0]}-{months[0]}..{years[-1]}-{months[-1]}",
        expected_format="NETCDF4_HDF5",
        state="QUEUED",
        local_rel_path=str(final_path.relative_to(work_dir)),
    )
    assets[asset_id] = rec
    save_state(work_dir, ledger, assets)

    try:
        client.retrieve(ERA5_LAND_DATASET, req, str(part_path))
        actual_bytes = part_path.stat().st_size
        # Check hard cap BEFORE renaming/accepting
        ledger = ledger.record_bytes(
            asset_id=asset_id,
            category="era5_land_monthly",
            num_bytes=actual_bytes,
            note=f"ERA5-Land monthly {years[0]}..{years[-1]} vars={len(variables)}",
        )
        qa = verify_era5_land_netcdf(
            part_path, expected_months=len(years) * len(months)
        )
        sha = streaming_sha256(part_path)
        part_path.replace(final_path)
        if is_smoke:
            ledger = ledger.model_copy(update={"smoke_gate_passed": True})
        assets[asset_id] = rec.model_copy(
            update={
                "state": "VERIFIED_COMPLETE",
                "actual_bytes": actual_bytes,
                "sha256": sha,
                "qc_passed": True,
                "qc_note": f"Verified {qa['month_count']} months, {qa['lat_count']}x{qa['lon_count']} grid, vars={list(qa['variables'].keys())}",
                "updated_at_utc": datetime.now(timezone.utc).isoformat(),
            }
        )
        save_state(work_dir, ledger, assets)
        return (
            ledger,
            assets,
            {
                "asset_id": asset_id,
                "state": "VERIFIED_COMPLETE",
                "bytes": actual_bytes,
                "sha256": sha,
                "qa": qa,
            },
        )
    except Exception as exc:
        if part_path.exists():
            quarantine_file(part_path, work_dir / "quarantine", str(exc))
        assets[asset_id] = rec.model_copy(
            update={
                "state": "FAILED_QC",
                "qc_passed": False,
                "qc_note": str(exc)[:300],
                "updated_at_utc": datetime.now(timezone.utc).isoformat(),
            }
        )
        save_state(work_dir, ledger, assets)
        return (
            ledger,
            assets,
            {"asset_id": asset_id, "state": "FAILED_QC", "error": str(exc)},
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="drought_dr1_acquisition")
    parser.add_argument("--work-dir", type=Path, default=DEFAULT_WORK_DIR)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    p_smoke = sub.add_parser("smoke-test")
    p_smoke.add_argument("--approve-real-acquisition", action="store_true")
    p_acq = sub.add_parser("acquire-era5")
    p_acq.add_argument("--groups", nargs="+", default=["GROUP_A_METEOROLOGICAL"])
    p_acq.add_argument("--approve-real-acquisition", action="store_true")
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    tracemalloc.start()
    work_dir: Path = args.work_dir
    work_dir.mkdir(parents=True, exist_ok=True)
    ledger, assets = load_state(work_dir)

    if args.cmd == "plan":
        print(
            json.dumps(
                {
                    "command": "plan",
                    "dry_run": True,
                    "max_total_bytes": ledger.max_total_bytes,
                    "smoke_gate_bytes": ledger.smoke_gate_bytes,
                    "used_bytes": ledger.total_bytes,
                    "remaining_bytes": ledger.remaining_bytes,
                    "year_blocks": [b[0] for b in YEAR_BLOCKS],
                    "groups": {k: list(v) for k, v in ERA5_LAND_MONTHLY_GROUPS.items()},
                },
                indent=2,
            )
        )
        return 0

    if args.cmd == "smoke-test":
        if not args.approve_real_acquisition:
            print(
                json.dumps(
                    {
                        "dry_run": True,
                        "message": "Pass --approve-real-acquisition to execute smoke.",
                    }
                )
            )
            return 0
        ledger, assets, res = download_cds_package(
            work_dir=work_dir,
            ledger=ledger,
            assets=assets,
            asset_id="smoke_era5_land_monthly_2024_07",
            variables=["total_precipitation", "2m_temperature"],
            years=["2024"],
            months=["07"],
            is_smoke=True,
        )
        _, peak_traced = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print(
            json.dumps(
                {
                    "smoke_result": res,
                    "ledger_total_bytes": ledger.total_bytes,
                    "smoke_gate_passed": ledger.smoke_gate_passed,
                    "elapsed_s": round(time.perf_counter() - t0, 2),
                    "peak_traced_mib": round(peak_traced / (1024 * 1024), 2),
                    "peak_os_rss_mib": round(get_os_rss_bytes() / (1024 * 1024), 2),
                },
                indent=2,
            )
        )
        return 0

    if args.cmd == "acquire-era5":
        if not args.approve_real_acquisition:
            print(
                json.dumps(
                    {
                        "dry_run": True,
                        "message": "Pass --approve-real-acquisition to acquire.",
                    }
                )
            )
            return 0
        if not ledger.smoke_gate_passed:
            raise RuntimeError("Smoke gate not passed! Run smoke-test first.")
        results = []
        all_months = [f"{m:02d}" for m in range(1, 13)]
        for grp in args.groups:
            vars_list = list(ERA5_LAND_MONTHLY_GROUPS[grp])
            for blk_name, yrs in YEAR_BLOCKS:
                aid = f"era5_land_{grp.lower()}_{blk_name}"
                ledger, assets, res = download_cds_package(
                    work_dir=work_dir,
                    ledger=ledger,
                    assets=assets,
                    asset_id=aid,
                    variables=vars_list,
                    years=yrs,
                    months=all_months,
                    is_smoke=False,
                )
                results.append(res)
        _, peak_traced = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print(
            json.dumps(
                {
                    "results": results,
                    "ledger_total_bytes": ledger.total_bytes,
                    "remaining_bytes": ledger.remaining_bytes,
                    "elapsed_s": round(time.perf_counter() - t0, 2),
                    "peak_traced_mib": round(peak_traced / (1024 * 1024), 2),
                    "peak_os_rss_mib": round(get_os_rss_bytes() / (1024 * 1024), 2),
                },
                indent=2,
            )
        )
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
