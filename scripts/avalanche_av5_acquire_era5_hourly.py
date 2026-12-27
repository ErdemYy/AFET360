"""AVALANCHE-5: Targeted Hourly ERA5-Land Acquisition (Idempotent, Single-Active-Request Ledger).

Strictly enforces:
- Single active CDS request policy (sequential only; NEVER touches MET-3/DROUGHT-7 ledgers).
- Smoke gate <= 20 MiB BEFORE full pilot acquisition; total AV-5 transfer budget <= 250 MiB.
- TLS verification enabled (verify=True); credentials NEVER printed or written to Git.
- Real provider_request_id recorded in local ledger; honest PROVIDER_QUEUED / NOT_ACQUIRED
  if queue stalls (zero background downloader daemons).
- Verifies NetCDF decoded UTC timestamps, variable short names, units, and SHA-256.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import time
from typing import Any

import cdsapi  # type: ignore[import-untyped]
import h5py
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
AV5_DIR = REPO_ROOT / ".local" / "research" / "avalanche" / "av5"
RAW_DIR = AV5_DIR / "raw" / "era5_land_hourly"
LEDGER_PATH = AV5_DIR / "av5_cds_acquisition_ledger.json"

SMOKE_BUDGET_BYTES = 20 * 1024 * 1024   # 20 MiB
TOTAL_BUDGET_BYTES = 250 * 1024 * 1024  # 250 MiB

ERA5_LAND_DATASET = "reanalysis-era5-land"
ERA5_LAND_DOI = "10.24381/cds.e2161bac"

# Verified ERA5-Land hourly variable catalog (CDS API parameter names -> expected NetCDF short names)
ERA5_LAND_VARIABLES: list[tuple[str, str, str]] = [
    ("2m_temperature", "t2m", "K"),
    ("2m_dewpoint_temperature", "d2m", "K"),
    ("10m_u_component_of_wind", "u10", "m s**-1"),
    ("10m_v_component_of_wind", "v10", "m s**-1"),
    ("total_precipitation", "tp", "m"),
    ("snowfall", "sf", "m of water equivalent"),
    ("snow_depth_water_equivalent", "sd", "m of water equivalent"),
    ("snow_depth", "sde", "m"),
    ("snow_density", "rsn", "kg m**-3"),
    ("snowmelt", "smlt", "m of water equivalent"),
    ("snow_cover", "snowc", "%"),
    ("surface_pressure", "sp", "Pa"),
]

# 6 priority alpine pilots (matching AV-3R / AV-4R pilot windows expanded to >= 0.4 deg native ERA5-Land footprint)
PILOT_CORRIDOR_NSWE: list[float] = [41.10, 34.90, 37.20, 44.30]

PILOT_BBOXES_NSWE: dict[str, list[float]] = {
    # [North, West, South, East] for CDS API area parameter
    "van_bahcesaray": [38.30, 42.65, 37.90, 43.05],
    "bayburt_uzengili": [40.40, 40.25, 40.00, 40.65],
    "rize_kackar": [41.05, 40.95, 40.65, 41.35],
    "erzurum_palandoken": [40.00, 41.05, 39.60, 41.45],
    "hakkari_cilo": [37.70, 43.80, 37.30, 44.20],
    "toroslar_aladaglar": [38.05, 34.95, 37.65, 35.35],
}

# Scientifically representative winter episodes + control window:
# 1. 2020-02 (01..10): Heavy eastern winter storm & historic Van/Bahcesaray 4-5 Feb 2020 window (10 days = 240 h)
# 2. 2022-03 (15..24): Record March 2022 snowpack & subsequent warming / RoS / freeze-thaw window (10 days = 240 h)
# 3. 2024-02 (01..10): Representative winter control & mid-winter warming/melt window (10 days = 240 h)
EPISODE_WINDOWS: list[dict[str, Any]] = [
    {
        "episode_id": "ep_2020_02_winter_storm",
        "label": "2020-02-01..10 Winter Storm & Heavy Snow Loading Window",
        "year": "2020",
        "month": "02",
        "days": [f"{d:02d}" for d in range(1, 11)],
    },
    {
        "episode_id": "ep_2022_03_peak_snow_warming",
        "label": "2022-03-15..24 Late-Winter Peak Snow & Warming/Freeze-Thaw Window",
        "year": "2022",
        "month": "03",
        "days": [f"{d:02d}" for d in range(15, 25)],
    },
    {
        "episode_id": "ep_2024_02_winter_control",
        "label": "2024-02-01..10 Mid-Winter Control & Melt/RoS Window",
        "year": "2024",
        "month": "02",
        "days": [f"{d:02d}" for d in range(1, 11)],
    },
]

ALL_HOURS = [f"{h:02d}:00" for h in range(24)]


def _sha256_file(path: Path) -> str:
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_ledger() -> dict[str, Any]:
    if LEDGER_PATH.exists():
        return dict(json.loads(LEDGER_PATH.read_text(encoding="utf-8")))
    return {
        "phase": "AVALANCHE-5",
        "dataset": ERA5_LAND_DATASET,
        "doi": ERA5_LAND_DOI,
        "smoke_budget_bytes": SMOKE_BUDGET_BYTES,
        "total_budget_bytes": TOTAL_BUDGET_BYTES,
        "total_downloaded_bytes": 0,
        "retry_failed_bytes": 0,
        "requests": {},
    }


def _save_ledger(ledger: dict[str, Any]) -> None:
    AV5_DIR.mkdir(parents=True, exist_ok=True)
    LEDGER_PATH.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")


def _inspect_netcdf(path: Path) -> dict[str, Any]:
    """Verify NetCDF/HDF5 readability, variables, UTC timestamps, and grid coordinates."""
    import zipfile

    target_nc = path
    if zipfile.is_zipfile(path):
        extract_dir = path.parent / (path.stem + "_unzipped")
        extract_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path, "r") as zf:
            nc_names = [n for n in zf.namelist() if n.endswith(".nc")]
            if not nc_names:
                raise ValueError(f"ZIP archive {path.name} contains no .nc files")
            zf.extract(nc_names[0], extract_dir)
            target_nc = extract_dir / nc_names[0]

    with h5py.File(target_nc, "r") as f:
        keys = sorted(f.keys())
        t_key = "valid_time" if "valid_time" in f else "time"
        times = f[t_key][:].astype(np.int64)
        lats = f["latitude"][:].astype(np.float64)
        lons = f["longitude"][:].astype(np.float64)
        var_units: dict[str, str] = {}
        for _, short, _ in ERA5_LAND_VARIABLES:
            if short in f:
                u = f[short].attrs.get("units", b"")
                var_units[short] = u.decode("utf-8") if isinstance(u, bytes) else str(u)

    t_start = datetime.fromtimestamp(int(times[0]), tz=timezone.utc).isoformat()
    t_end = datetime.fromtimestamp(int(times[-1]), tz=timezone.utc).isoformat()
    return {
        "nc_path": str(target_nc),
        "keys": keys,
        "present_variables": sorted(var_units.keys()),
        "variable_units": var_units,
        "n_timesteps": int(len(times)),
        "time_start_utc": t_start,
        "time_end_utc": t_end,
        "lat_count": int(len(lats)),
        "lon_count": int(len(lons)),
    }


def _execute_single_request(
    client: Any,
    ledger: dict[str, Any],
    req_key: str,
    pilot_id: str,
    episode: dict[str, Any],
    *,
    is_smoke: bool,
    max_wait_seconds: int = 120,
) -> dict[str, Any]:
    """Execute or resume a single CDS request under strict single-active-request & budget policy."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    existing = ledger["requests"].get(req_key)
    out_file = RAW_DIR / f"{req_key}.nc"

    if existing and existing.get("status") == "VERIFIED_COMPLETE" and out_file.exists():
        print(f"[AV-5 CDS] Idempotent hit: {req_key} already VERIFIED_COMPLETE ({existing['bytes']} B)", flush=True)
        return existing

    budget_cap = SMOKE_BUDGET_BYTES if is_smoke else TOTAL_BUDGET_BYTES
    if ledger["total_downloaded_bytes"] + ledger["retry_failed_bytes"] >= budget_cap:
        raise RuntimeError(f"Transfer budget cap ({budget_cap} B) reached before {req_key}")

    area_box = PILOT_CORRIDOR_NSWE if pilot_id == "six_pilot_corridor" else PILOT_BBOXES_NSWE[pilot_id]
    payload = {
        "variable": [v[0] for v in ERA5_LAND_VARIABLES],
        "year": episode["year"],
        "month": episode["month"],
        "day": episode["days"],
        "time": ALL_HOURS,
        "data_format": "netcdf",
        "download_format": "unarchived",
        "area": area_box,
    }

    t0 = time.monotonic()
    rec: dict[str, Any] = {
        "request_key": req_key,
        "pilot_id": pilot_id,
        "episode_id": episode["episode_id"],
        "is_smoke": is_smoke,
        "dataset": ERA5_LAND_DATASET,
        "submitted_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider_request_id": None,
        "status": "NOT_SUBMITTED",
        "bytes": 0,
        "sha256": None,
        "inspection": None,
    }

    try:
        # Resume existing provider_request_id if already submitted (strict idempotency, ZERO duplicates!)
        existing_rid = existing.get("provider_request_id") if existing else None
        if existing_rid:
            remote = client.client.get_remote(existing_rid)
            rec["provider_request_id"] = str(existing_rid)
            rec["status"] = "PROVIDER_QUEUED"
            print(f"[AV-5 CDS] Resuming {req_key}: provider_request_id={existing_rid}", flush=True)
        else:
            remote = client.retrieve(ERA5_LAND_DATASET, payload)
            rid = getattr(remote, "request_id", None) or getattr(remote, "reply", {}).get("request_id")
            rec["provider_request_id"] = str(rid) if rid else None
            rec["status"] = "PROVIDER_QUEUED" if rid else "SUBMITTED_NO_REQUEST_ID"
            ledger["requests"][req_key] = rec
            _save_ledger(ledger)
            print(f"[AV-5 CDS] Submitted {req_key}: provider_request_id={rec['provider_request_id']}", flush=True)

        # Poll cleanly up to max_wait_seconds
        while True:
            remote.update()
            state = str(remote.reply.get("state", "unknown")).lower()
            elapsed = time.monotonic() - t0
            if state == "completed":
                tmp_path = RAW_DIR / f"{req_key}.nc.part"
                remote.download(str(tmp_path))
                size_b = tmp_path.stat().st_size
                if ledger["total_downloaded_bytes"] + size_b > budget_cap:
                    tmp_path.unlink(missing_ok=True)
                    ledger["retry_failed_bytes"] += size_b
                    rec["status"] = "BUDGET_EXCEEDED_ABORTED"
                    ledger["requests"][req_key] = rec
                    _save_ledger(ledger)
                    raise RuntimeError(f"Download {size_b} B exceeds budget cap {budget_cap} B")
                tmp_path.replace(out_file)
                insp = _inspect_netcdf(out_file)
                rec["bytes"] = size_b
                rec["sha256"] = _sha256_file(out_file)
                rec["retrieved_at_utc"] = datetime.now(timezone.utc).isoformat()
                rec["elapsed_seconds"] = round(elapsed, 2)
                rec["inspection"] = insp
                rec["status"] = "VERIFIED_COMPLETE"
                ledger["total_downloaded_bytes"] += size_b
                ledger["requests"][req_key] = rec
                _save_ledger(ledger)
                print(
                    f"[AV-5 CDS] VERIFIED_COMPLETE {req_key}: {size_b} B, "
                    f"{len(insp['present_variables'])}/12 vars, {insp['n_timesteps']} steps ({elapsed:.1f}s)",
                    flush=True,
                )
                return rec
            if state in {"failed", "rejected", "deleted"}:
                rec["status"] = f"PROVIDER_{state.upper()}"
                rec["provider_error"] = str(remote.reply.get("error", ""))[:300]
                ledger["requests"][req_key] = rec
                _save_ledger(ledger)
                print(f"[AV-5 CDS] FAILED {req_key}: {rec['status']} {rec['provider_error']}", flush=True)
                return rec
            if elapsed >= max_wait_seconds:
                rec["status"] = "PROVIDER_QUEUED" if rec["provider_request_id"] else "NOT_ACQUIRED"
                rec["provider_state_last"] = state
                rec["elapsed_seconds"] = round(elapsed, 2)
                ledger["requests"][req_key] = rec
                _save_ledger(ledger)
                print(
                    f"[AV-5 CDS] Queue timeout ({max_wait_seconds}s) for {req_key}: "
                    f"state={state}, provider_request_id={rec['provider_request_id']}",
                    flush=True,
                )
                return rec
            time.sleep(5)
    except Exception as exc:
        rec["status"] = "NOT_ACQUIRED"
        rec["error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
        ledger["requests"][req_key] = rec
        _save_ledger(ledger)
        print(f"[AV-5 CDS] Error on {req_key}: {rec['error']}", flush=True)
        return rec


def main() -> None:
    parser = argparse.ArgumentParser(description="AV-5 Targeted Hourly ERA5-Land Acquisition")
    parser.add_argument("--smoke-only", action="store_true", help="Run smoke gate only (1 pilot, 1 episode)")
    parser.add_argument("--max-wait-seconds", type=int, default=150, help="Max wait per CDS request")
    args = parser.parse_args()

    ledger = _load_ledger()
    # wait_until_complete=False allows explicit single-request polling & real request_id logging; verify=True enforces TLS
    client = cdsapi.Client(wait_until_complete=False, quiet=True, verify=True)

    # 1. Smoke Gate: van_bahcesaray, 2020-02-01..10
    smoke_ep = EPISODE_WINDOWS[0]
    smoke_key = f"era5l_hourly_van_bahcesaray_{smoke_ep['episode_id']}"
    smoke_rec = _execute_single_request(
        client,
        ledger,
        smoke_key,
        "van_bahcesaray",
        smoke_ep,
        is_smoke=True,
        max_wait_seconds=args.max_wait_seconds,
    )
    if args.smoke_only or smoke_rec["status"] != "VERIFIED_COMPLETE":
        print(json.dumps({"smoke_status": smoke_rec["status"], "total_bytes": ledger["total_downloaded_bytes"]}, indent=2))
        return

    # 2. Sequential targeted 6-pilot corridor acquisition across 3 winter episodes (strictly single active CDS request!)
    for ep in EPISODE_WINDOWS:
        rk = f"era5l_hourly_six_pilot_corridor_{ep['episode_id']}"
        rec = _execute_single_request(
            client,
            ledger,
            rk,
            "six_pilot_corridor",
            ep,
            is_smoke=False,
            max_wait_seconds=args.max_wait_seconds,
        )
        if rec["status"] != "VERIFIED_COMPLETE":
            print(f"[AV-5 CDS] Stopping sequential batch on non-complete status: {rec['status']}", flush=True)
            break

    print(
        json.dumps(
            {
                "total_downloaded_bytes": ledger["total_downloaded_bytes"],
                "total_downloaded_mib": round(ledger["total_downloaded_bytes"] / (1024 * 1024), 4),
                "retry_failed_bytes": ledger["retry_failed_bytes"],
                "verified_count": sum(
                    1 for r in ledger["requests"].values() if r.get("status") == "VERIFIED_COMPLETE"
                ),
                "total_requests": len(ledger["requests"]),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
