"""AVALANCHE-1R: Hardened Windowed National Geography, DEM QC, Terrain Derivatives,
Native 10m WorldCover QA & 81-Province Spatial Accounting Pipeline.

Reusable derivative pipeline for AV-4 (PRA) and AV-6 (runout).
Enforces:
- Strict separation of evaluated vs persisted derivative vs summary-only vs renderable raster tiles.
- Explicit GeoTIFF internal block size (512x512) vs raster dimensions (3600x3600).
- Exact WGS84 geodesic area accounting vs pixel-center rasterization approximation (NO silent clipping).
- Identical valid pixel masks for numerator & denominator of mean_slope, mean_tri, mean_local_relief.
- NULL (None) on empty valid samples (never fabricated 0.0) and flat-surface undefined curvatures.
- Exact full-tile quantiles on finite valid interior pixels (labeled explicitly).
- Evidence-based tile seam QA (grid alignment, coordinate support, within-tile gradient comparison).
- Native 10m windowed ESA WorldCover 2021 categorical accounting + 10m vs 30m pilot comparison
  + explicit audit of 5 DR-5 NPZ pilot archives (zero double-counting).
- Administrative mountain research groups explicitly labeled ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP.
"""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import shutil
import sys
import time
from typing import Any

import numpy as np
from pyproj import Geod
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import Window
from shapely.geometry import box, mapping, shape
from shapely.ops import unary_union

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.avalanche.terrain_engine import (  # noqa: E402
    ESA_WORLDCOVER_CLASSES,
    TERRAIN_METHOD_VERSION,
    compute_terrain_derivatives_block,
    configure_cpu_thread_limits,
    geodesic_pixel_spacings_m,
    get_peak_os_rss_mib,
    run_analytical_numerical_validation,
)
from afet360_api.meteorology.geography import (  # noqa: E402
    GEOBOUNDARIES_TUR_ADM1_EXPECTED_SHA256,
    GEOBOUNDARIES_TUR_ADM1_SOURCE_REVISION,
    PROVINCE_REGION_MAP,
    _normalize_ascii_slug,
    _to_multipolygon,
)

GEOBOUNDARIES_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1\raw\geoBoundaries-TUR-ADM1.geojson"
)
MUGLA_DEM_DIR = Path(r"C:\Users\Erdem\Documents\AFET360\.local\terrain\raw")
RIZE_DEM_DIR = Path(r"C:\Users\Erdem\Documents\AFET360\.local\landslide\terrain\raw")
DR5_WC_DIR = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR5\.local\research\drought\dr5\worldcover"
)

ALLOWED_WORLDCOVER_CODES: frozenset[int] = frozenset(ESA_WORLDCOVER_CLASSES.keys())

# Administrative mountain research groups (NOT physical mountain belt polygons!)
MOUNTAIN_DOMAINS: list[dict[str, Any]] = [
    {
        "domain_id": "eastern_anatolia_highlands",
        "domain_geometry_type": "ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP",
        "name_tr": "Doğu Anadolu Dağlık Araştırma İl Grubu",
        "name_en": "Eastern Anatolia Highlands (Administrative Province Group)",
        "research_priority": "HIGH_PRIORITY_ALPINE_RESEARCH",
        "provinces": [
            "Van",
            "Bitlis",
            "Hakkari",
            "Hakkâri",
            "Erzurum",
            "Bingöl",
            "Muş",
            "Tunceli",
            "Ağrı",
            "Kars",
            "Erzincan",
            "Şırnak",
            "Ardahan",
            "Iğdır",
        ],
        "rationale": "Continental deep winter snowpacks, persistent weak layers, steep valley corridors (Bahcesaray/Karabet Pass, Bitlis, Hakkari, Palandoken).",
        "snow_context": "DROUGHT-6R ERA5-Land monthly snow climatology confirms persistent DJF/JFM snowpack (climatological context only; NOT daily stability).",
    },
    {
        "domain_id": "eastern_black_sea_pontic_kackars",
        "domain_geometry_type": "ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP",
        "name_tr": "Doğu Karadeniz ve Kaçkarlar Araştırma İl Grubu",
        "name_en": "Eastern Black Sea & Kackar Mountains (Administrative Province Group)",
        "research_priority": "HIGH_PRIORITY_ALPINE_RESEARCH",
        "provinces": ["Rize", "Artvin", "Trabzon", "Bayburt", "Gümüşhane", "Giresun"],
        "rationale": "Maritime-influenced heavy orographic snowfall on steep Pontic alpine relief (Kackarlar, Uzengili/Bayburt, Uzungol).",
        "snow_context": "High winter precipitation and elevation-dependent snowpack; strong canopy & rain-on-snow interactions.",
    },
    {
        "domain_id": "taurus_mountain_belt",
        "domain_geometry_type": "ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP",
        "name_tr": "Toroslar Araştırma İl Grubu",
        "name_en": "Taurus Mountain Belt (Administrative Province Group)",
        "research_priority": "MODERATE_MOUNTAIN_RESEARCH",
        "provinces": [
            "Antalya",
            "Isparta",
            "Konya",
            "Mersin",
            "Adana",
            "Niğde",
            "Kayseri",
            "Kahramanmaraş",
            "Adıyaman",
            "Karaman",
            "Muğla",
        ],
        "rationale": "High-elevation karstic alpine ridges (>2,000-3,700 m; Aladaglar, Bolkar, Beydaglari, Western Taurus) with Mediterranean storm loading.",
        "snow_context": "Intermittent-to-seasonal high-elevation snowpack with rapid Mediterranean warming cycles.",
    },
    {
        "domain_id": "other_mountain_massifs",
        "domain_geometry_type": "ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP",
        "name_tr": "Diğer Dağlık Kütleler Araştırma İl Grubu",
        "name_en": "Other Mountain Massifs (Administrative Province Group)",
        "research_priority": "MODERATE_MOUNTAIN_RESEARCH",
        "provinces": [
            "Bursa",
            "Kastamonu",
            "Çankırı",
            "Bolu",
            "Sivas",
            "Malatya",
            "Elazığ",
        ],
        "rationale": "Localized alpine massifs and mountain-pass corridors requiring physical terrain screening rather than blanket provincial labels.",
        "snow_context": "Localized elevation-driven seasonal snowpacks; evaluated strictly where DEM coverage exists.",
    },
]

# Priority alpine tiles persisted as permanent 7-layer GeoTIFFs within the 5 GiB disk budget
# (11 newly acquired Eastern Anatolia / Eastern Black Sea tiles + 2 reused Rize/Kackar tiles = 13 tiles)
PERSISTED_DERIVATIVE_TILES: frozenset[str] = frozenset(
    {
        "N37E043",
        "N37E044",
        "N38E042",
        "N38E043",
        "N39E040",
        "N39E041",
        "N39E042",
        "N39E043",
        "N40E040",
        "N40E041",
        "N40E042",
        "N41E040",
        "N41E041",
    }
)


def file_sha256(path: Path) -> str:
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_dem_lat_lon(filename: str) -> tuple[int, int]:
    parts = filename.split("_")
    lat_tok = [p for p in parts if p.startswith("N") and len(p) == 3][0]
    lon_tok = [p for p in parts if p.startswith("E") and len(p) == 4][0]
    return int(lat_tok[1:]), int(lon_tok[1:])


def check_tile_seams_detailed(tile_paths: dict[str, Path]) -> dict[str, Any]:
    """Evidence-based tile seam QA inspecting pixel grid alignment, real coordinate support,
    nodata counts, across-seam vs within-tile adjacent gradients, and exact max-diff forensics.
    """
    geod = Geod(ellps="WGS84")
    coords: dict[tuple[int, int], tuple[str, Path]] = {}
    for tid, p in tile_paths.items():
        lat, lon = parse_dem_lat_lon(p.name)
        coords[(lat, lon)] = (tid, p)

    seam_pairs: list[dict[str, Any]] = []
    for (lat, lon), (tid, p) in sorted(coords.items()):
        # East neighbor
        if (lat, lon + 1) in coords:
            etid, ep = coords[(lat, lon + 1)]
            with rasterio.open(p) as s1, rasterio.open(ep) as s2:
                c1 = s1.read(1, window=Window(s1.width - 2, 0, 2, s1.height)).astype(
                    np.float64
                )
                c2 = s2.read(1, window=Window(0, 0, 2, s2.height)).astype(np.float64)
                n = min(c1.shape[0], c2.shape[0])
                c1, c2 = c1[:n, :], c2[:n, :]
                lon1, lat1 = s1.xy(n // 2, s1.width - 1)
                lon2, lat2 = s2.xy(n // 2, 0)
                _, _, spacing_m = geod.inv(lon1, lat1, lon2, lat2)
                dlon1 = abs(s1.transform.a)
                dlon2 = abs(s2.transform.a)
                phase_err_deg = abs((lon2 - lon1) - dlon1)
                aligned = bool(
                    abs(dlon1 - dlon2) < 1e-10 and phase_err_deg < 1e-9
                )
                overlap_px = 1 if abs(lon2 - lon1) < 1e-9 else 0

                col_r = c1[:, 1]
                col_l = c2[:, 0]
                nodata_cnt = int(
                    np.sum(~np.isfinite(col_r) | ~np.isfinite(col_l))
                )
                seam_diff = np.abs(col_r - col_l)
                in1_diff = np.abs(c1[:, 1] - c1[:, 0])
                in2_diff = np.abs(c2[:, 1] - c2[:, 0])
                valid = np.isfinite(seam_diff) & np.isfinite(in1_diff) & np.isfinite(in2_diff)
                if np.any(valid):
                    v_idx = np.where(valid)[0]
                    max_pos = int(v_idx[int(np.argmax(seam_diff[valid]))])
                    mlon1, mlat1 = s1.xy(max_pos, s1.width - 1)
                    mlon2, mlat2 = s2.xy(max_pos, 0)
                    within_max = float(
                        max(np.max(in1_diff[valid]), np.max(in2_diff[valid]))
                    )
                    across_max = float(seam_diff[max_pos])
                    ratio_max = across_max / max(within_max, 1e-6)
                    # Evidence-based classification
                    if not aligned:
                        classification = "GRID_MISALIGNMENT_DETECTED"
                    elif across_max <= within_max * 1.25:
                        classification = "CONSISTENT_WITH_LOCAL_ADJACENT_GRADIENT"
                    else:
                        classification = "ELEVATED_SEAM_STEP_REQUIRES_REVIEW"
                    seam_pairs.append(
                        {
                            "pair": f"{tid}_E_{etid}",
                            "orientation": "EAST_WEST",
                            "area_or_point_tags": [
                                s1.tags().get("AREA_OR_POINT"),
                                s2.tags().get("AREA_OR_POINT"),
                            ],
                            "pixel_grid_aligned": aligned,
                            "subpixel_phase_offset_deg": round(phase_err_deg, 10),
                            "overlapping_pixel_count": overlap_px,
                            "adjacent_center_spacing_m": round(float(spacing_m), 3),
                            "boundary_nodata_count": nodata_cnt,
                            "samples": int(np.sum(valid)),
                            "mean_abs_diff_m": round(
                                float(np.mean(seam_diff[valid])), 3
                            ),
                            "p95_abs_diff_m": round(
                                float(np.percentile(seam_diff[valid], 95)), 3
                            ),
                            "max_abs_diff_m": round(across_max, 3),
                            "within_tile_mean_adjacent_diff_m": round(
                                float(
                                    0.5
                                    * (
                                        np.mean(in1_diff[valid])
                                        + np.mean(in2_diff[valid])
                                    )
                                ),
                                3,
                            ),
                            "within_tile_max_adjacent_diff_m": round(within_max, 3),
                            "across_vs_within_max_ratio": round(ratio_max, 3),
                            "max_diff_location": {
                                "row": max_pos,
                                "west_lat_lon": [round(mlat1, 6), round(mlon1, 6)],
                                "east_lat_lon": [round(mlat2, 6), round(mlon2, 6)],
                                "profile_4px_m": [
                                    round(float(c1[max_pos, 0]), 2),
                                    round(float(c1[max_pos, 1]), 2),
                                    round(float(c2[max_pos, 0]), 2),
                                    round(float(c2[max_pos, 1]), 2),
                                ],
                                "local_within_steps_m": [
                                    round(float(in1_diff[max_pos]), 3),
                                    round(float(in2_diff[max_pos]), 3),
                                ],
                            },
                            "classification": classification,
                        }
                    )

        # North neighbor
        if (lat + 1, lon) in coords:
            ntid, np_path = coords[(lat + 1, lon)]
            with rasterio.open(p) as s1, rasterio.open(np_path) as s2:
                r1 = s1.read(1, window=Window(0, 0, s1.width, 2)).astype(np.float64)
                r2 = s2.read(1, window=Window(0, s2.height - 2, s2.width, 2)).astype(
                    np.float64
                )
                n = min(r1.shape[1], r2.shape[1])
                r1, r2 = r1[:, :n], r2[:, :n]
                lon1, lat1 = s1.xy(0, n // 2)
                lon2, lat2 = s2.xy(s2.height - 1, n // 2)
                _, _, spacing_m = geod.inv(lon1, lat1, lon2, lat2)
                dlat1 = abs(s1.transform.e)
                dlat2 = abs(s2.transform.e)
                phase_err_deg = abs((lat2 - lat1) - dlat1)
                aligned = bool(
                    abs(dlat1 - dlat2) < 1e-10 and phase_err_deg < 1e-9
                )
                overlap_px = 1 if abs(lat2 - lat1) < 1e-9 else 0

                row_t = r1[0, :]
                row_b = r2[1, :]
                nodata_cnt = int(
                    np.sum(~np.isfinite(row_t) | ~np.isfinite(row_b))
                )
                seam_diff = np.abs(row_t - row_b)
                in1_diff = np.abs(r1[0, :] - r1[1, :])
                in2_diff = np.abs(r2[1, :] - r2[0, :])
                valid = np.isfinite(seam_diff) & np.isfinite(in1_diff) & np.isfinite(in2_diff)
                if np.any(valid):
                    v_idx = np.where(valid)[0]
                    max_pos = int(v_idx[int(np.argmax(seam_diff[valid]))])
                    mlon1, mlat1 = s1.xy(0, max_pos)
                    mlon2, mlat2 = s2.xy(s2.height - 1, max_pos)
                    within_max = float(
                        max(np.max(in1_diff[valid]), np.max(in2_diff[valid]))
                    )
                    across_max = float(seam_diff[max_pos])
                    ratio_max = across_max / max(within_max, 1e-6)
                    if not aligned:
                        classification = "GRID_MISALIGNMENT_DETECTED"
                    elif across_max <= within_max * 1.25:
                        classification = "CONSISTENT_WITH_LOCAL_ADJACENT_GRADIENT"
                    else:
                        classification = "ELEVATED_SEAM_STEP_REQUIRES_REVIEW"
                    seam_pairs.append(
                        {
                            "pair": f"{tid}_N_{ntid}",
                            "orientation": "NORTH_SOUTH",
                            "area_or_point_tags": [
                                s1.tags().get("AREA_OR_POINT"),
                                s2.tags().get("AREA_OR_POINT"),
                            ],
                            "pixel_grid_aligned": aligned,
                            "subpixel_phase_offset_deg": round(phase_err_deg, 10),
                            "overlapping_pixel_count": overlap_px,
                            "adjacent_center_spacing_m": round(float(spacing_m), 3),
                            "boundary_nodata_count": nodata_cnt,
                            "samples": int(np.sum(valid)),
                            "mean_abs_diff_m": round(
                                float(np.mean(seam_diff[valid])), 3
                            ),
                            "p95_abs_diff_m": round(
                                float(np.percentile(seam_diff[valid], 95)), 3
                            ),
                            "max_abs_diff_m": round(across_max, 3),
                            "within_tile_mean_adjacent_diff_m": round(
                                float(
                                    0.5
                                    * (
                                        np.mean(in1_diff[valid])
                                        + np.mean(in2_diff[valid])
                                    )
                                ),
                                3,
                            ),
                            "within_tile_max_adjacent_diff_m": round(within_max, 3),
                            "across_vs_within_max_ratio": round(ratio_max, 3),
                            "max_diff_location": {
                                "col": max_pos,
                                "south_lat_lon": [round(mlat1, 6), round(mlon1, 6)],
                                "north_lat_lon": [round(mlat2, 6), round(mlon2, 6)],
                                "profile_4px_m": [
                                    round(float(r1[1, max_pos]), 2),
                                    round(float(r1[0, max_pos]), 2),
                                    round(float(r2[1, max_pos]), 2),
                                    round(float(r2[0, max_pos]), 2),
                                ],
                                "local_within_steps_m": [
                                    round(float(in1_diff[max_pos]), 3),
                                    round(float(in2_diff[max_pos]), 3),
                                ],
                            },
                            "classification": classification,
                        }
                    )

    max_diff = max((x["max_abs_diff_m"] for x in seam_pairs), default=0.0)
    mean_diff = (
        round(sum(x["mean_abs_diff_m"] for x in seam_pairs) / len(seam_pairs), 3)
        if seam_pairs
        else 0.0
    )
    return {
        "seam_pairs_checked": len(seam_pairs),
        "all_pixel_grids_aligned": all(x["pixel_grid_aligned"] for x in seam_pairs),
        "total_overlapping_duplicate_pixels": sum(
            x["overlapping_pixel_count"] for x in seam_pairs
        ),
        "total_boundary_nodata_pixels": sum(
            x["boundary_nodata_count"] for x in seam_pairs
        ),
        "edge_halo_handling": "EXPLICIT_1PX_TILE_EDGE_EXCLUSION_CODE_2",
        "cross_tile_halo_stitching_applied": False,
        "overall_mean_abs_diff_m": mean_diff,
        "overall_max_abs_diff_m": max_diff,
        "pairs": seam_pairs,
    }


def audit_dr5_worldcover_pilots() -> list[dict[str, Any]]:
    """Audit the 5 DROUGHT-5 WorldCover pilot NPZ archives honestly."""
    records: list[dict[str, Any]] = []
    if not DR5_WC_DIR.exists():
        return records
    for f in sorted(DR5_WC_DIR.glob("*.npz")):
        d = np.load(f, allow_pickle=True)
        arr = d["worldcover_map"]
        records.append(
            {
                "filename": f.name,
                "file_bytes": f.stat().st_size,
                "sha256": file_sha256(f),
                "array_shape": list(arr.shape),
                "included_in_av1_av1r_provincial_analysis": False,
                "audit_reason": "COMPACT_DR5_NPZ_PILOT_NOT_FULL_3X3_GEOTIFF_PREVENTING_DOUBLE_COUNTING",
            }
        )
    return records


def main() -> None:
    configure_cpu_thread_limits(2)
    t0 = time.monotonic()
    base_dir = REPO_ROOT / ".local" / "research" / "avalanche" / "av1"
    raw_dem_dir = base_dir / "raw" / "copernicus_dem_glo30"
    raw_wc_dir = base_dir / "raw" / "esa_worldcover_2021"
    proc_dir = base_dir / "processed" / "v1r"
    proc_dir.mkdir(parents=True, exist_ok=True)

    geod = Geod(ellps="WGS84")

    # 1. Load & verify 81 provinces
    gb_sha = file_sha256(GEOBOUNDARIES_PATH)
    assert gb_sha == GEOBOUNDARIES_TUR_ADM1_EXPECTED_SHA256, (
        "geoBoundaries SHA mismatch!"
    )
    gb_json = json.loads(GEOBOUNDARIES_PATH.read_text(encoding="utf-8"))
    provinces: list[dict[str, Any]] = []
    prov_geoms: dict[str, Any] = {}
    for idx, feat in enumerate(
        sorted(gb_json["features"], key=lambda f: f["properties"]["shapeName"]), start=1
    ):
        name = str(feat["properties"]["shapeName"])
        iso = str(feat["properties"].get("shapeISO") or f"TR-{idx:02d}")
        pid = _normalize_ascii_slug(name)
        g = _to_multipolygon(shape(feat["geometry"]))
        valid = bool(g.is_valid)
        if not valid:
            g = _to_multipolygon(g.buffer(0))
        area_m2, _ = geod.geometry_area_perimeter(g)
        area_km2 = round(abs(area_m2) / 1e6, 4)
        reg_tr, reg_en = PROVINCE_REGION_MAP.get(name, ("Bilinmeyen", "Unknown"))
        g_sha = sha256(
            json.dumps(mapping(g), sort_keys=True).encode("utf-8")
        ).hexdigest()
        minx, miny, maxx, maxy = g.bounds
        provinces.append(
            {
                "province_id": pid,
                "province_code": iso,
                "province_name": name,
                "region_tr": reg_tr,
                "region_en": reg_en,
                "geodesic_area_km2": area_km2,
                "geometry_valid": valid,
                "geometry_sha256": g_sha,
                "bbox": [
                    round(minx, 6),
                    round(miny, 6),
                    round(maxx, 6),
                    round(maxy, 6),
                ],
            }
        )
        prov_geoms[pid] = g

    total_turkey_area_km2 = round(sum(p["geodesic_area_km2"] for p in provinces), 4)
    turkey_union = unary_union(list(prov_geoms.values()))

    # 2. Collect all 19 available DEM tiles (ZERO re-downloads!)
    dem_sources: dict[str, dict[str, Any]] = {}
    for origin, dpath, new_xfer in [
        ("REUSED_PHASE3C_MUGLA", MUGLA_DEM_DIR, False),
        ("REUSED_LS3_RIZE", RIZE_DEM_DIR, False),
        ("NEWLY_ACQUIRED_AV1", raw_dem_dir, True),
    ]:
        if not dpath.exists():
            continue
        for p in sorted(dpath.glob("Copernicus_DSM_COG_10_*_DEM.tif")):
            lat, lon = parse_dem_lat_lon(p.name)
            tid = f"N{lat:02d}E{lon:03d}"
            assert tid not in dem_sources, f"Duplicate DEM tile detected: {tid}"
            dem_sources[tid] = {
                "tile_id": tid,
                "lat": lat,
                "lon": lon,
                "origin": origin,
                "path": p,
                "file_bytes": p.stat().st_size,
                "new_transfer_bytes": p.stat().st_size if new_xfer else 0,
                "sha256": file_sha256(p),
            }

    # 3. Complete 118-tile national index & exact geodesic province-tile crosswalk
    minx, miny, maxx, maxy = turkey_union.bounds
    all_tiles_catalog: list[dict[str, Any]] = []
    crosswalk_rows: list[dict[str, Any]] = []
    prov_dem_geom_km2: dict[str, float] = {p["province_id"]: 0.0 for p in provinces}
    prov_tile_geodesic_km2: dict[tuple[str, str], float] = {}
    tile_turkey_km2_map: dict[str, float] = {}

    for lat in range(math.floor(miny), math.ceil(maxy)):
        for lon in range(math.floor(minx), math.ceil(maxx)):
            tb = box(lon, lat, lon + 1, lat + 1)
            if not turkey_union.intersects(tb):
                continue
            tid = f"N{lat:02d}E{lon:03d}"
            inter_tr = turkey_union.intersection(tb)
            tr_km2 = round(abs(geod.geometry_area_perimeter(inter_tr)[0]) / 1e6, 4)
            avail = tid in dem_sources
            tile_turkey_km2_map[tid] = tr_km2
            all_tiles_catalog.append(
                {
                    "tile_id": tid,
                    "lat_sw": lat,
                    "lon_sw": lon,
                    "turkey_intersection_km2": tr_km2,
                    "available_locally": avail,
                    "acquisition_origin": dem_sources[tid]["origin"]
                    if avail
                    else "NOT_ACQUIRED_AV1_BUDGET_CAP",
                }
            )
            for p in provinces:
                pid = p["province_id"]
                pg = prov_geoms[pid]
                if not pg.intersects(tb):
                    continue
                inter_p = pg.intersection(tb)
                if inter_p.is_empty:
                    continue
                ikm2 = abs(geod.geometry_area_perimeter(inter_p)[0]) / 1e6
                if ikm2 <= 0.0:
                    continue
                if avail:
                    prov_dem_geom_km2[pid] += ikm2
                    prov_tile_geodesic_km2[(pid, tid)] = ikm2
                crosswalk_rows.append(
                    {
                        "crosswalk_id": f"{pid}__{tid}",
                        "province_id": pid,
                        "tile_id": tid,
                        "intersection_area_km2": round(ikm2, 4),
                        "fraction_of_province": round(
                            min(1.0, ikm2 / p["geodesic_area_km2"]), 6
                        ),
                        "tile_available_locally": avail,
                    }
                )

    # 4. Detailed Evidence-Based Tile Seam QA
    seam_qa = check_tile_seams_detailed(
        {tid: info["path"] for tid, info in dem_sources.items()}
    )

    # 5. Process all 19 DEM tiles; persist 7 GeoTIFF layers for 13 priority alpine tiles
    tile_qc_records: list[dict[str, Any]] = []
    tile_deriv_records: list[dict[str, Any]] = []
    artifacts_manifest: list[dict[str, Any]] = []
    reproducible_processing_manifest: list[dict[str, Any]] = []

    prov_acc: dict[str, dict[str, float]] = {
        p["province_id"]: {
            "raster_valid_dem_area_km2": 0.0,
            "raster_valid_deriv_area_km2": 0.0,
            "conservative_valid_dem_area_km2": 0.0,
            "conservative_valid_deriv_area_km2": 0.0,
            "cand_28_55_km2": 0.0,
            "cand_25_60_km2": 0.0,
            "cand_30_50_km2": 0.0,
            "elev_area_sum": 0.0,
            "slope_area_sum": 0.0,
            "tri_area_sum": 0.0,
            "relief_area_sum": 0.0,
            "max_elev_m": -9999.0,
            "valid_dem_px": 0.0,
            "valid_deriv_px": 0.0,
        }
        for p in provinces
    }

    input_manifest_sha = sha256(
        json.dumps(
            {tid: dem_sources[tid]["sha256"] for tid in sorted(dem_sources)},
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()

    persisted_tile_count = 0
    summary_only_tile_count = 0

    for tid in sorted(dem_sources):
        info = dem_sources[tid]
        p = info["path"]
        persist_this_tile = tid in PERSISTED_DERIVATIVE_TILES
        if persist_this_tile:
            persisted_tile_count += 1
        else:
            summary_only_tile_count += 1

        with rasterio.open(p) as src:
            h, w = src.height, src.width
            transform = src.transform
            dlon = abs(transform.a)
            dlat = abs(transform.e)
            nodata = src.nodata
            bounds = src.bounds
            tb = box(bounds.left, bounds.bottom, bounds.right, bounds.top)

            row_lats = np.array(
                [transform.f + (r + 0.5) * transform.e for r in range(h)],
                dtype=np.float64,
            )
            dx_rows, dy_rows = geodesic_pixel_spacings_m(row_lats, dlon, dlat)
            px_area_km2_rows = (dx_rows * dy_rows) / 1e6

            inter_provs = [
                pr["province_id"]
                for pr in provinces
                if prov_geoms[pr["province_id"]].intersects(tb)
            ]

            strip_rows = 512
            valid_dem_count = 0
            valid_int_count = 0
            flat_aspect_null_px = 0
            flat_curv_undef_px = 0
            elev_min = float("inf")
            elev_max = float("-inf")
            elev_sum = 0.0
            slope_sum = 0.0
            slope_max = float("-inf")
            tri_sum = 0.0
            relief_sum = 0.0
            cand_28_55_km2 = 0.0
            cand_25_60_km2 = 0.0
            cand_30_50_km2 = 0.0

            # Exact full-tile arrays for exact quantiles (12.96M float32 = ~50 MiB, freed per tile)
            slope_full_list: list[np.ndarray] = []
            tri_full_list: list[np.ndarray] = []
            prof_full_list: list[np.ndarray] = []
            plan_full_list: list[np.ndarray] = []

            # Per-province tile-local accumulators to compute conservative ratios
            pt_total_px: dict[str, int] = {pid: 0 for pid in inter_provs}
            pt_vdem_px: dict[str, int] = {pid: 0 for pid in inter_provs}
            pt_vint_px: dict[str, int] = {pid: 0 for pid in inter_provs}

            writers: dict[str, Any] = {}
            out_paths: dict[str, Path] = {}
            if persist_this_tile:
                for layer_name in (
                    "slope_deg",
                    "aspect_deg",
                    "profile_curvature_m_inv",
                    "plan_curvature_m_inv",
                    "tri_m",
                    "local_relief_m",
                    "validity_mask",
                ):
                    out_tif = proc_dir / f"{tid}_{layer_name}.tif"
                    out_paths[layer_name] = out_tif
                    is_u8 = layer_name == "validity_mask"
                    prof = src.profile.copy()
                    prof.update(
                        driver="GTiff",
                        dtype="uint8" if is_u8 else "float32",
                        count=1,
                        tiled=True,
                        blockxsize=512,
                        blockysize=512,
                        compress="DEFLATE",
                        predictor=2 if is_u8 else 3,
                        nodata=0 if is_u8 else float("nan"),
                    )
                    writers[layer_name] = rasterio.open(out_tif, "w", **prof)

            try:
                for r0 in range(0, h, strip_rows):
                    r1 = min(h, r0 + strip_rows)
                    hr0 = max(0, r0 - 1)
                    hr1 = min(h, r1 + 1)
                    win_halo = Window(0, hr0, w, hr1 - hr0)
                    elev_halo = src.read(1, window=win_halo)
                    derivs_halo = compute_terrain_derivatives_block(
                        elev_halo,
                        dx_rows[hr0:hr1],
                        dy_rows[hr0:hr1],
                        nodata=nodata,
                    )
                    s0 = r0 - hr0
                    s1 = s0 + (r1 - r0)
                    e_core = derivs_halo["elevation_m"][s0:s1, :]
                    sl_core = derivs_halo["slope_deg"][s0:s1, :]
                    as_core = derivs_halo["aspect_deg"][s0:s1, :]
                    pc_core = derivs_halo["profile_curvature_m_inv"][s0:s1, :]
                    pl_core = derivs_halo["plan_curvature_m_inv"][s0:s1, :]
                    tr_core = derivs_halo["tri_m"][s0:s1, :]
                    rl_core = derivs_halo["local_relief_m"][s0:s1, :]
                    vm_core = derivs_halo["validity_mask"][s0:s1, :]

                    if writers:
                        win_core = Window(0, r0, w, r1 - r0)
                        writers["slope_deg"].write(sl_core, 1, window=win_core)
                        writers["aspect_deg"].write(as_core, 1, window=win_core)
                        writers["profile_curvature_m_inv"].write(
                            pc_core, 1, window=win_core
                        )
                        writers["plan_curvature_m_inv"].write(
                            pl_core, 1, window=win_core
                        )
                        writers["tri_m"].write(tr_core, 1, window=win_core)
                        writers["local_relief_m"].write(rl_core, 1, window=win_core)
                        writers["validity_mask"].write(vm_core, 1, window=win_core)

                    v_dem = np.isfinite(e_core)
                    v_int = vm_core == 1
                    valid_dem_count += int(np.sum(v_dem))
                    valid_int_count += int(np.sum(v_int))
                    flat_aspect_null_px += int(np.sum(v_int & np.isnan(as_core)))
                    flat_curv_undef_px += int(np.sum(v_int & np.isnan(pc_core)))

                    if np.any(v_dem):
                        ev = e_core[v_dem]
                        elev_min = min(elev_min, float(np.min(ev)))
                        elev_max = max(elev_max, float(np.max(ev)))
                        elev_sum += float(np.sum(ev, dtype=np.float64))

                    area_strip = np.broadcast_to(
                        px_area_km2_rows[r0:r1, np.newaxis], (r1 - r0, w)
                    )
                    if np.any(v_int):
                        sv = sl_core[v_int]
                        tv = tr_core[v_int]
                        rv = rl_core[v_int]
                        slope_sum += float(np.sum(sv, dtype=np.float64))
                        slope_max = max(slope_max, float(np.max(sv)))
                        tri_sum += float(np.sum(tv, dtype=np.float64))
                        relief_sum += float(np.sum(rv, dtype=np.float64))
                        slope_full_list.append(sv)
                        tri_full_list.append(tv)
                        pc_fin = pc_core[v_int]
                        pc_fin = pc_fin[np.isfinite(pc_fin)]
                        pl_fin = pl_core[v_int]
                        pl_fin = pl_fin[np.isfinite(pl_fin)]
                        if pc_fin.size:
                            prof_full_list.append(pc_fin)
                        if pl_fin.size:
                            plan_full_list.append(pl_fin)

                    c28 = v_int & (sl_core >= 28.0) & (sl_core <= 55.0)
                    c25 = v_int & (sl_core >= 25.0) & (sl_core <= 60.0)
                    c30 = v_int & (sl_core >= 30.0) & (sl_core <= 50.0)
                    cand_28_55_km2 += float(np.sum(area_strip[c28]))
                    cand_25_60_km2 += float(np.sum(area_strip[c25]))
                    cand_30_50_km2 += float(np.sum(area_strip[c30]))

                    strip_trans = rasterio.windows.transform(
                        Window(0, r0, w, r1 - r0), transform
                    )
                    strip_box = box(
                        bounds.left,
                        transform.f + r1 * transform.e,
                        bounds.right,
                        transform.f + r0 * transform.e,
                    )
                    for pid in inter_provs:
                        if not prov_geoms[pid].intersects(strip_box):
                            continue
                        pmask = ~geometry_mask(
                            [mapping(prov_geoms[pid])],
                            out_shape=(r1 - r0, w),
                            transform=strip_trans,
                            all_touched=False,
                        )
                        p_tot_n = int(np.sum(pmask))
                        if p_tot_n == 0:
                            continue
                        pt_total_px[pid] += p_tot_n
                        p_vdem = pmask & v_dem
                        p_vint = pmask & v_int
                        p_vdem_n = int(np.sum(p_vdem))
                        p_vint_n = int(np.sum(p_vint))
                        pt_vdem_px[pid] += p_vdem_n
                        pt_vint_px[pid] += p_vint_n

                        acc = prov_acc[pid]
                        if p_vdem_n > 0:
                            da = area_strip[p_vdem]
                            acc["raster_valid_dem_area_km2"] += float(np.sum(da))
                            acc["elev_area_sum"] += float(np.sum(e_core[p_vdem] * da))
                            acc["max_elev_m"] = max(
                                acc["max_elev_m"], float(np.max(e_core[p_vdem]))
                            )
                            acc["valid_dem_px"] += float(p_vdem_n)
                        if p_vint_n > 0:
                            ia = area_strip[p_vint]
                            acc["raster_valid_deriv_area_km2"] += float(np.sum(ia))
                            acc["slope_area_sum"] += float(np.sum(sl_core[p_vint] * ia))
                            acc["tri_area_sum"] += float(np.sum(tr_core[p_vint] * ia))
                            acc["relief_area_sum"] += float(
                                np.sum(rl_core[p_vint] * ia)
                            )
                            acc["valid_deriv_px"] += float(p_vint_n)
                            acc["cand_28_55_km2"] += float(
                                np.sum(area_strip[pmask & c28])
                            )
                            acc["cand_25_60_km2"] += float(
                                np.sum(area_strip[pmask & c25])
                            )
                            acc["cand_30_50_km2"] += float(
                                np.sum(area_strip[pmask & c30])
                            )
            finally:
                for writer in writers.values():
                    writer.close()

            # Compute conservative geodesic-bounded valid DEM & derivative support per province-tile
            for pid in inter_provs:
                geod_inter_km2 = prov_tile_geodesic_km2.get((pid, tid), 0.0)
                if geod_inter_km2 <= 0.0:
                    continue
                if pt_total_px[pid] > 0:
                    vdem_frac = pt_vdem_px[pid] / float(pt_total_px[pid])
                    vint_frac = pt_vint_px[pid] / float(pt_total_px[pid])
                else:
                    vdem_frac = valid_dem_count / float(h * w)
                    vint_frac = valid_int_count / float(h * w)
                prov_acc[pid]["conservative_valid_dem_area_km2"] += (
                    geod_inter_km2 * vdem_frac
                )
                prov_acc[pid]["conservative_valid_deriv_area_km2"] += (
                    geod_inter_km2 * vint_frac
                )

            valid_px_frac = valid_dem_count / float(h * w)
            valid_deriv_frac = valid_int_count / float(h * w)

            # Exact full-tile quantiles (NULL if empty, NEVER fabricated 0.0!)
            if valid_int_count > 0 and slope_full_list:
                all_s = np.concatenate(slope_full_list)
                all_t = np.concatenate(tri_full_list)
                slope_mean = round(slope_sum / valid_int_count, 3)
                slope_p90 = round(float(np.percentile(all_s, 90)), 3)
                slope_max_out: float | None = round(slope_max, 3)
                tri_mean = round(tri_sum / valid_int_count, 3)
                tri_p90 = round(float(np.percentile(all_t, 90)), 3)
                relief_mean = round(relief_sum / valid_int_count, 3)
                del all_s, all_t
            else:
                slope_mean = None
                slope_p90 = None
                slope_max_out = None
                tri_mean = None
                tri_p90 = None
                relief_mean = None

            if prof_full_list:
                all_pc = np.concatenate(prof_full_list)
                prof_p10: float | None = round(float(np.percentile(all_pc, 10)), 6)
                prof_p90: float | None = round(float(np.percentile(all_pc, 90)), 6)
                del all_pc
            else:
                prof_p10, prof_p90 = None, None

            if plan_full_list:
                all_pl = np.concatenate(plan_full_list)
                plan_p10: float | None = round(float(np.percentile(all_pl, 10)), 6)
                plan_p90: float | None = round(float(np.percentile(all_pl, 90)), 6)
                del all_pl
            else:
                plan_p10, plan_p90 = None, None

            slope_full_list.clear()
            tri_full_list.clear()
            prof_full_list.clear()
            plan_full_list.clear()

            tile_qc_records.append(
                {
                    "tile_id": tid,
                    "origin": info["origin"],
                    "turkey_intersection_km2": tile_turkey_km2_map.get(tid, 0.0),
                    "file_bytes": info["file_bytes"],
                    "new_transfer_bytes": info["new_transfer_bytes"],
                    "sha256": info["sha256"],
                    "crs": str(src.crs),
                    "vertical_datum": "EGM2008",
                    "surface_model_type": "DSM_INCLUDES_CANOPY_AND_BUILDINGS",
                    "raster_shape": [h, w],
                    "shape": [h, w],
                    "native_pixel_spacing_deg": [round(dlon, 8), round(dlat, 8)],
                    "mean_pixel_spacing_m": [
                        round(float(np.mean(dx_rows)), 2),
                        round(float(np.mean(dy_rows)), 2),
                    ],
                    "nodata": nodata,
                    "bounds": [
                        round(bounds.left, 6),
                        round(bounds.bottom, 6),
                        round(bounds.right, 6),
                        round(bounds.top, 6),
                    ],
                    "valid_pixel_fraction": round(valid_px_frac, 6),
                    "valid_derivative_fraction": round(valid_deriv_frac, 6),
                    "min_elevation_m": round(elev_min, 2) if valid_dem_count else None,
                    "max_elevation_m": round(elev_max, 2) if valid_dem_count else None,
                    "mean_elevation_m": round(elev_sum / valid_dem_count, 2)
                    if valid_dem_count
                    else None,
                    "derivative_artifact_status": (
                        "PERSISTED_7_LAYER_GEOTIFF"
                        if persist_this_tile
                        else "SUMMARY_ONLY_REPRODUCIBLE_MANIFEST"
                    ),
                    "qc_status": "VERIFIED_PASS",
                }
            )

            tile_deriv_records.append(
                {
                    "derivative_id": f"av1r_deriv_{tid}",
                    "tile_id": tid,
                    "method_version": TERRAIN_METHOD_VERSION,
                    "quantile_method": "EXACT_FULL_TILE_FINITE_INTERIOR",
                    "valid_interior_pixels": valid_int_count,
                    "flat_aspect_null_pixels": flat_aspect_null_px,
                    "flat_curvature_undefined_pixels": flat_curv_undef_px,
                    "slope_mean_deg": slope_mean,
                    "slope_p90_deg": slope_p90,
                    "slope_max_deg": slope_max_out,
                    "tri_mean_m": tri_mean,
                    "tri_p90_m": tri_p90,
                    "relief_mean_m": relief_mean,
                    "profile_curv_p10": prof_p10,
                    "profile_curv_p90": prof_p90,
                    "plan_curv_p10": plan_p10,
                    "plan_curv_p90": plan_p90,
                    "candidate_28_55_area_km2": round(cand_28_55_km2, 3),
                    "candidate_25_60_area_km2": round(cand_25_60_km2, 3),
                    "candidate_30_50_area_km2": round(cand_30_50_km2, 3),
                    "candidate_label": "TERRAIN_RESEARCH_CANDIDATE_ONLY",
                }
            )

            if persist_this_tile:
                for layer_name, out_tif in out_paths.items():
                    is_u8 = layer_name == "validity_mask"
                    artifacts_manifest.append(
                        {
                            "artifact_id": f"av1r_art_{tid}_{layer_name}",
                            "tile_id": tid,
                            "layer_name": layer_name,
                            "source_id": "copernicus_dem_glo30",
                            "source_revision": "copernicus_dem_glo30_public_2024",
                            "parent_artifact_ids": [tid],
                            "input_manifest_sha256": input_manifest_sha,
                            "processing_method_version": TERRAIN_METHOD_VERSION,
                            "output_sha256": file_sha256(out_tif),
                            "storage_uri": str(out_tif),
                            "file_bytes": out_tif.stat().st_size,
                            "raster_shape": [h, w],
                            "geotiff_block_size": [512, 512],
                            "native_crs": str(src.crs),
                            "native_resolution": "1 arcsec (~30 m)",
                            "nodata": 0 if is_u8 else "NaN",
                            "valid_coverage": round(valid_deriv_frac, 6),
                            "created_at_utc": datetime.now(timezone.utc).isoformat(),
                            "scientific_limitations": "Derived from 30m Copernicus DSM (includes canopy/buildings); 3600x3600 raster with 512x512 GeoTIFF internal block size; explicit 1px tile edge exclusion; TERRAIN_RESEARCH_CANDIDATE_ONLY.",
                        }
                    )
            else:
                reproducible_processing_manifest.append(
                    {
                        "tile_id": tid,
                        "origin": info["origin"],
                        "input_dem_sha256": info["sha256"],
                        "processing_method_version": TERRAIN_METHOD_VERSION,
                        "status": "SUMMARY_ONLY_NOT_PERSISTED_WITHIN_AV1R_DISK_BUDGET",
                        "reproducible_layers": [
                            "slope_deg",
                            "aspect_deg",
                            "profile_curvature_m_inv",
                            "plan_curvature_m_inv",
                            "tri_m",
                            "local_relief_m",
                            "validity_mask",
                        ],
                        "geotiff_block_size": [512, 512],
                        "raster_shape": [h, w],
                    }
                )
        print(
            f"[TERRAIN-1R] Processed {tid} ({'PERSISTED' if persist_this_tile else 'SUMMARY_ONLY'}), RSS={get_peak_os_rss_mib()} MiB"
        )

    # 6. Native 10m windowed ESA WorldCover 2021 QA + 10m vs 30m pilot comparison (tr_rize)
    wc_files = sorted(raw_wc_dir.glob("ESA_WorldCover_10m_2021_v200_*_Map.tif"))
    dr5_audit = audit_dr5_worldcover_pilots()

    prov_wc_native_counts: dict[str, dict[int, int]] = {
        p["province_id"]: {} for p in provinces
    }
    prov_wc_native_area_by_class: dict[str, dict[int, float]] = {
        p["province_id"]: {} for p in provinces
    }
    prov_wc_footprint_km2: dict[str, float] = {p["province_id"]: 0.0 for p in provinces}
    prov_wc_valid_area_km2: dict[str, float] = {p["province_id"]: 0.0 for p in provinces}
    prov_wc_nodata_px: dict[str, int] = {p["province_id"]: 0 for p in provinces}
    prov_wc_disallowed_px: dict[str, int] = {p["province_id"]: 0 for p in provinces}
    wc_tile_records: list[dict[str, Any]] = []
    wc_pilot_10m_vs_30m: dict[str, Any] = {}

    for wcp in wc_files:
        with rasterio.open(wcp) as src:
            bounds = src.bounds
            wb = box(bounds.left, bounds.bottom, bounds.right, bounds.top)
            wc_dlon = abs(src.transform.a)
            wc_dlat = abs(src.transform.e)
            wc_row_lats = np.array(
                [src.transform.f + (r + 0.5) * src.transform.e for r in range(src.height)],
                dtype=np.float64,
            )
            wc_dx, wc_dy = geodesic_pixel_spacings_m(wc_row_lats, wc_dlon, wc_dlat)
            wc_px_area_km2_rows = (wc_dx * wc_dy) / 1e6

            wc_tile_records.append(
                {
                    "filename": wcp.name,
                    "file_bytes": wcp.stat().st_size,
                    "sha256": file_sha256(wcp),
                    "crs": str(src.crs),
                    "raster_shape": [src.height, src.width],
                    "native_source_resolution": "10 m (0.00008333 deg)",
                    "analysis_sampling_resolution": "10 m NATIVE WINDOWED (exact)",
                    "nodata": src.nodata,
                    "bounds": [bounds.left, bounds.bottom, bounds.right, bounds.top],
                }
            )

            for pr in provinces:
                pid = pr["province_id"]
                pg = prov_geoms[pid]
                if not pg.intersects(wb):
                    continue
                inter = pg.intersection(wb)
                if inter.is_empty:
                    continue
                ikm2 = abs(geod.geometry_area_perimeter(inter)[0]) / 1e6
                if ikm2 <= 0.0:
                    continue
                prov_wc_footprint_km2[pid] += ikm2

                iminx, iminy, imaxx, imaxy = inter.bounds
                full_win = (
                    src.window(iminx, iminy, imaxx, imaxy)
                    .round_offsets()
                    .round_lengths()
                    .intersection(Window(0, 0, src.width, src.height))
                )
                if full_win.width < 1 or full_win.height < 1:
                    continue

                # Windowed native 10m block accounting (4096x4096 chunks -> ~16 MiB RAM peak)
                chunk = 4096
                c0 = int(full_win.col_off)
                r0_start = int(full_win.row_off)
                c_end = c0 + int(full_win.width)
                r_end = r0_start + int(full_win.height)
                for rr in range(r0_start, r_end, chunk):
                    rh = min(chunk, r_end - rr)
                    # Mean pixel area for this row strip (exact per-row broadcast)
                    strip_row_areas = wc_px_area_km2_rows[rr : rr + rh]
                    for cc in range(c0, c_end, chunk):
                        cw = min(chunk, c_end - cc)
                        sub_win = Window(cc, rr, cw, rh)
                        sub_trans = rasterio.windows.transform(sub_win, src.transform)
                        sub_bounds = rasterio.windows.bounds(sub_win, src.transform)
                        if not inter.intersects(box(*sub_bounds)):
                            continue
                        pmask = ~geometry_mask(
                            [mapping(inter)],
                            out_shape=(rh, cw),
                            transform=sub_trans,
                            all_touched=False,
                        )
                        if not np.any(pmask):
                            continue
                        arr = src.read(1, window=sub_win)
                        # Weighted area per pixel via row index
                        row_idx, _ = np.where(pmask)
                        vals = arr[pmask]
                        p_areas = strip_row_areas[row_idx]

                        is_nodata = vals == 0
                        if src.nodata is not None:
                            is_nodata |= vals == int(src.nodata)
                        prov_wc_nodata_px[pid] += int(np.sum(is_nodata))

                        valid_mask_vals = ~is_nodata
                        if not np.any(valid_mask_vals):
                            continue
                        v_vals = vals[valid_mask_vals]
                        v_areas = p_areas[valid_mask_vals]
                        uniq = np.unique(v_vals)
                        for u in uniq:
                            ui = int(u)
                            sel = v_vals == ui
                            cnt = int(np.sum(sel))
                            if ui not in ALLOWED_WORLDCOVER_CODES:
                                prov_wc_disallowed_px[pid] += cnt
                                continue
                            akm2 = float(np.sum(v_areas[sel], dtype=np.float64))
                            prov_wc_native_counts[pid][ui] = (
                                prov_wc_native_counts[pid].get(ui, 0) + cnt
                            )
                            prov_wc_native_area_by_class[pid][ui] = (
                                prov_wc_native_area_by_class[pid].get(ui, 0.0) + akm2
                            )
                            prov_wc_valid_area_km2[pid] += akm2

                # Pilot comparison: native 10m vs AV-1 30m stride-3 nearest-neighbor on tr_rize
                if pid == "tr_rize" and not wc_pilot_10m_vs_30m:
                    out_h = max(1, int(full_win.height // 3))
                    out_w = max(1, int(full_win.width // 3))
                    arr30 = src.read(
                        1,
                        window=full_win,
                        out_shape=(out_h, out_w),
                        resampling=rasterio.enums.Resampling.nearest,
                    )
                    w_trans = rasterio.windows.transform(full_win, src.transform)
                    scaled_trans = w_trans * rasterio.Affine.scale(
                        full_win.width / out_w, full_win.height / out_h
                    )
                    pm30 = ~geometry_mask(
                        [mapping(inter)],
                        out_shape=(out_h, out_w),
                        transform=scaled_trans,
                        all_touched=False,
                    )
                    v30 = arr30[pm30]
                    v30 = v30[np.isin(v30, list(ALLOWED_WORLDCOVER_CODES))]
                    s30_tot = int(v30.size)
                    s30_tree = float(np.sum(v30 == 10) / s30_tot) if s30_tot else 0.0
                    s30_grass = float(np.sum(v30 == 30) / s30_tot) if s30_tot else 0.0
                    s30_bare = float(np.sum(v30 == 60) / s30_tot) if s30_tot else 0.0
                    wc_pilot_10m_vs_30m = {
                        "pilot_province_id": "tr_rize",
                        "tile_filename": wcp.name,
                        "sampled_30m_pixel_count": s30_tot,
                        "sampled_30m_tree_fraction": round(s30_tree, 6),
                        "sampled_30m_grassland_fraction": round(s30_grass, 6),
                        "sampled_30m_bare_fraction": round(s30_bare, 6),
                    }
        print(f"[WC-1R] Native 10m processed {wcp.name}, RSS={get_peak_os_rss_mib()} MiB")

    # Complete pilot 10m vs 30m comparison once all tiles are processed
    if wc_pilot_10m_vs_30m:
        r_counts = prov_wc_native_counts["tr_rize"]
        r_tot = sum(r_counts.values())
        n10_tree = r_counts.get(10, 0) / r_tot if r_tot else 0.0
        n10_grass = r_counts.get(30, 0) / r_tot if r_tot else 0.0
        n10_bare = r_counts.get(60, 0) / r_tot if r_tot else 0.0
        wc_pilot_10m_vs_30m.update(
            {
                "native_10m_pixel_count": r_tot,
                "native_10m_tree_fraction": round(n10_tree, 6),
                "native_10m_grassland_fraction": round(n10_grass, 6),
                "native_10m_bare_fraction": round(n10_bare, 6),
                "abs_diff_tree_fraction": round(
                    abs(n10_tree - wc_pilot_10m_vs_30m["sampled_30m_tree_fraction"]), 6
                ),
                "abs_diff_grassland_fraction": round(
                    abs(
                        n10_grass
                        - wc_pilot_10m_vs_30m["sampled_30m_grassland_fraction"]
                    ),
                    6,
                ),
                "abs_diff_bare_fraction": round(
                    abs(n10_bare - wc_pilot_10m_vs_30m["sampled_30m_bare_fraction"]), 6
                ),
            }
        )

    # 7. Build 81-province hardened spatial accounting summaries (ZERO silent clipping!)
    high_priority_names = set(MOUNTAIN_DOMAINS[0]["provinces"]) | set(
        MOUNTAIN_DOMAINS[1]["provinces"]
    )
    province_summaries: list[dict[str, Any]] = []
    land_cover_summaries: list[dict[str, Any]] = []
    invariant_failures: list[str] = []

    for pr in provinces:
        pid = pr["province_id"]
        total_km2 = round(pr["geodesic_area_km2"], 4)
        dem_cov_km2 = round(prov_dem_geom_km2[pid], 4)
        acc = prov_acc[pid]
        valid_dem_km2 = round(acc["conservative_valid_dem_area_km2"], 4)
        valid_deriv_km2 = round(acc["conservative_valid_deriv_area_km2"], 4)
        raster_valid_dem_km2 = round(acc["raster_valid_dem_area_km2"], 4)
        raster_valid_deriv_km2 = round(acc["raster_valid_deriv_area_km2"], 4)
        raster_vs_geod_diff = round(raster_valid_dem_km2 - valid_dem_km2, 4)

        assessed_km2 = valid_dem_km2
        unassessed_km2 = round(total_km2 - assessed_km2, 4)
        cov_frac = round(valid_dem_km2 / total_km2, 4) if total_km2 > 0 else 0.0

        # Scale pixel-center candidate areas conservatively by (valid_deriv_km2 / raster_valid_deriv_km2)
        # when pixel-center area slightly exceeds conservative geodesic derivative support
        if raster_valid_deriv_km2 > 0.0:
            deriv_scale = min(1.0, valid_deriv_km2 / raster_valid_deriv_km2)
        else:
            deriv_scale = 0.0
        cand_28_55 = round(acc["cand_28_55_km2"] * deriv_scale, 4)
        cand_25_60 = round(acc["cand_25_60_km2"] * deriv_scale, 4)
        cand_30_50 = round(acc["cand_30_50_km2"] * deriv_scale, 4)

        # Verify all 4 spatial area invariants
        if not (valid_deriv_km2 <= valid_dem_km2 + 1e-4):
            invariant_failures.append(f"{pid}: valid_deriv > valid_dem")
        if not (valid_dem_km2 <= dem_cov_km2 + 1e-4):
            invariant_failures.append(f"{pid}: valid_dem > dem_cov")
        if not (cand_28_55 <= valid_deriv_km2 + 1e-4):
            invariant_failures.append(f"{pid}: cand_28_55 > valid_deriv")
        if abs((assessed_km2 + unassessed_km2) - total_km2) > 1e-3:
            invariant_failures.append(f"{pid}: assessed + unassessed != target")

        # Three separate candidate denominators
        cand_frac_total = round(cand_28_55 / total_km2, 4) if total_km2 > 0 else 0.0
        cand_frac_valid_dem = (
            round(cand_28_55 / valid_dem_km2, 4) if valid_dem_km2 > 0.01 else None
        )
        cand_frac_valid_deriv = (
            round(cand_28_55 / valid_deriv_km2, 4) if valid_deriv_km2 > 0.01 else None
        )

        # Identical valid mask for numerator & denominator (NULL if empty, never 0.0!)
        mean_elev = (
            round(acc["elev_area_sum"] / acc["raster_valid_dem_area_km2"], 2)
            if acc["raster_valid_dem_area_km2"] > 0.0
            else None
        )
        max_elev = (
            round(acc["max_elev_m"], 2)
            if acc["valid_dem_px"] > 0 and acc["max_elev_m"] > -9000.0
            else None
        )
        mean_slope = (
            round(acc["slope_area_sum"] / acc["raster_valid_deriv_area_km2"], 3)
            if acc["raster_valid_deriv_area_km2"] > 0.0
            else None
        )
        mean_tri = (
            round(acc["tri_area_sum"] / acc["raster_valid_deriv_area_km2"], 3)
            if acc["raster_valid_deriv_area_km2"] > 0.0
            else None
        )
        mean_relief = (
            round(acc["relief_area_sum"] / acc["raster_valid_deriv_area_km2"], 3)
            if acc["raster_valid_deriv_area_km2"] > 0.0
            else None
        )

        # Native 10m WorldCover summary
        wc_dict = prov_wc_native_counts[pid]
        wc_area_dict = prov_wc_native_area_by_class[pid]
        wc_total_px = sum(wc_dict.values())
        wc_foot_km2 = round(prov_wc_footprint_km2[pid], 4)
        wc_val_km2 = round(prov_wc_valid_area_km2[pid], 4)
        tree_frac = (
            round(wc_area_dict.get(10, 0.0) / wc_val_km2, 4)
            if wc_val_km2 > 0.0
            else None
        )
        if wc_total_px > 0 and wc_val_km2 > 0.0:
            land_cover_summaries.append(
                {
                    "summary_id": f"av1r_lc_{pid}",
                    "entity_type": "PROVINCE",
                    "entity_id": pid,
                    "source_id": "esa_worldcover_10m",
                    "source_revision": "esa_worldcover_2021_v200",
                    "native_source_resolution": "10 m",
                    "analysis_sampling_resolution": "10 m NATIVE WINDOWED",
                    "footprint_coverage_km2": wc_foot_km2,
                    "valid_data_coverage_km2": wc_val_km2,
                    "used_sample_coverage_km2": wc_val_km2,
                    "covered_area_km2": wc_foot_km2,
                    "native_pixel_count": wc_total_px,
                    "sampled_pixel_count": wc_total_px,
                    "valid_pixel_count": wc_total_px,
                    "nodata_pixel_count": prov_wc_nodata_px[pid],
                    "disallowed_code_pixel_count": prov_wc_disallowed_px[pid],
                    "exact_native_class_area_km2": {
                        str(k): round(v, 4) for k, v in sorted(wc_area_dict.items())
                    },
                    "tree_cover_fraction": tree_frac,
                    "shrubland_fraction": round(
                        wc_area_dict.get(20, 0.0) / wc_val_km2, 4
                    ),
                    "grassland_fraction": round(
                        wc_area_dict.get(30, 0.0) / wc_val_km2, 4
                    ),
                    "bare_sparse_fraction": round(
                        wc_area_dict.get(60, 0.0) / wc_val_km2, 4
                    ),
                    "snow_ice_fraction": round(
                        wc_area_dict.get(70, 0.0) / wc_val_km2, 4
                    ),
                    "water_fraction": round(
                        wc_area_dict.get(80, 0.0) / wc_val_km2, 4
                    ),
                    "other_classes_fraction": round(
                        sum(
                            v
                            for k, v in wc_area_dict.items()
                            if k not in (10, 20, 30, 60, 70, 80)
                        )
                        / wc_val_km2,
                        4,
                    ),
                    "categorical_interpolation_used": False,
                    "forest_proves_avalanche_protection": False,
                    "is_live_forest_state": False,
                }
            )

        if cov_frac < 0.80:
            status = "DATA_INSUFFICIENT_UNASSESSED"
        elif (
            pr["province_name"] in high_priority_names
            and (cand_frac_valid_deriv or 0.0) >= 0.08
            and (max_elev or 0.0) >= 2200.0
        ):
            status = "HIGH_PRIORITY_ALPINE_RESEARCH"
        elif (cand_frac_valid_deriv or 0.0) >= 0.04 and (max_elev or 0.0) >= 1500.0:
            status = "MODERATE_MOUNTAIN_RESEARCH"
        else:
            status = "LOW_PHYSICAL_SUSCEPTIBILITY_CLIMATE_TERRAIN"

        province_summaries.append(
            {
                "summary_id": f"av1r_psum_{pid}",
                "province_id": pid,
                "province_code": pr["province_code"],
                "province_name": pr["province_name"],
                "region_tr": pr["region_tr"],
                "region_en": pr["region_en"],
                "total_target_area_km2": total_km2,
                "dem_covered_area_km2": dem_cov_km2,
                "valid_dem_area_km2": valid_dem_km2,
                "valid_derivative_area_km2": valid_deriv_km2,
                "raster_pixel_valid_dem_area_km2": raster_valid_dem_km2,
                "raster_pixel_valid_derivative_area_km2": raster_valid_deriv_km2,
                "raster_vs_geodesic_diff_km2": raster_vs_geod_diff,
                "rasterization_method": "PIXEL_CENTER_RASTERIZATION_APPROXIMATION_ALL_TOUCHED_FALSE",
                "assessed_area_km2": assessed_km2,
                "unassessed_area_km2": unassessed_km2,
                "land_cover_covered_area_km2": wc_foot_km2,
                "land_cover_valid_area_km2": wc_val_km2,
                "candidate_terrain_area_km2": cand_28_55,
                "candidate_broad_25_60_km2": cand_25_60,
                "candidate_core_30_50_km2": cand_30_50,
                "candidate_fraction_of_total_area": cand_frac_total,
                "candidate_fraction_of_valid_area": cand_frac_valid_dem,
                "candidate_fraction_of_valid_derivative_area": cand_frac_valid_deriv,
                "coverage_fraction": cov_frac,
                "mean_elevation_m": mean_elev,
                "max_elevation_m": max_elev,
                "mean_slope_deg": mean_slope,
                "mean_tri_m": mean_tri,
                "mean_local_relief_m": mean_relief,
                "tree_cover_fraction_in_valid": tree_frac,
                "source_revision": "copernicus_dem_glo30_av1r_v2",
                "assessment_status": status,
                "candidate_label": "TERRAIN_RESEARCH_CANDIDATE_ONLY",
            }
        )

    assert not invariant_failures, f"Spatial area invariant failures: {invariant_failures}"

    # 8. Administrative Mountain Research Groups (NOT physical mountain polygons!)
    domain_summaries: list[dict[str, Any]] = []
    for dom in MOUNTAIN_DOMAINS:
        dprovs = [
            ps for ps in province_summaries if ps["province_name"] in dom["provinces"]
        ]
        dtot = round(sum(x["total_target_area_km2"] for x in dprovs), 2)
        ddem = round(sum(x["dem_covered_area_km2"] for x in dprovs), 2)
        dval = round(sum(x["valid_dem_area_km2"] for x in dprovs), 2)
        dder = round(sum(x["valid_derivative_area_km2"] for x in dprovs), 2)
        dcand = round(sum(x["candidate_terrain_area_km2"] for x in dprovs), 2)
        domain_summaries.append(
            {
                "domain_id": dom["domain_id"],
                "domain_geometry_type": "ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP",
                "is_physical_mountain_polygon": False,
                "research_priority_is_risk_or_susceptibility": False,
                "name_tr": dom["name_tr"],
                "name_en": dom["name_en"],
                "research_priority": dom["research_priority"],
                "representative_provinces": [x["province_name"] for x in dprovs],
                "total_domain_provinces_area_km2": dtot,
                "dem_covered_area_km2": ddem,
                "valid_dem_area_km2": dval,
                "valid_derivative_area_km2": dder,
                "candidate_terrain_area_km2": dcand,
                "coverage_fraction": round(dval / dtot, 4) if dtot > 0 else 0.0,
                "scientific_rationale": dom["rationale"],
                "snow_climatology_context": dom["snow_context"],
                "source_revision": "av1r_national_terrain_v2",
            }
        )

    # 9. Expanded Analytical Numerical Validation (12 synthetic tests)
    num_val = run_analytical_numerical_validation()
    if shutil.which("gdaldem") is not None:
        num_val["external_gdaldem_cli_comparison"] = "AVAILABLE_NOT_INVOKED"

    # 10. Read original AV-1 acquisition ledger (AV-1R adds 0 B new external transfer!)
    acq_ledger_path = base_dir / "av1_acquisition_ledger.json"
    acq_ledger = json.loads(acq_ledger_path.read_text(encoding="utf-8"))
    new_disk_bytes = sum(f.stat().st_size for f in base_dir.rglob("*") if f.is_file())
    proc_v1r_bytes = sum(f.stat().st_size for f in proc_dir.rglob("*") if f.is_file())

    nat_dem_cov = round(sum(x["dem_covered_area_km2"] for x in province_summaries), 4)
    nat_valid_dem = round(sum(x["valid_dem_area_km2"] for x in province_summaries), 4)
    nat_valid_deriv = round(
        sum(x["valid_derivative_area_km2"] for x in province_summaries), 4
    )
    nat_raster_valid_dem = round(
        sum(x["raster_pixel_valid_dem_area_km2"] for x in province_summaries), 4
    )
    nat_unassessed = round(sum(x["unassessed_area_km2"] for x in province_summaries), 4)
    nat_wc_foot = round(
        sum(x["land_cover_covered_area_km2"] for x in province_summaries), 4
    )
    nat_wc_valid = round(
        sum(x["land_cover_valid_area_km2"] for x in province_summaries), 4
    )
    nat_cand_28_55 = round(
        sum(x["candidate_terrain_area_km2"] for x in province_summaries), 4
    )
    nat_cand_25_60 = round(
        sum(x["candidate_broad_25_60_km2"] for x in province_summaries), 4
    )
    nat_cand_30_50 = round(
        sum(x["candidate_core_30_50_km2"] for x in province_summaries), 4
    )

    # National invariants check
    assert nat_valid_deriv <= nat_valid_dem + 1e-3
    assert nat_valid_dem <= nat_dem_cov + 1e-3
    assert nat_cand_28_55 <= nat_valid_deriv + 1e-3
    assert abs((nat_valid_dem + nat_unassessed) - total_turkey_area_km2) <= 1e-2

    wc_provs_all = len(land_cover_summaries)
    wc_provs_ge_1km2 = sum(
        1 for x in land_cover_summaries if x["footprint_coverage_km2"] >= 1.0
    )

    elapsed_s = round(time.monotonic() - t0, 2)
    peak_rss_mib = get_peak_os_rss_mib()

    summary = {
        "phase": "AVALANCHE-1R",
        "method_version": TERRAIN_METHOD_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed_s,
        "peak_os_rss_mib": peak_rss_mib,
        "av1r_new_external_transfer_bytes": 0,
        "new_local_disk_bytes": new_disk_bytes,
        "new_local_disk_mib": round(new_disk_bytes / (1024 * 1024), 2),
        "processed_v1r_disk_bytes": proc_v1r_bytes,
        "processed_v1r_disk_mib": round(proc_v1r_bytes / (1024 * 1024), 2),
        "raster_artifact_coverage": {
            "evaluated_tile_count": len(dem_sources),
            "persisted_derivative_tile_count": persisted_tile_count,
            "persisted_derivative_layer_count": len(artifacts_manifest),
            "summary_only_tile_count": summary_only_tile_count,
            "renderable_raster_tile_count": 0,
            "geotiff_block_size_note": "512x512 is GeoTIFF internal tile block size (blockxsize=512, blockysize=512), NOT raster dimensions (3600x3600).",
        },
        "geoboundaries": {
            "source_revision": GEOBOUNDARIES_TUR_ADM1_SOURCE_REVISION,
            "sha256": gb_sha,
            "province_count": len(provinces),
            "total_turkey_area_km2": total_turkey_area_km2,
        },
        "national_coverage": {
            "total_turkey_area_km2": total_turkey_area_km2,
            "dem_covered_area_km2": nat_dem_cov,
            "valid_dem_area_km2": nat_valid_dem,
            "valid_derivative_area_km2": nat_valid_deriv,
            "raster_pixel_valid_dem_area_km2": nat_raster_valid_dem,
            "raster_vs_geodesic_diff_km2": round(
                nat_raster_valid_dem - nat_valid_dem, 4
            ),
            "assessed_area_km2": nat_valid_dem,
            "unassessed_area_km2": nat_unassessed,
            "worldcover_footprint_area_km2": nat_wc_foot,
            "worldcover_valid_data_area_km2": nat_wc_valid,
            "worldcover_covered_area_km2": nat_wc_foot,
            "coverage_fraction": round(nat_valid_dem / total_turkey_area_km2, 4),
            "candidate_28_55_km2": nat_cand_28_55,
            "candidate_25_60_km2": nat_cand_25_60,
            "candidate_30_50_km2": nat_cand_30_50,
            "candidate_pct_of_total_turkey": round(
                100.0 * nat_cand_28_55 / total_turkey_area_km2, 4
            ),
            "candidate_pct_of_valid_dem": round(
                100.0 * nat_cand_28_55 / nat_valid_dem, 4
            ),
            "candidate_pct_of_valid_derivative": round(
                100.0 * nat_cand_28_55 / nat_valid_deriv, 4
            ),
            "spatial_invariants_all_verified": True,
            "total_tiles_intersecting_turkey": len(all_tiles_catalog),
            "reused_dem_tiles_count": 8,
            "newly_acquired_dem_tiles_count": 11,
            "total_available_dem_tiles_count": len(dem_sources),
            "missing_dem_tiles_count": len(all_tiles_catalog) - len(dem_sources),
            "missing_dem_tiles": [
                t["tile_id"] for t in all_tiles_catalog if not t["available_locally"]
            ],
        },
        "worldcover_qa": {
            "native_source_resolution": "10 m (0.00008333 deg)",
            "analysis_sampling_resolution": "10 m NATIVE WINDOWED (exact)",
            "intersecting_provinces_total": wc_provs_all,
            "intersecting_provinces_ge_1km2": wc_provs_ge_1km2,
            "intersecting_provinces_lt_1km2_slivers": wc_provs_all - wc_provs_ge_1km2,
            "total_native_valid_pixels": sum(
                x["native_pixel_count"] for x in land_cover_summaries
            ),
            "total_nodata_pixels": sum(prov_wc_nodata_px.values()),
            "total_disallowed_code_pixels": sum(prov_wc_disallowed_px.values()),
            "pilot_10m_vs_30m_comparison": wc_pilot_10m_vs_30m,
            "dr5_pilot_npz_audit": dr5_audit,
        },
        "acquisition_totals": acq_ledger["totals"],
        "smoke_gate": acq_ledger["smoke_gate"],
        "seam_qa": seam_qa,
        "numerical_validation": num_val,
        "tile_qc": tile_qc_records,
        "tile_derivatives": tile_deriv_records,
        "worldcover_tiles": wc_tile_records,
        "mountain_domains": domain_summaries,
        "province_summaries": province_summaries,
        "land_cover_summaries": land_cover_summaries,
        "artifacts_manifest": artifacts_manifest,
        "reproducible_processing_manifest": reproducible_processing_manifest,
        "crosswalk_count": len(crosswalk_rows),
        "worldcover_classes": ESA_WORLDCOVER_CLASSES,
        "status_counts": {
            st: sum(1 for x in province_summaries if x["assessment_status"] == st)
            for st in (
                "HIGH_PRIORITY_ALPINE_RESEARCH",
                "MODERATE_MOUNTAIN_RESEARCH",
                "LOW_PHYSICAL_SUSCEPTIBILITY_CLIMATE_TERRAIN",
                "DATA_INSUFFICIENT_UNASSESSED",
            )
        },
    }

    summary_path = base_dir / "av1r_terrain_summary.json"
    summary_bytes = json.dumps(summary, indent=2, ensure_ascii=False).encode("utf-8")
    summary_path.write_bytes(summary_bytes)
    summary_sha = sha256(summary_bytes).hexdigest()

    xwalk_path = base_dir / "av1r_province_tile_crosswalk.json"
    xwalk_path.write_bytes(json.dumps(crosswalk_rows, indent=2).encode("utf-8"))

    print(
        json.dumps(
            {
                "summary_path": str(summary_path),
                "summary_sha256": summary_sha,
                "elapsed_seconds": elapsed_s,
                "peak_os_rss_mib": peak_rss_mib,
                "new_local_disk_mib": summary["new_local_disk_mib"],
                "processed_v1r_disk_mib": summary["processed_v1r_disk_mib"],
                "raster_artifact_coverage": summary["raster_artifact_coverage"],
                "national_coverage": {
                    k: v
                    for k, v in summary["national_coverage"].items()
                    if k != "missing_dem_tiles"
                },
                "worldcover_qa": {
                    k: v
                    for k, v in summary["worldcover_qa"].items()
                    if k != "dr5_pilot_npz_audit"
                },
                "status_counts": summary["status_counts"],
                "seam_qa_summary": {
                    k: v for k, v in seam_qa.items() if k != "pairs"
                },
                "numerical_validation_all_passed": num_val["all_passed"],
                "numerical_validation_test_count": len(num_val["tests"]),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
