"""DROUGHT-3 Controlled Group B ERA5-Land Acquisition (<= 250 MiB Cap, 50 MiB Smoke Gate).

Enforces:
- Separate DROUGHT-3 transfer ledger (never touches MET-3 / DR1 / DR2 / DR2R ledgers).
- Single concurrent CDS request lock, persisted request ID, atomic .part -> final, SHA-256.
- Exact grid_fingerprint parity with DROUGHT-1/2R reference grid.
- Automatic ECMWF DR2_ERA5L_ACCUMULATION_202209_202402 protection:
  - Instantaneous/state vars (d2m, sp, u10, v10): monthly_averaged_reanalysis (1989-2025).
  - Accumulated flux vars (ssrd, ssr, str, e, pev):
      * Unaffected periods (1989-2020, 2021-01..2022-08, 2024-03..2025-12): monthly_averaged_reanalysis.
      * Affected 18 months (2022-09..2024-02): monthly_averaged_reanalysis_by_hour_of_day at 00:00 UTC.
- Does NOT re-download tp or t2m (already verified in DR1/DR2R).
"""

from __future__ import annotations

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

DR3_DIR = Path(".local/research/drought/dr3")
RAW_DIR = DR3_DIR / "raw_group_b"
QUARANTINE_DIR = DR3_DIR / "quarantine"
LEDGER_PATH = DR3_DIR / "drought3_transfer_ledger.json"
MANIFEST_PATH = DR3_DIR / "drought3_group_b_manifest.json"
LOCK_PATH = DR3_DIR / ".cds_dr3.lock"

DR3_CAP_BYTES = 250 * 1024 * 1024  # 262,144,000 B
DR3_SMOKE_CAP_BYTES = 50 * 1024 * 1024  # 52,428,800 B (inside 250 MiB)
TURKIYE_BBOX = [42.5, 25.5, 35.5, 45.0]
REF_GRID_FP = "e5a640e5e1ae77e385e4ea8736c7feb2a21c16dfbbd12401cd63638f612b0bda"
DATASET_ID = "reanalysis-era5-land-monthly-means"

STATE_VARS_CDS = [
    "2m_dewpoint_temperature",
    "surface_pressure",
    "10m_u_component_of_wind",
    "10m_v_component_of_wind",
]
STATE_VARS_NC = ("d2m", "sp", "u10", "v10")

ACCUM_VARS_CDS = [
    "surface_solar_radiation_downwards",
    "surface_net_solar_radiation",
    "surface_net_thermal_radiation",
    "total_evaporation",
    "potential_evaporation",
]
ACCUM_VARS_NC = ("ssrd", "ssr", "str", "e", "pev")

ALL_MONTHS = [f"{m:02d}" for m in range(1, 13)]


def _load_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if path.exists():
        return dict(json.loads(path.read_text(encoding="utf-8")))
    return dict(default)


def _verify_group_b_nc(
    nc_path: Path,
    *,
    expected_ym: list[tuple[int, int]],
    expected_vars: tuple[str, ...],
) -> dict[str, Any]:
    with h5py.File(nc_path, "r") as hf:
        t_key = "valid_time" if "valid_time" in hf else "time"
        raw_t = np.asarray(hf[t_key][:], dtype=np.int64)
        decoded_ym = [
            (
                datetime.fromtimestamp(int(ts), timezone.utc).year,
                datetime.fromtimestamp(int(ts), timezone.utc).month,
            )
            for ts in raw_t.tolist()
        ]
        if decoded_ym != expected_ym:
            raise ValueError(
                f"YM mismatch in {nc_path.name}: got {len(decoded_ym)} ({decoded_ym[:2]}..) vs expected {len(expected_ym)}"
            )
        lats = np.asarray(hf["latitude"][:], dtype=np.float64)
        lons = np.asarray(hf["longitude"][:], dtype=np.float64)
        grid_fp = compute_grid_fingerprint(lats.tolist(), lons.tolist())
        if grid_fp != REF_GRID_FP:
            raise ValueError(f"Grid fingerprint mismatch in {nc_path.name}: {grid_fp}")

        var_meta: dict[str, dict[str, Any]] = {}
        for vk in expected_vars:
            if vk not in hf:
                raise ValueError(f"Missing variable '{vk}' in {nc_path.name}")
            ds = hf[vk]
            arr = np.asarray(ds[:], dtype=np.float64)
            if arr.shape != (len(decoded_ym), lats.size, lons.size):
                raise ValueError(f"Shape mismatch for '{vk}': {arr.shape}")
            units_raw = ds.attrs.get("units", b"")
            units = (
                units_raw.decode("utf-8", "ignore")
                if isinstance(units_raw, bytes)
                else str(units_raw)
            )
            fin = np.isfinite(arr)
            var_meta[vk] = {
                "units": units,
                "valid_t0_cells": int(np.sum(fin[0])),
                "min_val": round(float(np.nanmin(arr)), 6),
                "max_val": round(float(np.nanmax(arr)), 6),
                "mean_val": round(float(np.nanmean(arr)), 6),
            }
    return {
        "month_count": len(decoded_ym),
        "grid_fingerprint": grid_fp,
        "variables": var_meta,
    }


def _retrieve_package(
    asset_id: str,
    request_body: dict[str, Any],
    *,
    expected_ym: list[tuple[int, int]],
    expected_vars: tuple[str, ...],
    cap_bytes: int,
    ledger: dict[str, Any],
    manifest: dict[str, Any],
) -> dict[str, Any]:
    dest = RAW_DIR / f"{asset_id}.nc"
    if (
        asset_id in manifest
        and manifest[asset_id].get("status") == "VERIFIED_COMPLETE"
        and dest.exists()
    ):
        if streaming_sha256(dest) == manifest[asset_id].get("sha256"):
            return manifest[asset_id]

    spent = int(ledger.get("actual_transferred_bytes", 0))
    if spent >= cap_bytes:
        raise RuntimeError(f"DR3 budget cap reached: {spent} >= {cap_bytes}")
    check_disk_space_available(DR3_DIR, 200 * 1024 * 1024)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(".nc.part")
    acquire_single_request_lock(LOCK_PATH, asset_id)
    try:
        client = cdsapi.Client(quiet=True)
        res = client.retrieve(DATASET_ID, request_body)
        req_id = getattr(res, "reply", {}).get("request_id") or getattr(
            res, "location", "unknown"
        )
        res.download(str(part))
        size_b = part.stat().st_size
        ledger["actual_transferred_bytes"] = spent + size_b
        ledger["remaining_bytes"] = max(
            0, DR3_CAP_BYTES - ledger["actual_transferred_bytes"]
        )

        if ledger["actual_transferred_bytes"] > cap_bytes:
            q_p = quarantine_file(part, QUARANTINE_DIR, "CAP_EXCEEDED")
            ledger["failed_retry_bytes"] = (
                int(ledger.get("failed_retry_bytes", 0)) + size_b
            )
            atomic_write_json(LEDGER_PATH, ledger)
            raise RuntimeError(f"DR3 cap exceeded; quarantined at {q_p}")

        if not (
            verify_magic_signature(part, "NETCDF4_HDF5")
            or verify_magic_signature(part, "NETCDF3")
        ):
            q_p = quarantine_file(part, QUARANTINE_DIR, "BAD_MAGIC")
            ledger["failed_retry_bytes"] = (
                int(ledger.get("failed_retry_bytes", 0)) + size_b
            )
            atomic_write_json(LEDGER_PATH, ledger)
            raise RuntimeError(f"Invalid NetCDF magic; quarantined at {q_p}")

        qa = _verify_group_b_nc(
            part, expected_ym=expected_ym, expected_vars=expected_vars
        )
        part.replace(dest)
        sha = streaming_sha256(dest)
        rec = {
            "asset_id": asset_id,
            "status": "VERIFIED_COMPLETE",
            "dataset_id": DATASET_ID,
            "product_type": request_body["product_type"][0],
            "time_utc": request_body["time"][0],
            "variables": list(expected_vars),
            "provider_request_id": str(req_id),
            "month_count": qa["month_count"],
            "expected_ym_range": f"{expected_ym[0][0]:04d}-{expected_ym[0][1]:02d}..{expected_ym[-1][0]:04d}-{expected_ym[-1][1]:02d}",
            "grid_fingerprint": qa["grid_fingerprint"],
            "file_bytes": size_b,
            "sha256": sha,
            "qa": qa["variables"],
            "local_path": str(dest),
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        manifest[asset_id] = rec
        atomic_write_json(LEDGER_PATH, ledger)
        atomic_write_json(MANIFEST_PATH, manifest)
        print(
            f"[dr3_acq] {asset_id}: {size_b:,} B (total {ledger['actual_transferred_bytes'] / (1024 * 1024):.2f} MiB)",
            flush=True,
        )
        return rec
    finally:
        release_single_request_lock(LOCK_PATH)


def main() -> None:
    t0 = time.perf_counter()
    tracemalloc.start()
    DR3_DIR.mkdir(parents=True, exist_ok=True)
    ledger = _load_json(
        LEDGER_PATH,
        {
            "ledger_scope": "DROUGHT_3_GROUP_B_ET0_SPEI_ONLY",
            "hard_cap_bytes": DR3_CAP_BYTES,
            "smoke_gate_bytes": DR3_SMOKE_CAP_BYTES,
            "actual_transferred_bytes": 0,
            "failed_retry_bytes": 0,
            "remaining_bytes": DR3_CAP_BYTES,
            "previous_ledgers_untouched": True,
        },
    )
    manifest = _load_json(MANIFEST_PATH, {})

    # 1. Smoke Gate (<= 50 MiB): 1 month (2024-07) all 9 Group B variables
    smoke_rec = _retrieve_package(
        "smoke_group_b_2024_07",
        {
            "product_type": ["monthly_averaged_reanalysis"],
            "variable": STATE_VARS_CDS + ACCUM_VARS_CDS,
            "year": ["2024"],
            "month": ["07"],
            "time": ["00:00"],
            "data_format": "netcdf",
            "download_format": "unarchived",
            "area": TURKIYE_BBOX,
        },
        expected_ym=[(2024, 7)],
        expected_vars=STATE_VARS_NC + ACCUM_VARS_NC,
        cap_bytes=DR3_SMOKE_CAP_BYTES,
        ledger=ledger,
        manifest=manifest,
    )
    print("[smoke_passed]", smoke_rec["file_bytes"], "B", flush=True)

    # 2. Stream 1: Instantaneous/State variables (1989-2025, 5 blocks, unaffected by ECMWF accum bug)
    state_blocks = [
        ("group_b_state_1989_1990_warmup", [str(y) for y in range(1989, 1991)]),
        ("group_b_state_1991_2000_ref1", [str(y) for y in range(1991, 2001)]),
        ("group_b_state_2001_2010_ref2", [str(y) for y in range(2001, 2011)]),
        ("group_b_state_2011_2020_ref3", [str(y) for y in range(2011, 2021)]),
        ("group_b_state_2021_2025_eval", [str(y) for y in range(2021, 2026)]),
    ]
    for aid, yrs in state_blocks:
        exp_ym = [(int(y), m) for y in yrs for m in range(1, 13)]
        _retrieve_package(
            aid,
            {
                "product_type": ["monthly_averaged_reanalysis"],
                "variable": STATE_VARS_CDS,
                "year": yrs,
                "month": ALL_MONTHS,
                "time": ["00:00"],
                "data_format": "netcdf",
                "download_format": "unarchived",
                "area": TURKIYE_BBOX,
            },
            expected_ym=exp_ym,
            expected_vars=STATE_VARS_NC,
            cap_bytes=DR3_CAP_BYTES,
            ledger=ledger,
            manifest=manifest,
        )

    # 3. Stream 2: Accumulated Flux variables (unaffected blocks via monthly_averaged_reanalysis,
    #    affected 2022-09..2024-02 STRICTLY via monthly_averaged_reanalysis_by_hour_of_day 00:00 UTC!)
    accum_specs: list[tuple[str, str, list[str], list[str], list[tuple[int, int]]]] = [
        (
            "group_b_accum_1989_1990_warmup",
            "monthly_averaged_reanalysis",
            [str(y) for y in range(1989, 1991)],
            ALL_MONTHS,
            [(y, m) for y in range(1989, 1991) for m in range(1, 13)],
        ),
        (
            "group_b_accum_1991_2000_ref1",
            "monthly_averaged_reanalysis",
            [str(y) for y in range(1991, 2001)],
            ALL_MONTHS,
            [(y, m) for y in range(1991, 2001) for m in range(1, 13)],
        ),
        (
            "group_b_accum_2001_2010_ref2",
            "monthly_averaged_reanalysis",
            [str(y) for y in range(2001, 2011)],
            ALL_MONTHS,
            [(y, m) for y in range(2001, 2011) for m in range(1, 13)],
        ),
        (
            "group_b_accum_2011_2020_ref3",
            "monthly_averaged_reanalysis",
            [str(y) for y in range(2011, 2021)],
            ALL_MONTHS,
            [(y, m) for y in range(2011, 2021) for m in range(1, 13)],
        ),
        (
            "group_b_accum_2021_eval",
            "monthly_averaged_reanalysis",
            ["2021"],
            ALL_MONTHS,
            [(2021, m) for m in range(1, 13)],
        ),
        (
            "group_b_accum_2022_01_08_eval",
            "monthly_averaged_reanalysis",
            ["2022"],
            [f"{m:02d}" for m in range(1, 9)],
            [(2022, m) for m in range(1, 9)],
        ),
        (
            "group_b_accum_2022_09_12_00utc_clean",
            "monthly_averaged_reanalysis_by_hour_of_day",
            ["2022"],
            ["09", "10", "11", "12"],
            [(2022, m) for m in range(9, 13)],
        ),
        (
            "group_b_accum_2023_01_12_00utc_clean",
            "monthly_averaged_reanalysis_by_hour_of_day",
            ["2023"],
            ALL_MONTHS,
            [(2023, m) for m in range(1, 13)],
        ),
        (
            "group_b_accum_2024_01_02_00utc_clean",
            "monthly_averaged_reanalysis_by_hour_of_day",
            ["2024"],
            ["01", "02"],
            [(2024, 1), (2024, 2)],
        ),
        (
            "group_b_accum_2024_03_12_eval",
            "monthly_averaged_reanalysis",
            ["2024"],
            [f"{m:02d}" for m in range(3, 13)],
            [(2024, m) for m in range(3, 13)],
        ),
        (
            "group_b_accum_2025_eval",
            "monthly_averaged_reanalysis",
            ["2025"],
            ALL_MONTHS,
            [(2025, m) for m in range(1, 13)],
        ),
    ]
    for aid, ptype, yrs, mos, exp_ym in accum_specs:
        _retrieve_package(
            aid,
            {
                "product_type": [ptype],
                "variable": ACCUM_VARS_CDS,
                "year": yrs,
                "month": mos,
                "time": ["00:00"],
                "data_format": "netcdf",
                "download_format": "unarchived",
                "area": TURKIYE_BBOX,
            },
            expected_ym=exp_ym,
            expected_vars=ACCUM_VARS_NC,
            cap_bytes=DR3_CAP_BYTES,
            ledger=ledger,
            manifest=manifest,
        )

    _, peak_traced = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(
        json.dumps(
            {
                "status": "VERIFIED_COMPLETE",
                "elapsed_s": round(time.perf_counter() - t0, 2),
                "peak_traced_mib": round(peak_traced / (1024 * 1024), 2),
                "packages_verified": len(manifest),
                "total_transferred_bytes": ledger["actual_transferred_bytes"],
                "total_transferred_mib": round(
                    ledger["actual_transferred_bytes"] / (1024 * 1024), 2
                ),
                "remaining_mib": round(ledger["remaining_bytes"] / (1024 * 1024), 2),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
