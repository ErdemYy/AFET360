"""Build compact, versioned, SHA-256-verified Muğla Feature Bundle for Kaggle (WF-DATASET-R2).

Reads ONLY from local verified read-only archives (zero new external downloads, zero
modification to source worktrees, zero personal path leakage in manifest).
"""

from __future__ import annotations

import argparse
from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
import zipfile
from typing import Any

import numpy as np
import rasterio
from rasterio.mask import mask as rio_mask

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "apps" / "api") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.wildfire.grid import MUGLA_REFERENCE_SHA256, load_mugla_context  # noqa: E402
from afet360_api.wildfire_archive.feature_store import FEATURE_BUNDLE_SCHEMA_VERSION  # noqa: E402


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def _file_sha256(path: Path) -> str:
    h = sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _compute_terrain_229(
    ctx: Any,
    terrain_dir: Path,
) -> tuple[dict[str, dict[str, float | None]], dict[str, str]]:
    elev_p = terrain_dir / "elevation.cog.tif"
    slope_p = terrain_dir / "slope.cog.tif"
    aspect_p = terrain_dir / "aspect.cog.tif"
    hashes = {
        "elevation.cog.tif": _file_sha256(elev_p),
        "slope.cog.tif": _file_sha256(slope_p),
        "aspect.cog.tif": _file_sha256(aspect_p),
    }

    cells_out: dict[str, dict[str, float | None]] = {}
    with rasterio.open(elev_p) as ds_e, rasterio.open(slope_p) as ds_s, rasterio.open(aspect_p) as ds_a:
        for cell in sorted(ctx.primary_cells.values(), key=lambda c: c.cell_key):
            geom = [cell.clipped_geom_32635.__geo_interface__]
            e_arr, _ = rio_mask(ds_e, geom, crop=True, filled=False)
            s_arr, _ = rio_mask(ds_s, geom, crop=True, filled=False)
            a_arr, _ = rio_mask(ds_a, geom, crop=True, filled=False)

            e_vals = e_arr.compressed().astype(np.float64)
            e_vals = e_vals[np.isfinite(e_vals)]
            s_vals = s_arr.compressed().astype(np.float64)
            s_vals = s_vals[np.isfinite(s_vals)]
            a_vals = a_arr.compressed().astype(np.float64)
            a_vals = a_vals[np.isfinite(a_vals) & (a_vals >= 0.0)]

            aspect_sin: float | None = None
            aspect_cos: float | None = None
            if len(a_vals) > 0:
                rad = np.deg2rad(a_vals)
                aspect_sin = round(float(np.mean(np.sin(rad))), 6)
                aspect_cos = round(float(np.mean(np.cos(rad))), 6)

            cells_out[cell.cell_key] = {
                "terrain_elevation_m": round(float(np.mean(e_vals)), 3) if len(e_vals) else None,
                "terrain_elevation_std_m": round(float(np.std(e_vals)), 3) if len(e_vals) else None,
                "terrain_slope_deg": round(float(np.mean(s_vals)), 4) if len(s_vals) else None,
                "terrain_slope_std_deg": round(float(np.std(s_vals)), 4) if len(s_vals) else None,
                "terrain_aspect_sin": aspect_sin,
                "terrain_aspect_cos": aspect_cos,
            }
    return cells_out, hashes


def _load_worldcover_229(wc_path: Path) -> tuple[dict[str, dict[str, float | None]], str]:
    raw = json.loads(wc_path.read_text(encoding="utf-8"))
    out: dict[str, dict[str, float | None]] = {}
    for rec in raw.get("primary_grid_summaries", []):
        ck = str(rec["cell_key"])
        fracs = rec.get("all_class_fractions", {})
        out[ck] = {
            "veg_worldcover_forest_frac": round(float(fracs.get("forest", 0.0)), 6),
            "veg_worldcover_shrub_frac": round(float(fracs.get("shrubland", 0.0)), 6),
            "veg_worldcover_grass_frac": round(float(fracs.get("grassland", 0.0)), 6),
            "veg_worldcover_crop_frac": round(float(fracs.get("cropland", 0.0)), 6),
            "veg_worldcover_built_frac": round(float(fracs.get("built_up", 0.0)), 6),
            "veg_worldcover_bare_frac": round(float(fracs.get("bare_ground", 0.0)), 6),
            "veg_worldcover_water_frac": round(float(fracs.get("water", 0.0)), 6),
        }
    return out, _file_sha256(wc_path)


def _load_vnp13a1_series(veg_dir: Path) -> tuple[list[dict[str, Any]], int]:
    composites: list[dict[str, Any]] = []
    files = sorted(veg_dir.glob("*_mugla_summary.json.gz"))
    for fp in files:
        with gzip.open(fp, "rt", encoding="utf-8") as gz:
            obj = json.load(gz)
        cells_map: dict[str, dict[str, float | None]] = {}
        for cs in obj.get("primary_cell_summaries", []) or []:
            ck = str(cs.get("cell_key", "")).strip()
            if not ck:
                continue
            ndvi = cs.get("ndvi_mean")
            evi = cs.get("evi_mean")
            if ndvi is None and evi is None:
                continue
            cells_map[ck] = {
                "ndvi_mean": round(float(ndvi), 5) if ndvi is not None else None,
                "evi_mean": round(float(evi), 5) if evi is not None else None,
            }
        composites.append(
            {
                "granule_title": str(obj.get("granule_title", fp.stem)),
                "composite_start_utc": obj.get("composite_start_utc"),
                "composite_end_utc": obj.get("composite_end_utc"),
                "cells": cells_map,
            }
        )
    return composites, len(files)


def _aggregate_era5_daily_cutoff(
    met_dir: Path,
) -> tuple[dict[str, tuple[float, float]], dict[str, dict[str, dict[str, float | None]]], dict[str, str]]:
    """Aggregate Open-Meteo ERA5 2020-2025 hourly into strictly-past daily 00:00 UTC cutoff rows."""
    point_coords: dict[str, tuple[float, float]] = {}
    # Store per-point daily aggregates keyed by calendar day YYYY-MM-DD (covering 00:00..23:00 UTC of that day)
    # Then cutoff on day D (D 00:00 UTC) uses day D-1 (prior 24h) and D-3..D-1 (72h), D-7..D-1 (7d), D-30..D-1 (30d)!
    daily_accum: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    source_hashes: dict[str, str] = {}

    for yr in (2020, 2021, 2022, 2023, 2024, 2025):
        fp = met_dir / f"era5_mugla_hourly_{yr}.jsonl.gz"
        if not fp.is_file():
            continue
        source_hashes[fp.name] = _file_sha256(fp)
        with gzip.open(fp, "rt", encoding="utf-8") as gz:
            for line in gz:
                row = json.loads(line)
                pid = str(row["point_id"])
                if pid not in point_coords:
                    point_coords[pid] = (float(row["returned_lat"]), float(row["returned_lon"]))
                ts_str = str(row["valid_time_utc"])
                day_str = ts_str[:10]
                hour = int(ts_str[11:13])

                acc = daily_accum[pid].get(day_str)
                if acc is None:
                    acc = {
                        "n": 0,
                        "t_sum": 0.0,
                        "t_max": -999.0,
                        "rh_sum": 0.0,
                        "rh_min": 999.0,
                        "ws_sum": 0.0,
                        "wd_sin_sum": 0.0,
                        "wd_cos_sum": 0.0,
                        "prcp_sum": 0.0,
                        "noon_t": None,
                        "noon_rh": None,
                        "noon_ws_kmh": None,
                    }
                    daily_accum[pid][day_str] = acc

                t2m = row.get("temperature_2m")
                rh2m = row.get("relative_humidity_2m")
                ws_ms = row.get("wind_speed_10m_ms")
                ws_kmh = row.get("wind_speed_10m")
                wd_deg = row.get("wind_direction_10m")
                prcp = row.get("precipitation")

                if t2m is not None and rh2m is not None and ws_ms is not None:
                    acc["n"] += 1
                    ft = float(t2m)
                    frh = float(rh2m)
                    fws = float(ws_ms)
                    acc["t_sum"] += ft
                    if ft > acc["t_max"]:
                        acc["t_max"] = ft
                    acc["rh_sum"] += frh
                    if frh < acc["rh_min"]:
                        acc["rh_min"] = frh
                    acc["ws_sum"] += fws
                    if wd_deg is not None:
                        rad = math.radians(float(wd_deg))
                        acc["wd_sin_sum"] += math.sin(rad)
                        acc["wd_cos_sum"] += math.cos(rad)
                if prcp is not None:
                    acc["prcp_sum"] += float(prcp)
                # 09:00 UTC == 12:00 TRT (Turkey noon for Canadian FWI inputs)
                if hour == 9:
                    if t2m is not None:
                        acc["noon_t"] = float(t2m)
                    if rh2m is not None:
                        acc["noon_rh"] = float(rh2m)
                    if ws_kmh is not None:
                        acc["noon_ws_kmh"] = float(ws_kmh)

    # Convert daily calendar summaries into strictly-past cutoff_date (D 00:00 UTC uses <= D-1)
    met_by_point_cutoff: dict[str, dict[str, dict[str, float | None]]] = {}
    for pid, day_map in sorted(daily_accum.items()):
        sorted_days = sorted(day_map.keys())
        prcp_window: deque[tuple[str, float]] = deque(maxlen=30)
        cutoff_map: dict[str, dict[str, float | None]] = {}

        for day_str in sorted_days:
            acc = day_map[day_str]
            prcp_window.append((day_str, float(acc["prcp_sum"])))
            # Cutoff is next day 00:00 UTC (strictly after all 24 hours of day_str)
            day_dt = datetime.fromisoformat(f"{day_str}T00:00:00+00:00")
            cutoff_str = (day_dt + timedelta(days=1)).strftime("%Y-%m-%d")
            if cutoff_str < "2021-01-01" or cutoff_str > "2025-12-31":
                continue

            n = acc["n"]
            p24 = round(float(acc["prcp_sum"]), 4)
            p72 = round(sum(v for _, v in list(prcp_window)[-3:]), 4) if len(prcp_window) >= 3 else None
            p7d = round(sum(v for _, v in list(prcp_window)[-7:]), 4) if len(prcp_window) >= 7 else None
            p30d = round(sum(v for _, v in prcp_window), 4) if len(prcp_window) >= 30 else None

            cutoff_map[cutoff_str] = {
                "met_temp_2m_c": round(acc["t_sum"] / n, 3) if n else None,
                "met_temp_2m_max_c": round(acc["t_max"], 3) if n else None,
                "met_rh_2m_pct": round(acc["rh_sum"] / n, 2) if n else None,
                "met_rh_2m_min_pct": round(acc["rh_min"], 2) if n else None,
                "met_wind_10m_ms": round(acc["ws_sum"] / n, 3) if n else None,
                "met_wind_dir_sin": round(acc["wd_sin_sum"] / n, 4) if n else None,
                "met_wind_dir_cos": round(acc["wd_cos_sum"] / n, 4) if n else None,
                "met_precip_24h_mm": p24,
                "met_precip_72h_mm": p72,
                "met_precip_7d_mm": p7d,
                "met_precip_30d_mm": p30d,
                "met_fwi_noon_temp_c": round(acc["noon_t"], 3) if acc["noon_t"] is not None else None,
                "met_fwi_noon_rh_pct": round(acc["noon_rh"], 2) if acc["noon_rh"] is not None else None,
                "met_fwi_noon_wind_kmh": round(acc["noon_ws_kmh"], 3) if acc["noon_ws_kmh"] is not None else None,
                "met_fwi_precip_24h_mm": p24,
            }
        met_by_point_cutoff[pid] = cutoff_map
    return point_coords, met_by_point_cutoff, source_hashes


def _extract_drought_mugla_subset(
    needed_drought_ids: set[str],
    spi_path: Path,
    spei_path: Path,
    ssmi_path: Path,
    sri_path: Path,
) -> tuple[dict[str, dict[str, dict[str, float | None]]], dict[str, str]]:
    hashes = {
        spi_path.name: _file_sha256(spi_path),
        spei_path.name: _file_sha256(spei_path),
        ssmi_path.name: _file_sha256(ssmi_path),
        sri_path.name: _file_sha256(sri_path),
    }

    def _safe_float(val: Any) -> float | None:
        fv = float(val)
        return round(fv, 4) if math.isfinite(fv) else None

    out: dict[str, dict[str, dict[str, float | None]]] = {
        cid: {} for cid in sorted(needed_drought_ids)
    }

    # Helper to merge one NPZ archive for ym in [2020-12 .. 2025-12]
    def _merge_npz(path: Path, field_map: dict[str, str]) -> None:
        z = np.load(path, allow_pickle=False)
        yms = [str(x) for x in z["ym"]]
        cids = [str(x) for x in z["cell_ids"]]
        cid_to_idx = {c: i for i, c in enumerate(cids) if c in needed_drought_ids}
        ym_indices = [(i, y) for i, y in enumerate(yms) if "2020-12" <= y <= "2025-12"]
        arrays = {out_k: z[in_k] for out_k, in_k in field_map.items() if in_k in z.files}
        for cid, cidx in cid_to_idx.items():
            for yidx, ym in ym_indices:
                rec = out[cid].setdefault(ym, {})
                for out_k, arr in arrays.items():
                    rec[out_k] = _safe_float(arr[yidx, cidx])

    _merge_npz(
        spi_path,
        {
            "drought_spi_1": "spi_1",
            "drought_spi_3": "spi_3",
            "drought_spi_6": "spi_6",
            "drought_spi_12": "spi_12",
        },
    )
    _merge_npz(
        spei_path,
        {
            "drought_spei_1": "spei_1",
            "drought_spei_3": "spei_3",
            "drought_spei_6": "spei_6",
            "drought_spei_12": "spei_12",
        },
    )
    _merge_npz(
        ssmi_path,
        {
            "drought_ssmi_root": "ssmi_rz_1",
            "drought_ssmi_3": "ssmi_rz_3",
            "drought_ssmi_6": "ssmi_rz_6",
            "drought_ssmi_12": "ssmi_rz_12",
        },
    )
    _merge_npz(
        sri_path,
        {
            "drought_sri_3_emp": "sri_3_emp",
        },
    )
    return out, hashes


def build_feature_bundle(output_dir: Path) -> tuple[Path, Path, str, dict[str, Any]]:
    docs_root = Path(r"C:\Users\Erdem\Documents")
    aoi_path = docs_root / "AFET360" / ".local" / "phase-2-def" / "mugla-reference.geojson"
    terrain_dir = docs_root / "AFET360" / ".local" / "terrain" / "processed" / "mugla-v1"
    wf_proc = docs_root / "AFET360" / ".local" / "research" / "wildfire" / "processed"
    wc_path = wf_proc / "land_cover" / "worldcover_2021_grid_summaries.json"
    veg_dir = wf_proc / "vegetation" / "vnp13a1_series"
    met_dir = wf_proc / "meteorology"

    spi_path = docs_root / "AFET360-Drought-DR2" / ".local" / "research" / "drought" / "dr2r" / "era5_land_turkiye_spi_v2_repaired_1989_2025.npz"
    spei_path = docs_root / "AFET360-Drought-DR3" / ".local" / "research" / "drought" / "dr3" / "era5_land_turkiye_spei_fao56_approx_v2_1989_2025.npz"
    ssmi_path = docs_root / "AFET360-Drought-DR4" / ".local" / "research" / "drought" / "dr4" / "era5_land_turkiye_ssmi_rootzone_1989_2025.npz"
    sri_path = docs_root / "AFET360-Drought-DR7" / ".local" / "research" / "drought" / "dr7" / "drought7r_sri_full_spatial_v3_1989_2025.npz"

    ctx = load_mugla_context(aoi_path)
    terrain_229, terrain_hashes = _compute_terrain_229(ctx, terrain_dir)
    wc_229, wc_hash = _load_worldcover_229(wc_path)
    veg_composites, veg_count = _load_vnp13a1_series(veg_dir)
    era5_coords, met_by_point_cutoff, met_hashes = _aggregate_era5_daily_cutoff(met_dir)

    # Build drought cell coordinate index from SPI V2 valid cell_ids (lat = 42.5 - 0.1*r, lon = 25.5 + 0.1*c)
    spi_z = np.load(spi_path, allow_pickle=False)
    drought_coords: dict[str, tuple[float, float]] = {}
    for cid_raw in spi_z["cell_ids"]:
        cid = str(cid_raw)
        # Format: era5l_r050_c030
        parts = cid.split("_")
        r = int(parts[1][1:])
        c = int(parts[2][1:])
        drought_coords[cid] = (round(42.5 - 0.1 * r, 4), round(25.5 + 0.1 * c, 4))

    # Build spatial crosswalk for all 229 primary Muğla cells
    crosswalk_cells: dict[str, dict[str, Any]] = {}
    needed_drought_ids: set[str] = set()
    for cell in sorted(ctx.primary_cells.values(), key=lambda c: c.cell_key):
        best_era5 = min(
            era5_coords.items(),
            key=lambda kv: _haversine_km(cell.centroid_lat, cell.centroid_lon, kv[1][0], kv[1][1]),
        )
        best_dr = min(
            drought_coords.items(),
            key=lambda kv: _haversine_km(cell.centroid_lat, cell.centroid_lon, kv[1][0], kv[1][1]),
        )
        needed_drought_ids.add(best_dr[0])
        crosswalk_cells[cell.cell_key] = {
            "centroid_lat": round(cell.centroid_lat, 6),
            "centroid_lon": round(cell.centroid_lon, 6),
            "era5_point_id": best_era5[0],
            "era5_distance_km": round(
                _haversine_km(cell.centroid_lat, cell.centroid_lon, best_era5[1][0], best_era5[1][1]),
                3,
            ),
            "drought_cell_id": best_dr[0],
            "drought_distance_km": round(
                _haversine_km(cell.centroid_lat, cell.centroid_lon, best_dr[1][0], best_dr[1][1]),
                3,
            ),
        }

    drought_subset, drought_hashes = _extract_drought_mugla_subset(
        needed_drought_ids, spi_path, spei_path, ssmi_path, sri_path
    )

    def _gz_bytes(obj: Any) -> bytes:
        raw = (json.dumps(obj, separators=(",", ":"), sort_keys=True)).encode("utf-8")
        return gzip.compress(raw, compresslevel=6, mtime=0)

    def _json_bytes(obj: Any) -> bytes:
        return (json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")

    members: dict[str, bytes] = {
        "spatial_crosswalk.json": _json_bytes(
            {
                "aoi_reference_sha256": MUGLA_REFERENCE_SHA256,
                "grid_crs": "EPSG:32635",
                "primary_cell_count": len(crosswalk_cells),
                "cells": crosswalk_cells,
            }
        ),
        "terrain_mugla_229.json": _json_bytes(
            {
                "source": "Copernicus DEM GLO-30 Public (30m EPSG:32635)",
                "license": "Copernicus DEM License (Free/Open)",
                "cells": terrain_229,
            }
        ),
        "land_cover_worldcover_2021_229.json": _json_bytes(
            {
                "source": "ESA WorldCover 2021 v200 (10m -> EPSG:32635 nearest)",
                "license": "CC BY 4.0",
                "cells": wc_229,
            }
        ),
        "drought_mugla_monthly_2020_2025.json.gz": _gz_bytes(
            {
                "source": "ERA5-Land Monthly V2 (DR-2R SPI, DR-3R SPEI, DR-4R SSMI, DR-7R SRI V3)",
                "native_resolution": "0.10 deg (~9 km) monthly",
                "temporal_rule": "COMPLETED_PRIOR_CALENDAR_MONTH_ONLY",
                "cells": drought_subset,
            }
        ),
        "vegetation_vnp13a1_mugla_2020_2025.json.gz": _gz_bytes(
            {
                "source": "NASA VIIRS VNP13A1 v002 (500m 16-day composite, h20v05)",
                "composite_count": veg_count,
                "temporal_rule": "COMPOSITE_END_UTC_STRICTLY_BEFORE_CUTOFF",
                "composites": veg_composites,
            }
        ),
        "meteorology_era5_mugla_daily_cutoff_2020_2025.json.gz": _gz_bytes(
            {
                "source": "Open-Meteo ERA5 Reanalysis (0.25 deg hourly -> strictly-past 00:00 UTC daily cutoff)",
                "data_class": "RETROSPECTIVE_REANALYSIS",
                "as_of_eligible": False,
                "points": met_by_point_cutoff,
            }
        ),
    }

    file_hashes = {k: sha256(v).hexdigest() for k, v in sorted(members.items())}
    manifest = {
        "schema_version": FEATURE_BUNDLE_SCHEMA_VERSION,
        "built_at_utc": datetime.now(UTC).isoformat(),
        "aoi_name": "Mugla Pilot AOI v1 (OSM TR-48 rel 223136 v78)",
        "aoi_reference_sha256": MUGLA_REFERENCE_SHA256,
        "grid_crs": "EPSG:32635",
        "primary_cell_count": len(crosswalk_cells),
        "drought_mugla_cell_count": len(drought_subset),
        "era5_mugla_point_count": len(era5_coords),
        "vnp13a1_composite_count": veg_count,
        "reanalysis_as_operational_prohibited": True,
        "monthly_as_daily_duplication_prohibited": True,
        "source_artifacts": {
            "meteorology_era5": {
                "dataset": "Open-Meteo ERA5 Reanalysis (2020-2025)",
                "license": "CC BY 4.0 / Copernicus C3S",
                "native_resolution": "0.25 deg hourly",
                "data_class": "RETROSPECTIVE_REANALYSIS",
                "file_sha256s": met_hashes,
            },
            "drought_v2": {
                "dataset": "ERA5-Land Monthly V2 (SPI/SPEI/SSMI/SRI, 2020-12..2025-12 Mugla subset)",
                "license": "Copernicus C3S License",
                "native_resolution": "0.10 deg monthly",
                "data_class": "RETROSPECTIVE_REANALYSIS",
                "file_sha256s": drought_hashes,
            },
            "vegetation_vnp13a1": {
                "dataset": "NASA VNP13A1 v002 (500m 16-day NDVI/EVI, 232 Mugla composites)",
                "license": "NASA EOSDIS Open Data",
                "native_resolution": "500 m 16-day",
                "data_class": "SATELLITE_COMPOSITE",
                "composite_count": veg_count,
            },
            "land_cover_worldcover": {
                "dataset": "ESA WorldCover 2021 v200 (10m -> EPSG:32635)",
                "license": "CC BY 4.0",
                "native_resolution": "10 m static 2021",
                "data_class": "STATIC_PROXY",
                "file_sha256": wc_hash,
            },
            "terrain_dem": {
                "dataset": "Copernicus DEM GLO-30 Public (30m EPSG:32635)",
                "license": "Copernicus DEM License",
                "native_resolution": "30 m static",
                "data_class": "STATIC_TOPOGRAPHY",
                "file_sha256s": terrain_hashes,
            },
        },
        "unavailable_variables": [
            {
                "variable_id": "veg_vci_vhi",
                "status": "INSUFFICIENT_INPUTS",
                "reason": "DR-5 MODIS climatology covers Konya/Cukurova/Harran basins, not Mugla; >=10y Mugla pixel climatology absent.",
            },
            {
                "variable_id": "operational_nwp_gfs_multiyear",
                "status": "AVAILABLE_PARTIAL_PILOT_ONLY",
                "reason": "Only 6-day Jul-2021 GFS pilot acquired; full 2021-2025 operational NWP forecast archive (~12.35 GiB seasonal) requires separate approved transfer.",
            },
            {
                "variable_id": "flash_drought_daily_cds",
                "status": "NOT_AVAILABLE",
                "reason": "CDS daily flash-drought pilot remains PENDING_PROVIDER_QUEUE.",
            },
        ],
        "files": file_hashes,
    }
    members["feature_bundle_manifest.json"] = _json_bytes(manifest)

    output_dir.mkdir(parents=True, exist_ok=True)
    zip_path = output_dir / "AFET360_Wildfire_Mugla_Feature_Bundle_v1.zip"
    sha_path = output_dir / "AFET360_Wildfire_Mugla_Feature_Bundle_v1.zip.sha256"
    tmp_zip = zip_path.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel, data in sorted(members.items()):
            zf.writestr(rel, data)
    tmp_zip.replace(zip_path)
    digest = sha256(zip_path.read_bytes()).hexdigest()
    sha_path.write_text(f"{digest}  {zip_path.name}\n", encoding="utf-8")
    return zip_path, sha_path, digest, manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Build AFET360 Muğla Feature Bundle v1")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "wildfire_dataset_release",
    )
    args = parser.parse_args()
    zpath, spath, digest, manifest = build_feature_bundle(args.output_dir)
    print(
        json.dumps(
            {
                "feature_bundle_zip": str(zpath),
                "feature_bundle_sha256_file": str(spath),
                "size_bytes": zpath.stat().st_size,
                "size_mib": round(zpath.stat().st_size / (1024 * 1024), 3),
                "sha256": digest,
                "primary_cell_count": manifest["primary_cell_count"],
                "drought_mugla_cell_count": manifest["drought_mugla_cell_count"],
                "era5_mugla_point_count": manifest["era5_mugla_point_count"],
                "vnp13a1_composite_count": manifest["vnp13a1_composite_count"],
                "raw_viirs_bytes_downloaded": 0,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
