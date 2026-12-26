"""AVALANCHE-1: Read-Only Inventory of Existing Local Archives & National Tile Planner."""

from __future__ import annotations

from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Any

import httpx
from pyproj import Geod
import rasterio
from shapely.geometry import box, shape
from shapely.ops import unary_union

GEOBOUNDARIES_PATH = Path(
    r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1\raw\geoBoundaries-TUR-ADM1.geojson"
)
MUGLA_DEM_DIR = Path(r"C:\Users\Erdem\Documents\AFET360\.local\terrain\raw")
RIZE_DEM_DIR = Path(r"C:\Users\Erdem\Documents\AFET360\.local\landslide\terrain\raw")
DR5_WC_DIR = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR5\.local\research\drought\dr5\worldcover"
)
DR6R_SUMMARY = Path(
    r"C:\Users\Erdem\Documents\AFET360-Drought-DR6\.local\research\drought\dr6\drought6r_summary.json"
)
MET1_GHCN_DIR = Path(
    r"C:\Users\Erdem\Documents\AFET360-Meteorology-MET1\.local\research\meteorology\raw\ghcn"
)

PRIORITY_NEW_DEM_TILES = [
    # Eastern Anatolia Highlands (Van/Bahcesaray, Bitlis, Hakkari, Erzurum, Agri, Bingol, Mus, Tunceli)
    (37, 42),
    (37, 43),
    (37, 44),
    (38, 41),
    (38, 42),
    (38, 43),
    (39, 39),
    (39, 40),
    (39, 41),
    (39, 42),
    (39, 43),
    # Eastern Black Sea / Kackars (Rize/Artvin/Erzurum/Bayburt)
    (40, 41),
    (40, 42),
    (41, 41),
    # Taurus Mountains core (Bolkar & Aladaglar)
    (37, 34),
    (37, 35),
]

PRIORITY_NEW_WC_TILES = [
    # 3x3 deg tiles: lat_sw, lon_sw
    (36, 42),  # Hakkari, Van south, Bahcesaray
    (39, 39),  # Erzurum, Bayburt, Rize/Kackars, Bingol, Tunceli
    (39, 42),  # Agri, Kars, Artvin, Van north
]


def file_sha256(path: Path) -> str:
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def copernicus_tile_name(lat: int, lon: int) -> str:
    return f"Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM"


def copernicus_url(lat: int, lon: int) -> str:
    name = copernicus_tile_name(lat, lon)
    return f"https://copernicus-dem-30m.s3.amazonaws.com/{name}/{name}.tif"


def worldcover_tile_name(lat: int, lon: int) -> str:
    return f"ESA_WorldCover_10m_2021_v200_N{lat:02d}E{lon:03d}_Map.tif"


def worldcover_url(lat: int, lon: int) -> str:
    name = worldcover_tile_name(lat, lon)
    return f"https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/{name}"


def main() -> None:
    geod = Geod(ellps="WGS84")
    # 1. Verify geoBoundaries TUR ADM1
    gb_sha = file_sha256(GEOBOUNDARIES_PATH)
    gb_data = json.loads(GEOBOUNDARIES_PATH.read_text(encoding="utf-8"))
    features = gb_data["features"]
    geoms = []
    total_area_km2 = 0.0
    invalid_count = 0
    for feat in features:
        g = shape(feat["geometry"])
        if not g.is_valid:
            invalid_count += 1
            g = g.buffer(0)
        area_m2, _ = geod.geometry_area_perimeter(g)
        total_area_km2 += abs(area_m2) / 1e6
        geoms.append((feat["properties"].get("shapeName", ""), g))
    turkey_union = unary_union([g for _, g in geoms])
    minx, miny, maxx, maxy = turkey_union.bounds

    # All 1x1 deg tiles intersecting Turkey
    all_tr_tiles = []
    for lat in range(math.floor(miny), math.ceil(maxy)):
        for lon in range(math.floor(minx), math.ceil(maxx)):
            tb = box(lon, lat, lon + 1, lat + 1)
            if turkey_union.intersects(tb):
                inter = turkey_union.intersection(tb)
                inter_m2, _ = geod.geometry_area_perimeter(inter)
                all_tr_tiles.append(
                    {
                        "tile_id": f"N{lat:02d}E{lon:03d}",
                        "lat": lat,
                        "lon": lon,
                        "turkey_intersection_km2": round(abs(inter_m2) / 1e6, 3),
                    }
                )

    # 2. Verify existing local DEM tiles
    reused_dem = []
    for label, d in [("phase3c_mugla", MUGLA_DEM_DIR), ("ls3_rize", RIZE_DEM_DIR)]:
        for p in sorted(d.glob("Copernicus_DSM_COG_10_*_DEM.tif")):
            with rasterio.open(p) as src:
                reused_dem.append(
                    {
                        "source_archive": label,
                        "filename": p.name,
                        "path": str(p),
                        "bytes": p.stat().st_size,
                        "sha256": file_sha256(p),
                        "crs": str(src.crs),
                        "shape": list(src.shape),
                        "res": list(src.res),
                        "nodata": src.nodata,
                        "bounds": list(src.bounds),
                    }
                )

    # 3. Verify DROUGHT-5 WorldCover files
    reused_wc = []
    for p in sorted(DR5_WC_DIR.glob("*.npz")):
        reused_wc.append(
            {
                "filename": p.name,
                "path": str(p),
                "bytes": p.stat().st_size,
                "sha256": file_sha256(p),
            }
        )

    # 4. HEAD checks for candidate new DEM & WorldCover tiles (TLS verified)
    dem_plan: list[dict[str, Any]] = []
    wc_plan: list[dict[str, Any]] = []
    head_bytes = 0
    with httpx.Client(verify=True, timeout=20.0, follow_redirects=True) as client:
        for lat, lon in PRIORITY_NEW_DEM_TILES:
            url = copernicus_url(lat, lon)
            resp = client.head(url)
            cl = int(resp.headers.get("content-length", "0"))
            head_bytes += len(resp.content)
            dem_plan.append(
                {
                    "tile_id": f"N{lat:02d}E{lon:03d}",
                    "status": resp.status_code,
                    "content_length": cl,
                    "mib": round(cl / (1024 * 1024), 2),
                    "url": url,
                }
            )
        for lat, lon in PRIORITY_NEW_WC_TILES:
            url = worldcover_url(lat, lon)
            resp = client.head(url)
            cl = int(resp.headers.get("content-length", "0"))
            head_bytes += len(resp.content)
            wc_plan.append(
                {
                    "tile_id": f"N{lat:02d}E{lon:03d}",
                    "status": resp.status_code,
                    "content_length": cl,
                    "mib": round(cl / (1024 * 1024), 2),
                    "url": url,
                }
            )

    out = {
        "geoboundaries": {
            "path": str(GEOBOUNDARIES_PATH),
            "sha256": gb_sha,
            "province_count": len(features),
            "invalid_geometries": invalid_count,
            "total_area_km2": round(total_area_km2, 2),
            "total_1x1_tiles_intersecting_turkey": len(all_tr_tiles),
        },
        "reused_dem_count": len(reused_dem),
        "reused_dem_total_mib": round(
            sum(r["bytes"] for r in reused_dem) / (1024 * 1024), 2
        ),
        "reused_wc_count": len(reused_wc),
        "reused_wc_total_mib": round(
            sum(r["bytes"] for r in reused_wc) / (1024 * 1024), 2
        ),
        "dr6r_summary_exists": DR6R_SUMMARY.exists(),
        "met1_ghcn_csv_count": len(list(MET1_GHCN_DIR.glob("*.csv")))
        if MET1_GHCN_DIR.exists()
        else 0,
        "dem_plan_count": len(dem_plan),
        "dem_plan_total_mib": round(
            sum(x["content_length"] for x in dem_plan) / (1024 * 1024), 2
        ),
        "wc_plan_count": len(wc_plan),
        "wc_plan_total_mib": round(
            sum(x["content_length"] for x in wc_plan) / (1024 * 1024), 2
        ),
        "dem_plan": dem_plan,
        "wc_plan": wc_plan,
        "reused_dem": reused_dem,
        "reused_wc": reused_wc,
        "all_turkey_tiles": all_tr_tiles,
    }
    out_path = Path(".local/research/avalanche/av1/inventory_and_plan.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                k: v
                for k, v in out.items()
                if k not in ("all_turkey_tiles", "reused_dem", "reused_wc")
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
