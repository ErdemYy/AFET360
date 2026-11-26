"""Authenticated Copernicus CDS API client for ERA5 & ERA5-Land pilots and cross-comparison."""

from __future__ import annotations

from datetime import UTC, datetime
import gzip
import json
import math
import os
from pathlib import Path
from typing import Any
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
