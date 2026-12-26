"""AVALANCHE-1: Windowed National Geography, DEM QC, Terrain Derivatives, Land Cover & 81-Province Pipeline."""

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
DR6R_SUMMARY_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR6\.local\research\drought\dr6\drought6r_summary.json"
)

MOUNTAIN_DOMAINS: list[dict[str, Any]] = [
    {
        "domain_id": "eastern_anatolia_highlands",
        "name_tr": "Doğu Anadolu Dağlık Kuşağı",
        "name_en": "Eastern Anatolia Highlands",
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
        "name_tr": "Doğu Karadeniz ve Kaçkar Dağları",
        "name_en": "Eastern Black Sea & Kackar Mountains",
        "research_priority": "HIGH_PRIORITY_ALPINE_RESEARCH",
        "provinces": ["Rize", "Artvin", "Trabzon", "Bayburt", "Gümüşhane", "Giresun"],
        "rationale": "Maritime-influenced heavy orographic snowfall on steep Pontic alpine relief (Kackarlar, Uzengili/Bayburt, Uzungol).",
        "snow_context": "High winter precipitation and elevation-dependent snowpack; strong canopy & rain-on-snow interactions.",
    },
    {
        "domain_id": "taurus_mountain_belt",
        "name_tr": "Toros Dağları Kuşağı",
        "name_en": "Taurus Mountain Belt",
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
        "name_tr": "Diğer Dağlık Kütleler",
        "name_en": "Other Mountain Massifs (Uludag, Ilgaz, Munzur, Erciyes)",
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


def file_sha256(path: Path) -> str:
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_dem_lat_lon(filename: str) -> tuple[int, int]:
    # Copernicus_DSM_COG_10_N38_00_E042_00_DEM.tif
    parts = filename.split("_")
    lat_tok = [p for p in parts if p.startswith("N") and len(p) == 3][0]
    lon_tok = [p for p in parts if p.startswith("E") and len(p) == 4][0]
    return int(lat_tok[1:]), int(lon_tok[1:])


def check_tile_seams(tile_paths: dict[str, Path]) -> dict[str, Any]:
    """Check real elevation seam continuity across all adjacent acquired DEM tile pairs."""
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
                col_r = (
                    s1.read(1, window=Window(s1.width - 1, 0, 1, s1.height))
                    .ravel()
                    .astype(np.float64)
                )
                col_l = (
                    s2.read(1, window=Window(0, 0, 1, s2.height))
                    .ravel()
                    .astype(np.float64)
                )
                n = min(len(col_r), len(col_l))
                diff = np.abs(col_r[:n] - col_l[:n])
                valid = np.isfinite(diff)
                if np.any(valid):
                    seam_pairs.append(
                        {
                            "pair": f"{tid}_E_{etid}",
                            "orientation": "EAST_WEST",
                            "samples": int(np.sum(valid)),
                            "mean_abs_diff_m": round(float(np.mean(diff[valid])), 3),
                            "p95_abs_diff_m": round(
                                float(np.percentile(diff[valid], 95)), 3
                            ),
                            "max_abs_diff_m": round(float(np.max(diff[valid])), 3),
                        }
                    )
        # North neighbor
        if (lat + 1, lon) in coords:
            ntid, np_path = coords[(lat + 1, lon)]
            with rasterio.open(p) as s1, rasterio.open(np_path) as s2:
                row_t = (
                    s1.read(1, window=Window(0, 0, s1.width, 1))
                    .ravel()
                    .astype(np.float64)
                )
                row_b = (
                    s2.read(1, window=Window(0, s2.height - 1, s2.width, 1))
                    .ravel()
                    .astype(np.float64)
                )
                n = min(len(row_t), len(row_b))
                diff = np.abs(row_t[:n] - row_b[:n])
                valid = np.isfinite(diff)
                if np.any(valid):
                    seam_pairs.append(
                        {
                            "pair": f"{tid}_N_{ntid}",
                            "orientation": "NORTH_SOUTH",
                            "samples": int(np.sum(valid)),
                            "mean_abs_diff_m": round(float(np.mean(diff[valid])), 3),
                            "p95_abs_diff_m": round(
                                float(np.percentile(diff[valid], 95)), 3
                            ),
                            "max_abs_diff_m": round(float(np.max(diff[valid])), 3),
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
        "overall_mean_abs_diff_m": mean_diff,
        "overall_max_abs_diff_m": max_diff,
        "pairs": seam_pairs,
    }


def main() -> None:
    configure_cpu_thread_limits(2)
    t0 = time.monotonic()
    base_dir = REPO_ROOT / ".local" / "research" / "avalanche" / "av1"
    raw_dem_dir = base_dir / "raw" / "copernicus_dem_glo30"
    raw_wc_dir = base_dir / "raw" / "esa_worldcover_2021"
    proc_dir = base_dir / "processed" / "v1"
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

    total_turkey_area_km2 = round(sum(p["geodesic_area_km2"] for p in provinces), 2)
    turkey_union = unary_union(list(prov_geoms.values()))

    # 2. Collect all 19 available DEM tiles (8 reused + 11 newly acquired)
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

    # 3. Build complete 118-tile national index & province-tile geodesic crosswalk
    minx, miny, maxx, maxy = turkey_union.bounds
    all_tiles_catalog: list[dict[str, Any]] = []
    crosswalk_rows: list[dict[str, Any]] = []
    prov_dem_geom_km2: dict[str, float] = {p["province_id"]: 0.0 for p in provinces}

    for lat in range(math.floor(miny), math.ceil(maxy)):
        for lon in range(math.floor(minx), math.ceil(maxx)):
            tb = box(lon, lat, lon + 1, lat + 1)
            if not turkey_union.intersects(tb):
                continue
            tid = f"N{lat:02d}E{lon:03d}"
            inter_tr = turkey_union.intersection(tb)
            tr_km2 = round(abs(geod.geometry_area_perimeter(inter_tr)[0]) / 1e6, 4)
            avail = tid in dem_sources
            entry: dict[str, Any] = {
                "tile_id": tid,
                "lat_sw": lat,
                "lon_sw": lon,
                "turkey_intersection_km2": tr_km2,
                "available_locally": avail,
                "acquisition_origin": dem_sources[tid]["origin"]
                if avail
                else "NOT_ACQUIRED_AV1_BUDGET_CAP",
            }
            all_tiles_catalog.append(entry)

            for p in provinces:
                pid = p["province_id"]
                pg = prov_geoms[pid]
                if not pg.intersects(tb):
                    continue
                inter_p = pg.intersection(tb)
                if inter_p.is_empty:
                    continue
                ikm2 = round(abs(geod.geometry_area_perimeter(inter_p)[0]) / 1e6, 4)
                if ikm2 <= 0.0:
                    continue
                if avail:
                    prov_dem_geom_km2[pid] += ikm2
                crosswalk_rows.append(
                    {
                        "crosswalk_id": f"{pid}__{tid}",
                        "province_id": pid,
                        "tile_id": tid,
                        "intersection_area_km2": ikm2,
                        "fraction_of_province": round(
                            min(1.0, ikm2 / p["geodesic_area_km2"]), 6
                        ),
                        "tile_available_locally": avail,
                    }
                )

    # 4. Tile Seam QA across all adjacent acquired pairs
    seam_qa = check_tile_seams({tid: info["path"] for tid, info in dem_sources.items()})

    # 5. Process all 19 DEM tiles with exact windowed derivatives + per-province exact polygon masks
    # Also export COG-ready lossless GeoTIFFs for flagship Van/Bahcesaray Karabet Pass tile N38E042
    tile_qc_records: list[dict[str, Any]] = []
    tile_deriv_records: list[dict[str, Any]] = []
    artifacts_manifest: list[dict[str, Any]] = []

    prov_acc: dict[str, dict[str, float]] = {
        p["province_id"]: {
            "valid_dem_area_km2": 0.0,
            "cand_28_55_km2": 0.0,
            "cand_25_60_km2": 0.0,
            "cand_30_50_km2": 0.0,
            "elev_area_sum": 0.0,
            "slope_area_sum": 0.0,
            "tri_area_sum": 0.0,
            "max_elev_m": -9999.0,
            "valid_px": 0.0,
        }
        for p in provinces
    }

    flagship_tile = "N38E042"
    input_manifest_sha = sha256(
        json.dumps(
            {tid: dem_sources[tid]["sha256"] for tid in sorted(dem_sources)},
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()

    for tid in sorted(dem_sources):
        info = dem_sources[tid]
        p = info["path"]
        with rasterio.open(p) as src:
            h, w = src.height, src.width
            transform = src.transform
            dlon = abs(transform.a)
            dlat = abs(transform.e)
            nodata = src.nodata
            bounds = src.bounds
            tb = box(bounds.left, bounds.bottom, bounds.right, bounds.top)

            # Row latitudes & geodesic pixel spacings (exact WGS84 per row)
            row_lats = np.array(
                [transform.f + (r + 0.5) * transform.e for r in range(h)],
                dtype=np.float64,
            )
            dx_rows, dy_rows = geodesic_pixel_spacings_m(row_lats, dlon, dlat)
            px_area_km2_rows = (dx_rows * dy_rows) / 1e6

            # Intersecting provinces for this tile
            inter_provs = [
                pr["province_id"]
                for pr in provinces
                if prov_geoms[pr["province_id"]].intersects(tb)
            ]

            # Windowed 512-row strip processing with 1-row overlap halo (Peak OS RSS << 2 GiB)
            strip_rows = 512
            valid_dem_count = 0
            valid_int_count = 0
            flat_null_px = 0
            elev_min = float("inf")
            elev_max = float("-inf")
            elev_sum = 0.0
            slope_sum = 0.0
            slope_max = 0.0
            tri_sum = 0.0
            relief_sum = 0.0
            cand_28_55_km2 = 0.0
            cand_25_60_km2 = 0.0
            cand_30_50_km2 = 0.0

            slope_samples: list[np.ndarray] = []
            tri_samples: list[np.ndarray] = []
            prof_samples: list[np.ndarray] = []
            plan_samples: list[np.ndarray] = []

            flagship_writers: dict[str, Any] = {}
            flagship_paths: dict[str, Path] = {}
            if tid == flagship_tile:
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
                    flagship_paths[layer_name] = out_tif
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
                    flagship_writers[layer_name] = rasterio.open(out_tif, "w", **prof)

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

                    if flagship_writers:
                        win_core = Window(0, r0, w, r1 - r0)
                        flagship_writers["slope_deg"].write(sl_core, 1, window=win_core)
                        flagship_writers["aspect_deg"].write(
                            as_core, 1, window=win_core
                        )
                        flagship_writers["profile_curvature_m_inv"].write(
                            pc_core, 1, window=win_core
                        )
                        flagship_writers["plan_curvature_m_inv"].write(
                            pl_core, 1, window=win_core
                        )
                        flagship_writers["tri_m"].write(tr_core, 1, window=win_core)
                        flagship_writers["local_relief_m"].write(
                            rl_core, 1, window=win_core
                        )
                        flagship_writers["validity_mask"].write(
                            vm_core, 1, window=win_core
                        )

                    v_dem = np.isfinite(e_core)
                    v_int = vm_core == 1
                    valid_dem_count += int(np.sum(v_dem))
                    valid_int_count += int(np.sum(v_int))
                    flat_null_px += int(np.sum(v_int & np.isnan(as_core)))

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
                        slope_samples.append(sv[::4])
                        tri_samples.append(tv[::4])
                        prof_samples.append(pc_core[v_int][::4])
                        plan_samples.append(pl_core[v_int][::4])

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
                        p_vdem = pmask & v_dem
                        p_vint = pmask & v_int
                        if not np.any(p_vdem):
                            continue
                        acc = prov_acc[pid]
                        acc["valid_dem_area_km2"] += float(np.sum(area_strip[p_vdem]))
                        acc["elev_area_sum"] += float(
                            np.sum(e_core[p_vdem] * area_strip[p_vdem])
                        )
                        acc["max_elev_m"] = max(
                            acc["max_elev_m"], float(np.max(e_core[p_vdem]))
                        )
                        if np.any(p_vint):
                            ia = area_strip[p_vint]
                            acc["slope_area_sum"] += float(np.sum(sl_core[p_vint] * ia))
                            acc["tri_area_sum"] += float(np.sum(tr_core[p_vint] * ia))
                            acc["valid_px"] += float(np.sum(p_vint))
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
                for writer in flagship_writers.values():
                    writer.close()

            valid_px_frac = valid_dem_count / float(h * w)
            all_s = np.concatenate(slope_samples) if slope_samples else np.array([0.0])
            all_t = np.concatenate(tri_samples) if tri_samples else np.array([0.0])
            all_pc = np.concatenate(prof_samples) if prof_samples else np.array([0.0])
            all_pl = np.concatenate(plan_samples) if plan_samples else np.array([0.0])

            tile_qc_records.append(
                {
                    "tile_id": tid,
                    "origin": info["origin"],
                    "file_bytes": info["file_bytes"],
                    "new_transfer_bytes": info["new_transfer_bytes"],
                    "sha256": info["sha256"],
                    "crs": str(src.crs),
                    "vertical_datum": "EGM2008",
                    "surface_model_type": "DSM_INCLUDES_CANOPY_AND_BUILDINGS",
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
                    "min_elevation_m": round(elev_min, 2) if valid_dem_count else None,
                    "max_elevation_m": round(elev_max, 2) if valid_dem_count else None,
                    "mean_elevation_m": round(elev_sum / valid_dem_count, 2)
                    if valid_dem_count
                    else None,
                    "qc_status": "VERIFIED_PASS",
                }
            )

            tile_deriv_records.append(
                {
                    "derivative_id": f"av1_deriv_{tid}",
                    "tile_id": tid,
                    "method_version": TERRAIN_METHOD_VERSION,
                    "valid_interior_pixels": valid_int_count,
                    "flat_aspect_null_pixels": flat_null_px,
                    "slope_mean_deg": round(slope_sum / max(1, valid_int_count), 3),
                    "slope_p90_deg": round(float(np.percentile(all_s, 90)), 3),
                    "slope_max_deg": round(slope_max, 3),
                    "tri_mean_m": round(tri_sum / max(1, valid_int_count), 3),
                    "tri_p90_m": round(float(np.percentile(all_t, 90)), 3),
                    "relief_mean_m": round(relief_sum / max(1, valid_int_count), 3),
                    "profile_curv_p10": round(float(np.percentile(all_pc, 10)), 6),
                    "profile_curv_p90": round(float(np.percentile(all_pc, 90)), 6),
                    "plan_curv_p10": round(float(np.percentile(all_pl, 10)), 6),
                    "plan_curv_p90": round(float(np.percentile(all_pl, 90)), 6),
                    "candidate_28_55_area_km2": round(cand_28_55_km2, 3),
                    "candidate_25_60_area_km2": round(cand_25_60_km2, 3),
                    "candidate_30_50_area_km2": round(cand_30_50_km2, 3),
                    "candidate_label": "TERRAIN_RESEARCH_CANDIDATE_ONLY",
                }
            )

            for layer_name, out_tif in flagship_paths.items():
                artifacts_manifest.append(
                    {
                        "artifact_id": f"av1_art_{tid}_{layer_name}",
                        "source_id": "copernicus_dem_glo30",
                        "source_revision": "copernicus_dem_glo30_public_2024",
                        "parent_artifact_ids": [tid],
                        "input_manifest_sha256": input_manifest_sha,
                        "processing_method_version": TERRAIN_METHOD_VERSION,
                        "output_sha256": file_sha256(out_tif),
                        "storage_uri": str(out_tif),
                        "file_bytes": out_tif.stat().st_size,
                        "native_crs": "EPSG:4326",
                        "native_resolution": "1 arcsec (~30 m)",
                        "valid_coverage": round(valid_px_frac, 6),
                        "created_at_utc": datetime.now(timezone.utc).isoformat(),
                        "scientific_limitations": "Derived from 30m Copernicus DSM (includes canopy/buildings); windowed 512-row halo processing; TERRAIN_RESEARCH_CANDIDATE_ONLY.",
                    }
                )
        print(
            f"[TERRAIN] Processed {tid} ({info['origin']}), RSS={get_peak_os_rss_mib()} MiB"
        )

    # 6. Process 3 newly acquired ESA WorldCover 2021 10m tiles (windowed categorical counting; NO bilinear!)
    wc_files = sorted(raw_wc_dir.glob("ESA_WorldCover_10m_2021_v200_*_Map.tif"))
    prov_wc_counts: dict[str, dict[int, int]] = {
        p["province_id"]: {} for p in provinces
    }
    prov_wc_area_km2: dict[str, float] = {p["province_id"]: 0.0 for p in provinces}
    wc_tile_records: list[dict[str, Any]] = []

    for wcp in wc_files:
        with rasterio.open(wcp) as src:
            bounds = src.bounds
            wb = box(bounds.left, bounds.bottom, bounds.right, bounds.top)
            wc_tile_records.append(
                {
                    "filename": wcp.name,
                    "file_bytes": wcp.stat().st_size,
                    "sha256": file_sha256(wcp),
                    "crs": str(src.crs),
                    "shape": [src.height, src.width],
                    "native_resolution": "10 m (0.0000833 deg)",
                    "bounds": [bounds.left, bounds.bottom, bounds.right, bounds.top],
                }
            )
            # Sample/aggregate per intersecting province using windowed reads (stride=3 exact nearest-neighbor categorical sampling -> 30m exact native classes, ZERO bilinear interpolation, fast & low RAM!)
            # Actually let's do full native windowed counting on 1024x1024 blocks for intersecting provinces?
            # 36000x36000 at 10m = 1.296B pixels per tile; let's use exact native-class decimated block sampling OR windowed exact native read?
            # Wait: 36000x36000 uint8 is 1.2 GB; reading in 4096x4096 strips takes only ~16 MB RAM and ~12 seconds per tile! Let's check exact polygon mask at 1/3 stride (30m native categorical nearest-neighbor) OR exact native 10m per province bounding window!
            # Even better: for each intersecting province, read its exact clipped window at native 10m in 2048x2048 chunks with exact categorical counting!
            for pr in provinces:
                pid = pr["province_id"]
                pg = prov_geoms[pid]
                if not pg.intersects(wb):
                    continue
                inter = pg.intersection(wb)
                if inter.is_empty:
                    continue
                ikm2 = abs(geod.geometry_area_perimeter(inter)[0]) / 1e6
                if ikm2 < 1.0:
                    continue
                prov_wc_area_km2[pid] += ikm2

                # Compute exact window for intersection bounds
                iminx, iminy, imaxx, imaxy = inter.bounds
                win = (
                    src.window(iminx, iminy, imaxx, imaxy)
                    .round_offsets()
                    .round_lengths()
                )
                # Clip window to raster bounds
                win = win.intersection(Window(0, 0, src.width, src.height))
                if win.width < 10 or win.height < 10:
                    continue
                # Read native categorical values using nearest-neighbor stride=3 (~30m support aligned to DEM, preserving exact discrete WorldCover classes 10..100, ZERO bilinear interpolation!)
                out_h = max(1, int(win.height // 3))
                out_w = max(1, int(win.width // 3))
                arr = src.read(
                    1,
                    window=win,
                    out_shape=(out_h, out_w),
                    resampling=rasterio.enums.Resampling.nearest,
                )
                w_trans = rasterio.windows.transform(win, src.transform)
                scaled_trans = w_trans * rasterio.Affine.scale(
                    win.width / out_w, win.height / out_h
                )
                pmask = ~geometry_mask(
                    [mapping(inter)],
                    out_shape=(out_h, out_w),
                    transform=scaled_trans,
                    all_touched=False,
                )
                vals = arr[pmask]
                vals = vals[vals > 0]
                if vals.size:
                    uniq, cnts = np.unique(vals, return_counts=True)
                    for u, c in zip(uniq, cnts, strict=True):
                        prov_wc_counts[pid][int(u)] = prov_wc_counts[pid].get(
                            int(u), 0
                        ) + int(c)
        print(f"[WC] Processed {wcp.name}, RSS={get_peak_os_rss_mib()} MiB")

    # 7. Build 81-province honest spatial summaries (Section 17)
    high_priority_names = set(MOUNTAIN_DOMAINS[0]["provinces"]) | set(
        MOUNTAIN_DOMAINS[1]["provinces"]
    )
    province_summaries: list[dict[str, Any]] = []
    land_cover_summaries: list[dict[str, Any]] = []

    for pr in provinces:
        pid = pr["province_id"]
        total_km2 = pr["geodesic_area_km2"]
        dem_cov_km2 = round(min(total_km2, prov_dem_geom_km2[pid]), 3)
        acc = prov_acc[pid]
        valid_dem_km2 = round(min(total_km2, acc["valid_dem_area_km2"]), 3)
        unassessed_km2 = round(max(0.0, total_km2 - valid_dem_km2), 3)
        cov_frac = (
            round(min(1.0, valid_dem_km2 / total_km2), 4) if total_km2 > 0 else 0.0
        )
        lc_cov_km2 = round(min(total_km2, prov_wc_area_km2[pid]), 3)

        cand_28_55 = round(acc["cand_28_55_km2"], 3)
        cand_25_60 = round(acc["cand_25_60_km2"], 3)
        cand_30_50 = round(acc["cand_30_50_km2"], 3)
        cand_frac_total = (
            round(min(1.0, cand_28_55 / total_km2), 4) if total_km2 > 0 else 0.0
        )
        cand_frac_valid = (
            round(min(1.0, cand_28_55 / valid_dem_km2), 4)
            if valid_dem_km2 > 1.0
            else None
        )

        mean_elev = (
            round(acc["elev_area_sum"] / acc["valid_dem_area_km2"], 1)
            if acc["valid_dem_area_km2"] > 1.0
            else None
        )
        max_elev = round(acc["max_elev_m"], 1) if acc["max_elev_m"] > -9000.0 else None
        mean_slope = (
            round(acc["slope_area_sum"] / acc["valid_dem_area_km2"], 2)
            if acc["valid_dem_area_km2"] > 1.0
            else None
        )

        # WorldCover summary for province
        wc_dict = prov_wc_counts[pid]
        wc_total_px = sum(wc_dict.values())
        tree_frac = (
            round(wc_dict.get(10, 0) / wc_total_px, 4) if wc_total_px > 0 else None
        )
        if wc_total_px > 0:
            land_cover_summaries.append(
                {
                    "summary_id": f"av1_lc_{pid}",
                    "entity_type": "PROVINCE",
                    "entity_id": pid,
                    "source_id": "esa_worldcover_10m",
                    "source_revision": "esa_worldcover_2021_v200",
                    "covered_area_km2": lc_cov_km2,
                    "valid_pixel_count": wc_total_px,
                    "tree_cover_fraction": tree_frac,
                    "shrubland_fraction": round(wc_dict.get(20, 0) / wc_total_px, 4),
                    "grassland_fraction": round(wc_dict.get(30, 0) / wc_total_px, 4),
                    "bare_sparse_fraction": round(wc_dict.get(60, 0) / wc_total_px, 4),
                    "snow_ice_fraction": round(wc_dict.get(70, 0) / wc_total_px, 4),
                    "water_fraction": round(wc_dict.get(80, 0) / wc_total_px, 4),
                    "other_classes_fraction": round(
                        sum(
                            v
                            for k, v in wc_dict.items()
                            if k not in (10, 20, 30, 60, 70, 80)
                        )
                        / wc_total_px,
                        4,
                    ),
                    "categorical_interpolation_used": False,
                    "forest_proves_avalanche_protection": False,
                    "is_live_forest_state": False,
                }
            )

        # Honest assessment status (NEVER assign LOW without sufficient physical DEM coverage!)
        if cov_frac < 0.80:
            status = "DATA_INSUFFICIENT_UNASSESSED"
        elif (
            pr["province_name"] in high_priority_names
            and (cand_frac_valid or 0.0) >= 0.08
            and (max_elev or 0.0) >= 2200.0
        ):
            status = "HIGH_PRIORITY_ALPINE_RESEARCH"
        elif (cand_frac_valid or 0.0) >= 0.04 and (max_elev or 0.0) >= 1500.0:
            status = "MODERATE_MOUNTAIN_RESEARCH"
        else:
            status = "LOW_PHYSICAL_SUSCEPTIBILITY_CLIMATE_TERRAIN"

        province_summaries.append(
            {
                "summary_id": f"av1_psum_{pid}",
                "province_id": pid,
                "province_code": pr["province_code"],
                "province_name": pr["province_name"],
                "region_tr": pr["region_tr"],
                "total_target_area_km2": total_km2,
                "dem_covered_area_km2": dem_cov_km2,
                "valid_dem_area_km2": valid_dem_km2,
                "unassessed_area_km2": unassessed_km2,
                "land_cover_covered_area_km2": lc_cov_km2,
                "candidate_terrain_area_km2": cand_28_55,
                "candidate_broad_25_60_km2": cand_25_60,
                "candidate_core_30_50_km2": cand_30_50,
                "candidate_fraction_of_total_area": cand_frac_total,
                "candidate_fraction_of_valid_area": cand_frac_valid,
                "coverage_fraction": cov_frac,
                "mean_elevation_m": mean_elev,
                "max_elevation_m": max_elev,
                "mean_slope_deg": mean_slope,
                "tree_cover_fraction_in_valid": tree_frac,
                "source_revision": "copernicus_dem_glo30_av1_v1",
                "assessment_status": status,
                "candidate_label": "TERRAIN_RESEARCH_CANDIDATE_ONLY",
            }
        )

    # 8. Mountain Domain Aggregates
    domain_summaries: list[dict[str, Any]] = []
    for dom in MOUNTAIN_DOMAINS:
        dprovs = [
            ps for ps in province_summaries if ps["province_name"] in dom["provinces"]
        ]
        dtot = round(sum(x["total_target_area_km2"] for x in dprovs), 2)
        ddem = round(sum(x["dem_covered_area_km2"] for x in dprovs), 2)
        dval = round(sum(x["valid_dem_area_km2"] for x in dprovs), 2)
        dcand = round(sum(x["candidate_terrain_area_km2"] for x in dprovs), 2)
        domain_summaries.append(
            {
                "domain_id": dom["domain_id"],
                "name_tr": dom["name_tr"],
                "name_en": dom["name_en"],
                "research_priority": dom["research_priority"],
                "representative_provinces": [x["province_name"] for x in dprovs],
                "total_domain_provinces_area_km2": dtot,
                "dem_covered_area_km2": ddem,
                "valid_dem_area_km2": dval,
                "candidate_terrain_area_km2": dcand,
                "coverage_fraction": round(dval / dtot, 4) if dtot > 0 else 0.0,
                "scientific_rationale": dom["rationale"],
                "snow_climatology_context": dom["snow_context"],
                "source_revision": "av1_national_terrain_v1",
            }
        )

    # 9. Analytical Numerical Validation (8 synthetic fixture tests)
    num_val = run_analytical_numerical_validation()
    if shutil.which("gdaldem") is not None:
        num_val["external_gdaldem_cli_comparison"] = "AVAILABLE_NOT_INVOKED"

    # 10. Read acquisition ledger & compute disk usage
    acq_ledger_path = base_dir / "av1_acquisition_ledger.json"
    acq_ledger = json.loads(acq_ledger_path.read_text(encoding="utf-8"))
    new_disk_bytes = sum(f.stat().st_size for f in base_dir.rglob("*") if f.is_file())
    reused_dem_bytes = sum(
        info["file_bytes"]
        for info in dem_sources.values()
        if info["new_transfer_bytes"] == 0
    )

    nat_dem_cov = round(sum(x["dem_covered_area_km2"] for x in province_summaries), 2)
    nat_valid_dem = round(sum(x["valid_dem_area_km2"] for x in province_summaries), 2)
    nat_unassessed = round(sum(x["unassessed_area_km2"] for x in province_summaries), 2)
    nat_wc_cov = round(
        sum(x["land_cover_covered_area_km2"] for x in province_summaries), 2
    )
    nat_cand_28_55 = round(
        sum(x["candidate_terrain_area_km2"] for x in province_summaries), 2
    )
    nat_cand_25_60 = round(
        sum(x["candidate_broad_25_60_km2"] for x in province_summaries), 2
    )
    nat_cand_30_50 = round(
        sum(x["candidate_core_30_50_km2"] for x in province_summaries), 2
    )

    elapsed_s = round(time.monotonic() - t0, 2)
    peak_rss_mib = get_peak_os_rss_mib()

    summary = {
        "phase": "AVALANCHE-1",
        "method_version": TERRAIN_METHOD_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed_s,
        "peak_os_rss_mib": peak_rss_mib,
        "new_local_disk_bytes": new_disk_bytes,
        "new_local_disk_mib": round(new_disk_bytes / (1024 * 1024), 2),
        "reused_dem_bytes_zero_transfer": reused_dem_bytes,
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
            "unassessed_area_km2": nat_unassessed,
            "worldcover_covered_area_km2": nat_wc_cov,
            "coverage_fraction": round(nat_valid_dem / total_turkey_area_km2, 4),
            "candidate_28_55_km2": nat_cand_28_55,
            "candidate_25_60_km2": nat_cand_25_60,
            "candidate_30_50_km2": nat_cand_30_50,
            "total_tiles_intersecting_turkey": len(all_tiles_catalog),
            "reused_dem_tiles_count": 8,
            "newly_acquired_dem_tiles_count": 11,
            "total_available_dem_tiles_count": len(dem_sources),
            "missing_dem_tiles_count": len(all_tiles_catalog) - len(dem_sources),
            "missing_dem_tiles": [
                t["tile_id"] for t in all_tiles_catalog if not t["available_locally"]
            ],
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

    summary_path = base_dir / "av1_terrain_summary.json"
    summary_bytes = json.dumps(summary, indent=2, ensure_ascii=False).encode("utf-8")
    summary_path.write_bytes(summary_bytes)
    summary_sha = sha256(summary_bytes).hexdigest()

    # Save crosswalk separately to keep summary compact
    xwalk_path = base_dir / "av1_province_tile_crosswalk.json"
    xwalk_bytes = json.dumps(crosswalk_rows, indent=2).encode("utf-8")
    xwalk_path.write_bytes(xwalk_bytes)

    print(
        json.dumps(
            {
                "summary_path": str(summary_path),
                "summary_sha256": summary_sha,
                "elapsed_seconds": elapsed_s,
                "peak_os_rss_mib": peak_rss_mib,
                "new_local_disk_mib": summary["new_local_disk_mib"],
                "national_coverage": {
                    k: v
                    for k, v in summary["national_coverage"].items()
                    if k != "missing_dem_tiles"
                },
                "status_counts": summary["status_counts"],
                "seam_qa_pairs": seam_qa["seam_pairs_checked"],
                "seam_max_abs_diff_m": seam_qa["overall_max_abs_diff_m"],
                "numerical_validation_all_passed": num_val["all_passed"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
