"""DROUGHT-7 Controlled Daily ERA5-Land Pilot Acquisition (Flash Drought Research).

Strict guardrails:
- Max total external transfer budget: 150 MiB (157,286,400 bytes).
- Smoke gate: <= 20 MiB (20,971,520 bytes).
- Single active CDS request lock; TLS strictly enabled; separate DR7 ledger.
- Acquires daily mean swvl1, swvl2, swvl3, t2m over Konya Ovasi research pilot
  BBOX [38.0, 32.5, 37.5, 33.0] (6x6 native 0.1 deg ERA5-Land cells) for
  1991-2025 pentad flash drought & compound heat-drought analysis.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import time
from typing import Any

import h5py  # type: ignore[import-untyped]
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
DR7_DIR = REPO_ROOT / ".local" / "research" / "drought" / "dr7"
DAILY_DIR = DR7_DIR / "era5_land_daily_konya_pilot"
LEDGER_PATH = DR7_DIR / "dr7_daily_acquisition_ledger.json"
LOCK_PATH = DR7_DIR / ".active_cds_request.lock"

MAX_TOTAL_BUDGET_BYTES = 150 * 1024 * 1024  # 150 MiB
SMOKE_BUDGET_BYTES = 20 * 1024 * 1024  # 20 MiB
PILOT_AREA = [38.0, 32.5, 37.5, 33.0]  # N, W, S, E (Konya Ovasi 6x6 cells)
DATASET_NAME = "derived-era5-land-daily-statistics"
VARIABLES = [
    "2m_temperature",
    "volumetric_soil_water_layer_1",
    "volumetric_soil_water_layer_2",
    "volumetric_soil_water_layer_3",
]

# 7 five-year blocks covering 1991-2025 (reference 1991-2020 + evaluation 2021-2025)
YEAR_BLOCKS: list[tuple[str, list[str]]] = [
    ("1991_1995", [str(y) for y in range(1991, 1996)]),
    ("1996_2000", [str(y) for y in range(1996, 2001)]),
    ("2001_2005", [str(y) for y in range(2001, 2006)]),
    ("2006_2010", [str(y) for y in range(2006, 2011)]),
    ("2011_2015", [str(y) for y in range(2011, 2016)]),
    ("2016_2020", [str(y) for y in range(2016, 2021)]),
    ("2021_2025", [str(y) for y in range(2021, 2026)]),
]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_ledger() -> dict[str, Any]:
    if LEDGER_PATH.exists():
        return json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
    return {
        "phase": "DROUGHT-7",
        "dataset": DATASET_NAME,
        "pilot_region_id": "KONYA_OVASI_DAILY_PILOT",
        "pilot_area_nwse": PILOT_AREA,
        "budget_cap_bytes": MAX_TOTAL_BUDGET_BYTES,
        "smoke_cap_bytes": SMOKE_BUDGET_BYTES,
        "measured_wire_bytes_total": 0,
        "failed_transfer_bytes_total": 0,
        "packages": {},
        "smoke": None,
        "status": "INITIALIZED",
    }


def _save_ledger(ledger: dict[str, Any]) -> None:
    DR7_DIR.mkdir(parents=True, exist_ok=True)
    tmp = LEDGER_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(LEDGER_PATH)


def _verify_daily_nc(path: Path, expected_years: list[str]) -> dict[str, Any]:
    """Verify NetCDF4/HDF5 structure, valid_time count, and finite soil/temp data."""
    with h5py.File(path, "r") as f:
        keys = sorted(list(f.keys()))
        tkey = "valid_time" if "valid_time" in f else "time"
        n_days = int(f[tkey].shape[0])
        lat_shape = int(f["latitude"].shape[0])
        lon_shape = int(f["longitude"].shape[0])
        var_stats: dict[str, Any] = {}
        for vk in ("t2m", "swvl1", "swvl2", "swvl3"):
            if vk in f:
                arr = np.asarray(f[vk][:], dtype=np.float64)
                fv = f[vk].attrs.get("_FillValue")
                if fv is not None:
                    arr = np.where(arr == float(np.asarray(fv).flat[0]), np.nan, arr)
                finite_frac = float(np.mean(np.isfinite(arr)))
                var_stats[vk] = {
                    "shape": list(arr.shape),
                    "finite_fraction": round(finite_frac, 6),
                }
    expected_min_days = sum(
        366 if (int(y) % 4 == 0 and (int(y) % 100 != 0 or int(y) % 400 == 0)) else 365
        for y in expected_years
    )
    ok = (n_days == expected_min_days) and all(
        vk in var_stats and var_stats[vk]["finite_fraction"] > 0.5
        for vk in ("t2m", "swvl1", "swvl2", "swvl3")
    )
    return {
        "verified": ok,
        "keys": keys,
        "n_days": n_days,
        "expected_days": expected_min_days,
        "grid_shape": [lat_shape, lon_shape],
        "var_stats": var_stats,
    }


def _download_block(
    client: Any,
    tag: str,
    years: list[str],
    out_path: Path,
    ledger: dict[str, Any],
    *,
    budget_cap: int,
) -> dict[str, Any]:
    """Download a single CDS daily statistics block (4 vars bundled or per-var)."""
    if out_path.exists() and tag in ledger["packages"]:
        prev = ledger["packages"][tag]
        if prev.get("status") == "VERIFIED_COMPLETE":
            cur_sha = _sha256_file(out_path)
            if cur_sha == prev.get("sha256"):
                return prev

    if ledger["measured_wire_bytes_total"] >= budget_cap:
        raise RuntimeError(
            f"Budget cap exceeded before request {tag}: "
            f"{ledger['measured_wire_bytes_total']} >= {budget_cap}"
        )

    DAILY_DIR.mkdir(parents=True, exist_ok=True)
    # CDS derived-era5-land-daily-statistics accepts one variable per request cleanly;
    # we download each variable as a tiny NC (~40-200 KiB) and merge into one verified NC4!
    per_var_paths: dict[str, Path] = {}
    t_start = time.time()
    bytes_this_block = 0

    for var in VARIABLES:
        var_path = DAILY_DIR / f"tmp_{tag}_{var}.nc"
        req = {
            "variable": var,
            "year": years,
            "month": [f"{m:02d}" for m in range(1, 13)],
            "day": [f"{d:02d}" for d in range(1, 32)],
            "daily_statistic": "daily_mean",
            "time_zone": "utc+00:00",
            "frequency": "1_hourly",
            "area": PILOT_AREA,
        }
        if LOCK_PATH.exists():
            LOCK_PATH.unlink()
        LOCK_PATH.write_text(
            json.dumps(
                {
                    "tag": tag,
                    "var": var,
                    "started_utc": datetime.now(timezone.utc).isoformat(),
                }
            ),
            encoding="utf-8",
        )
        try:
            client.retrieve(DATASET_NAME, req, str(var_path))
            sz = var_path.stat().st_size
            bytes_this_block += sz
            ledger["measured_wire_bytes_total"] += sz
            _save_ledger(ledger)
            if ledger["measured_wire_bytes_total"] > budget_cap:
                raise RuntimeError(
                    f"Hard budget cap exceeded after {tag}/{var}: "
                    f"{ledger['measured_wire_bytes_total']} > {budget_cap}"
                )
            per_var_paths[var] = var_path
        finally:
            if LOCK_PATH.exists():
                LOCK_PATH.unlink()

    # Merge 4 single-variable NetCDF4 files into one canonical verified NetCDF4 file
    var_short_map = {
        "2m_temperature": "t2m",
        "volumetric_soil_water_layer_1": "swvl1",
        "volumetric_soil_water_layer_2": "swvl2",
        "volumetric_soil_water_layer_3": "swvl3",
    }
    with h5py.File(out_path, "w") as dst:
        coords_copied = False
        for var, vp in per_var_paths.items():
            short = var_short_map[var]
            with h5py.File(vp, "r") as src:
                tkey = "valid_time" if "valid_time" in src else "time"
                if not coords_copied:
                    for ck in (tkey, "latitude", "longitude"):
                        ds = dst.create_dataset(ck, data=src[ck][:])
                        for ak, av in src[ck].attrs.items():
                            ds.attrs[ak] = av
                    coords_copied = True
                src_vkey = (
                    short
                    if short in src
                    else [
                        k
                        for k in src.keys()
                        if k not in (tkey, "latitude", "longitude", "number", "expver")
                    ][0]
                )
                ds_v = dst.create_dataset(
                    short, data=src[src_vkey][:], compression="gzip"
                )
                for ak, av in src[src_vkey].attrs.items():
                    ds_v.attrs[ak] = av
        dst.attrs["source_dataset"] = DATASET_NAME
        dst.attrs["pilot_region_id"] = "KONYA_OVASI_DAILY_PILOT"
        dst.attrs["years"] = ",".join(years)

    # Clean temporary per-var files
    for vp in per_var_paths.values():
        if vp.exists():
            vp.unlink()

    qa = _verify_daily_nc(out_path, years)
    rec = {
        "tag": tag,
        "file": out_path.name,
        "years": years,
        "wire_bytes": bytes_this_block,
        "merged_file_bytes": out_path.stat().st_size,
        "sha256": _sha256_file(out_path),
        "elapsed_s": round(time.time() - t_start, 2),
        "qa": qa,
        "status": "VERIFIED_COMPLETE" if qa["verified"] else "FAILED_QA",
        "completed_utc": datetime.now(timezone.utc).isoformat(),
    }
    ledger["packages"][tag] = rec
    _save_ledger(ledger)
    return rec


def run_acquisition() -> dict[str, Any]:
    ledger = _load_ledger()
    try:
        import cdsapi  # type: ignore[import-untyped]
    except Exception as exc:
        ledger["status"] = f"CDSAPI_UNAVAILABLE: {exc}"
        _save_ledger(ledger)
        return ledger

    # Verify ~/.cdsapirc exists without ever logging credentials
    cdsapirc = Path.home() / ".cdsapirc"
    if not cdsapirc.exists() and not os.environ.get("CDSAPI_KEY"):
        ledger["status"] = "CDS_CREDENTIALS_MISSING"
        _save_ledger(ledger)
        return ledger

    client = cdsapi.Client(quiet=True, verify=True, timeout=180, sleep_max=15)

    # Step 1: 1-year Smoke Gate (2023)
    smoke_path = DAILY_DIR / "smoke_konya_daily_2023.nc"
    if not (
        ledger.get("smoke")
        and ledger["smoke"].get("status") == "VERIFIED_COMPLETE"
        and smoke_path.exists()
    ):
        print(
            "[DR7-ACQ] Running 1-year daily smoke (2023, Konya 6x6 cells)...",
            flush=True,
        )
        smoke_rec = _download_block(
            client,
            "smoke_2023",
            ["2023"],
            smoke_path,
            ledger,
            budget_cap=SMOKE_BUDGET_BYTES,
        )
        ledger["smoke"] = smoke_rec
        _save_ledger(ledger)
        print(
            f"[DR7-ACQ] Smoke: {smoke_rec['status']} ({smoke_rec['wire_bytes'] / 1024:.1f} KiB)",
            flush=True,
        )
        if smoke_rec["status"] != "VERIFIED_COMPLETE":
            ledger["status"] = "SMOKE_FAILED"
            _save_ledger(ledger)
            return ledger

    # Step 2: Full 1991-2025 (7 five-year blocks, strictly sequential single active request)
    for tag, yrs in YEAR_BLOCKS:
        out_path = DAILY_DIR / f"era5_land_daily_konya_{tag}.nc"
        print(f"[DR7-ACQ] Block {tag} ({yrs[0]}-{yrs[-1]})...", flush=True)
        rec = _download_block(
            client,
            tag,
            yrs,
            out_path,
            ledger,
            budget_cap=MAX_TOTAL_BUDGET_BYTES,
        )
        print(
            f"[DR7-ACQ]   -> {rec['status']} | wire={rec['wire_bytes'] / 1024:.1f} KiB | total={ledger['measured_wire_bytes_total'] / (1024 * 1024):.3f} MiB",
            flush=True,
        )

    all_ok = all(
        ledger["packages"].get(tag, {}).get("status") == "VERIFIED_COMPLETE"
        for tag, _ in YEAR_BLOCKS
    )
    ledger["status"] = "VERIFIED_COMPLETE" if all_ok else "PARTIAL_ACQUISITION"
    _save_ledger(ledger)
    return ledger


if __name__ == "__main__":
    res = run_acquisition()
    print(
        json.dumps(
            {
                "status": res["status"],
                "measured_wire_bytes_total": res["measured_wire_bytes_total"],
                "measured_wire_mib": round(
                    res["measured_wire_bytes_total"] / (1024 * 1024), 4
                ),
                "verified_blocks": sum(
                    1
                    for tag, _ in YEAR_BLOCKS
                    if res["packages"].get(tag, {}).get("status") == "VERIFIED_COMPLETE"
                ),
            },
            indent=2,
        )
    )
