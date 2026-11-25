"""Copernicus DEM GLO-30 product catalog, licensing, and bounded tile planning."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

TERRAIN_NAMESPACE = uuid5(NAMESPACE_URL, "afet360:science:terrain")
ADAPTER_VERSION = "3C.1"
PROCESSING_ALGORITHM_VERSION = "terrain_v1_horn_30m_epsg32635"

ALLOWED_DEM_HOSTS = frozenset({"copernicus-dem-30m.s3.amazonaws.com"})
COPERNICUS_GLO30_BASE_URL = "https://copernicus-dem-30m.s3.amazonaws.com"
COPERNICUS_GLO30_TILE_LIST_URL = f"{COPERNICUS_GLO30_BASE_URL}/tileList.txt"
COPERNICUS_GLO30_README_URL = f"{COPERNICUS_GLO30_BASE_URL}/readme.html"

COPERNICUS_GLO30_LICENSE_URL = (
    "https://spacedata.copernicus.eu/documents/20126/0/CSCDI_License_Terms.pdf"
)
COPERNICUS_GLO30_ATTRIBUTION = (
    "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under "
    "COPERNICUS by the European Union and ESA; all rights reserved. Accessed from AWS Open Data "
    "(https://registry.opendata.aws/copernicus-dem/)."
)

# Resource ceilings (upper bounds, not targets)
MAX_SINGLE_TILE_BYTES = 128 * 1024 * 1024  # 128 MiB per 1x1 deg tile
MAX_TOTAL_DOWNLOAD_BYTES = 1024 * 1024 * 1024  # 1 GiB pilot download cap
MAX_PILOT_DISK_BYTES = 20 * 1024 * 1024 * 1024  # 20 GiB ceiling
MIN_FREE_DISK_BYTES = 2 * 1024 * 1024 * 1024  # Require at least 2 GiB free before running
ESTIMATED_TILE_BYTES = 45 * 1024 * 1024  # ~45 MiB average GLO-30 tile

TARGET_SRID = 32635
TARGET_HORIZONTAL_CRS = "EPSG:32635"
TARGET_PIXEL_SIZE_M = 30.0
ELEVATION_NODATA = -9999.0
SLOPE_NODATA = -9999.0
ASPECT_NODATA = -9999.0
HILLSHADE_NODATA = 0
FLAT_SLOPE_THRESHOLD_DEG = 0.05
ASPECT_RELIABLE_R_THRESHOLD = 0.15


@dataclass(frozen=True)
class DemProductSpec:
    provider: str
    product_id: str
    product_version: str
    surface_type: str
    horizontal_crs: str
    vertical_datum: str
    vertical_crs: str
    nominal_resolution_m: float
    elevation_unit: str
    acquisition_period: str
    license_ref: str
    attribution: str
    authentication: str
    limitations: tuple[str, ...]


COPERNICUS_GLO30_SPEC = DemProductSpec(
    provider="copernicus_dem",
    product_id="COP-DEM_GLO-30-DGED",
    product_version="GLO-30-Public-COG-v1",
    surface_type="DSM",
    horizontal_crs="EPSG:4326",
    vertical_datum="EGM2008",
    vertical_crs="EPSG:3855",
    nominal_resolution_m=30.0,
    elevation_unit="meters",
    acquisition_period="2011-2015",
    license_ref=COPERNICUS_GLO30_LICENSE_URL,
    attribution=COPERNICUS_GLO30_ATTRIBUTION,
    authentication="ANONYMOUS_PUBLIC_HTTPS",
    limitations=(
        "Digital Surface Model (DSM) including vegetation canopy and structures; not a bare-earth DTM.",
        "Horizontal CRS EPSG:4326 (WGS84); vertical datum EGM2008 orthometric height (EPSG:3855), not converted to WGS84 ellipsoid.",
        "Nominal 1 arcsecond (~30 m) spacing varies in east-west meters with latitude.",
        "Primary TanDEM-X acquisitions span 2011-2015 and do not reflect subsequent terrain modifications.",
        "Ocean-only 1x1 degree cells have no published tiles; absence of a tile is not automatically a land/sea mask.",
    ),
)


def dataset_uuid(spec: DemProductSpec = COPERNICUS_GLO30_SPEC) -> UUID:
    return uuid5(
        TERRAIN_NAMESPACE,
        f"dataset:{spec.provider}:{spec.product_id}:{spec.product_version}",
    )


def asset_uuid(
    raster_dataset_id: UUID,
    region_id: UUID,
    asset_role: str,
    algorithm_version: str,
    object_ref: str,
) -> UUID:
    return uuid5(
        TERRAIN_NAMESPACE,
        f"asset:{raster_dataset_id}:{region_id}:{asset_role}:{algorithm_version}:{object_ref}",
    )


def format_glo30_tile_id(lat_floor: int, lon_floor: int) -> str:
    ns = "N" if lat_floor >= 0 else "S"
    ew = "E" if lon_floor >= 0 else "W"
    return f"Copernicus_DSM_COG_10_{ns}{abs(lat_floor):02d}_00_{ew}{abs(lon_floor):03d}_00_DEM"


def tile_url(tile_id: str) -> str:
    return f"{COPERNICUS_GLO30_BASE_URL}/{tile_id}/{tile_id}.tif"


def required_tile_ids_for_bounds(
    bounds_wgs84: tuple[float, float, float, float],
    *,
    buffer_deg: float = 0.02,
    available_tiles: set[str] | None = None,
) -> tuple[list[str], list[str]]:
    """Return (planned_tile_ids, missing_ocean_or_unavailable_tile_ids) for WGS84 bounds."""
    west, south, east, north = bounds_wgs84
    if not (-180.0 <= west < east <= 180.0 and -90.0 <= south < north <= 90.0):
        raise ValueError(f"Invalid WGS84 bounds: {bounds_wgs84}")
    if (east - west) > 10.0 or (north - south) > 10.0:
        raise ValueError("Bounds exceed bounded pilot acquisition limit (10x10 degrees).")

    min_lon = math.floor(west - buffer_deg)
    max_lon = math.floor(east + buffer_deg)
    min_lat = math.floor(south - buffer_deg)
    max_lat = math.floor(north + buffer_deg)

    candidates: list[str] = []
    for lat in range(min_lat, max_lat + 1):
        for lon in range(min_lon, max_lon + 1):
            candidates.append(format_glo30_tile_id(lat, lon))

    if available_tiles is None:
        return candidates, []

    present = [t for t in candidates if t in available_tiles]
    missing = [t for t in candidates if t not in available_tiles]
    return present, missing


def build_acquisition_plan(
    *,
    aoi_id: str,
    aoi_version: str,
    bounds_wgs84: tuple[float, float, float, float],
    available_tiles: set[str] | None = None,
    spec: DemProductSpec = COPERNICUS_GLO30_SPEC,
) -> dict[str, Any]:
    planned, missing = required_tile_ids_for_bounds(
        bounds_wgs84, available_tiles=available_tiles
    )
    est_download = len(planned) * ESTIMATED_TILE_BYTES
    est_temp = int(est_download * 1.5)
    est_final = int(est_download * 2.0)
    return {
        "dataset_id": str(dataset_uuid(spec)),
        "provider": spec.provider,
        "product_id": spec.product_id,
        "product_version": spec.product_version,
        "surface_type": spec.surface_type,
        "aoi_id": aoi_id,
        "aoi_version": aoi_version,
        "aoi_bounds_wgs84": list(bounds_wgs84),
        "tile_ids": planned,
        "missing_from_index": missing,
        "tile_urls": {t: tile_url(t) for t in planned},
        "tile_count": len(planned),
        "estimated_download_bytes": est_download,
        "estimated_temp_disk_bytes": est_temp,
        "estimated_final_disk_bytes": est_final,
        "download_budget_bytes": MAX_TOTAL_DOWNLOAD_BYTES,
        "disk_ceiling_bytes": MAX_PILOT_DISK_BYTES,
        "source_horizontal_crs": spec.horizontal_crs,
        "vertical_datum": spec.vertical_datum,
        "vertical_crs": spec.vertical_crs,
        "processing_crs": TARGET_HORIZONTAL_CRS,
        "target_pixel_size_m": TARGET_PIXEL_SIZE_M,
        "derived_rasters": ["ELEVATION", "SLOPE", "ASPECT", "HILLSHADE"],
        "license_ref": spec.license_ref,
        "attribution": spec.attribution,
        "authentication": spec.authentication,
        "algorithm_version": PROCESSING_ALGORITHM_VERSION,
    }
