"""Auditable, bounded, resumable FL-1 National Geospatial & Hydrological Acquisition Runner.

Safe and non-acquiring by default (`plan` / `status`). Real acquisition requires explicit
`acquire --confirm-bounded-fl1` and enforces hard transfer/disk/RAM/HTTPS/checksum guards.
"""

from __future__ import annotations

import argparse
import json
import sys
import tracemalloc
import urllib.request
import ssl
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pyproj
import rasterio
from rasterio.warp import Resampling, calculate_default_transform, reproject

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.flood.acquisition import (  # noqa: E402
    AcquisitionBudget,
    download_asset_bounded,
    load_ledger,
    save_ledger_atomic,
    sha256_file,
)
from afet360_api.flood.contracts import (  # noqa: E402
    OFFICIAL_TURKEY_BASINS,
    PILOT_BASINS,
    AuthorityStatus,
)
from afet360_api.flood.geography import (  # noqa: E402
    TURKEY_POLITICAL_BBOX,
    TURKEY_TRANSBOUNDARY_BBOX,
    HydroNode,
    ProvinceRecord,
    assign_nearest_official_basin,
    compute_equal_area_km2,
    compute_geodesic_area_km2,
    compute_spatial_crosswalk,
    ensure_multipolygon,
    validate_hydrological_topology,
    validate_provinces,
)
from afet360_api.flood.shapefile_reader import (  # noqa: E402
    iter_shapefile_zip,
    load_geojson_features,
)
from afet360_api.flood.terrain import (  # noqa: E402
    TERRAIN_ALGORITHM_VERSION,
    TerrainParameters,
    derive_hydrological_terrain,
)

FL1_ROOT = REPO_ROOT / ".local" / "research" / "flood" / "fl1"
RAW_DIR = FL1_ROOT / "raw"
DERIVED_DIR = FL1_ROOT / "derived"
TEMP_DIR = FL1_ROOT / "temp"
CHECKPOINT_PATH = FL1_ROOT / "fl1_checkpoint.json"

GEOBOUNDARIES_META_URL = "https://www.geoboundaries.org/api/current/gbOpen/TUR/ADM1/"
HYDROBASINS_L6_URL = (
    "https://data.hydrosheds.org/file/HydroBASINS/standard/hybas_eu_lev06_v1c.zip"
)
HYDROBASINS_L8_URL = (
    "https://data.hydrosheds.org/file/HydroBASINS/standard/hybas_eu_lev08_v1c.zip"
)
HYDRORIVERS_V10_URL = (
    "https://data.hydrosheds.org/file/HydroRIVERS/HydroRIVERS_v10_eu_shp.zip"
)
DEM_S3_BASE = "https://copernicus-dem-30m.s3.amazonaws.com"


def _resolve_geoboundaries_url() -> tuple[str, str]:
    ctx = ssl.create_default_context()
    req = urllib.request.Request(
        GEOBOUNDARIES_META_URL, headers={"User-Agent": "AFET360-FL1/1.0"}
    )
    with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
        meta = json.loads(resp.read(32768).decode("utf-8"))
    return str(meta["gjDownloadURL"]), str(meta.get("boundaryLicense", "CC BY-SA 2.0"))


def _planned_assets() -> list[dict[str, str]]:
    assets = [
        {
            "asset_id": "tur_provinces_adm1",
            "url": "DYNAMIC_GEOBOUNDARIES",
            "filename": "geoBoundaries-TUR-ADM1.geojson",
        },
        {
            "asset_id": "hybas_eu_lev06",
            "url": HYDROBASINS_L6_URL,
            "filename": "hybas_eu_lev06_v1c.zip",
        },
        {
            "asset_id": "hybas_eu_lev08",
            "url": HYDROBASINS_L8_URL,
            "filename": "hybas_eu_lev08_v1c.zip",
        },
        {
            "asset_id": "hydrorivers_eu_v10",
            "url": HYDRORIVERS_V10_URL,
            "filename": "HydroRIVERS_v10_eu_shp.zip",
        },
    ]
    seen_tiles: set[str] = set()
    for p in PILOT_BASINS:
        for tile in p.dem_tiles:
            if tile in seen_tiles:
                continue
            seen_tiles.add(tile)
            assets.append(
                {
                    "asset_id": f"dem_{tile}",
                    "url": f"{DEM_S3_BASE}/{tile}/{tile}.tif",
                    "filename": f"{tile}.tif",
                }
            )
    return assets


def _process_provinces(
    geojson_path: Path, license_str: str
) -> tuple[list[ProvinceRecord], dict[str, Any]]:
    feats = load_geojson_features(geojson_path)
    checksum = sha256_file(geojson_path)
    records: list[ProvinceRecord] = []
    for idx, (props, geom) in enumerate(feats, start=1):
        mp, q_status, notes = ensure_multipolygon(geom)
        iso_code = str(props.get("shapeISO") or f"TR-{idx:02d}")
        code = (
            iso_code.replace("TR-", "").zfill(2)
            if iso_code.startswith("TR-")
            else f"{idx:02d}"
        )
        name = str(props.get("shapeName") or f"Province-{idx}")
        records.append(
            ProvinceRecord(
                province_id=f"tr-prov-{code}",
                province_code=code,
                province_name_tr=name,
                province_name_en=name,
                source="geoBoundaries gbOpen TUR ADM1",
                source_feature_id=str(props.get("shapeID") or iso_code),
                source_version="gbOpen-current",
                geometry=mp,
                bounding_box=tuple(round(float(x), 6) for x in mp.bounds),  # type: ignore[arg-type]
                area_km2_geodesic=round(compute_geodesic_area_km2(mp), 4),
                area_km2_laea=round(compute_equal_area_km2(mp), 4),
                coordinate_reference_system="EPSG:4326",
                geometry_quality_status=q_status,
                repair_notes=notes,
                license=license_str,
                authority_status=AuthorityStatus.NON_AUTHORITATIVE_OPEN,
            )
        )
    records.sort(key=lambda r: r.province_code)
    val = validate_provinces(records)
    val_dict: dict[str, Any] = {
        "province_count": val.province_count,
        "expected_count": val.expected_count,
        "unique_ids": val.unique_ids,
        "unique_codes": val.unique_codes,
        "valid_count": val.valid_count,
        "repaired_count": val.repaired_count,
        "failed_count": val.failed_count,
        "total_area_km2_geodesic": val.total_area_km2_geodesic,
        "total_area_km2_laea": val.total_area_km2_laea,
        "overlap_pair_count": val.overlap_pair_count,
        "max_overlap_km2": val.max_overlap_km2,
        "within_turkey_bounds": val.within_turkey_bounds,
        "passed": val.passed,
        "issues": val.issues,
    }
    index_payload: dict[str, Any] = {
        "source": "geoBoundaries gbOpen TUR ADM1",
        "license": license_str,
        "authority_status": AuthorityStatus.NON_AUTHORITATIVE_OPEN.value,
        "checksum": checksum,
        "validation": val_dict,
        "items": [
            {
                "province_id": r.province_id,
                "province_code": r.province_code,
                "province_name_tr": r.province_name_tr,
                "province_name_en": r.province_name_en,
                "source": r.source,
                "source_feature_id": r.source_feature_id,
                "bounding_box": list(r.bounding_box),
                "area_km2_geodesic": r.area_km2_geodesic,
                "area_km2_laea": r.area_km2_laea,
                "geometry_quality_status": r.geometry_quality_status.value,
                "repair_notes": r.repair_notes,
                "authority_status": r.authority_status.value,
                "license": r.license,
            }
            for r in records
        ],
    }
    (FL1_ROOT / "provinces_index.json").write_text(
        json.dumps(index_payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return records, val_dict


def _process_hydrobasins(
    zip_path: Path, level: int
) -> tuple[list[tuple[str, Any]], dict[str, Any]]:
    nodes: list[HydroNode] = []
    geoms_for_crosswalk: list[tuple[str, Any]] = []
    items: list[dict[str, Any]] = []
    transboundary_count = 0

    for attrs, geom in iter_shapefile_zip(
        zip_path, bbox_filter=TURKEY_TRANSBOUNDARY_BBOX
    ):
        mp, q_status, _notes = ensure_multipolygon(geom)
        if mp.is_empty:
            continue
        hybas_id = int(attrs["HYBAS_ID"])
        next_down = int(attrs["NEXT_DOWN"])
        main_bas = int(attrs["MAIN_BAS"])
        pfaf_id = int(attrs["PFAF_ID"])
        sub_area = float(attrs.get("SUB_AREA") or 0.0)
        up_area = float(attrs.get("UP_AREA") or 0.0)
        endo = int(attrs.get("ENDO") or 0)
        coast = int(attrs.get("COAST") or 0)
        c = mp.representative_point()
        in_tr_box = (
            TURKEY_POLITICAL_BBOX[0] <= c.x <= TURKEY_POLITICAL_BBOX[2]
            and TURKEY_POLITICAL_BBOX[1] <= c.y <= TURKEY_POLITICAL_BBOX[3]
        )
        if not in_tr_box:
            transboundary_count += 1
        approx_code = assign_nearest_official_basin(c.x, c.y)
        nodes.append(
            HydroNode(
                hybas_id=hybas_id,
                next_down=next_down,
                main_bas=main_bas,
                pfaf_id=pfaf_id,
                sub_area_km2=sub_area,
                up_area_km2=up_area,
                endo=endo,
                coast=coast,
            )
        )
        geoms_for_crosswalk.append((str(hybas_id), mp))
        items.append(
            {
                "hybas_id": hybas_id,
                "pfaf_id": pfaf_id,
                "main_bas": main_bas,
                "next_down": next_down,
                "basin_level": level,
                "sub_area_km2": round(sub_area, 3),
                "up_area_km2": round(up_area, 3),
                "endo": endo,
                "coast": coast,
                "approx_official_basin_code": approx_code,
                "is_transboundary_context": not in_tr_box,
                "bounding_box": [round(float(x), 6) for x in mp.bounds],
                "geometry_quality_status": q_status.value,
            }
        )

    topo = validate_hydrological_topology(nodes)
    topo_dict: dict[str, Any] = {
        "node_count": topo.node_count,
        "unique_ids": topo.unique_ids,
        "self_reference_count": topo.self_reference_count,
        "cycle_count": topo.cycle_count,
        "missing_downstream_count": topo.missing_downstream_count,
        "external_outlet_count": topo.external_outlet_count,
        "coastal_outlet_count": topo.coastal_outlet_count,
        "endorheic_outlet_count": topo.endorheic_outlet_count,
        "connected_components": topo.connected_components,
        "passed": topo.passed,
        "issues": topo.issues,
    }
    payload: dict[str, Any] = {
        "source": f"HydroSHEDS HydroBASINS v1c (Europe/Middle East Level {level})",
        "license": "HydroSHEDS Academic/Research Licence",
        "authority_status": AuthorityStatus.ALTERNATIVE_GEOMETRY_AVAILABLE.value,
        "checksum": sha256_file(zip_path),
        "transboundary_context_polygons": transboundary_count,
        "topology_validation": topo_dict,
        "items": items,
    }
    (FL1_ROOT / f"hydrobasins_l{level}_index.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return geoms_for_crosswalk, topo_dict


def _process_hydrorivers(zip_path: Path) -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    total_reaches = 0
    total_length_km = 0.0
    strahler_hist: dict[str, int] = {}

    for attrs, geom in iter_shapefile_zip(zip_path, bbox_filter=TURKEY_POLITICAL_BBOX):
        total_reaches += 1
        ord_stra = int(attrs.get("ORD_STRA") or 1)
        length_km = float(attrs.get("LENGTH_KM") or 0.0)
        total_length_km += length_km
        key = str(ord_stra)
        strahler_hist[key] = strahler_hist.get(key, 0) + 1
        # Store indexed metadata for Strahler >= 3 (major rivers) to keep JSON index compact
        if ord_stra >= 3:
            items.append(
                {
                    "hyriv_id": int(attrs["HYRIV_ID"]),
                    "next_down": int(attrs["NEXT_DOWN"]),
                    "main_riv": int(attrs["MAIN_RIV"]),
                    "strahler_order": ord_stra,
                    "length_km": round(length_km, 3),
                    "up_area_km2": round(float(attrs.get("UPLAND_SKM") or 0.0), 3),
                    "dis_av_cms": round(float(attrs.get("DIS_AV_CMS") or 0.0), 3),
                    "bounding_box": [round(float(x), 6) for x in geom.bounds],
                }
            )

    summary = {
        "source": "HydroSHEDS HydroRIVERS v10 (Europe/Middle East)",
        "license": "HydroSHEDS Academic/Research Licence",
        "checksum": sha256_file(zip_path),
        "total_river_reaches_turkey_bbox": total_reaches,
        "indexed_major_reaches_strahler_ge_3": len(items),
        "total_length_km": round(total_length_km, 2),
        "strahler_histogram": strahler_hist,
        "items": items,
    }
    (FL1_ROOT / "hydrorivers_index.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return {
        "total_river_reaches_turkey_bbox": total_reaches,
        "indexed_major_reaches_strahler_ge_3": len(items),
        "total_length_km": round(total_length_km, 2),
        "strahler_histogram": strahler_hist,
    }


def _process_pilot_terrain() -> list[dict[str, Any]]:
    DERIVED_DIR.mkdir(parents=True, exist_ok=True)
    assets: list[dict[str, Any]] = []

    for pilot in PILOT_BASINS:
        # Use primary tile for bounded catchment window (or merge 2 tiles if needed)
        tile_paths = [
            RAW_DIR / f"{t}.tif"
            for t in pilot.dem_tiles
            if (RAW_DIR / f"{t}.tif").is_file()
        ]
        if not tile_paths:
            continue
        primary_tile = tile_paths[0]
        orig_sha = sha256_file(primary_tile)
        min_lon, min_lat, max_lon, max_lat = pilot.processing_bbox_wgs84

        # Clip & reproject bounded pilot window to metric UTM at 30 m native resolution (capped to ~600x600 for fast deterministic CPU processing)
        with rasterio.open(primary_tile) as src:
            # Intersect pilot bbox with tile bounds
            b = src.bounds
            c_minx = max(min_lon, b.left)
            c_miny = max(min_lat, b.bottom)
            c_maxx = min(max_lon, b.right)
            c_maxy = min(max_lat, b.top)
            win = rasterio.windows.from_bounds(
                c_minx, c_miny, c_maxx, c_maxy, src.transform
            )
            win = win.round_offsets().round_lengths()
            # Bound window to max 512x512 (~15.4 km x 15.4 km at 30 m) for fast deterministic CPU run
            h = min(int(win.height), 512)
            w = min(int(win.width), 512)
            win = rasterio.windows.Window(int(win.col_off), int(win.row_off), w, h)
            sub_data = src.read(1, window=win)
            sub_transform = src.window_transform(win)
            src_crs = src.crs
            src_nodata = src.nodata if src.nodata is not None else -9999.0

        dst_crs = rasterio.crs.CRS.from_string(pilot.utm_epsg)
        dst_transform, dst_w, dst_h = calculate_default_transform(
            src_crs,
            dst_crs,
            w,
            h,
            *rasterio.windows.bounds(win, src.transform),
            resolution=30.0,
        )
        dst_dem = np.full((dst_h, dst_w), -9999.0, dtype=np.float32)
        reproject(
            source=sub_data,
            destination=dst_dem,
            src_transform=sub_transform,
            src_crs=src_crs,
            src_nodata=src_nodata,
            dst_transform=dst_transform,
            dst_crs=dst_crs,
            dst_nodata=-9999.0,
            resampling=Resampling.bilinear,
        )

        params = TerrainParameters(
            cell_size_m=30.0, stream_area_threshold_km2=0.5, nodata=-9999.0
        )
        derived = derive_hydrological_terrain(dst_dem, params)

        out_dir = DERIVED_DIR / pilot.pilot_id
        out_dir.mkdir(parents=True, exist_ok=True)
        layers: list[tuple[str, np.ndarray, str, float | int]] = [
            ("elevation_utm30m", derived.elevation_m, "float32", -9999.0),
            ("slope_deg", derived.slope_deg, "float32", -9999.0),
            ("flow_direction_d8", derived.flow_direction, "uint8", 255),
            ("flow_accumulation_cells", derived.flow_accumulation_cells, "int32", -1),
            ("hand_m", derived.hand_m, "float32", -9999.0),
            ("twi", derived.twi, "float32", -9999.0),
            ("distance_to_river_m", derived.distance_to_river_m, "float32", -9999.0),
        ]

        for role, arr, dtype_str, nd in layers:
            out_path = out_dir / f"{pilot.pilot_id}_{role}.tif"
            write_arr = arr.copy()
            if dtype_str == "float32":
                write_arr = np.where(
                    np.isfinite(write_arr), write_arr, np.float32(nd)
                ).astype(np.float32)
            with rasterio.open(
                out_path,
                "w",
                driver="GTiff",
                height=dst_h,
                width=dst_w,
                count=1,
                dtype=dtype_str,
                crs=dst_crs,
                transform=dst_transform,
                nodata=nd,
                compress="deflate",
                tiled=True,
                blockxsize=256,
                blockysize=256,
            ) as dst:
                dst.write(write_arr, 1)

            p_sha = sha256_file(out_path)
            p_size = out_path.stat().st_size
            assets.append(
                {
                    "asset_id": f"{pilot.pilot_id}__{role}",
                    "pilot_id": pilot.pilot_id,
                    "asset_role": role,
                    "product_name": "Copernicus DEM GLO-30",
                    "product_version": "2023_1",
                    "surface_type": "DSM" if role == "elevation_utm30m" else "DERIVED",
                    "horizontal_crs": pilot.utm_epsg,
                    "vertical_datum": "EGM2008",
                    "native_resolution_m": 30.0,
                    "effective_resolution_m": 30.0,
                    "nodata_value": nd,
                    "object_ref": f"flood/fl1/derived/{pilot.pilot_id}/{out_path.name}",
                    "original_checksum": orig_sha,
                    "processed_checksum": p_sha,
                    "processed_size_bytes": p_size,
                    "algorithm_version": TERRAIN_ALGORITHM_VERSION,
                    "license": "Copernicus DEM Licence",
                    "quality_status": "VALID",
                    "diagnostics": derived.diagnostics
                    if role in ("hand_m", "twi", "elevation_utm30m")
                    else {},
                    "provenance_id": f"prov-fl1-{pilot.pilot_id}",
                }
            )

    manifest = {
        "phase": "FL-1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "rasterio": rasterio.__version__,
            "pyproj": pyproj.__version__,
            "gdal": rasterio.__gdal_version__,
        },
        "asset_count": len(assets),
        "assets": assets,
    }
    (FL1_ROOT / "terrain_assets_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return assets


def run_pipeline(*, do_acquire: bool) -> dict[str, Any]:
    tracemalloc.start()
    budget = AcquisitionBudget()
    run_id = f"fl1-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    ledger = load_ledger(CHECKPOINT_PATH, run_id)

    license_str = "Creative Commons Attribution-ShareAlike 2.0"
    if do_acquire:
        gb_url, license_str = _resolve_geoboundaries_url()
        for item in _planned_assets():
            url = gb_url if item["url"] == "DYNAMIC_GEOBOUNDARIES" else item["url"]
            dest = RAW_DIR / item["filename"]
            download_asset_bounded(
                asset_id=item["asset_id"],
                url=url,
                dest_path=dest,
                temp_dir=TEMP_DIR,
                ledger=ledger,
                checkpoint_path=CHECKPOINT_PATH,
                budget=budget,
            )
        save_ledger_atomic(CHECKPOINT_PATH, ledger)

    # Process from local raw files (offline replay compatible)
    prov_path = RAW_DIR / "geoBoundaries-TUR-ADM1.geojson"
    hybas_l6_path = RAW_DIR / "hybas_eu_lev06_v1c.zip"
    hybas_l8_path = RAW_DIR / "hybas_eu_lev08_v1c.zip"
    rivers_path = RAW_DIR / "HydroRIVERS_v10_eu_shp.zip"

    provinces, prov_val = _process_provinces(prov_path, license_str)
    hybas_l6_geoms, l6_topo = _process_hydrobasins(hybas_l6_path, 6)
    _hybas_l8_geoms, l8_topo = _process_hydrobasins(hybas_l8_path, 8)
    rivers_summary = _process_hydrorivers(rivers_path)

    # Many-to-many equal-area crosswalk: 81 provinces <-> HydroBASINS L6
    cw_links = compute_spatial_crosswalk(
        [(p.province_code, p.geometry) for p in provinces],
        hybas_l6_geoms,
        authority_status=AuthorityStatus.APPROXIMATE_CROSSWALK,
    )
    cw_payload = {
        "method": "EPSG:3035_EQUAL_AREA_INTERSECTION",
        "authority_status": AuthorityStatus.APPROXIMATE_CROSSWALK.value,
        "total_links": len(cw_links),
        "sliver_links": sum(1 for x in cw_links if x.sliver_flag),
        "non_sliver_links": sum(1 for x in cw_links if not x.sliver_flag),
        "items": [
            {
                "source_feature_id": x.source_feature_id,
                "target_feature_id": x.target_feature_id,
                "intersection_area_km2": x.intersection_area_km2,
                "source_area_fraction": x.source_area_fraction,
                "target_area_fraction": x.target_area_fraction,
                "sliver_flag": x.sliver_flag,
                "crosswalk_method": x.crosswalk_method,
                "crosswalk_quality": x.crosswalk_quality,
                "authority_status": x.authority_status.value,
            }
            for x in cw_links
        ],
    }
    (FL1_ROOT / "crosswalk_province_hybas_l6.json").write_text(
        json.dumps(cw_payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    terrain_assets = _process_pilot_terrain()
    _, peak_ram = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    # Measure total persistent disk
    persistent_bytes = sum(p.stat().st_size for p in FL1_ROOT.rglob("*") if p.is_file())
    summary = {
        "phase": "FL-1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "province_count": prov_val["province_count"],
        "province_validation": prov_val,
        "official_basin_metadata_count": len(OFFICIAL_TURKEY_BASINS),
        "official_basin_geometry_count": 0,
        "hydrobasins_l6_count": l6_topo["node_count"],
        "hydrobasins_l6_topology": l6_topo,
        "hydrobasins_l8_count": l8_topo["node_count"],
        "hydrobasins_l8_topology": l8_topo,
        "hydrorivers_summary": rivers_summary,
        "crosswalk_province_hybas_l6_links": cw_payload["total_links"],
        "crosswalk_non_sliver_links": cw_payload["non_sliver_links"],
        "pilot_area_count": len(PILOT_BASINS),
        "pilot_terrain_asset_count": len(terrain_assets),
        "resource_usage": {
            "total_transfer_bytes": ledger.total_transfer_bytes,
            "total_persistent_bytes": persistent_bytes,
            "peak_temp_bytes": ledger.peak_temp_bytes,
            "peak_traced_ram_bytes": peak_ram,
        },
    }
    (FL1_ROOT / "fl1_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=("plan", "status", "acquire", "offline-replay", "verify-manifests"),
        default="plan",
        nargs="?",
    )
    parser.add_argument(
        "--confirm-bounded-fl1",
        action="store_true",
        help="Explicitly authorize bounded FL-1 acquisition (hard cap 2.0 GiB).",
    )
    args = parser.parse_args()

    if args.action == "plan":
        print(
            json.dumps(
                {"action": "plan", "hard_cap_gib": 2.0, "assets": _planned_assets()},
                indent=2,
            )
        )
        return
    if args.action == "status":
        if CHECKPOINT_PATH.is_file():
            print(CHECKPOINT_PATH.read_text(encoding="utf-8"))
        else:
            print(json.dumps({"status": "NOT_STARTED"}))
        return
    if args.action == "acquire":
        if not args.confirm_bounded_fl1:
            raise SystemExit("Refusing to acquire without --confirm-bounded-fl1")
        summary = run_pipeline(do_acquire=True)
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return
    if args.action == "offline-replay":
        summary = run_pipeline(do_acquire=False)
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return
    if args.action == "verify-manifests":
        mpath = FL1_ROOT / "terrain_assets_manifest.json"
        if not mpath.is_file():
            raise SystemExit("No terrain manifest found")
        m = json.loads(mpath.read_text(encoding="utf-8"))
        verified = 0
        for a in m["assets"]:
            p = FL1_ROOT / "derived" / a["pilot_id"] / Path(a["object_ref"]).name
            assert p.is_file(), f"Missing {p}"
            assert sha256_file(p) == a["processed_checksum"], f"Checksum mismatch {p}"
            verified += 1
        print(json.dumps({"verified_assets": verified, "status": "PASS"}))


if __name__ == "__main__":
    main()
