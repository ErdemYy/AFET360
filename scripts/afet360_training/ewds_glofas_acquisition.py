"""MODEL-03D-ACQ-01: Independent, Crash-Resilient Copernicus EWDS GloFAS v5 Acquisition Engine.

Strictly isolated from ERA5 CDS acquisition:
- Reads ONLY `~/.ewdsapirc` (NEVER reads/modifies `~/.cdsapirc` or ERA5 lease/checkpoint).
- Never prints, logs, or persists API keys.
- Single-worker lease (`ewds_worker.lease.json`), single active EWDS request, Request ID tracking.
- Hard transfer ceilings: `10 MiB` smoke cap, `300 MiB` total transfer cap (fail-closed).
- Atomic writes (`.part` -> rename), duplicate download guard, independent streaming SHA-256.
- Scientific NetCDF QA (coordinates, 0.05 deg resolution, time axis, m3/s units, non-negativity,
  ocean/land accounting, 46-year 1980-2025 compressed & uncompressed projection, and GloFAS v4 vs v5
  comparison at the 4 FL-1 pilot river mainstems).
- GloFAS reanalysis is NEVER presented as DSİ AGİ gauge observations or operational flood forecasts.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
import numpy as np

from .security import compute_sha256

EWDS_DEFAULT_URL = "https://ewds.climate.copernicus.eu/api"
GLOFAS_DATASET_ID = "cems-glofas-historical"
GLOFAS_SYSTEM_VERSION = "version_5_0"
GLOFAS_MODEL = "lisflood"
GLOFAS_PRODUCT_TYPE = "consolidated"
GLOFAS_VARIABLE = "average_river_discharge_in_the_last_24_hours"
GLOFAS_TIMESPAN = "time_mean"

# Turkey + transboundary basins [North, West, South, East]
TURKEY_EWDS_AREA_NWSE: list[float] = [44.0, 23.0, 34.0, 48.0]
GLOFAS_V5_FIRST_YEAR = 1980  # Verified via EWDS constraints (1979 is v4 only)
GLOFAS_V5_LAST_YEAR = 2025

EWDS_SMOKE_CAP_BYTES = 10 * 1024 * 1024  # 10 MiB
EWDS_TOTAL_CAP_BYTES = 300 * 1024 * 1024  # 300 MiB

DEFAULT_EWDS_WORK_DIR = Path(".local/research/flood/glofas_v5")


@dataclass(frozen=True)
class EwdsCredentials:
    url: str
    key: str


def load_ewds_credentials(rc_path: Path | None = None) -> EwdsCredentials:
    """Read EWDS URL and key strictly from `~/.ewdsapirc` (never `~/.cdsapirc`)."""
    p = rc_path if rc_path is not None else (Path.home() / ".ewdsapirc")
    if not p.is_file():
        raise FileNotFoundError(
            "EWDS config file ~/.ewdsapirc not found. Configure ~/.ewdsapirc separately from ~/.cdsapirc."
        )
    url = ""
    key = ""
    for line in p.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.lower().startswith("url:"):
            url = s.split(":", 1)[1].strip().rstrip("/")
        elif s.lower().startswith("key:"):
            key = s.split(":", 1)[1].strip()
    if not url or not key:
        raise ValueError("~/.ewdsapirc must contain non-empty 'url:' and 'key:' entries.")
    if "ewds.climate.copernicus.eu" not in url:
        raise ValueError(f"Refusing non-EWDS URL in ~/.ewdsapirc: {url}")
    return EwdsCredentials(url=url, key=key)


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def _build_default_checkpoint() -> dict[str, Any]:
    packets: dict[str, dict[str, Any]] = {
        "smoke_2024_07": {
            "packet_id": "smoke_2024_07",
            "kind": "smoke",
            "year": 2024,
            "months": ["07"],
            "days": [f"{d:02d}" for d in range(1, 32)],
            "status": "NOT_SUBMITTED",
            "request_id": None,
            "compressed_bytes": 0,
            "uncompressed_bytes": 0,
            "sha256": None,
            "local_file": None,
            "qa_passed": False,
        }
    }
    for yr in range(GLOFAS_V5_FIRST_YEAR, GLOFAS_V5_LAST_YEAR + 1):
        pid = f"glofas_v5_tr_dis24_{yr}"
        packets[pid] = {
            "packet_id": pid,
            "kind": "national_yearly",
            "year": yr,
            "months": [f"{m:02d}" for m in range(1, 13)],
            "days": [f"{d:02d}" for d in range(1, 32)],
            "status": "NOT_SUBMITTED",
            "request_id": None,
            "compressed_bytes": 0,
            "uncompressed_bytes": 0,
            "sha256": None,
            "local_file": None,
            "qa_passed": False,
        }
    return {
        "schema_version": "ewds-glofas-v5-checkpoint-v1",
        "dataset_id": GLOFAS_DATASET_ID,
        "system_version": GLOFAS_SYSTEM_VERSION,
        "variable": GLOFAS_VARIABLE,
        "area_nwse": TURKEY_EWDS_AREA_NWSE,
        "smoke_cap_bytes": EWDS_SMOKE_CAP_BYTES,
        "total_cap_bytes": EWDS_TOTAL_CAP_BYTES,
        "total_transfer_bytes": 0,
        "smoke_transfer_bytes": 0,
        "created_at_utc": dt.datetime.now(dt.UTC).isoformat(),
        "updated_at_utc": dt.datetime.now(dt.UTC).isoformat(),
        "packets": packets,
    }


def inspect_glofas_netcdf_qa(
    downloaded_path: Path,
    *,
    expected_days: int,
    glofas_v4_npz_path: Path | None = None,
) -> dict[str, Any]:
    """Run scientific QA on a downloaded GloFAS v5 NetCDF (or ZIP containing NetCDF)."""
    import xarray as xr  # type: ignore[import-not-found]

    nc_path = downloaded_path
    uncompressed_bytes = downloaded_path.stat().st_size
    extracted_dir: Path | None = None

    if zipfile.is_zipfile(downloaded_path):
        extracted_dir = downloaded_path.parent / f"{downloaded_path.stem}_extracted"
        extracted_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(downloaded_path, "r") as zf:
            nc_names = [n for n in zf.namelist() if n.endswith(".nc")]
            if not nc_names:
                raise ValueError(f"No .nc file inside downloaded ZIP: {downloaded_path.name}")
            target_nc = extracted_dir / Path(nc_names[0]).name
            target_nc.write_bytes(zf.read(nc_names[0]))
            nc_path = target_nc
            uncompressed_bytes = target_nc.stat().st_size

    with xr.open_dataset(str(nc_path)) as ds:
        var_names = list(ds.data_vars)
        if not var_names:
            raise ValueError("NetCDF contains no data variables.")
        vname = "dis24" if "dis24" in ds.data_vars else var_names[0]
        da = ds[vname]
        units = str(da.attrs.get("units", "unknown"))
        long_name = str(da.attrs.get("long_name", ""))

        lat_name = "latitude" if "latitude" in ds.coords else "lat"
        lon_name = "longitude" if "longitude" in ds.coords else "lon"
        time_name = "valid_time" if "valid_time" in ds.coords else ("time" if "time" in ds.coords else list(da.dims)[0])

        lats = np.asarray(ds[lat_name].values, dtype=np.float64)
        lons = np.asarray(ds[lon_name].values, dtype=np.float64)
        times = ds[time_name].values
        vals = np.asarray(da.values, dtype=np.float64)

        lat_step = round(float(np.median(np.abs(np.diff(lats)))), 4) if lats.size > 1 else 0.0
        lon_step = round(float(np.median(np.abs(np.diff(lons)))), 4) if lons.size > 1 else 0.0
        finite_mask = np.isfinite(vals)
        finite_vals = vals[finite_mask]
        neg_count = int(np.sum(finite_vals < 0.0))
        valid_cell_fraction = float(np.mean(finite_mask))

        # Project 46-year (1980-2025 = 16,802 days) compressed & uncompressed archive size
        comp_bytes = downloaded_path.stat().st_size
        n_days_actual = int(len(times))
        scale_46yr = 16802.0 / max(n_days_actual, 1)
        proj_comp_mib = round((comp_bytes * scale_46yr) / (1024 * 1024), 2)
        proj_uncomp_mib = round((uncompressed_bytes * scale_46yr) / (1024 * 1024), 2)

        # Optional GloFAS v4 vs v5 pilot comparison on overlapping dates
        v4_vs_v5: list[dict[str, Any]] = []
        if glofas_v4_npz_path is not None and glofas_v4_npz_path.is_file():
            # Map pilot coordinates from MODEL-03D
            pilot_coords = {
                "pilot-01-western-black-sea": (41.975006, 33.925003),
                "pilot-02-meric-ergene": (41.625, 26.52501),
                "pilot-03-western-mediterranean": (36.875, 30.875015),
                "pilot-04-lower-seyhan": (36.775, 35.125015),
            }
            nc_dates = [str(np.datetime_as_string(t, unit="D")) for t in times]
            with np.load(str(glofas_v4_npz_path), allow_pickle=False) as d4:
                p4_ids = [str(x) for x in d4["pilot_ids"].tolist()]
                d4_dates = [str(x) for x in d4["dates_iso"].tolist()]
                d4_mat = d4["river_discharge_m3s"].astype(np.float64)
            date_to_idx4 = {d_str: idx for idx, d_str in enumerate(d4_dates)}
            overlap_pairs = [(i5, date_to_idx4[ds_d]) for i5, ds_d in enumerate(nc_dates) if ds_d in date_to_idx4]
            if overlap_pairs:
                i5_arr = np.array([p[0] for p in overlap_pairs], dtype=np.int64)
                i4_arr = np.array([p[1] for p in overlap_pairs], dtype=np.int64)
                for p_idx, pid in enumerate(p4_ids):
                    if pid not in pilot_coords:
                        continue
                    plat, plon = pilot_coords[pid]
                    la_i = int(np.argmin(np.abs(lats - plat)))
                    lo_i = int(np.argmin(np.abs(lons - plon)))
                    # Handle possible extra singleton dims by squeezing
                    squeezed = np.squeeze(vals)
                    v5_series = squeezed[i5_arr, la_i, lo_i]
                    v4_series = d4_mat[p_idx, i4_arr]
                    ok = np.isfinite(v5_series) & np.isfinite(v4_series)
                    if np.any(ok):
                        s5, s4 = v5_series[ok], v4_series[ok]
                        corr = float(np.corrcoef(s5, s4)[0, 1]) if (np.std(s5) > 1e-9 and np.std(s4) > 1e-9) else None
                        v4_vs_v5.append(
                            {
                                "pilot_id": pid,
                                "v5_grid_lat": round(float(lats[la_i]), 4),
                                "v5_grid_lon": round(float(lons[lo_i]), 4),
                                "overlap_days": int(np.sum(ok)),
                                "v4_mean_m3s": round(float(np.mean(s4)), 4),
                                "v5_mean_m3s": round(float(np.mean(s5)), 4),
                                "mean_diff_v5_minus_v4_m3s": round(float(np.mean(s5 - s4)), 4),
                                "mae_v5_vs_v4_m3s": round(float(np.mean(np.abs(s5 - s4))), 4),
                                "pearson_r": round(corr, 4) if corr is not None and np.isfinite(corr) else None,
                            }
                        )

        qa_passed = (
            n_days_actual == expected_days
            and neg_count == 0
            and abs(lat_step - 0.05) < 0.005
            and abs(lon_step - 0.05) < 0.005
            and ("m" in units.lower() and "s" in units.lower())
            and finite_vals.size > 0
        )

        return {
            "qa_passed": bool(qa_passed),
            "variable_name": vname,
            "long_name": long_name,
            "units": units,
            "shape": [int(x) for x in vals.shape],
            "lat_range": [round(float(np.min(lats)), 4), round(float(np.max(lats)), 4)],
            "lon_range": [round(float(np.min(lons)), 4), round(float(np.max(lons)), 4)],
            "lat_step_deg": lat_step,
            "lon_step_deg": lon_step,
            "days_actual": n_days_actual,
            "days_expected": expected_days,
            "time_start": str(np.datetime_as_string(times[0], unit="D")) if n_days_actual else None,
            "time_end": str(np.datetime_as_string(times[-1], unit="D")) if n_days_actual else None,
            "valid_land_fraction": round(valid_cell_fraction, 4),
            "negative_count": neg_count,
            "min_m3s": round(float(np.min(finite_vals)), 4) if finite_vals.size else 0.0,
            "p50_m3s": round(float(np.percentile(finite_vals, 50)), 4) if finite_vals.size else 0.0,
            "p95_m3s": round(float(np.percentile(finite_vals, 95)), 4) if finite_vals.size else 0.0,
            "max_m3s": round(float(np.max(finite_vals)), 4) if finite_vals.size else 0.0,
            "compressed_bytes": comp_bytes,
            "uncompressed_bytes": uncompressed_bytes,
            "projected_46yr_compressed_mib": proj_comp_mib,
            "projected_46yr_uncompressed_mib": proj_uncomp_mib,
            "projected_46yr_fits_300mib_budget": proj_comp_mib <= 300.0,
            "v4_vs_v5_pilot_comparison": v4_vs_v5,
            "nc_sha256": compute_sha256(nc_path),
            "downloaded_sha256": compute_sha256(downloaded_path),
        }


class EwdsGlofasAcquisitionRunner:
    """Single-worker, resumable, hard-budgeted EWDS GloFAS v5 runner."""

    def __init__(
        self,
        work_dir: Path = DEFAULT_EWDS_WORK_DIR,
        *,
        rc_path: Path | None = None,
        smoke_cap_bytes: int = EWDS_SMOKE_CAP_BYTES,
        total_cap_bytes: int = EWDS_TOTAL_CAP_BYTES,
    ) -> None:
        self.work_dir = work_dir
        self.rc_path = rc_path
        self.smoke_cap_bytes = smoke_cap_bytes
        self.total_cap_bytes = total_cap_bytes
        self.checkpoint_path = work_dir / "ewds_checkpoint.json"
        self.lease_path = work_dir / "ewds_worker.lease.json"
        self.stop_flag_path = work_dir / "ewds_stop.flag"
        self.data_dir = work_dir / "downloads"
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def load_checkpoint(self) -> dict[str, Any]:
        if not self.checkpoint_path.is_file():
            ckpt = _build_default_checkpoint()
            ckpt["smoke_cap_bytes"] = self.smoke_cap_bytes
            ckpt["total_cap_bytes"] = self.total_cap_bytes
            _atomic_write_json(self.checkpoint_path, ckpt)
            return ckpt
        return dict(json.loads(self.checkpoint_path.read_text(encoding="utf-8")))

    def save_checkpoint(self, ckpt: dict[str, Any]) -> None:
        ckpt["updated_at_utc"] = dt.datetime.now(dt.UTC).isoformat()
        _atomic_write_json(self.checkpoint_path, ckpt)

    def acquire_lease(self) -> None:
        if self.lease_path.is_file():
            existing = json.loads(self.lease_path.read_text(encoding="utf-8"))
            age_s = time.time() - float(existing.get("heartbeat_epoch", 0.0))
            if age_s < 1800 and int(existing.get("pid", -1)) != os.getpid():
                raise RuntimeError(
                    f"Another EWDS worker holds active lease (pid={existing.get('pid')}, age={int(age_s)}s)."
                )
        _atomic_write_json(
            self.lease_path,
            {
                "pid": os.getpid(),
                "acquired_at_utc": dt.datetime.now(dt.UTC).isoformat(),
                "heartbeat_epoch": time.time(),
            },
        )

    def release_lease(self) -> None:
        if self.lease_path.is_file():
            self.lease_path.unlink(missing_ok=True)

    def request_stop(self) -> Path:
        self.stop_flag_path.write_text(dt.datetime.now(dt.UTC).isoformat() + "\n", encoding="utf-8")
        return self.stop_flag_path

    def status_summary(self) -> dict[str, Any]:
        ckpt = self.load_checkpoint()
        pkts = ckpt["packets"]
        counts: dict[str, int] = {}
        active_reqs: list[dict[str, Any]] = []
        for p in pkts.values():
            st = str(p["status"])
            counts[st] = counts.get(st, 0) + 1
            if p.get("request_id") and st in ("SUBMITTED", "QUEUED", "RUNNING", "ACCEPTED"):
                active_reqs.append({"packet_id": p["packet_id"], "request_id": p["request_id"], "status": st})
        return {
            "dataset_id": ckpt["dataset_id"],
            "system_version": ckpt["system_version"],
            "counts_by_status": counts,
            "active_requests": active_reqs,
            "transfer_budget": {
                "smoke_cap_bytes": ckpt["smoke_cap_bytes"],
                "total_cap_bytes": ckpt["total_cap_bytes"],
                "smoke_used_bytes": ckpt["smoke_transfer_bytes"],
                "total_used_bytes": ckpt["total_transfer_bytes"],
                "total_used_mib": round(ckpt["total_transfer_bytes"] / (1024 * 1024), 4),
                "remaining_bytes": ckpt["total_cap_bytes"] - ckpt["total_transfer_bytes"],
            },
            "lease_active": self.lease_path.is_file(),
            "stop_flag_present": self.stop_flag_path.is_file(),
            "checkpoint_path": str(self.checkpoint_path),
        }

    def auth_check(self) -> dict[str, Any]:
        """0 B authorization & catalogue probe via `~/.ewdsapirc`."""
        creds = load_ewds_credentials(self.rc_path)
        with httpx.Client(timeout=30.0, follow_redirects=True) as client:
            rj = client.get(f"{creds.url}/retrieve/v1/jobs?limit=5", headers={"PRIVATE-TOKEN": creds.key})
            if rj.status_code in (401, 403):
                raise PermissionError(f"EWDS auth failed HTTP {rj.status_code}: {rj.text[:300]}")
            rc = client.get(f"{creds.url}/catalogue/v1/collections/{GLOFAS_DATASET_ID}")
            return {
                "ewds_url": creds.url,
                "auth_http_status": rj.status_code,
                "catalogue_http_status": rc.status_code,
                "existing_jobs": len(rj.json().get("jobs", [])) if rj.status_code == 200 else None,
                "authorized": rj.status_code == 200,
            }

    def _submit_packet(self, client: httpx.Client, creds: EwdsCredentials, pkt: dict[str, Any]) -> str:
        payload = {
            "inputs": {
                "system_version": [GLOFAS_SYSTEM_VERSION],
                "hydrological_model": [GLOFAS_MODEL],
                "product_type": [GLOFAS_PRODUCT_TYPE],
                "timespan": [GLOFAS_TIMESPAN],
                "variable": [GLOFAS_VARIABLE],
                "year": [str(pkt["year"])],
                "month": list(pkt["months"]),
                "day": list(pkt["days"]),
                "area": TURKEY_EWDS_AREA_NWSE,
                "data_format": "netcdf",
                "download_format": "zip",
            }
        }
        r = client.post(
            f"{creds.url}/retrieve/v1/processes/{GLOFAS_DATASET_ID}/execution",
            headers={"PRIVATE-TOKEN": creds.key},
            json=payload,
        )
        if r.status_code in (401, 403):
            raise PermissionError(f"EWDS submit rejected HTTP {r.status_code}: {r.text[:300]}")
        if r.status_code not in (200, 201, 202):
            raise RuntimeError(f"EWDS submit failed HTTP {r.status_code}: {r.text[:400]}")
        job = r.json()
        job_id = str(job.get("jobID") or job.get("id") or "")
        if not job_id:
            raise RuntimeError(f"EWDS submit response missing jobID: {r.text[:300]}")
        return job_id

    def _poll_and_download_packet(
        self,
        client: httpx.Client,
        creds: EwdsCredentials,
        ckpt: dict[str, Any],
        pkt: dict[str, Any],
        *,
        max_wait_seconds: int = 180,
        glofas_v4_npz_path: Path | None = None,
    ) -> dict[str, Any]:
        job_id = str(pkt["request_id"])
        deadline = time.monotonic() + max_wait_seconds
        poll_sleep = 3.0
        last_status = str(pkt["status"])

        while True:
            r = client.get(
                f"{creds.url}/retrieve/v1/jobs/{job_id}",
                headers={"PRIVATE-TOKEN": creds.key},
            )
            if r.status_code != 200:
                raise RuntimeError(f"EWDS job poll HTTP {r.status_code}: {r.text[:300]}")
            info = r.json()
            st = str(info.get("status", "unknown")).lower()
            last_status = st.upper()
            pkt["status"] = last_status
            self.save_checkpoint(ckpt)

            if st in ("successful", "completed"):
                break
            if st in ("failed", "dismissed"):
                raise RuntimeError(f"EWDS job {job_id} ended with status={st}: {info}")
            if time.monotonic() >= deadline or self.stop_flag_path.is_file():
                return {
                    "packet_id": pkt["packet_id"],
                    "request_id": job_id,
                    "status": last_status,
                    "note": "Job still in EWDS queue/running; safely persisted in checkpoint for resume.",
                }
            time.sleep(min(poll_sleep, max(1.0, deadline - time.monotonic())))
            poll_sleep = min(15.0, poll_sleep * 1.4)

        # Fetch download link from results endpoint
        r_res = client.get(
            f"{creds.url}/retrieve/v1/jobs/{job_id}/results",
            headers={"PRIVATE-TOKEN": creds.key},
        )
        if r_res.status_code != 200:
            raise RuntimeError(f"EWDS job results HTTP {r_res.status_code}: {r_res.text[:300]}")
        res_json = r_res.json()
        asset = res_json.get("asset", {}).get("value", {})
        dl_url = str(asset.get("href") or "")
        if not dl_url:
            raise RuntimeError(f"EWDS results missing asset href: {res_json}")

        is_smoke = pkt["kind"] == "smoke"
        cap_rem = ckpt["total_cap_bytes"] - ckpt["total_transfer_bytes"]
        if is_smoke:
            cap_rem = min(cap_rem, ckpt["smoke_cap_bytes"] - ckpt["smoke_transfer_bytes"])
        if cap_rem <= 0:
            raise RuntimeError("EWDS transfer budget exhausted before download (fail-closed).")

        dest = self.data_dir / f"{pkt['packet_id']}.zip"
        tmp = dest.with_suffix(".zip.part")
        h = hashlib.sha256()
        total_b = 0
        with client.stream("GET", dl_url) as resp:
            if resp.status_code != 200:
                raise RuntimeError(f"EWDS asset download HTTP {resp.status_code}")
            cl = resp.headers.get("content-length")
            if cl and int(cl) > cap_rem:
                raise RuntimeError(f"EWDS asset Content-Length {cl} exceeds remaining cap {cap_rem} B.")
            with tmp.open("wb") as fh:
                for chunk in resp.iter_bytes(65536):
                    total_b += len(chunk)
                    if total_b > cap_rem:
                        fh.close()
                        tmp.unlink(missing_ok=True)
                        raise RuntimeError(f"EWDS streamed bytes {total_b} exceeded cap {cap_rem} B.")
                    fh.write(chunk)
                    h.update(chunk)
        tmp.replace(dest)

        expected_days = 31 if is_smoke else (366 if (int(pkt["year"]) % 4 == 0) else 365)
        qa = inspect_glofas_netcdf_qa(
            dest,
            expected_days=expected_days,
            glofas_v4_npz_path=glofas_v4_npz_path,
        )
        pkt["compressed_bytes"] = total_b
        pkt["uncompressed_bytes"] = int(qa["uncompressed_bytes"])
        pkt["sha256"] = h.hexdigest()
        pkt["local_file"] = str(dest)
        pkt["qa_passed"] = bool(qa["qa_passed"])
        pkt["qa_summary"] = qa
        pkt["status"] = "VERIFIED_COMPLETE" if qa["qa_passed"] else "QA_FAILED"
        pkt["completed_at_utc"] = dt.datetime.now(dt.UTC).isoformat()

        ckpt["total_transfer_bytes"] += total_b
        if is_smoke:
            ckpt["smoke_transfer_bytes"] += total_b
        self.save_checkpoint(ckpt)
        return pkt

    def run_packet(
        self,
        packet_id: str,
        *,
        max_wait_seconds: int = 180,
        glofas_v4_npz_path: Path | None = None,
    ) -> dict[str, Any]:
        """Submit (if not already submitted) and poll/download a single EWDS packet with lease guard."""
        creds = load_ewds_credentials(self.rc_path)
        self.acquire_lease()
        try:
            ckpt = self.load_checkpoint()
            if packet_id not in ckpt["packets"]:
                raise KeyError(f"Unknown EWDS packet_id: {packet_id}")
            pkt = ckpt["packets"][packet_id]
            if pkt["status"] == "VERIFIED_COMPLETE" and pkt.get("local_file") and Path(pkt["local_file"]).is_file():
                return dict(pkt)  # Duplicate download guard

            # Enforce single active EWDS request policy across all packets
            for other_id, other in ckpt["packets"].items():
                if other_id != packet_id and other.get("request_id") and other["status"] in ("SUBMITTED", "QUEUED", "RUNNING", "ACCEPTED"):
                    raise RuntimeError(
                        f"Single-active-request guard: '{other_id}' (job={other['request_id']}) is still {other['status']}."
                    )

            with httpx.Client(timeout=60.0, follow_redirects=True) as client:
                if not pkt.get("request_id"):
                    job_id = self._submit_packet(client, creds, pkt)
                    pkt["request_id"] = job_id
                    pkt["status"] = "ACCEPTED"
                    pkt["submitted_at_utc"] = dt.datetime.now(dt.UTC).isoformat()
                    self.save_checkpoint(ckpt)
                return self._poll_and_download_packet(
                    client,
                    creds,
                    ckpt,
                    pkt,
                    max_wait_seconds=max_wait_seconds,
                    glofas_v4_npz_path=glofas_v4_npz_path,
                )
        finally:
            self.release_lease()
