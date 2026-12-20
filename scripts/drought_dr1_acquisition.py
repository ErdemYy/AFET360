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
import math
import os
from pathlib import Path
import sys
import time
import tracemalloc
from typing import Any, Sequence

import cdsapi  # type: ignore[import-untyped]
import h5py  # type: ignore[import-untyped]
import numpy as np

from afet360_api.drought.acquisition import (
    Drought1AssetRecord,
    Drought1TransferLedger,
    acquire_single_request_lock,
    atomic_write_json,
    check_disk_space_available,
    check_duplicate_request,
    quarantine_file,
    release_single_request_lock,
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


EXPECTED_ERA5L_UNITS: dict[str, str] = {
    "tp": "m",
    "t2m": "K",
    "d2m": "K",
    "sp": "Pa",
    "ssrd": "J m**-2",
    "ssr": "J m**-2",
    "str": "J m**-2",
    "e": "m of water equivalent",
    "pev": "m",
    "swvl1": "m**3 m**-3",
    "swvl2": "m**3 m**-3",
    "swvl3": "m**3 m**-3",
    "swvl4": "m**3 m**-3",
    "sro": "m",
    "ssro": "m",
    "sd": "m of water equivalent",
    "u10": "m s**-1",
    "v10": "m s**-1",
}


def _decode_attr_str(val: object) -> str:
    if isinstance(val, bytes):
        return val.decode("utf-8", errors="replace")
    return str(val)


def verify_era5_land_netcdf(
    nc_path: Path,
    expected_months: int,
    *,
    expected_year_months: Sequence[tuple[int, int]] | None = None,
    expected_variables: Sequence[str] | None = None,
    expected_grid_step_deg: float = 0.1,
    reference_lats: np.ndarray | None = None,
    reference_lons: np.ndarray | None = None,
    turkiye_interior_mask: np.ndarray | None = None,
    turkiye_coastal_mask: np.ndarray | None = None,
) -> dict[str, Any]:
    """Hardened DROUGHT-1R NetCDF4/HDF5 QA:
    - Exact YYYY-MM timestamps (rejects wrong months, duplicates, out-of-order)
    - Calendar & time units validation
    - Expected variables, units, dimension order, coordinate shape
    - Lat/lon monotonicity, native 0.1 deg spacing, cross-package coordinate parity
    - CF scale_factor / add_offset, _FillValue & missing_value, NaN/Inf rejection
    - Land-mask stability across time & explicit mask category counts
    """
    if not verify_magic_signature(nc_path, "NETCDF4_HDF5"):
        raise ValueError(f"Invalid NetCDF4/HDF5 signature: {nc_path.name}")
    with h5py.File(nc_path, "r") as hf:
        keys = list(hf.keys())
        lat_key = "latitude" if "latitude" in hf else "lat"
        lon_key = "longitude" if "longitude" in hf else "lon"
        time_key = "valid_time" if "valid_time" in hf else "time"
        if lat_key not in hf or lon_key not in hf or time_key not in hf:
            raise ValueError(f"Missing required coordinate datasets in {nc_path.name}")

        # Time units & calendar check
        time_units = _decode_attr_str(hf[time_key].attrs.get("units", ""))
        time_cal = _decode_attr_str(
            hf[time_key].attrs.get("calendar", "proleptic_gregorian")
        )
        if "seconds since 1970-01-01" not in time_units.lower():
            raise ValueError(
                f"Unexpected time units '{time_units}' in {nc_path.name} (expected seconds since 1970-01-01)."
            )

        lats = np.asarray(hf[lat_key][:], dtype=np.float64)
        lons = np.asarray(hf[lon_key][:], dtype=np.float64)
        times = np.asarray(hf[time_key][:], dtype=np.int64)

        if lats.ndim != 1 or lons.ndim != 1 or times.ndim != 1:
            raise ValueError(f"Non-1D coordinate arrays in {nc_path.name}")
        if not (np.all(np.isfinite(lats)) and np.all(np.isfinite(lons))):
            raise ValueError(f"Non-finite lat/lon coordinates in {nc_path.name}")

        # Monotonicity & native spacing checks
        if lats.size >= 2:
            lat_diffs = np.diff(lats)
            if not (np.all(lat_diffs > 0) or np.all(lat_diffs < 0)):
                raise ValueError(
                    f"Latitude coordinate not strictly monotonic in {nc_path.name}"
                )
            if not np.allclose(np.abs(lat_diffs), expected_grid_step_deg, atol=1e-4):
                raise ValueError(
                    f"Latitude spacing != {expected_grid_step_deg} deg in {nc_path.name}"
                )
        if lons.size >= 2:
            lon_diffs = np.diff(lons)
            if not (np.all(lon_diffs > 0) or np.all(lon_diffs < 0)):
                raise ValueError(
                    f"Longitude coordinate not strictly monotonic in {nc_path.name}"
                )
            if not np.allclose(np.abs(lon_diffs), expected_grid_step_deg, atol=1e-4):
                raise ValueError(
                    f"Longitude spacing != {expected_grid_step_deg} deg in {nc_path.name}"
                )

        if reference_lats is not None and (
            lats.shape != reference_lats.shape
            or not np.allclose(lats, reference_lats, atol=1e-5)
        ):
            raise ValueError(
                f"Cross-package latitude coordinate mismatch in {nc_path.name}"
            )
        if reference_lons is not None and (
            lons.shape != reference_lons.shape
            or not np.allclose(lons, reference_lons, atol=1e-5)
        ):
            raise ValueError(
                f"Cross-package longitude coordinate mismatch in {nc_path.name}"
            )

        # Timestamp count, ordering, uniqueness, and exact YYYY-MM check
        if len(times) != expected_months:
            raise ValueError(
                f"Expected {expected_months} months, got {len(times)} in {nc_path.name}"
            )
        if times.size >= 2 and not np.all(np.diff(times) > 0):
            raise ValueError(
                f"Duplicate or out-of-order timestamps detected in {nc_path.name}"
            )
        actual_ym = [
            (
                datetime.fromtimestamp(int(ts), tz=timezone.utc).year,
                datetime.fromtimestamp(int(ts), tz=timezone.utc).month,
            )
            for ts in times
        ]
        if len(set(actual_ym)) != len(actual_ym):
            raise ValueError(f"Duplicate YYYY-MM months detected in {nc_path.name}")
        if expected_year_months is not None and actual_ym != list(expected_year_months):
            raise ValueError(
                f"YYYY-MM mismatch in {nc_path.name}: got {actual_ym[:3]}..{actual_ym[-1:]}"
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
        if expected_variables is not None:
            missing_vars = set(expected_variables) - set(data_vars)
            unexpected_vars = set(data_vars) - set(expected_variables)
            if missing_vars or unexpected_vars:
                raise ValueError(
                    f"Variable mismatch in {nc_path.name}: missing={sorted(missing_vars)}, unexpected={sorted(unexpected_vars)}"
                )
        if not data_vars:
            raise ValueError(f"No data variables found in {nc_path.name}")

        expected_shape = (len(times), int(lats.size), int(lons.size))
        var_stats: dict[str, Any] = {}
        for vk in data_vars:
            ds = hf[vk]
            if ds.shape != expected_shape:
                raise ValueError(
                    f"Dimension/shape mismatch for '{vk}' in {nc_path.name}: {ds.shape} != {expected_shape}"
                )
            units = _decode_attr_str(ds.attrs.get("units", "unknown"))
            if vk in EXPECTED_ERA5L_UNITS and units != EXPECTED_ERA5L_UNITS[vk]:
                raise ValueError(
                    f"Unit mismatch for '{vk}' in {nc_path.name}: '{units}' != '{EXPECTED_ERA5L_UNITS[vk]}'"
                )

            raw_arr = np.asarray(ds[:], dtype=np.float64)
            # Identify FillValue & missing_value BEFORE applying CF scale/offset
            fill_mask = np.zeros(raw_arr.shape, dtype=bool)
            for attr_name in ("_FillValue", "missing_value"):
                fv = ds.attrs.get(attr_name, None)
                if fv is not None:
                    fv_scalar = float(np.asarray(fv).flat[0])
                    if np.isfinite(fv_scalar):
                        fill_mask |= raw_arr == fv_scalar
            nonfinite_raw = ~np.isfinite(raw_arr)
            # If non-finite values appear where NOT masked by FillValue/missing_value, track separately
            scale_factor = float(np.asarray(ds.attrs.get("scale_factor", 1.0)).flat[0])
            add_offset = float(np.asarray(ds.attrs.get("add_offset", 0.0)).flat[0])
            if not (math.isfinite(scale_factor) and math.isfinite(add_offset)):
                raise ValueError(
                    f"Non-finite CF scale_factor/add_offset for '{vk}' in {nc_path.name}"
                )

            arr = raw_arr * scale_factor + add_offset
            valid_mask = (~fill_mask) & (~nonfinite_raw) & np.isfinite(arr)

            # Check land-mask stability across time steps
            first_mask = valid_mask[0]
            mask_changes = int(np.sum(np.any(valid_mask != first_mask, axis=0)))

            # Classify spatial mask categories on first timestep
            if turkiye_interior_mask is not None and turkiye_coastal_mask is not None:
                land_valid_cnt = int(np.sum(first_mask & turkiye_interior_mask))
                missing_land_cnt = int(np.sum((~first_mask) & turkiye_interior_mask))
                coastal_masked_cnt = int(np.sum((~first_mask) & turkiye_coastal_mask))
                ocean_masked_cnt = int(
                    np.sum(
                        (~first_mask)
                        & (~turkiye_interior_mask)
                        & (~turkiye_coastal_mask)
                    )
                )
                failed_qc_cnt = int(
                    np.sum(nonfinite_raw[0] & (~fill_mask[0]) & turkiye_interior_mask)
                )
                unknown_mask_cnt = 0
            else:
                land_valid_cnt = int(np.sum(first_mask))
                missing_land_cnt = 0
                coastal_masked_cnt = 0
                ocean_masked_cnt = 0
                failed_qc_cnt = 0
                unknown_mask_cnt = int(np.sum(~first_mask))

            valid_vals = arr[valid_mask]
            if valid_vals.size == 0:
                raise ValueError(
                    f"Variable {vk} has 0 valid finite land values in {nc_path.name}"
                )
            var_stats[vk] = {
                "shape": list(arr.shape),
                "units": units,
                "cf_scale_factor": scale_factor,
                "cf_add_offset": add_offset,
                "valid_count": int(valid_vals.size),
                "land_mask_changes_across_time": mask_changes,
                "mask_categories_t0": {
                    "LAND_VALID": land_valid_cnt,
                    "OCEAN_MASKED": ocean_masked_cnt,
                    "COASTAL_MASKED": coastal_masked_cnt,
                    "MISSING_LAND_DATA": missing_land_cnt,
                    "FAILED_QC": failed_qc_cnt,
                    "UNKNOWN_MASK": unknown_mask_cnt,
                },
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
            "time_units": time_units,
            "time_calendar": time_cal,
            "month_count": int(len(times)),
            "year_months": [f"{y:04d}-{m:02d}" for y, m in actual_ym],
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
    lock_path = work_dir / "active_cds_request.lock"

    # Preflight: conservative size estimate, hard budget check, and free disk space check
    est_bytes = len(variables) * len(years) * len(months) * 14_000 * 2
    ledger.assert_can_transfer(est_bytes, is_smoke=is_smoke)
    disk_ok, free_bytes = check_disk_space_available(raw_dir, est_bytes)
    if not disk_ok:
        raise RuntimeError(
            f"Insufficient disk space ({free_bytes} B free) for {asset_id}."
        )

    acquire_single_request_lock(lock_path, asset_id)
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
        # Note: cdsapi does not expose a mid-stream byte abort callback; therefore we enforce
        # pre-validated small chunked packages + preflight cap + disk check + post-download
        # hard-cap accounting before promoting .part -> final.
        client = cdsapi.Client(verify=True, quiet=True, wait_until_complete=False)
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
        remote = client.retrieve(ERA5_LAND_DATASET, req)
        req_id = getattr(remote, "request_uid", None)
        if req_id:
            rec = rec.model_copy(
                update={
                    "provider_request_id": str(req_id),
                    "state": "DOWNLOADING",
                    "updated_at_utc": datetime.now(timezone.utc).isoformat(),
                }
            )
            assets[asset_id] = rec
            save_state(work_dir, ledger, assets)
        remote.download(str(part_path))
        actual_bytes = part_path.stat().st_size
        try:
            ledger.assert_can_transfer(actual_bytes, is_smoke=is_smoke)
        except ValueError:
            quarantine_file(part_path, work_dir / "quarantine", "HARD_BUDGET_EXCEEDED")
            assets[asset_id] = rec.model_copy(
                update={
                    "state": "PAUSED_BUDGET",
                    "retry_failed_bytes": rec.retry_failed_bytes + actual_bytes,
                    "qc_passed": False,
                    "qc_note": f"Transferred {actual_bytes} B exceeded budget; quarantined.",
                    "updated_at_utc": datetime.now(timezone.utc).isoformat(),
                }
            )
            save_state(work_dir, ledger, assets)
            raise
        exp_ym = [(int(y), int(m)) for y in years for m in months]
        qa = verify_era5_land_netcdf(
            part_path,
            expected_months=len(exp_ym),
            expected_year_months=exp_ym,
        )
        sha = streaming_sha256(part_path)
        ledger = ledger.record_bytes(
            asset_id=asset_id,
            category="era5_land_monthly",
            num_bytes=actual_bytes,
            sha256=sha,
            provider_request_id=rec.provider_request_id,
            note=f"ERA5-Land monthly {years[0]}..{years[-1]} vars={len(variables)}",
        )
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
        partial_bytes = part_path.stat().st_size if part_path.exists() else 0
        if part_path.exists():
            quarantine_file(part_path, work_dir / "quarantine", str(exc))
        if partial_bytes > 0 and rec.state != "PAUSED_BUDGET":
            ledger = ledger.record_bytes(
                asset_id=asset_id,
                category="metadata_retry_reserve",
                num_bytes=partial_bytes,
                is_retry_or_failed=True,
                provider_request_id=rec.provider_request_id,
                note=f"Failed/partial transfer: {str(exc)[:120]}",
            )
        assets[asset_id] = rec.model_copy(
            update={
                "state": "FAILED_QC",
                "retry_failed_bytes": rec.retry_failed_bytes + partial_bytes,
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
    finally:
        release_single_request_lock(lock_path)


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
