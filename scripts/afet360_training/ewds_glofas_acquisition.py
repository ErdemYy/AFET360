"""MODEL-03D-ACQ-01 / ACQ-02: Independent, Crash-Resilient Copernicus EWDS GloFAS v5 Acquisition Engine.

Strictly isolated from ERA5 CDS acquisition:
- Reads ONLY `~/.ewdsapirc` (NEVER reads/modifies `~/.cdsapirc`, ERA5 PID, or ERA5 lease/checkpoint).
- Never prints, logs, or persists API keys.
- Single-worker lease (`ewds_worker.lease.json`), single active EWDS request, Request ID tracking.
- Audit-logged budget transition: initial `300 MiB` -> user-approved Option A `1.20 GiB` (1,288,490,188 B)
  without resetting cumulative transfer counters (`smoke_2024_07` 2,123,014 B preserved).
- Controlled 30-300 s exponential backoff polling, atomic writes (`.part` -> rename), duplicate
  request/download guards, disk & RAM preflight checks, and `verify` archive integrity command.
- Scientific NetCDF QA: canonical grid fingerprint `(200, 500)`, `0.05 deg`, `lat [34.025, 43.975]`,
  `lon [23.025, 47.975]`, exact `365`/`366` days (`16,802` days across 1980-2025), `avg_dis` units
  `m**3 s**-1`, zero negative values, valid land fraction, and independent ZIP/NetCDF SHA-256.
- GloFAS reanalysis is NEVER presented as DSİ AGİ gauge observations or operational flood forecasts.
"""

from __future__ import annotations

import calendar
import datetime as dt
import hashlib
import importlib
import json
import os
import shutil
import time
import zipfile
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
import numpy as np

from .engine import measure_peak_rss_mib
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
CANONICAL_GRID_SHAPE_YX: tuple[int, int] = (200, 500)
CANONICAL_LAT_RANGE: tuple[float, float] = (34.025, 43.975)
CANONICAL_LON_RANGE: tuple[float, float] = (23.025, 47.975)

GLOFAS_V5_FIRST_YEAR = 1980  # Verified via EWDS constraints (1979 is v4 only)
GLOFAS_V5_LAST_YEAR = 2025
GLOFAS_V5_EXPECTED_YEARLY_PACKETS = 46
GLOFAS_V5_EXPECTED_TOTAL_DAYS = sum(
    366 if calendar.isleap(y) else 365 for y in range(GLOFAS_V5_FIRST_YEAR, GLOFAS_V5_LAST_YEAR + 1)
)  # 16,802 days

EWDS_SMOKE_CAP_BYTES = 10 * 1024 * 1024  # 10 MiB
EWDS_TOTAL_CAP_BYTES = 300 * 1024 * 1024  # 300 MiB (ACQ-01 initial cap)
EWDS_NATIONAL_CAP_BYTES = int(1.20 * 1024 * 1024 * 1024)  # 1.20 GiB = 1,288,490,188 B (ACQ-02 Option A)

DEFAULT_MAX_ASSET_ATTEMPTS = 3
DEFAULT_ASSET_RETRY_BASE_SECONDS = 2.0
DEFAULT_ASSET_RETRY_MAX_SECONDS = 30.0


class EwdsAssetDownloadError(RuntimeError):
    """Fail-closed error raised when bounded EWDS asset download recovery cannot succeed."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None,
        reason_code: str,
        attempts: int,
        failed_bytes: int,
        requires_new_request_approval: bool,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.reason_code = reason_code
        self.attempts = attempts
        self.failed_bytes = failed_bytes
        self.requires_new_request_approval = requires_new_request_approval


def _parse_retry_after_seconds(
    header_value: str | None,
    *,
    default_wait: float,
    max_wait: float,
) -> float:
    """Parse HTTP Retry-After (integer seconds or HTTP-date), clamped to [0.0, max_wait]."""
    if not header_value:
        return min(max(0.0, default_wait), max_wait)
    raw = header_value.strip()
    try:
        secs = float(raw)
        return min(max(0.0, secs), max_wait)
    except ValueError:
        pass
    try:
        target = parsedate_to_datetime(raw)
        if target.tzinfo is None:
            target = target.replace(tzinfo=dt.UTC)
        delta = (target - dt.datetime.now(dt.UTC)).total_seconds()
        return min(max(0.0, delta), max_wait)
    except Exception:
        return min(max(0.0, default_wait), max_wait)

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
        "budget_audit_log": [],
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
        vname = "avg_dis" if "avg_dis" in ds.data_vars else ("dis24" if "dis24" in ds.data_vars else var_names[0])
        da = ds[vname]
        units = str(da.attrs.get("units", "unknown"))
        long_name = str(da.attrs.get("long_name", ""))

        lat_name = "latitude" if "latitude" in ds.coords else "lat"
        lon_name = "longitude" if "longitude" in ds.coords else "lon"
        if lat_name not in ds.coords or lon_name not in ds.coords:
            raise ValueError("NetCDF missing latitude/longitude coordinates.")
        time_name = "valid_time" if "valid_time" in ds.coords else ("time" if "time" in ds.coords else "")
        if not time_name or time_name not in ds.coords:
            raise ValueError("NetCDF missing valid_time/time axis.")

        lats = np.asarray(ds[lat_name].values, dtype=np.float64)
        lons = np.asarray(ds[lon_name].values, dtype=np.float64)
        times = ds[time_name].values
        vals = np.asarray(da.values, dtype=np.float64)

        lat_step = round(float(np.median(np.abs(np.diff(lats)))), 4) if lats.size > 1 else 0.0
        lon_step = round(float(np.median(np.abs(np.diff(lons)))), 4) if lons.size > 1 else 0.0
        lat_range = [round(float(np.min(lats)), 4), round(float(np.max(lats)), 4)]
        lon_range = [round(float(np.min(lons)), 4), round(float(np.max(lons)), 4)]
        grid_yx = (int(lats.size), int(lons.size))
        grid_fingerprint_ok = (
            grid_yx == CANONICAL_GRID_SHAPE_YX
            and abs(lat_range[0] - CANONICAL_LAT_RANGE[0]) < 0.01
            and abs(lat_range[1] - CANONICAL_LAT_RANGE[1]) < 0.01
            and abs(lon_range[0] - CANONICAL_LON_RANGE[0]) < 0.01
            and abs(lon_range[1] - CANONICAL_LON_RANGE[1]) < 0.01
            and abs(lat_step - 0.05) < 0.005
            and abs(lon_step - 0.05) < 0.005
        )

        finite_mask = np.isfinite(vals)
        finite_vals = vals[finite_mask]
        neg_count = int(np.sum(finite_vals < 0.0))
        valid_cell_fraction = float(np.mean(finite_mask))

        comp_bytes = downloaded_path.stat().st_size
        n_days_actual = int(len(times))
        scale_46yr = float(GLOFAS_V5_EXPECTED_TOTAL_DAYS) / max(n_days_actual, 1)
        proj_comp_mib = round((comp_bytes * scale_46yr) / (1024 * 1024), 2)
        proj_uncomp_mib = round((uncompressed_bytes * scale_46yr) / (1024 * 1024), 2)

        v4_vs_v5: list[dict[str, Any]] = []
        if glofas_v4_npz_path is not None and glofas_v4_npz_path.is_file():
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
            and grid_fingerprint_ok
            and ("m" in units.lower() and "s" in units.lower())
            and finite_vals.size > 0
        )

        return {
            "qa_passed": bool(qa_passed),
            "grid_fingerprint_ok": bool(grid_fingerprint_ok),
            "variable_name": vname,
            "long_name": long_name,
            "units": units,
            "shape": [int(x) for x in vals.shape],
            "lat_range": lat_range,
            "lon_range": lon_range,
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
            "projected_46yr_fits_120gib_budget": proj_comp_mib <= (1.20 * 1024.0),
            "v4_vs_v5_pilot_comparison": v4_vs_v5,
            "nc_sha256": compute_sha256(nc_path),
            "downloaded_sha256": compute_sha256(downloaded_path),
        }


def merge_glofas_half_year_zips(
    *,
    h1_zip: Path,
    h2_zip: Path,
    dest_zip: Path,
    year: int,
) -> dict[str, Any]:
    """Strictly merge verified H1 and H2 GloFAS v5 NetCDF ZIPs into a canonical full-year ZIP."""
    import tempfile

    xr: Any = importlib.import_module("xarray")

    expected_h1_days = sum(calendar.monthrange(year, m)[1] for m in range(1, 7))
    expected_h2_days = sum(calendar.monthrange(year, m)[1] for m in range(7, 13))
    expected_total_days = expected_h1_days + expected_h2_days

    with tempfile.TemporaryDirectory() as tmpdir_str:
        tmpdir = Path(tmpdir_str)
        nc_paths: list[Path] = []
        for label, zp in (("h1", h1_zip), ("h2", h2_zip)):
            sub = tmpdir / label
            sub.mkdir(parents=True, exist_ok=True)
            if zipfile.is_zipfile(zp):
                with zipfile.ZipFile(zp, "r") as zf:
                    ncs = [n for n in zf.namelist() if n.endswith(".nc")]
                    if not ncs:
                        raise ValueError(f"No .nc file inside {zp.name}")
                    zf.extract(ncs[0], sub)
                    nc_paths.append(sub / ncs[0])
            else:
                nc_paths.append(zp)

        with xr.open_dataset(nc_paths[0], engine="h5netcdf") as ds1, xr.open_dataset(
            nc_paths[1], engine="h5netcdf"
        ) as ds2:
            # Verify variable & unit compatibility
            v1 = "avg_dis" if "avg_dis" in ds1.data_vars else ("dis24" if "dis24" in ds1.data_vars else "")
            v2 = "avg_dis" if "avg_dis" in ds2.data_vars else ("dis24" if "dis24" in ds2.data_vars else "")
            if not v1 or v1 != v2:
                raise ValueError(f"Incompatible GloFAS variables between H1 ({v1}) and H2 ({v2}).")

            # Verify identical spatial coordinates (no resampling allowed)
            lat_name = "latitude" if "latitude" in ds1.coords else "lat"
            lon_name = "longitude" if "longitude" in ds1.coords else "lon"
            if lat_name not in ds2.coords or lon_name not in ds2.coords:
                raise ValueError("Spatial coordinate name mismatch between H1 and H2.")
            lat1, lat2 = np.asarray(ds1[lat_name].values, dtype=float), np.asarray(ds2[lat_name].values, dtype=float)
            lon1, lon2 = np.asarray(ds1[lon_name].values, dtype=float), np.asarray(ds2[lon_name].values, dtype=float)
            if lat1.shape != lat2.shape or lon1.shape != lon2.shape:
                raise ValueError(f"Grid shape mismatch: H1=({lat1.size},{lon1.size}) vs H2=({lat2.size},{lon2.size}).")
            if not (np.allclose(lat1, lat2, atol=1e-6) and np.allclose(lon1, lon2, atol=1e-6)):
                raise ValueError("Grid coordinate mismatch between H1 and H2 (fail-closed).")

            # Verify system version / GRIB metadata compatibility if present
            for attr_key in ("GRIB_centre", "Conventions"):
                a1, a2 = ds1.attrs.get(attr_key), ds2.attrs.get(attr_key)
                if a1 is not None and a2 is not None and a1 != a2:
                    raise ValueError(f"Dataset attribute mismatch on '{attr_key}': {a1} != {a2}")

            time_dim = "valid_time" if "valid_time" in ds1.dims else "time"
            if time_dim not in ds2.dims:
                raise ValueError(f"Time dimension '{time_dim}' missing in H2.")

            t1 = np.asarray(ds1[time_dim].values).astype("datetime64[D]")
            t2 = np.asarray(ds2[time_dim].values).astype("datetime64[D]")
            if len(t1) != expected_h1_days or len(t2) != expected_h2_days:
                raise ValueError(
                    f"Unexpected half-year day counts: H1={len(t1)} (exp {expected_h1_days}), "
                    f"H2={len(t2)} (exp {expected_h2_days})."
                )
            combined_dates = np.concatenate([t1, t2])
            unique_dates = np.unique(combined_dates)
            if len(unique_dates) != len(combined_dates):
                raise ValueError("Duplicate timestamps detected across H1 and H2 (fail-closed).")

            expected_calendar_dates = np.arange(
                np.datetime64(f"{year}-01-01", "D"),
                np.datetime64(f"{year + 1}-01-01", "D"),
                dtype="datetime64[D]",
            )
            # GloFAS v5 24h time_mean valid_time uses end-of-window convention: YYYY-01-02 .. (YYYY+1)-01-01
            expected_end_of_window_dates = expected_calendar_dates + np.timedelta64(1, "D")
            if len(unique_dates) != expected_total_days or not (
                np.array_equal(unique_dates, expected_calendar_dates)
                or np.array_equal(unique_dates, expected_end_of_window_dates)
            ):
                raise ValueError(
                    f"Missing or out-of-range dates in merged {year} time axis: "
                    f"got {len(unique_dates)} unique days ({unique_dates[0]}..{unique_dates[-1]}), "
                    f"expected exact {expected_total_days} consecutive days."
                )

            merged = xr.concat([ds1, ds2], dim=time_dim).sortby(time_dim)
            out_nc = tmpdir / f"glofas_v5_tr_dis24_{year}.nc"
            merged.to_netcdf(out_nc, engine="h5netcdf")

        dest_zip.parent.mkdir(parents=True, exist_ok=True)
        tmp_zip = dest_zip.with_suffix(".zip.part")
        with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            zout.write(out_nc, arcname=out_nc.name)
        tmp_zip.replace(dest_zip)

    return {
        "year": year,
        "h1_days": expected_h1_days,
        "h2_days": expected_h2_days,
        "merged_unique_days": expected_total_days,
        "dest_zip": str(dest_zip),
        "dest_sha256": compute_sha256(dest_zip),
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
        self.log_path = work_dir / "ewds_run_loop.log"
        self.data_dir = work_dir / "downloads"
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def _log(self, msg: str) -> None:
        line = f"[{dt.datetime.now(dt.UTC).strftime('%Y-%m-%dT%H:%M:%SZ')}] [EWDS] {msg}"
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    def load_checkpoint(self) -> dict[str, Any]:
        if not self.checkpoint_path.is_file():
            ckpt = _build_default_checkpoint()
            ckpt["smoke_cap_bytes"] = self.smoke_cap_bytes
            ckpt["total_cap_bytes"] = self.total_cap_bytes
            _atomic_write_json(self.checkpoint_path, ckpt)
            return ckpt
        ckpt = dict(json.loads(self.checkpoint_path.read_text(encoding="utf-8")))
        ckpt.setdefault("budget_audit_log", [])
        ckpt.setdefault("resubmit_audit_log", [])
        ckpt.setdefault("failed_transfer_bytes", 0)
        return ckpt

    def save_checkpoint(self, ckpt: dict[str, Any]) -> None:
        ckpt["updated_at_utc"] = dt.datetime.now(dt.UTC).isoformat()
        _atomic_write_json(self.checkpoint_path, ckpt)

    def upgrade_budget_cap(self, new_cap_bytes: int, *, approved_by: str) -> dict[str, Any]:
        """Audit-logged total budget cap upgrade that strictly preserves cumulative transfer counters."""
        ckpt = self.load_checkpoint()
        prev_cap = int(ckpt["total_cap_bytes"])
        used_bytes = int(ckpt["total_transfer_bytes"])
        if new_cap_bytes < used_bytes:
            raise ValueError(
                f"Cannot set budget cap ({new_cap_bytes} B) below already-used transfer ({used_bytes} B)."
            )
        if new_cap_bytes == prev_cap:
            return ckpt
        entry = {
            "timestamp_utc": dt.datetime.now(dt.UTC).isoformat(),
            "previous_cap_bytes": prev_cap,
            "new_cap_bytes": new_cap_bytes,
            "preserved_total_transfer_bytes": used_bytes,
            "preserved_smoke_transfer_bytes": int(ckpt["smoke_transfer_bytes"]),
            "approved_by": approved_by,
        }
        ckpt["total_cap_bytes"] = new_cap_bytes
        ckpt.setdefault("budget_audit_log", []).append(entry)
        self.save_checkpoint(ckpt)
        self._log(f"Budget cap upgraded {prev_cap} B -> {new_cap_bytes} B (used={used_bytes} B, by={approved_by})")
        return ckpt

    def authorize_packet_resubmit(
        self,
        packet_id: str,
        *,
        approved_by: str,
        reason: str,
    ) -> dict[str, Any]:
        """Audit-logged, one-time user authorization to reset an unrecoverable EWDS packet for resubmission."""
        if not approved_by.strip():
            raise ValueError("approved_by must be non-empty for packet resubmit authorization.")
        self.acquire_lease()
        try:
            ckpt = self.load_checkpoint()
            if packet_id not in ckpt["packets"]:
                raise KeyError(f"Unknown EWDS packet_id: {packet_id}")
            pkt = ckpt["packets"][packet_id]
            if pkt["status"] == "VERIFIED_COMPLETE":
                raise RuntimeError(
                    f"Refusing to reset VERIFIED_COMPLETE packet '{packet_id}' (archive protection)."
                )
            if not pkt.get("requires_new_request_approval"):
                raise RuntimeError(
                    f"Refusing resubmit for '{packet_id}': requires_new_request_approval is not True."
                )
            for other_id, other in ckpt["packets"].items():
                if (
                    other_id != packet_id
                    and other.get("request_id")
                    and other["status"] in ("SUBMITTED", "QUEUED", "RUNNING", "ACCEPTED")
                ):
                    raise RuntimeError(
                        f"Cannot authorize resubmit while '{other_id}' (job={other['request_id']}) is {other['status']}."
                    )

            old_req_id = pkt.get("request_id")
            audit_entry = {
                "timestamp_utc": dt.datetime.now(dt.UTC).isoformat(),
                "packet_id": packet_id,
                "previous_request_id": old_req_id,
                "previous_status": pkt.get("status"),
                "previous_error_code": pkt.get("last_error_code"),
                "previous_error_http_status": pkt.get("last_error_http_status"),
                "approved_by": approved_by,
                "reason": reason,
                "preserved_total_transfer_bytes": int(ckpt["total_transfer_bytes"]),
                "preserved_total_cap_bytes": int(ckpt["total_cap_bytes"]),
            }
            ckpt.setdefault("resubmit_audit_log", []).append(audit_entry)
            pkt.setdefault("superseded_request_ids", []).append(audit_entry)
            pkt["request_id"] = None
            pkt["status"] = "NOT_SUBMITTED"
            pkt["requires_new_request_approval"] = False
            self.save_checkpoint(ckpt)
            self._log(
                f"Authorized resubmit for {packet_id}: old_job={old_req_id} -> NOT_SUBMITTED "
                f"(by={approved_by}, preserved_used={ckpt['total_transfer_bytes']} B)"
            )
            return audit_entry
        finally:
            self.release_lease()

    def register_half_year_recovery_packets(
        self,
        year: int = 2005,
        *,
        approved_by: str,
        reason: str = "USER_OPTION_A_HALF_YEAR_RECOVERY",
    ) -> dict[str, Any]:
        """Register standard H1 (Jan-Jun) and H2 (Jul-Dec) sub-packets for a blocked yearly packet."""
        if not approved_by.strip():
            raise ValueError("approved_by must be non-empty.")
        parent_id = f"glofas_v5_tr_dis24_{year}"
        h1_id = f"glofas_v5_tr_dis24_{year}_h1"
        h2_id = f"glofas_v5_tr_dis24_{year}_h2"
        h1_days = sum(calendar.monthrange(year, m)[1] for m in range(1, 7))
        h2_days = sum(calendar.monthrange(year, m)[1] for m in range(7, 13))

        self.acquire_lease()
        try:
            ckpt = self.load_checkpoint()
            if parent_id not in ckpt["packets"]:
                raise KeyError(f"Unknown parent yearly packet: {parent_id}")
            parent = ckpt["packets"][parent_id]
            if parent["status"] == "VERIFIED_COMPLETE":
                raise RuntimeError(f"Refusing half-year split on VERIFIED_COMPLETE packet '{parent_id}'.")

            for other_id, other in ckpt["packets"].items():
                if (
                    other_id not in (parent_id, h1_id, h2_id)
                    and other.get("request_id")
                    and other["status"] in ("SUBMITTED", "QUEUED", "RUNNING", "ACCEPTED")
                ):
                    raise RuntimeError(
                        f"Cannot register half-year recovery while '{other_id}' (job={other['request_id']}) is {other['status']}."
                    )

            # Archive superseded parent request ID if present
            if parent.get("request_id"):
                old_req_id = parent["request_id"]
                audit_entry = {
                    "timestamp_utc": dt.datetime.now(dt.UTC).isoformat(),
                    "packet_id": parent_id,
                    "previous_request_id": old_req_id,
                    "previous_status": parent.get("status"),
                    "previous_error_code": parent.get("last_error_code"),
                    "previous_error_http_status": parent.get("last_error_http_status"),
                    "approved_by": approved_by,
                    "reason": reason,
                    "recovery_strategy": "HALF_YEAR_H1_H2",
                    "preserved_total_transfer_bytes": int(ckpt["total_transfer_bytes"]),
                    "preserved_total_cap_bytes": int(ckpt["total_cap_bytes"]),
                }
                ckpt.setdefault("resubmit_audit_log", []).append(audit_entry)
                parent.setdefault("superseded_request_ids", []).append(audit_entry)
                parent["request_id"] = None
                parent["requires_new_request_approval"] = False

            parent["status"] = "HALF_YEAR_RECOVERY_IN_PROGRESS"
            parent["half_year_subpackets"] = [h1_id, h2_id]

            if h1_id not in ckpt["packets"]:
                ckpt["packets"][h1_id] = {
                    "packet_id": h1_id,
                    "kind": "national_half_year",
                    "parent_packet_id": parent_id,
                    "half": "H1",
                    "year": year,
                    "months": ["01", "02", "03", "04", "05", "06"],
                    "days": [f"{d:02d}" for d in range(1, 32)],
                    "expected_days": h1_days,
                    "status": "NOT_SUBMITTED",
                    "request_id": None,
                    "compressed_bytes": 0,
                    "uncompressed_bytes": 0,
                    "sha256": None,
                    "local_file": None,
                    "qa_passed": False,
                }
            if h2_id not in ckpt["packets"]:
                ckpt["packets"][h2_id] = {
                    "packet_id": h2_id,
                    "kind": "national_half_year",
                    "parent_packet_id": parent_id,
                    "half": "H2",
                    "year": year,
                    "months": ["07", "08", "09", "10", "11", "12"],
                    "days": [f"{d:02d}" for d in range(1, 32)],
                    "expected_days": h2_days,
                    "status": "NOT_SUBMITTED",
                    "request_id": None,
                    "compressed_bytes": 0,
                    "uncompressed_bytes": 0,
                    "sha256": None,
                    "local_file": None,
                    "qa_passed": False,
                }
            self.save_checkpoint(ckpt)
            self._log(
                f"Registered half-year recovery for {parent_id}: {h1_id} ({h1_days}d) + {h2_id} ({h2_days}d) "
                f"(by={approved_by})"
            )
            return {
                "parent_packet_id": parent_id,
                "h1_packet_id": h1_id,
                "h1_expected_days": h1_days,
                "h2_packet_id": h2_id,
                "h2_expected_days": h2_days,
                "h1_status": ckpt["packets"][h1_id]["status"],
                "h2_status": ckpt["packets"][h2_id]["status"],
            }
        finally:
            self.release_lease()

    def merge_half_year_packets_to_canonical_year(
        self,
        year: int = 2005,
        *,
        glofas_v4_npz_path: Path | None = None,
    ) -> dict[str, Any]:
        """Merge verified H1 + H2 NetCDF archives into canonical 365/366-day yearly ZIP (`0 B` external transfer)."""
        parent_id = f"glofas_v5_tr_dis24_{year}"
        h1_id = f"glofas_v5_tr_dis24_{year}_h1"
        h2_id = f"glofas_v5_tr_dis24_{year}_h2"
        expected_year_days = 366 if calendar.isleap(year) else 365

        self.acquire_lease()
        try:
            ckpt = self.load_checkpoint()
            parent = ckpt["packets"][parent_id]
            h1 = ckpt["packets"][h1_id]
            h2 = ckpt["packets"][h2_id]
            if h1["status"] != "VERIFIED_COMPLETE" or h2["status"] != "VERIFIED_COMPLETE":
                raise RuntimeError(
                    f"Both H1 ({h1['status']}) and H2 ({h2['status']}) must be VERIFIED_COMPLETE before merge."
                )
            h1_path = Path(str(h1["local_file"]))
            h2_path = Path(str(h2["local_file"]))
            dest = self.data_dir / f"{parent_id}.zip"
            merge_info = merge_glofas_half_year_zips(
                h1_zip=h1_path,
                h2_zip=h2_path,
                dest_zip=dest,
                year=year,
            )
            qa = inspect_glofas_netcdf_qa(
                dest,
                expected_days=expected_year_days,
                glofas_v4_npz_path=glofas_v4_npz_path,
            )
            if not qa["qa_passed"]:
                dest.unlink(missing_ok=True)
                raise RuntimeError(f"Merged canonical {year} archive failed NetCDF QA: {qa}")

            parent["compressed_bytes"] = int(dest.stat().st_size)
            parent["uncompressed_bytes"] = int(qa["uncompressed_bytes"])
            parent["sha256"] = compute_sha256(dest)
            parent["local_file"] = str(dest)
            parent["qa_passed"] = True
            parent["qa_summary"] = qa
            parent["status"] = "VERIFIED_COMPLETE"
            parent["completed_at_utc"] = dt.datetime.now(dt.UTC).isoformat()
            parent["last_error_code"] = None
            parent["requires_new_request_approval"] = False
            parent["merged_from_subpackets"] = {
                "h1_packet_id": h1_id,
                "h1_request_id": h1.get("request_id"),
                "h1_sha256": h1.get("sha256"),
                "h1_days": merge_info["h1_days"],
                "h2_packet_id": h2_id,
                "h2_request_id": h2.get("request_id"),
                "h2_sha256": h2.get("sha256"),
                "h2_days": merge_info["h2_days"],
                "merged_unique_days": merge_info["merged_unique_days"],
                "external_transfer_bytes_added": 0,
            }
            # Strictly do NOT double-count local merged file bytes into total_transfer_bytes!
            self.save_checkpoint(ckpt)
            self._log(
                f"Merged {h1_id} + {h2_id} -> {parent_id} ({merge_info['merged_unique_days']}d, "
                f"sha256={parent['sha256'][:12]}..., external_bytes_added=0)"
            )
            return dict(parent)
        finally:
            self.release_lease()

    def preflight_disk_and_memory_check(
        self,
        *,
        min_free_gib: float = 3.0,
        max_rss_mib: float = 2048.0,
    ) -> dict[str, Any]:
        """Verify sufficient disk space and bounded RAM before running national EWDS acquisition."""
        usage = shutil.disk_usage(self.work_dir)
        free_gib = round(usage.free / (1024**3), 3)
        rss_mib = round(measure_peak_rss_mib(), 3)
        ok = free_gib >= min_free_gib and rss_mib <= max_rss_mib
        result = {
            "preflight_passed": ok,
            "free_disk_gib": free_gib,
            "min_free_disk_gib": min_free_gib,
            "current_peak_rss_mib": rss_mib,
            "max_rss_mib": max_rss_mib,
        }
        if not ok:
            raise RuntimeError(f"EWDS preflight check failed: {result}")
        return result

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

    def _touch_lease(self) -> None:
        if self.lease_path.is_file():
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
        yearly_complete = 0
        yearly_total = 0
        active_reqs: list[dict[str, Any]] = []
        for p in pkts.values():
            st = str(p["status"])
            counts[st] = counts.get(st, 0) + 1
            if p["kind"] == "national_yearly":
                yearly_total += 1
                if st == "VERIFIED_COMPLETE":
                    yearly_complete += 1
            if p.get("request_id") and st in ("SUBMITTED", "QUEUED", "RUNNING", "ACCEPTED"):
                active_reqs.append({"packet_id": p["packet_id"], "request_id": p["request_id"], "status": st})
        return {
            "dataset_id": ckpt["dataset_id"],
            "system_version": ckpt["system_version"],
            "archive_status": "COMPLETE" if yearly_complete == yearly_total and yearly_total == GLOFAS_V5_EXPECTED_YEARLY_PACKETS else "INCOMPLETE",
            "yearly_packets_verified": yearly_complete,
            "yearly_packets_expected": yearly_total,
            "counts_by_status": counts,
            "active_requests": active_reqs,
            "transfer_budget": {
                "smoke_cap_bytes": ckpt["smoke_cap_bytes"],
                "total_cap_bytes": ckpt["total_cap_bytes"],
                "total_cap_gib": round(ckpt["total_cap_bytes"] / (1024**3), 4),
                "smoke_used_bytes": ckpt["smoke_transfer_bytes"],
                "total_used_bytes": ckpt["total_transfer_bytes"],
                "total_used_mib": round(ckpt["total_transfer_bytes"] / (1024 * 1024), 4),
                "remaining_bytes": ckpt["total_cap_bytes"] - ckpt["total_transfer_bytes"],
                "budget_audit_entries": len(ckpt.get("budget_audit_log", [])),
            },
            "lease_active": self.lease_path.is_file(),
            "stop_flag_present": self.stop_flag_path.is_file(),
            "checkpoint_path": str(self.checkpoint_path),
        }

    def verify_archive(self) -> dict[str, Any]:
        """Independently re-verify SHA-256 and QA metadata of all completed packets on disk."""
        ckpt = self.load_checkpoint()
        verified_yearly = 0
        verified_yearly_days = 0
        issues: list[str] = []
        smoke_ok = False

        for pid, p in sorted(ckpt["packets"].items()):
            if p["status"] != "VERIFIED_COMPLETE":
                continue
            lf = Path(str(p.get("local_file") or ""))
            if not lf.is_file():
                issues.append(f"Missing local file for {pid}: {lf}")
                continue
            actual_sha = compute_sha256(lf)
            if actual_sha.lower() != str(p.get("sha256", "")).lower():
                issues.append(f"SHA-256 mismatch for {pid}")
                continue
            qa = p.get("qa_summary") or {}
            if not qa.get("qa_passed"):
                issues.append(f"QA not passed for {pid}")
                continue
            if p["kind"] == "smoke":
                smoke_ok = True
            elif p["kind"] == "national_yearly":
                verified_yearly += 1
                verified_yearly_days += int(qa.get("days_actual", 0))

        is_complete = (
            len(issues) == 0
            and verified_yearly == GLOFAS_V5_EXPECTED_YEARLY_PACKETS
            and verified_yearly_days == GLOFAS_V5_EXPECTED_TOTAL_DAYS
        )
        return {
            "archive_status": "COMPLETE" if is_complete else "INCOMPLETE",
            "smoke_verified_on_disk": smoke_ok,
            "yearly_packets_verified_on_disk": verified_yearly,
            "yearly_packets_expected": GLOFAS_V5_EXPECTED_YEARLY_PACKETS,
            "verified_yearly_days": verified_yearly_days,
            "expected_total_days": GLOFAS_V5_EXPECTED_TOTAL_DAYS,
            "total_transfer_bytes": ckpt["total_transfer_bytes"],
            "total_cap_bytes": ckpt["total_cap_bytes"],
            "issues": issues,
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
        self._log(f"Submitted {pkt['packet_id']} -> jobID={job_id}")
        return job_id

    def _download_asset_with_recovery(
        self,
        client: httpx.Client,
        creds: EwdsCredentials,
        ckpt: dict[str, Any],
        pkt: dict[str, Any],
        *,
        is_smoke: bool,
        max_asset_attempts: int = DEFAULT_MAX_ASSET_ATTEMPTS,
        asset_retry_base_seconds: float = DEFAULT_ASSET_RETRY_BASE_SECONDS,
        asset_retry_max_seconds: float = DEFAULT_ASSET_RETRY_MAX_SECONDS,
    ) -> tuple[int, str, Path, dict[str, Any]]:
        """Resolve fresh asset URL from EWDS results and download with bounded, secret-free recovery."""
        job_id = str(pkt["request_id"])
        dest = self.data_dir / f"{pkt['packet_id']}.zip"
        tmp = dest.with_suffix(".zip.part")
        attempts_limit = max(1, int(max_asset_attempts))
        failed_bytes_acc = 0
        last_status_code: int | None = None
        last_reason = "UNKNOWN_ASSET_ERROR"
        last_host = "unknown"

        for attempt in range(1, attempts_limit + 1):
            self._touch_lease()
            r_res = client.get(
                f"{creds.url}/retrieve/v1/jobs/{job_id}/results",
                headers={"PRIVATE-TOKEN": creds.key},
            )
            if r_res.status_code in (404, 410):
                last_status_code = r_res.status_code
                last_reason = "ASSET_EXPIRED_OR_MISSING"
                self._log(
                    f"Recovery fail-closed {pkt['packet_id']} (job={job_id}): "
                    f"results HTTP {r_res.status_code} ({last_reason})"
                )
                break
            if r_res.status_code in (429, 500, 502, 503, 504):
                last_status_code = r_res.status_code
                last_reason = f"RESULTS_HTTP_{r_res.status_code}"
                if attempt < attempts_limit:
                    wait_s = _parse_retry_after_seconds(
                        r_res.headers.get("retry-after"),
                        default_wait=asset_retry_base_seconds * (2 ** (attempt - 1)),
                        max_wait=asset_retry_max_seconds,
                    )
                    self._log(
                        f"Recovery retry {attempt}/{attempts_limit} {pkt['packet_id']} "
                        f"(results HTTP {r_res.status_code}, wait={wait_s:.1f}s)"
                    )
                    if wait_s > 0:
                        time.sleep(wait_s)
                    continue
                break
            if r_res.status_code != 200:
                last_status_code = r_res.status_code
                last_reason = f"RESULTS_HTTP_{r_res.status_code}"
                break

            res_json = r_res.json()
            asset = res_json.get("asset", {}).get("value", {})
            dl_url = str(asset.get("href") or "")
            if not dl_url:
                last_status_code = 200
                last_reason = "RESULTS_MISSING_ASSET_HREF"
                break
            last_host = urlparse(dl_url).netloc or "unknown"

            cap_rem = int(ckpt["total_cap_bytes"]) - int(ckpt["total_transfer_bytes"])
            if is_smoke:
                cap_rem = min(cap_rem, int(ckpt["smoke_cap_bytes"]) - int(ckpt["smoke_transfer_bytes"]))
            if cap_rem <= 0:
                raise RuntimeError("EWDS transfer budget exhausted before download (fail-closed).")

            h = hashlib.sha256()
            attempt_bytes = 0
            try:
                # Never forward PRIVATE-TOKEN to third-party/object-store asset hosts
                with client.stream("GET", dl_url, headers={}) as resp:
                    last_status_code = resp.status_code
                    if resp.status_code in (404, 410):
                        last_reason = "ASSET_EXPIRED_OR_MISSING"
                        self._log(
                            f"Recovery fail-closed {pkt['packet_id']} host={last_host} "
                            f"HTTP {resp.status_code} ({last_reason})"
                        )
                        break
                    if resp.status_code in (403, 429) or 500 <= resp.status_code <= 599:
                        last_reason = (
                            "PERSISTENT_ASSET_403"
                            if resp.status_code == 403
                            else f"ASSET_HTTP_{resp.status_code}"
                        )
                        wait_s = _parse_retry_after_seconds(
                            resp.headers.get("retry-after"),
                            default_wait=asset_retry_base_seconds * (2 ** (attempt - 1)),
                            max_wait=asset_retry_max_seconds,
                        )
                        self._log(
                            f"Asset recovery {pkt['packet_id']} host={last_host} "
                            f"attempt={attempt}/{attempts_limit} HTTP {resp.status_code} "
                            f"({last_reason})"
                        )
                        if attempt < attempts_limit:
                            if wait_s > 0:
                                time.sleep(wait_s)
                            continue
                        break
                    if resp.status_code != 200:
                        last_reason = f"ASSET_HTTP_{resp.status_code}"
                        break

                    cl = resp.headers.get("content-length")
                    if cl and int(cl) > cap_rem:
                        raise RuntimeError(
                            f"EWDS asset Content-Length {cl} exceeds remaining cap {cap_rem} B."
                        )
                    with tmp.open("wb") as fh:
                        for chunk in resp.iter_bytes(65536):
                            attempt_bytes += len(chunk)
                            if attempt_bytes > cap_rem:
                                fh.close()
                                tmp.unlink(missing_ok=True)
                                failed_bytes_acc += attempt_bytes
                                ckpt["failed_transfer_bytes"] = (
                                    int(ckpt.get("failed_transfer_bytes", 0)) + attempt_bytes
                                )
                                ckpt["total_transfer_bytes"] = (
                                    int(ckpt["total_transfer_bytes"]) + attempt_bytes
                                )
                                self.save_checkpoint(ckpt)
                                raise RuntimeError(
                                    f"EWDS streamed bytes {attempt_bytes} exceeded cap {cap_rem} B."
                                )
                            fh.write(chunk)
                            h.update(chunk)
                tmp.replace(dest)
                return (
                    attempt_bytes,
                    h.hexdigest(),
                    dest,
                    {
                        "attempts": attempt,
                        "failed_partial_bytes": failed_bytes_acc,
                        "asset_host": last_host,
                    },
                )
            except (httpx.HTTPError, OSError) as exc:
                tmp.unlink(missing_ok=True)
                if attempt_bytes > 0:
                    failed_bytes_acc += attempt_bytes
                    ckpt["failed_transfer_bytes"] = (
                        int(ckpt.get("failed_transfer_bytes", 0)) + attempt_bytes
                    )
                    ckpt["total_transfer_bytes"] = int(ckpt["total_transfer_bytes"]) + attempt_bytes
                    if is_smoke:
                        ckpt["smoke_transfer_bytes"] = (
                            int(ckpt["smoke_transfer_bytes"]) + attempt_bytes
                        )
                    self.save_checkpoint(ckpt)
                last_reason = f"STREAM_ERROR_{type(exc).__name__}"
                self._log(
                    f"Asset stream error {pkt['packet_id']} host={last_host} "
                    f"attempt={attempt}/{attempts_limit} partial_bytes={attempt_bytes} ({last_reason})"
                )
                if attempt < attempts_limit:
                    wait_s = min(asset_retry_base_seconds * (2 ** (attempt - 1)), asset_retry_max_seconds)
                    if wait_s > 0:
                        time.sleep(wait_s)
                    continue
                break

        tmp.unlink(missing_ok=True)
        requires_approval = last_reason in ("PERSISTENT_ASSET_403", "ASSET_EXPIRED_OR_MISSING")
        pkt["last_error_code"] = last_reason
        pkt["last_error_http_status"] = last_status_code
        pkt["last_recovery_attempts"] = attempts_limit
        pkt["last_recovery_at_utc"] = dt.datetime.now(dt.UTC).isoformat()
        pkt["requires_new_request_approval"] = requires_approval
        self.save_checkpoint(ckpt)
        raise EwdsAssetDownloadError(
            f"EWDS asset download failed fail-closed for {pkt['packet_id']} "
            f"(job={job_id}, host={last_host}, http={last_status_code}, "
            f"reason={last_reason}, attempts={attempts_limit}, failed_bytes={failed_bytes_acc}, "
            f"requires_new_request_approval={requires_approval})",
            status_code=last_status_code,
            reason_code=last_reason,
            attempts=attempts_limit,
            failed_bytes=failed_bytes_acc,
            requires_new_request_approval=requires_approval,
        )

    def _poll_and_download_packet(
        self,
        client: httpx.Client,
        creds: EwdsCredentials,
        ckpt: dict[str, Any],
        pkt: dict[str, Any],
        *,
        max_wait_seconds: int = 180,
        min_poll_seconds: float = 30.0,
        max_poll_seconds: float = 300.0,
        glofas_v4_npz_path: Path | None = None,
        max_asset_attempts: int = DEFAULT_MAX_ASSET_ATTEMPTS,
        asset_retry_base_seconds: float = DEFAULT_ASSET_RETRY_BASE_SECONDS,
        asset_retry_max_seconds: float = DEFAULT_ASSET_RETRY_MAX_SECONDS,
    ) -> dict[str, Any]:
        job_id = str(pkt["request_id"])
        deadline = time.monotonic() + max_wait_seconds
        poll_sleep = max(1.0, float(min_poll_seconds))
        last_status = str(pkt["status"])

        while True:
            self._touch_lease()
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
            self._log(f"Poll {pkt['packet_id']} (job={job_id}): status={last_status}")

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
            wait_now = min(poll_sleep, max(1.0, deadline - time.monotonic()))
            time.sleep(wait_now)
            poll_sleep = min(float(max_poll_seconds), poll_sleep * 1.5)

        is_smoke = pkt["kind"] == "smoke"
        total_b, sha256_hex, dest, recovery_meta = self._download_asset_with_recovery(
            client,
            creds,
            ckpt,
            pkt,
            is_smoke=is_smoke,
            max_asset_attempts=max_asset_attempts,
            asset_retry_base_seconds=asset_retry_base_seconds,
            asset_retry_max_seconds=asset_retry_max_seconds,
        )

        expected_days = (
            int(pkt["expected_days"])
            if pkt.get("expected_days") is not None
            else (31 if is_smoke else (366 if calendar.isleap(int(pkt["year"])) else 365))
        )
        qa = inspect_glofas_netcdf_qa(
            dest,
            expected_days=expected_days,
            glofas_v4_npz_path=glofas_v4_npz_path,
        )
        pkt["compressed_bytes"] = total_b
        pkt["uncompressed_bytes"] = int(qa["uncompressed_bytes"])
        pkt["sha256"] = sha256_hex
        pkt["local_file"] = str(dest)
        pkt["qa_passed"] = bool(qa["qa_passed"])
        pkt["qa_summary"] = qa
        pkt["recovery_summary"] = recovery_meta
        pkt["last_error_code"] = None
        pkt["requires_new_request_approval"] = False
        pkt["status"] = "VERIFIED_COMPLETE" if qa["qa_passed"] else "QA_FAILED"
        pkt["completed_at_utc"] = dt.datetime.now(dt.UTC).isoformat()

        ckpt["total_transfer_bytes"] = int(ckpt["total_transfer_bytes"]) + total_b
        if is_smoke:
            ckpt["smoke_transfer_bytes"] = int(ckpt["smoke_transfer_bytes"]) + total_b
        self.save_checkpoint(ckpt)
        self._log(
            f"Completed {pkt['packet_id']}: status={pkt['status']} bytes={total_b} "
            f"attempts={recovery_meta['attempts']} "
            f"total_used={ckpt['total_transfer_bytes']}/{ckpt['total_cap_bytes']}"
        )
        return dict(pkt)

    def run_packet(
        self,
        packet_id: str,
        *,
        max_wait_seconds: int = 180,
        min_poll_seconds: float = 30.0,
        max_poll_seconds: float = 300.0,
        glofas_v4_npz_path: Path | None = None,
        max_asset_attempts: int = DEFAULT_MAX_ASSET_ATTEMPTS,
        asset_retry_base_seconds: float = DEFAULT_ASSET_RETRY_BASE_SECONDS,
        asset_retry_max_seconds: float = DEFAULT_ASSET_RETRY_MAX_SECONDS,
        http_transport: httpx.BaseTransport | None = None,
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
                if (
                    other_id != packet_id
                    and other.get("request_id")
                    and other["status"] in ("SUBMITTED", "QUEUED", "RUNNING", "ACCEPTED")
                ):
                    raise RuntimeError(
                        f"Single-active-request guard: '{other_id}' (job={other['request_id']}) is still {other['status']}."
                    )

            with httpx.Client(timeout=60.0, follow_redirects=True, transport=http_transport) as client:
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
                    min_poll_seconds=min_poll_seconds,
                    max_poll_seconds=max_poll_seconds,
                    glofas_v4_npz_path=glofas_v4_npz_path,
                    max_asset_attempts=max_asset_attempts,
                    asset_retry_base_seconds=asset_retry_base_seconds,
                    asset_retry_max_seconds=asset_retry_max_seconds,
                )
        finally:
            self.release_lease()
