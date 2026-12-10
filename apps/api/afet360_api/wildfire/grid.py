"""Offline deterministic Muğla AOI v1 & EPSG:32635 grid loader matching PostGIS ST_SquareGrid."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Any

from pyproj import Transformer
from shapely.geometry import MultiPolygon, Point, Polygon, box, shape  # type: ignore[import-untyped]
from shapely.ops import transform as shapely_transform  # type: ignore[import-untyped]

from .catalog import (
    EXPECTED_PRIMARY_CELLS,
    EXPECTED_SENSITIVITY_CELLS,
    PRIMARY_GRID_M,
    SENSITIVITY_GRID_M,
)

MUGLA_REFERENCE_SHA256 = (
    "5db83beccb27d3b9a368a432ff847c501de94133d833cae4af6a3aa063adc693"
)
DEFAULT_AOI_PATH = Path(".local/phase-2-def/mugla-reference.geojson")


@dataclass(frozen=True)
class GridCell:
    cell_key: str
    resolution_m: int
    row: int
    col: int
    clipped_geom_32635: Polygon | MultiPolygon
    centroid_lon: float
    centroid_lat: float
    area_m2: float
    fraction: float


@dataclass(frozen=True)
class MuglaSpatialContext:
    aoi_wgs84: Polygon | MultiPolygon
    aoi_32635: Polygon | MultiPolygon
    bounds_wgs84: tuple[float, float, float, float]  # (west, south, east, north)
    primary_cells: dict[tuple[int, int], GridCell]
    sensitivity_cells: dict[tuple[int, int], GridCell]
    to_32635: Transformer
    to_4326: Transformer

    def point_inside_aoi(self, lon: float, lat: float) -> bool:
        x, y = self.to_32635.transform(lon, lat)
        return bool(self.aoi_32635.covers(Point(x, y)))

    def assign_cell(
        self, lon: float, lat: float, resolution_m: int
    ) -> tuple[bool, GridCell | None]:
        """Return (inside_aoi, matching_cell). Points outside AOI geometry never receive a cell."""
        x, y = self.to_32635.transform(lon, lat)
        pt = Point(x, y)
        if not self.aoi_32635.covers(pt):
            return False, None
        col = math.floor(x / resolution_m)
        row = math.floor(y / resolution_m)
        cells = (
            self.primary_cells
            if resolution_m == PRIMARY_GRID_M
            else self.sensitivity_cells
        )
        cell = cells.get((row, col))
        if cell is not None and cell.clipped_geom_32635.covers(pt):
            return True, cell
        # Boundary tie fallback: check 3x3 neighborhood
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                cand = cells.get((row + dr, col + dc))
                if cand is not None and cand.clipped_geom_32635.covers(pt):
                    return True, cand
        return True, None


def _build_square_grid(
    aoi_32635: Polygon | MultiPolygon,
    resolution_m: int,
    to_4326: Transformer,
) -> dict[tuple[int, int], GridCell]:
    minx, miny, maxx, maxy = aoi_32635.bounds
    c0 = math.floor(minx / resolution_m)
    c1 = math.floor(maxx / resolution_m)
    r0 = math.floor(miny / resolution_m)
    r1 = math.floor(maxy / resolution_m)
    full_area = float(resolution_m * resolution_m)
    cells: dict[tuple[int, int], GridCell] = {}
    for row in range(r0, r1 + 1):
        y0 = row * resolution_m
        y1 = y0 + resolution_m
        for col in range(c0, c1 + 1):
            x0 = col * resolution_m
            x1 = x0 + resolution_m
            tile = box(x0, y0, x1, y1)
            if not aoi_32635.intersects(tile):
                continue
            inter = aoi_32635.intersection(tile)
            if inter.is_empty or inter.area <= 0.0:
                continue
            # Extract polygonal parts only
            if inter.geom_type in {"Polygon", "MultiPolygon"}:
                poly: Polygon | MultiPolygon = inter
            elif inter.geom_type == "GeometryCollection":
                polys = [g for g in inter.geoms if g.geom_type in {"Polygon", "MultiPolygon"}]
                if not polys:
                    continue
                poly = MultiPolygon(
                    [p for g in polys for p in (g.geoms if g.geom_type == "MultiPolygon" else [g])]
                )
            else:
                continue
            if poly.area <= 0.0:
                continue
            pt = poly.representative_point()
            lon, lat = to_4326.transform(pt.x, pt.y)
            cells[(row, col)] = GridCell(
                cell_key=f"g{resolution_m // 1000}km_r{row}_c{col}",
                resolution_m=resolution_m,
                row=row,
                col=col,
                clipped_geom_32635=poly,
                centroid_lon=round(float(lon), 6),
                centroid_lat=round(float(lat), 6),
                area_m2=float(poly.area),
                fraction=min(1.0, float(poly.area) / full_area),
            )
    return cells


def load_mugla_context(
    aoi_path: Path = DEFAULT_AOI_PATH, *, verify_hash: bool = True
) -> MuglaSpatialContext:
    raw = aoi_path.read_bytes()
    if verify_hash and sha256(raw).hexdigest() != MUGLA_REFERENCE_SHA256:
        raise ValueError(
            f"Muğla AOI reference hash mismatch at {aoi_path}; refusing to proceed."
        )
    data: dict[str, Any] = json.loads(raw.decode("utf-8"))
    if data.get("type") == "FeatureCollection":
        geom_wgs84 = shape(data["features"][0]["geometry"])
    elif data.get("type") == "Feature":
        geom_wgs84 = shape(data["geometry"])
    else:
        geom_wgs84 = shape(data)
    if geom_wgs84.geom_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError(f"Expected Polygon/MultiPolygon AOI, got {geom_wgs84.geom_type}")

    to_32635 = Transformer.from_crs("EPSG:4326", "EPSG:32635", always_xy=True)
    to_4326 = Transformer.from_crs("EPSG:32635", "EPSG:4326", always_xy=True)
    aoi_32635 = shapely_transform(to_32635.transform, geom_wgs84)

    primary = _build_square_grid(aoi_32635, PRIMARY_GRID_M, to_4326)
    sensitivity = _build_square_grid(aoi_32635, SENSITIVITY_GRID_M, to_4326)
    if verify_hash and (
        len(primary) != EXPECTED_PRIMARY_CELLS
        or len(sensitivity) != EXPECTED_SENSITIVITY_CELLS
    ):
        raise ValueError(
            f"Grid cell count mismatch: got primary={len(primary)} (expected {EXPECTED_PRIMARY_CELLS}), "
            f"sensitivity={len(sensitivity)} (expected {EXPECTED_SENSITIVITY_CELLS})"
        )
    west, south, east, north = geom_wgs84.bounds
    return MuglaSpatialContext(
        aoi_wgs84=geom_wgs84,
        aoi_32635=aoi_32635,
        bounds_wgs84=(float(west), float(south), float(east), float(north)),
        primary_cells=primary,
        sensitivity_cells=sensitivity,
        to_32635=to_32635,
        to_4326=to_4326,
    )
