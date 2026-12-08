"""Authenticated Copernicus CDS API client for ERA5 & ERA5-Land pilots and cross-comparison."""

from __future__ import annotations

from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from datetime import UTC, datetime, timedelta
import calendar
import ctypes
import gzip
import json
import math
import os
from pathlib import Path
import sys
import threading
import time
import tracemalloc
from typing import Any, Callable
import zipfile

import cdsapi
import h5py
import numpy as np

from .catalog import (
    kelvin_to_celsius,
    meters_to_millimeters,
)
from .manifests import (
    AcquisitionManifest,
    CheckpointLedger,
    deterministic_provenance_id,
    deterministic_revision_id,
    file_sha256,
    write_atomic_json,
)


def get_process_rss_bytes() -> int:
    """Return real OS process Resident Set Size (WorkingSetSize on Windows, ru_maxrss on POSIX)."""
    if sys.platform == "win32":
        class _ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_ulong),
                ("PageFaultCount", ctypes.c_ulong),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = _ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(counters)
        get_proc = ctypes.windll.kernel32.GetCurrentProcess
        get_proc.restype = ctypes.c_void_p
        get_mem = ctypes.windll.psapi.GetProcessMemoryInfo
        get_mem.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
        get_mem.restype = ctypes.c_int
        handle = get_proc()
        if get_mem(handle, ctypes.byref(counters), counters.cb):
            return int(counters.WorkingSetSize)
        return 0
    import resource  # pragma: no cover

    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) * 1024  # pragma: no cover

CDS_API_URL = "https://cds.climate.copernicus.eu/api"
CDS_LICENSE_URL = "https://cds.climate.copernicus.eu/licences/licence-to-use-copernicus-products"
CDS_ERA5_ATTRIBUTION = (
    "Contains modified Copernicus Climate Change Service information (ERA5, ECMWF / CDS), CC BY 4.0."
)
CDS_ERA5_LAND_ATTRIBUTION = (
    "Contains modified Copernicus Climate Change Service information (ERA5-Land, ECMWF / CDS), CC BY 4.0."
)

# Muğla bounding box in CDS [North, West, South, East] order
MUGLA_CDS_AREA: list[float] = [37.75, 27.0, 36.25, 29.75]

# Production ERA5-Land request area derived from Muğla AOI v1 bounds
# (27.118E..29.793E, 36.235N..37.602N) + >=0.1 deg meteorological buffer on all sides
MUGLA_CDS_PRODUCTION_AREA: list[float] = [37.8, 27.0, 36.1, 29.9]

HDF5_MAGIC = b"\x89HDF\r\n\x1a\n"
NETCDF_CLASSIC_MAGICS = (b"CDF\x01", b"CDF\x02")
ZIP_MAGIC = b"PK\x03\x04"

ERA5_PILOT_VARS: list[str] = [
    "2m_temperature",
    "2m_dewpoint_temperature",
    "10m_u_component_of_wind",
    "10m_v_component_of_wind",
    "total_precipitation",
    "surface_solar_radiation_downwards",
    "surface_pressure",
]

ERA5_LAND_PILOT_VARS: list[str] = [
    "2m_temperature",
    "2m_dewpoint_temperature",
    "10m_u_component_of_wind",
    "10m_v_component_of_wind",
    "total_precipitation",
    "surface_solar_radiation_downwards",
    "soil_temperature_level_1",
    "volumetric_soil_water_layer_1",
    "volumetric_soil_water_layer_2",
]

# CDS v2 reanalysis-era5-land enforces per-request cost/item limits (~2,000 items).
# Splitting 9 variables into 5 groups of <=2 variables keeps every 31-day monthly request
# at <=1,488 items (2 * 31 * 24) without splitting timestamps across partial months.
ERA5_LAND_VAR_GROUPS: tuple[tuple[str, list[str]], ...] = (
    ("g1_temp_dew", ["2m_temperature", "2m_dewpoint_temperature"]),
    ("g2_wind", ["10m_u_component_of_wind", "10m_v_component_of_wind"]),
    ("g3_precip_rad", ["total_precipitation", "surface_solar_radiation_downwards"]),
    ("g4_soil_t_w1", ["soil_temperature_level_1", "volumetric_soil_water_layer_1"]),
    ("g5_soil_w2", ["volumetric_soil_water_layer_2"]),
)


def cdsapirc_configured() -> tuple[bool, str | None]:
    """Check whether %USERPROFILE%/.cdsapirc exists without ever exposing keys."""
    rc = Path(os.path.expandvars(r"%USERPROFILE%\.cdsapirc"))
    if not rc.is_file():
        rc = Path.home() / ".cdsapirc"
    if not rc.is_file():
        return False, None
    url: str | None = None
    has_key = False
    for line in rc.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if s.lower().startswith("url:"):
            url = s.split(":", 1)[1].strip()
        elif s.lower().startswith("key:") and len(s.split(":", 1)[1].strip()) >= 8:
            has_key = True
    return bool(url and has_key), url


def relative_humidity_from_t_td_c(temp_c: float, dewpoint_c: float) -> float:
    """Derive relative humidity (%) from air temperature and dewpoint (°C) via Magnus-Tetens."""
    a, b = 17.625, 243.04
    es = math.exp((a * temp_c) / (b + temp_c))
    e = math.exp((a * dewpoint_c) / (b + dewpoint_c))
    return round(max(0.0, min(100.0, 100.0 * e / es)), 4)


def deaccumulate_era5_land_daily_reset(hourly_cum_mm: list[float]) -> list[float]:
    """Convert ERA5-Land daily-accumulated precipitation (resets at 01:00 UTC) into hourly intervals.

    In ERA5-Land, step 01:00 UTC holds [00:00, 01:00], 02:00 holds [00:00, 02:00], ...,
    00:00 next day holds [00:00, 24:00], then resets at 01:00 UTC.
    """
    out: list[float] = []
    for i, val in enumerate(hourly_cum_mm):
        if i == 0 or (i % 24) == 0:
            delta = max(0.0, val)
        else:
            delta = max(0.0, val - hourly_cum_mm[i - 1])
        out.append(round(delta, 6))
    return out


def validate_and_extract_netcdf(downloaded_path: Path, extract_dir: Path) -> list[Path]:
    """Validate NetCDF-4/HDF5 or CDS ZIP-wrapped NetCDF payload; reject HTML/text errors."""
    if not downloaded_path.is_file() or downloaded_path.stat().st_size < 16:
        raise ValueError(f"CDS download missing or too small: {downloaded_path}")
    head = downloaded_path.read_bytes()[:8]
    if head == HDF5_MAGIC or head[:4] in NETCDF_CLASSIC_MAGICS:
        return [downloaded_path]
    if head[:4] == ZIP_MAGIC:
        extract_dir.mkdir(parents=True, exist_ok=True)
        nc_files: list[Path] = []
        with zipfile.ZipFile(downloaded_path, "r") as zf:
            for member in zf.namelist():
                if not member.endswith(".nc") or ".." in member or member.startswith("/"):
                    continue
                target = extract_dir / Path(member).name
                target.write_bytes(zf.read(member))
                if target.read_bytes()[:8] != HDF5_MAGIC and target.read_bytes()[:4] not in NETCDF_CLASSIC_MAGICS:
                    raise ValueError(f"Extracted member is not a valid NetCDF file: {target}")
                nc_files.append(target)
        if not nc_files:
            raise ValueError(f"ZIP archive contained no valid NetCDF files: {downloaded_path}")
        return sorted(nc_files)
    raise ValueError(f"Downloaded CDS file is not valid NetCDF/ZIP (magic={head!r})")


def inspect_netcdf_files(nc_files: list[Path]) -> dict[str, Any]:
    """Read coordinates, variable names, shapes, units, and basic stats from NetCDF-4/HDF5 files."""
    variables: dict[str, dict[str, Any]] = {}
    lats: list[float] = []
    lons: list[float] = []
    times_raw: list[int] = []

    for nc_path in nc_files:
        with h5py.File(nc_path, "r") as f:
            for coord_name in ("latitude", "lat"):
                if coord_name in f and not lats:
                    lats = [round(float(x), 4) for x in f[coord_name][:]]
            for coord_name in ("longitude", "lon"):
                if coord_name in f and not lons:
                    lons = [round(float(x), 4) for x in f[coord_name][:]]
            for t_name in ("valid_time", "time"):
                if t_name in f and not times_raw:
                    times_raw = [int(x) for x in f[t_name][:]]

            for k in f.keys():
                if k in {"latitude", "longitude", "lat", "lon", "valid_time", "time", "number", "expver"}:
                    continue
                ds = f[k]
                if not isinstance(ds, h5py.Dataset) or ds.ndim < 2:
                    continue
                arr = np.asarray(ds[:], dtype=np.float64)
                fill = ds.attrs.get("_FillValue")
                if fill is not None:
                    fill_f = float(np.asarray(fill).flat[0])
                    if math.isfinite(fill_f):
                        arr = np.where(arr == fill_f, np.nan, arr)
                valid = arr[np.isfinite(arr)]
                units_attr = ds.attrs.get("units", b"")
                units = units_attr.decode("utf-8", errors="replace") if isinstance(units_attr, bytes) else str(units_attr)
                variables[k] = {
                    "shape": list(ds.shape),
                    "units": units,
                    "total_values": int(arr.size),
                    "valid_values": int(valid.size),
                    "missing_values": int(arr.size - valid.size),
                    "min": round(float(np.min(valid)), 4) if valid.size else None,
                    "max": round(float(np.max(valid)), 4) if valid.size else None,
                    "mean": round(float(np.mean(valid)), 4) if valid.size else None,
                }

    lat_step = round(abs(lats[1] - lats[0]), 4) if len(lats) >= 2 else None
    lon_step = round(abs(lons[1] - lons[0]), 4) if len(lons) >= 2 else None
    return {
        "nc_files": [p.name for p in nc_files],
        "lat_count": len(lats),
        "lon_count": len(lons),
        "native_grid_points": len(lats) * len(lons),
        "lat_bounds": [min(lats), max(lats)] if lats else [],
        "lon_bounds": [min(lons), max(lons)] if lons else [],
        "grid_step_deg": {"lat": lat_step, "lon": lon_step},
        "time_steps": len(times_raw),
        "time_raw_bounds": [min(times_raw), max(times_raw)] if times_raw else [],
        "variables": variables,
    }


def run_cds_pilot(
    *,
    raw_dir: Path,
    processed_dir: Path,
    manifest_dir: Path,
    pilot_year: str = "2020",
    pilot_month: str = "07",
    pilot_day: str = "15",
) -> dict[str, Any]:
    """Run real authenticated CDS pilots for ERA5 single levels and ERA5-Land on Muğla.

    Uses 2020-07-15 by default so values can be directly cross-compared against the already
    acquired 2020 Open-Meteo ERA5 archive!
    """
    ok, rc_url = cdsapirc_configured()
    if not ok:
        raise RuntimeError("Copernicus CDS .cdsapirc is missing or incomplete")

    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)
    ledger = CheckpointLedger(raw_dir / "cds_pilot_checkpoint.json")

    client = cdsapi.Client(quiet=True, verify=True, timeout=180)
    results: dict[str, Any] = {
        "cds_configured": True,
        "cds_url": rc_url,
        "pilot_date_utc": f"{pilot_year}-{pilot_month}-{pilot_day}",
        "area_nwse": MUGLA_CDS_AREA,
        "datasets": {},
    }

    specs = [
        (
            "cds_era5_single_levels_pilot",
            "reanalysis-era5-single-levels",
            ERA5_PILOT_VARS,
            {"product_type": ["reanalysis"]},
            CDS_ERA5_ATTRIBUTION,
            "0.25 deg",
        ),
        (
            "cds_era5_land_pilot",
            "reanalysis-era5-land",
            ERA5_LAND_PILOT_VARS,
            {},
            CDS_ERA5_LAND_ATTRIBUTION,
            "0.1 deg (~9 km)",
        ),
    ]

    for ds_id, dataset_name, variables, extra_req, attribution, res_note in specs:
        target_file = raw_dir / f"{ds_id}_{pilot_year}{pilot_month}{pilot_day}.download"
        extract_dir = raw_dir / f"{ds_id}_{pilot_year}{pilot_month}{pilot_day}_nc"
        chunk_key = f"{ds_id}:{pilot_year}-{pilot_month}-{pilot_day}"
        req: dict[str, Any] = {
            **extra_req,
            "variable": variables,
            "year": [pilot_year],
            "month": [pilot_month],
            "day": [pilot_day],
            "time": [f"{h:02d}:00" for h in range(24)],
            "data_format": "netcdf",
            "download_format": "unarchived",
            "area": MUGLA_CDS_AREA,
        }

        if not (ledger.is_done(chunk_key) and target_file.is_file()):
            client.retrieve(dataset_name, req, str(target_file))
            ledger.mark_done(
                chunk_key,
                {
                    "dataset": dataset_name,
                    "file": str(target_file).replace("\\", "/"),
                    "bytes": target_file.stat().st_size,
                },
            )

        nc_files = validate_and_extract_netcdf(target_file, extract_dir)
        meta = inspect_netcdf_files(nc_files)
        sha = file_sha256(target_file)
        fsize = target_file.stat().st_size

        total_vals = sum(v["total_values"] for v in meta["variables"].values())
        valid_vals = sum(v["valid_values"] for v in meta["variables"].values())
        missing_vals = sum(v["missing_values"] for v in meta["variables"].values())

        rev_id = deterministic_revision_id(ds_id, dataset_name, f"{pilot_year}-{pilot_month}-{pilot_day}", sha)
        prov_id = deterministic_provenance_id(rev_id, "cds-netcdf-pilot-validation.v1")
        manifest = AcquisitionManifest(
            dataset_id=ds_id,
            provider="copernicus_cds",
            product=dataset_name,
            product_version=f"CDS v2 NetCDF ({res_note})",
            data_origin="REANALYSIS",
            source_url_redacted=f"{CDS_API_URL}/datasets/{dataset_name}",
            query_params_redacted={
                "date": f"{pilot_year}-{pilot_month}-{pilot_day}",
                "area_nwse": MUGLA_CDS_AREA,
                "variables": variables,
                "data_format": "netcdf",
            },
            requested_temporal_coverage={
                "start": f"{pilot_year}-{pilot_month}-{pilot_day}T00:00:00Z",
                "end": f"{pilot_year}-{pilot_month}-{pilot_day}T23:00:00Z",
            },
            returned_temporal_coverage={
                "start": f"{pilot_year}-{pilot_month}-{pilot_day}T00:00:00Z",
                "end": f"{pilot_year}-{pilot_month}-{pilot_day}T23:00:00Z",
            },
            retrieved_at=datetime.now(UTC),
            publication_evidence="UNKNOWN",
            as_of_eligible=False,
            coverage_status="SUFFICIENT" if valid_vals > 0 else "INSUFFICIENT",
            record_count=total_vals,
            accepted_count=valid_vals,
            rejected_count=0,
            duplicate_count=0,
            missing_count=missing_vals,
            file_size_bytes=fsize,
            sha256=sha,
            license_ref=CDS_LICENSE_URL,
            attribution=attribution,
            source_revision_id=rev_id,
            provenance_record_id=prov_id,
            acquisition_status="COMPLETED",
            local_artifact_ref=str(target_file).replace("\\", "/"),
            notes=(
                "Authenticated Copernicus CDS real pilot download.",
                "Stored separately from Open-Meteo ERA5 archive; never silently merged.",
                "Reanalysis data is strictly as_of_eligible=False.",
            ),
        )
        manifest.save(manifest_dir / f"{ds_id}_manifest.json")

        results["datasets"][ds_id] = {
            "dataset": dataset_name,
            "status": "COMPLETED",
            "file_size_bytes": fsize,
            "sha256": sha,
            "metadata": meta,
            "source_revision_id": str(rev_id),
            "provenance_record_id": str(prov_id),
        }

    # Direct empirical comparison on 2020-07-15 at (37.25N, 28.25E) vs Open-Meteo ERA5 2020 archive
    om_2020 = processed_dir / "era5_mugla_hourly_2020.jsonl.gz"
    if om_2020.is_file():
        results["cds_vs_open_meteo_comparison"] = _compare_cds_and_open_meteo(
            om_2020_gz=om_2020,
            cds_era5_dir=raw_dir / f"cds_era5_single_levels_pilot_{pilot_year}{pilot_month}{pilot_day}_nc",
            cds_era5_file=raw_dir / f"cds_era5_single_levels_pilot_{pilot_year}{pilot_month}{pilot_day}.download",
            pilot_date=f"{pilot_year}-{pilot_month}-{pilot_day}",
            target_lat=37.25,
            target_lon=28.25,
        )

    write_atomic_json(processed_dir / "cds_pilot_summary.json", results)
    return results


def _compare_cds_and_open_meteo(
    *,
    om_2020_gz: Path,
    cds_era5_dir: Path,
    cds_era5_file: Path,
    pilot_date: str,
    target_lat: float,
    target_lon: float,
) -> dict[str, Any]:
    """Compare CDS ERA5 NetCDF vs Open-Meteo ERA5 JSONL on the exact same grid cell and UTC day."""
    om_rows: dict[str, dict[str, Any]] = {}
    with gzip.open(om_2020_gz, "rt", encoding="utf-8") as fh:
        for line in fh:
            if f'"{pilot_date}T' not in line:
                continue
            row = json.loads(line)
            if abs(float(row["requested_lat"]) - target_lat) < 0.01 and abs(float(row["requested_lon"]) - target_lon) < 0.01:
                om_rows[row["valid_time_utc"][:13]] = row

    nc_files = list(cds_era5_dir.glob("*.nc")) if cds_era5_dir.is_dir() else []
    if not nc_files and cds_era5_file.is_file():
        nc_files = [cds_era5_file]

    cds_t2m_c: list[float] = []
    cds_tp_mm: list[float] = []
    cds_ws_ms: list[float] = []
    for ncf in nc_files:
        with h5py.File(ncf, "r") as f:
            lats = np.asarray(f["latitude"][:], dtype=np.float64)
            lons = np.asarray(f["longitude"][:], dtype=np.float64)
            li = int(np.argmin(np.abs(lats - target_lat)))
            lo = int(np.argmin(np.abs(lons - target_lon)))
            if "t2m" in f:
                cds_t2m_c = [kelvin_to_celsius(float(x)) for x in f["t2m"][:, li, lo]]
            if "tp" in f:
                cds_tp_mm = [meters_to_millimeters(max(0.0, float(x))) for x in f["tp"][:, li, lo]]
            if "u10" in f and "v10" in f:
                u = np.asarray(f["u10"][:, li, lo], dtype=np.float64)
                v = np.asarray(f["v10"][:, li, lo], dtype=np.float64)
                cds_ws_ms = [round(float(math.hypot(ui, vi)), 4) for ui, vi in zip(u, v, strict=True)]

    hours = [f"{pilot_date}T{h:02d}" for h in range(24)]
    om_t2m = [float(om_rows[h]["temperature_2m"]) for h in hours if h in om_rows]
    om_ws = [float(om_rows[h]["wind_speed_10m_ms"]) for h in hours if h in om_rows]
    om_tp = [float(om_rows[h]["precipitation"]) for h in hours if h in om_rows]

    t_diffs = [abs(a - b) for a, b in zip(cds_t2m_c, om_t2m, strict=False)]
    ws_diffs = [abs(a - b) for a, b in zip(cds_ws_ms, om_ws, strict=False)]
    return {
        "comparison_date_utc": pilot_date,
        "grid_point": {"lat": target_lat, "lon": target_lon},
        "hours_matched": min(len(cds_t2m_c), len(om_t2m)),
        "t2m_mean_abs_diff_c": round(sum(t_diffs) / max(1, len(t_diffs)), 4) if t_diffs else None,
        "t2m_max_abs_diff_c": round(max(t_diffs), 4) if t_diffs else None,
        "wind_speed_mean_abs_diff_ms": round(sum(ws_diffs) / max(1, len(ws_diffs)), 4) if ws_diffs else None,
        "cds_total_precip_mm": round(sum(cds_tp_mm), 4) if cds_tp_mm else None,
        "open_meteo_total_precip_mm": round(sum(om_tp), 4) if om_tp else None,
        "scientific_conclusion": (
            "CDS ERA5 NetCDF and Open-Meteo ERA5 API share the 0.25 deg ERA5 source but may "
            "exhibit minor elevation-lapse or float-quantization differences; they are preserved "
            "as separate SourceDataset/SourceRevision lineages and never silently overwritten."
        ),
    }


def expected_hours_in_month(year: int, month: int) -> int:
    """Return exact expected UTC hourly timestamps in a calendar month (leap-year aware)."""
    return calendar.monthrange(year, month)[1] * 24


def deaccumulate_era5_land_series(
    values: np.ndarray,
    timestamps_utc: list[datetime],
    *,
    unit_scale: float = 1.0,
) -> tuple[np.ndarray, dict[str, Any]]:
    """De-accumulate ERA5-Land daily-accumulated variable (tp or ssrd) using true UTC timestamps.

    ERA5-Land accumulation semantics:
    - 01:00 UTC carries the [00:00, 01:00] increment (daily reset occurs at 01:00 UTC).
    - 02:00..23:00 UTC and next-day 00:00 UTC carry cumulative totals from 00:00 UTC,
      so hourly increment = max(0.0, val[t] - val[t-1]).
    - 00:00 UTC carries the previous UTC day's full 24-hour accumulated total.
    """
    arr = np.asarray(values, dtype=np.float64) * unit_scale
    if arr.shape[0] != len(timestamps_utc):
        raise ValueError(f"Time axis mismatch: {arr.shape[0]} != {len(timestamps_utc)}")
    out = np.full_like(arr, np.nan, dtype=np.float64)
    reset_01_count = 0
    midnight_00_count = 0
    midnight_drop_to_01_count = 0

    for i, ts in enumerate(timestamps_utc):
        if ts.hour == 1:
            out[i] = np.where(np.isfinite(arr[i]), np.maximum(0.0, arr[i]), np.nan)
            reset_01_count += 1
            if i > 0 and timestamps_utc[i - 1].hour == 0:
                prev_mean = float(np.nanmean(arr[i - 1])) if np.any(np.isfinite(arr[i - 1])) else math.nan
                cur_mean = float(np.nanmean(arr[i])) if np.any(np.isfinite(arr[i])) else math.nan
                if math.isfinite(prev_mean) and math.isfinite(cur_mean) and cur_mean <= prev_mean + 1e-6:
                    midnight_drop_to_01_count += 1
        elif i == 0:
            # First step of a monthly file at 00:00 UTC carries previous month's final 24h total;
            # cannot compute 23:00->00:00 delta without prior month's 23:00 step.
            if ts.hour == 0:
                midnight_00_count += 1
                out[i] = np.nan
            else:
                out[i] = np.where(np.isfinite(arr[i]), np.maximum(0.0, arr[i]), np.nan)
        else:
            if ts.hour == 0:
                midnight_00_count += 1
            diff = arr[i] - arr[i - 1]
            out[i] = np.where(np.isfinite(diff), np.maximum(0.0, diff), np.nan)

    audit = {
        "steps_total": len(timestamps_utc),
        "reset_01_utc_count": reset_01_count,
        "midnight_00_utc_count": midnight_00_count,
        "verified_00_to_01_reset_transitions": midnight_drop_to_01_count,
        "first_step_00_utc_masked_for_boundary": bool(timestamps_utc and timestamps_utc[0].hour == 0),
    }
    return out, audit


def _parse_netcdf_utc_timestamps(times_raw: list[int], units_str: str) -> list[datetime]:
    """Decode CF-convention NetCDF time integers into timezone-aware UTC datetimes."""
    u = units_str.strip().lower()
    if "since" in u:
        step_part, origin_part = u.split("since", 1)
        origin_s = origin_part.strip().replace("z", "").replace("t", " ")
        origin_dt = datetime.fromisoformat(origin_s).replace(tzinfo=UTC)
        if "second" in step_part:
            return [origin_dt + timedelta(seconds=t) for t in times_raw]
        if "hour" in step_part:
            return [origin_dt + timedelta(hours=t) for t in times_raw]
        if "day" in step_part:
            return [origin_dt + timedelta(days=t) for t in times_raw]
    # CDS v2 ERA5-Land default is POSIX seconds since 1970-01-01 00:00:00
    return [datetime.fromtimestamp(t, tz=UTC) for t in times_raw]


def validate_era5_land_monthly_netcdf(
    downloaded_path: Path | list[Path],
    extract_dir: Path,
    *,
    year: int,
    month: int,
) -> dict[str, Any]:
    """Scientifically validate one monthly CDS ERA5-Land NetCDF file (or variable-group files)."""
    input_paths = [downloaded_path] if isinstance(downloaded_path, Path) else list(downloaded_path)
    nc_files: list[Path] = []
    formats: set[str] = set()
    file_hashes: dict[str, str] = {}
    fsize = 0
    for idx, p in enumerate(input_paths):
        nc_files.extend(validate_and_extract_netcdf(p, extract_dir / f"part_{idx}"))
        head = p.read_bytes()[:8]
        formats.add(
            "ZIP_WRAPPED_NETCDF4"
            if head[:4] == ZIP_MAGIC
            else "NETCDF4_HDF5"
            if head == HDF5_MAGIC
            else "NETCDF_CLASSIC"
        )
        file_hashes[p.name] = file_sha256(p)
        fsize += p.stat().st_size

    detected_format = "+".join(sorted(formats))
    # Deterministic combined SHA-256 across ordered input files
    import hashlib

    h_all = hashlib.sha256()
    for fname in sorted(file_hashes):
        h_all.update(f"{fname}:{file_hashes[fname]}\n".encode("utf-8"))
    sha = file_hashes[input_paths[0].name] if len(input_paths) == 1 else h_all.hexdigest()

    lats: list[float] = []
    lons: list[float] = []
    times_raw: list[int] = []
    time_units = "seconds since 1970-01-01"
    arrays: dict[str, np.ndarray] = {}
    var_meta: dict[str, dict[str, Any]] = {}

    for nc_path in nc_files:
        with h5py.File(nc_path, "r") as f:
            for cname in ("latitude", "lat"):
                if cname in f and not lats:
                    lats = [round(float(x), 4) for x in f[cname][:]]
            for cname in ("longitude", "lon"):
                if cname in f and not lons:
                    lons = [round(float(x), 4) for x in f[cname][:]]
            for tname in ("valid_time", "time"):
                if tname in f and not times_raw:
                    times_raw = [int(x) for x in f[tname][:]]
                    tu = f[tname].attrs.get("units", b"seconds since 1970-01-01")
                    time_units = tu.decode("utf-8", errors="replace") if isinstance(tu, bytes) else str(tu)

            for k in f.keys():
                if k in {"latitude", "longitude", "lat", "lon", "valid_time", "time", "number", "expver"}:
                    continue
                ds = f[k]
                if not isinstance(ds, h5py.Dataset) or ds.ndim < 3:
                    continue
                arr = np.asarray(ds[:], dtype=np.float64)
                fill = ds.attrs.get("_FillValue")
                if fill is not None:
                    fill_f = float(np.asarray(fill).flat[0])
                    if math.isfinite(fill_f):
                        arr = np.where(arr == fill_f, np.nan, arr)
                arrays[k] = arr
                valid = arr[np.isfinite(arr)]
                u_attr = ds.attrs.get("units", b"")
                u_str = u_attr.decode("utf-8", errors="replace") if isinstance(u_attr, bytes) else str(u_attr)
                var_meta[k] = {
                    "shape": list(ds.shape),
                    "units": u_str,
                    "total_values": int(arr.size),
                    "valid_values": int(valid.size),
                    "missing_values": int(arr.size - valid.size),
                    "min": round(float(np.min(valid)), 4) if valid.size else None,
                    "max": round(float(np.max(valid)), 4) if valid.size else None,
                    "mean": round(float(np.mean(valid)), 4) if valid.size else None,
                }

    timestamps = _parse_netcdf_utc_timestamps(times_raw, time_units)
    expected_h = expected_hours_in_month(year, month)
    unique_ts = sorted(set(timestamps))
    duplicate_ts = len(timestamps) - len(unique_ts)
    expected_set = {
        datetime(year, month, 1, 0, tzinfo=UTC) + timedelta(hours=h)
        for h in range(expected_h)
    }
    missing_h = len(expected_set - set(unique_ts))

    native_points = len(lats) * len(lons)
    grid_time_rows = len(timestamps) * native_points
    scalar_values_total = sum(v["total_values"] for v in var_meta.values())
    scalar_values_valid = sum(v["valid_values"] for v in var_meta.values())

    # Sea vs valid land cell count from t2m (first time step)
    valid_land_cells = 0
    missing_sea_cells = 0
    if "t2m" in arrays and arrays["t2m"].shape[0] > 0:
        first_slice = arrays["t2m"][0]
        valid_land_cells = int(np.sum(np.isfinite(first_slice)))
        missing_sea_cells = int(first_slice.size - valid_land_cells)

    # Separate verification of tp and ssrd de-accumulation & unit conversions
    accum_checks: dict[str, Any] = {}
    if "tp" in arrays and timestamps:
        tp_hourly_mm, tp_audit = deaccumulate_era5_land_series(
            arrays["tp"], timestamps, unit_scale=1000.0
        )
        tp_valid = tp_hourly_mm[np.isfinite(tp_hourly_mm)]
        accum_checks["tp_mm_hourly"] = {
            **tp_audit,
            "hourly_min_mm": round(float(np.min(tp_valid)), 4) if tp_valid.size else None,
            "hourly_max_mm": round(float(np.max(tp_valid)), 4) if tp_valid.size else None,
            "hourly_mean_mm": round(float(np.mean(tp_valid)), 5) if tp_valid.size else None,
        }
    if "ssrd" in arrays and timestamps:
        ssrd_hourly_mj, ssrd_audit = deaccumulate_era5_land_series(
            arrays["ssrd"], timestamps, unit_scale=1e-6
        )
        ssrd_valid = ssrd_hourly_mj[np.isfinite(ssrd_hourly_mj)]
        accum_checks["ssrd_mj_m2_hourly"] = {
            **ssrd_audit,
            "hourly_min_mj_m2": round(float(np.min(ssrd_valid)), 4) if ssrd_valid.size else None,
            "hourly_max_mj_m2": round(float(np.max(ssrd_valid)), 4) if ssrd_valid.size else None,
            "hourly_mean_wm2": round(float(np.mean(ssrd_valid)) * 1e6 / 3600.0, 2) if ssrd_valid.size else None,
        }

    unit_checks: dict[str, Any] = {}
    if "t2m" in arrays:
        t2m_v = arrays["t2m"][np.isfinite(arrays["t2m"])]
        if t2m_v.size:
            unit_checks["t2m_c"] = {
                "min": kelvin_to_celsius(float(np.min(t2m_v))),
                "max": kelvin_to_celsius(float(np.max(t2m_v))),
                "mean": kelvin_to_celsius(float(np.mean(t2m_v))),
            }
    if "d2m" in arrays:
        d2m_v = arrays["d2m"][np.isfinite(arrays["d2m"])]
        if d2m_v.size:
            unit_checks["d2m_c"] = {
                "min": kelvin_to_celsius(float(np.min(d2m_v))),
                "max": kelvin_to_celsius(float(np.max(d2m_v))),
                "mean": kelvin_to_celsius(float(np.mean(d2m_v))),
            }
    if "u10" in arrays and "v10" in arrays:
        ws = np.hypot(arrays["u10"], arrays["v10"])
        ws_v = ws[np.isfinite(ws)]
        if ws_v.size:
            unit_checks["wind_speed_10m_ms"] = {
                "min": round(float(np.min(ws_v)), 4),
                "max": round(float(np.max(ws_v)), 4),
                "mean": round(float(np.mean(ws_v)), 4),
            }

    lat_step = round(abs(lats[1] - lats[0]), 4) if len(lats) >= 2 else None
    lon_step = round(abs(lons[1] - lons[0]), 4) if len(lons) >= 2 else None
    is_leap = calendar.isleap(year)

    return {
        "year": year,
        "month": month,
        "month_key": f"{year:04d}-{month:02d}",
        "is_leap_year": is_leap,
        "product": "reanalysis-era5-land",
        "data_origin": "REANALYSIS",
        "as_of_eligible": False,
        "detected_format": detected_format,
        "file_size_bytes": fsize,
        "sha256": sha,
        "native_grid": {
            "lat_count": len(lats),
            "lon_count": len(lons),
            "native_grid_points": native_points,
            "lat_bounds": [min(lats), max(lats)] if lats else [],
            "lon_bounds": [min(lons), max(lons)] if lons else [],
            "step_deg": {"lat": lat_step, "lon": lon_step},
            "valid_land_cells": valid_land_cells,
            "missing_sea_cells": missing_sea_cells,
        },
        "temporal": {
            "start_utc": timestamps[0].isoformat() if timestamps else None,
            "end_utc": timestamps[-1].isoformat() if timestamps else None,
            "expected_hours": expected_h,
            "actual_hours": len(timestamps),
            "missing_hours": missing_h,
            "duplicate_timestamps": duplicate_ts,
            "complete": missing_h == 0 and duplicate_ts == 0 and len(timestamps) == expected_h,
        },
        "variable_count": len(var_meta),
        "grid_time_row_count": grid_time_rows,
        "valid_land_grid_time_rows": len(timestamps) * valid_land_cells,
        "scalar_value_count_total": scalar_values_total,
        "scalar_value_count_valid_land": scalar_values_valid,
        "accumulation_verification": accum_checks,
        "unit_conversion_checks": unit_checks,
        "variables": var_meta,
        "license_ref": CDS_LICENSE_URL,
        "attribution": CDS_ERA5_LAND_ATTRIBUTION,
    }


def get_available_ram_gib() -> float:
    """Return current available system physical RAM in GiB (Windows GlobalMemoryStatusEx)."""
    if sys.platform == "win32":
        class _MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        mem = _MEMORYSTATUSEX()
        mem.dwLength = ctypes.sizeof(mem)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)):
            return round(float(mem.ullAvailPhys) / (1024**3), 3)
        return 0.0
    try:  # pragma: no cover
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemAvailable:"):
                    return round(int(line.split()[1]) / (1024**2), 3)
    except OSError:
        pass
    return 0.0


def plan_era5_land_monthly_chunks(
    start_year: int = 2018, end_year: int = 2025
) -> list[tuple[int, int]]:
    """Return ordered list of (year, month) tuples across [start_year..end_year]."""
    return [(y, m) for y in range(start_year, end_year + 1) for m in range(1, 13)]


def prioritized_era5_land_monthly_chunks(
    start_year: int = 2018,
    end_year: int = 2025,
    primary_start_year: int = 2021,
    partial_first: tuple[int, int] | None = (2018, 9),
) -> list[tuple[int, int]]:
    """Return recovery-prioritized (year, month) list: partial month -> primary 2021-2025 -> remaining 2018-2020."""
    all_chunks = plan_era5_land_monthly_chunks(start_year, end_year)
    ordered: list[tuple[int, int]] = []
    seen: set[tuple[int, int]] = set()
    if partial_first is not None and partial_first in all_chunks:
        ordered.append(partial_first)
        seen.add(partial_first)
    for ym in all_chunks:
        if ym not in seen and ym[0] >= primary_start_year:
            ordered.append(ym)
            seen.add(ym)
    for ym in all_chunks:
        if ym not in seen:
            ordered.append(ym)
            seen.add(ym)
    return ordered


def run_cds_era5_land_monthly_acquisition(
    *,
    raw_dir: Path,
    processed_dir: Path,
    manifest_dir: Path,
    months: list[tuple[int, int]] | None = None,
    area_nwse: list[float] | None = None,
    max_months: int | None = None,
    max_total_bytes: int = 1024**3,  # 1 GiB initial safety cap
    max_wall_seconds: float | None = 600.0,
    max_workers: int = 1,
    min_free_ram_gib: float = 0.75,
    stop_callback: Callable[[], bool] | None = None,
) -> dict[str, Any]:
    """Controlled production monthly CDS ERA5-Land acquisition with bounded parallelism & validation.

    - Uses %USERPROFILE%/.cdsapirc without ever logging credentials.
    - Never re-downloads verified pilot or already-completed months/groups.
    - Supports bounded group-level parallelism (1..4 workers) with a single Lock for atomic checkpointing.
    - Never mixes ERA5-Land with Open-Meteo ERA5; marks REANALYSIS and as_of_eligible=False.
    """
    ok, rc_url = cdsapirc_configured()
    if not ok:
        raise RuntimeError("Copernicus CDS .cdsapirc is missing or incomplete")

    bounded_workers = max(1, min(4, int(max_workers)))
    monthly_raw = raw_dir / "era5_land_monthly"
    monthly_raw.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)

    target_area = list(area_nwse or MUGLA_CDS_PRODUCTION_AREA)
    planned_months = (
        months if months is not None else prioritized_era5_land_monthly_chunks(2018, 2025)
    )
    checkpoint_path = monthly_raw / "cds_era5_land_monthly_checkpoint.json"
    state: dict[str, Any] = (
        json.loads(checkpoint_path.read_text(encoding="utf-8"))
        if checkpoint_path.is_file()
        else {"months": {}, "updated_at": None}
    )
    cp_lock = threading.Lock()

    def _save_cp() -> None:
        with cp_lock:
            state["updated_at"] = datetime.now(UTC).isoformat()
            write_atomic_json(checkpoint_path, state)

    def _download_single_group(
        year: int, month: int, days_in_m: int, gname: str, gvars: list[str], gfile: Path
    ) -> tuple[str, int, float]:
        t0_g = time.perf_counter()
        tmp_nc = gfile.with_suffix(".nc.tmp")
        req: dict[str, Any] = {
            "variable": gvars,
            "year": [f"{year:04d}"],
            "month": [f"{month:02d}"],
            "day": [f"{d:02d}" for d in range(1, days_in_m + 1)],
            "time": [f"{h:02d}:00" for h in range(24)],
            "data_format": "netcdf",
            "download_format": "unarchived",
            "area": target_area,
        }
        last_exc: Exception | None = None
        for attempt in range(4):
            try:
                worker_client = cdsapi.Client(quiet=True, verify=True, timeout=180)
                worker_client.retrieve("reanalysis-era5-land", req, str(tmp_nc))
                if not tmp_nc.is_file() or tmp_nc.stat().st_size < 16:
                    raise ValueError(f"CDS group download empty/invalid: {tmp_nc.name}")
                tmp_nc.replace(gfile)
                return gname, int(gfile.stat().st_size), round(time.perf_counter() - t0_g, 2)
            except Exception as exc:
                last_exc = exc
                if attempt >= 3 or (stop_callback is not None and stop_callback()):
                    raise
                time.sleep(20.0 * (2**attempt))
        assert last_exc is not None
        raise last_exc

    run_t0 = time.perf_counter()
    bytes_downloaded_this_run = 0
    months_completed_this_run = 0
    peak_rss_bytes = get_process_rss_bytes()
    peak_traced_bytes = 0
    stop_reason: str | None = None

    def _finalize_month(year: int, month: int, req_sec: float) -> None:
        nonlocal months_completed_this_run, peak_rss_bytes, peak_traced_bytes
        m_key = f"{year:04d}-{month:02d}"
        days_in_m = calendar.monthrange(year, month)[1]
        extract_dir = monthly_raw / f"era5_land_mugla_{year:04d}_{month:02d}_extracted"
        group_files = [
            monthly_raw / f"era5_land_mugla_{year:04d}_{month:02d}_{gname}.nc"
            for gname, _ in ERA5_LAND_VAR_GROUPS
        ]
        t_val0 = time.perf_counter()
        validation = validate_era5_land_monthly_netcdf(
            group_files, extract_dir, year=year, month=month
        )
        val_sec = round(time.perf_counter() - t_val0, 2)
        peak_rss_bytes = max(peak_rss_bytes, get_process_rss_bytes())

        fsize = int(validation["file_size_bytes"])
        sha = str(validation["sha256"])

        rev_id = deterministic_revision_id(
            "cds_era5_land_monthly", "reanalysis-era5-land", m_key, sha
        )
        prov_id = deterministic_provenance_id(rev_id, "cds-era5-land-monthly-validation.v1")
        manifest = AcquisitionManifest(
            dataset_id=f"cds_era5_land_{year:04d}_{month:02d}",
            provider="copernicus_cds",
            product="reanalysis-era5-land",
            product_version="CDS v2 NetCDF (0.1 deg, monthly, 5 var-groups)",
            data_origin="REANALYSIS",
            source_url_redacted=f"{CDS_API_URL}/datasets/reanalysis-era5-land",
            query_params_redacted={
                "year": year,
                "month": month,
                "area_nwse": target_area,
                "variables": ERA5_LAND_PILOT_VARS,
                "var_group_count": len(ERA5_LAND_VAR_GROUPS),
            },
            requested_temporal_coverage={
                "start": f"{year:04d}-{month:02d}-01T00:00:00Z",
                "end": f"{year:04d}-{month:02d}-{days_in_m:02d}T23:00:00Z",
            },
            returned_temporal_coverage={
                "start": validation["temporal"]["start_utc"],
                "end": validation["temporal"]["end_utc"],
            },
            retrieved_at=datetime.now(UTC),
            publication_evidence="UNKNOWN",
            as_of_eligible=False,
            coverage_status="SUFFICIENT" if validation["temporal"]["complete"] else "INSUFFICIENT",
            record_count=int(validation["scalar_value_count_total"]),
            accepted_count=int(validation["scalar_value_count_valid_land"]),
            rejected_count=0,
            duplicate_count=int(validation["temporal"]["duplicate_timestamps"]),
            missing_count=int(validation["temporal"]["missing_hours"]),
            file_size_bytes=fsize,
            sha256=sha,
            license_ref=CDS_LICENSE_URL,
            attribution=CDS_ERA5_LAND_ATTRIBUTION,
            source_revision_id=rev_id,
            provenance_record_id=prov_id,
            acquisition_status="COMPLETED" if validation["temporal"]["complete"] else "PARTIAL",
            local_artifact_ref=str(monthly_raw / f"era5_land_mugla_{year:04d}_{month:02d}_*.nc").replace("\\", "/"),
            notes=(
                "Monthly Copernicus CDS ERA5-Land 0.1 deg reanalysis (split into 5 <=2-var groups to obey CDS cost limit).",
                "Kept strictly separate from Open-Meteo ERA5 0.25 deg archive.",
                "Historical reanalysis is strictly as_of_eligible=False.",
            ),
        )
        manifest.save(manifest_dir / f"cds_era5_land_{year:04d}_{month:02d}_manifest.json")

        state["months"][m_key] = {
            "status": "COMPLETED" if validation["temporal"]["complete"] else "INCOMPLETE",
            "files": [str(gf).replace("\\", "/") for gf in group_files],
            "file_size_bytes": fsize,
            "sha256": sha,
            "queue_and_download_seconds": req_sec,
            "validation_seconds": val_sec,
            "source_revision_id": str(rev_id),
            "provenance_record_id": str(prov_id),
            "validation": validation,
        }
        _save_cp()
        months_completed_this_run += 1

    # Continuous cross-month sliding-window pipeline when bounded_workers > 1 (eliminates per-month idle barriers!)
    pending_months: list[tuple[int, int]] = []
    for year, month in planned_months:
        m_key = f"{year:04d}-{month:02d}"
        group_files = [
            monthly_raw / f"era5_land_mugla_{year:04d}_{month:02d}_{gname}.nc"
            for gname, _ in ERA5_LAND_VAR_GROUPS
        ]
        existing = state["months"].get(m_key, {})
        if existing.get("status") == "COMPLETED" and all(gf.is_file() for gf in group_files):
            continue
        pending_months.append((year, month))

    if max_months is not None:
        pending_months = pending_months[: max(0, int(max_months))]

    if bounded_workers > 1 and pending_months:
        task_queue: list[tuple[int, int, int, str, list[str], Path]] = []
        month_t0: dict[str, float] = {}
        for year, month in pending_months:
            m_key = f"{year:04d}-{month:02d}"
            days_in_m = calendar.monthrange(year, month)[1]
            group_files = [
                monthly_raw / f"era5_land_mugla_{year:04d}_{month:02d}_{gname}.nc"
                for gname, _ in ERA5_LAND_VAR_GROUPS
            ]
            if all(gf.is_file() and gf.stat().st_size >= 16 for gf in group_files):
                _finalize_month(year, month, 0.0)
                continue
            for (gname, gvars), gfile in zip(ERA5_LAND_VAR_GROUPS, group_files, strict=True):
                if not (gfile.is_file() and gfile.stat().st_size >= 16):
                    task_queue.append((year, month, days_in_m, gname, gvars, gfile))

        q_idx = 0
        in_flight: dict[Future[tuple[str, int, float]], tuple[int, int, str]] = {}

        def _can_submit_more() -> bool:
            nonlocal stop_reason
            if q_idx >= len(task_queue):
                return False
            if stop_callback is not None and stop_callback():
                stop_reason = "Graceful stop requested"
                return False
            avail_ram = get_available_ram_gib()
            if avail_ram > 0.0 and avail_ram < min_free_ram_gib:
                stop_reason = (
                    f"Low free RAM guard triggered ({avail_ram:.2f} GiB < {min_free_ram_gib:.2f} GiB)"
                )
                return False
            if max_wall_seconds is not None and (time.perf_counter() - run_t0) >= max_wall_seconds:
                stop_reason = f"Reached max_wall_seconds={max_wall_seconds}s safety limit; remaining months checkpointed"
                return False
            if bytes_downloaded_this_run >= max_total_bytes:
                stop_reason = f"Reached max_total_bytes={max_total_bytes} budget limit"
                return False
            return True

        with ThreadPoolExecutor(max_workers=bounded_workers) as pool:
            while len(in_flight) < bounded_workers and _can_submit_more():
                yr, mo, dim, gn, gv, gf = task_queue[q_idx]
                q_idx += 1
                mk = f"{yr:04d}-{mo:02d}"
                if mk not in month_t0:
                    month_t0[mk] = time.perf_counter()
                fut = pool.submit(_download_single_group, yr, mo, dim, gn, gv, gf)
                in_flight[fut] = (yr, mo, gn)

            while in_flight:
                done_set, _ = wait(in_flight.keys(), return_when=FIRST_COMPLETED)
                for fut in done_set:
                    yr, mo, gn = in_flight.pop(fut)
                    mk = f"{yr:04d}-{mo:02d}"
                    try:
                        _, gbytes, _ = fut.result()
                        bytes_downloaded_this_run += gbytes
                        gfiles = [
                            monthly_raw / f"era5_land_mugla_{yr:04d}_{mo:02d}_{g}.nc"
                            for g, _ in ERA5_LAND_VAR_GROUPS
                        ]
                        done_cnt = sum(1 for f in gfiles if f.is_file() and f.stat().st_size >= 16)
                        if done_cnt == len(ERA5_LAND_VAR_GROUPS):
                            _finalize_month(yr, mo, round(time.perf_counter() - month_t0.get(mk, run_t0), 2))
                        else:
                            state["months"][mk] = {
                                **state["months"].get(mk, {}),
                                "status": "QUEUED",
                                "area_nwse": target_area,
                                "workers_used": bounded_workers,
                                "var_groups_total": len(ERA5_LAND_VAR_GROUPS),
                                "var_groups_completed": done_cnt,
                            }
                            _save_cp()
                    except Exception as exc:
                        state["months"][mk] = {
                            **state["months"].get(mk, {}),
                            "status": "FAILED",
                            "error": f"{type(exc).__name__}: {str(exc)[:180]}",
                            "failed_at_utc": datetime.now(UTC).isoformat(),
                        }
                        _save_cp()
                        stop_reason = f"Stopped on error at {mk}/{gn}: {type(exc).__name__}"

                if stop_reason is None:
                    while len(in_flight) < bounded_workers and _can_submit_more():
                        yr, mo, dim, gn, gv, gf = task_queue[q_idx]
                        q_idx += 1
                        mk = f"{yr:04d}-{mo:02d}"
                        if mk not in month_t0:
                            month_t0[mk] = time.perf_counter()
                        fut = pool.submit(_download_single_group, yr, mo, dim, gn, gv, gf)
                        in_flight[fut] = (yr, mo, gn)
    else:
        for year, month in pending_months:
            m_key = f"{year:04d}-{month:02d}"
            group_files = [
                monthly_raw / f"era5_land_mugla_{year:04d}_{month:02d}_{gname}.nc"
                for gname, _ in ERA5_LAND_VAR_GROUPS
            ]
            existing = state["months"].get(m_key, {})

            if stop_callback is not None and stop_callback():
                stop_reason = "Graceful stop requested before month start"
                break
            avail_ram = get_available_ram_gib()
            if avail_ram > 0.0 and avail_ram < min_free_ram_gib:
                stop_reason = (
                    f"Low free RAM guard triggered ({avail_ram:.2f} GiB < {min_free_ram_gib:.2f} GiB)"
                )
                break
            if max_wall_seconds is not None and (time.perf_counter() - run_t0) >= max_wall_seconds:
                stop_reason = f"Reached max_wall_seconds={max_wall_seconds}s safety limit; remaining months checkpointed"
                break
            if bytes_downloaded_this_run >= max_total_bytes:
                stop_reason = f"Reached max_total_bytes={max_total_bytes} budget limit"
                break

            days_in_m = calendar.monthrange(year, month)[1]
            missing_groups = [
                (gname, gvars, gfile)
                for (gname, gvars), gfile in zip(ERA5_LAND_VAR_GROUPS, group_files, strict=True)
                if not (gfile.is_file() and gfile.stat().st_size >= 16)
            ]
            state["months"][m_key] = {
                **existing,
                "status": "QUEUED",
                "requested_at_utc": datetime.now(UTC).isoformat(),
                "area_nwse": target_area,
                "workers_used": 1,
                "var_groups_total": len(ERA5_LAND_VAR_GROUPS),
                "var_groups_completed": len(ERA5_LAND_VAR_GROUPS) - len(missing_groups),
            }
            _save_cp()

            t_req0 = time.perf_counter()
            tracemalloc.start()
            try:
                for gname, gvars, gfile in missing_groups:
                    if stop_callback is not None and stop_callback():
                        stop_reason = f"Graceful stop requested mid-month at {m_key}/{gname}"
                        break
                    if max_wall_seconds is not None and (time.perf_counter() - run_t0) >= max_wall_seconds:
                        stop_reason = f"Reached max_wall_seconds={max_wall_seconds}s mid-month at {m_key}/{gname}; partial groups checkpointed"
                        break
                    _, gbytes, _ = _download_single_group(year, month, days_in_m, gname, gvars, gfile)
                    bytes_downloaded_this_run += gbytes
                    state["months"][m_key]["var_groups_completed"] = sum(
                        1 for gf in group_files if gf.is_file() and gf.stat().st_size >= 16
                    )
                    _save_cp()

                if not all(gf.is_file() and gf.stat().st_size >= 16 for gf in group_files):
                    if tracemalloc.is_tracing():
                        tracemalloc.stop()
                    state["months"][m_key]["status"] = "PARTIAL_GROUPS"
                    _save_cp()
                    break

                req_sec = round(time.perf_counter() - t_req0, 2)
                _finalize_month(year, month, req_sec)
                _, peak_traced = tracemalloc.get_traced_memory()
                tracemalloc.stop()
                peak_traced_bytes = max(peak_traced_bytes, peak_traced)
            except Exception as exc:
                if tracemalloc.is_tracing():
                    tracemalloc.stop()
                state["months"][m_key] = {
                    **state["months"].get(m_key, {}),
                    "status": "FAILED",
                    "error": f"{type(exc).__name__}: {str(exc)[:180]}",
                    "failed_at_utc": datetime.now(UTC).isoformat(),
                }
                _save_cp()
                stop_reason = f"Stopped on error at {m_key}: {type(exc).__name__}"
                break

    # Build aggregate summary across all planned 96 months
    completed_keys = sorted(
        k for k, v in state["months"].items() if v.get("status") == "COMPLETED"
    )
    failed_keys = sorted(
        k for k, v in state["months"].items() if v.get("status") == "FAILED"
    )
    queued_keys = sorted(
        k for k, v in state["months"].items() if v.get("status") == "QUEUED"
    )
    pending_keys = [
        f"{y:04d}-{m:02d}"
        for y, m in planned_months
        if f"{y:04d}-{m:02d}" not in set(completed_keys)
    ]

    total_bytes_all = sum(
        int(state["months"][k].get("file_size_bytes", 0)) for k in completed_keys
    )
    total_grid_time_rows = sum(
        int(state["months"][k].get("validation", {}).get("grid_time_row_count", 0))
        for k in completed_keys
    )
    total_valid_land_rows = sum(
        int(state["months"][k].get("validation", {}).get("valid_land_grid_time_rows", 0))
        for k in completed_keys
    )
    total_scalars = sum(
        int(state["months"][k].get("validation", {}).get("scalar_value_count_total", 0))
        for k in completed_keys
    )
    total_valid_land_scalars = sum(
        int(state["months"][k].get("validation", {}).get("scalar_value_count_valid_land", 0))
        for k in completed_keys
    )
    mean_month_bytes = total_bytes_all / len(completed_keys) if completed_keys else 0.0
    mean_req_sec = (
        sum(float(state["months"][k].get("queue_and_download_seconds", 0.0)) for k in completed_keys)
        / len(completed_keys)
        if completed_keys
        else 0.0
    )

    summary = {
        "updated_at_utc": datetime.now(UTC).isoformat(),
        "cds_url": rc_url,
        "dataset": "reanalysis-era5-land",
        "data_origin": "REANALYSIS",
        "as_of_eligible": False,
        "area_nwse": target_area,
        "variables": ERA5_LAND_PILOT_VARS,
        "planned_month_count": len(planned_months),
        "completed_month_count": len(completed_keys),
        "pending_month_count": len(pending_keys),
        "failed_month_count": len(failed_keys),
        "queued_month_count": len(queued_keys),
        "completed_months": completed_keys,
        "pending_months": pending_keys,
        "failed_months": failed_keys,
        "completed_this_run": months_completed_this_run,
        "bytes_downloaded_this_run": bytes_downloaded_this_run,
        "total_completed_bytes": total_bytes_all,
        "total_completed_mib": round(total_bytes_all / (1024**2), 2),
        "mean_month_mib": round(mean_month_bytes / (1024**2), 3),
        "projected_96_month_gib": round((mean_month_bytes * 96) / (1024**3), 3),
        "mean_queue_and_download_seconds": round(mean_req_sec, 2),
        "projected_remaining_hours": round((len(pending_keys) * mean_req_sec) / 3600.0, 2),
        "total_grid_time_rows": total_grid_time_rows,
        "total_valid_land_grid_time_rows": total_valid_land_rows,
        "total_scalar_values": total_scalars,
        "total_valid_land_scalar_values": total_valid_land_scalars,
        "peak_process_rss_mib": round(peak_rss_bytes / (1024**2), 2),
        "peak_traced_python_ram_mib": round(peak_traced_bytes / (1024**2), 2),
        "stop_reason": stop_reason,
        "checkpoint_path": str(checkpoint_path).replace("\\", "/"),
    }
    write_atomic_json(processed_dir / "cds_era5_land_monthly_summary.json", summary)
    return summary
