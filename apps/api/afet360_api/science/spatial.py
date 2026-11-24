from typing import Annotated, Literal, Self
from uuid import UUID, uuid5

from pydantic import AfterValidator, Field, StrictInt, model_validator
from shapely.geometry import MultiPolygon as ShapeMultiPolygon  # type: ignore[import-untyped]
from shapely.geometry import Polygon as ShapePolygon

from .common import Contract, ScientificNumber, Text

Longitude = Annotated[ScientificNumber, Field(ge=-180, le=180)]
Latitude = Annotated[ScientificNumber, Field(ge=-90, le=90)]
Position = tuple[Longitude, Latitude]


def check_ring(ring: tuple[Position, ...]) -> tuple[Position, ...]:
    if ring[0] != ring[-1] or len(set(ring)) < 3:
        raise ValueError("A ring must close and contain three distinct vertices")
    if any(abs(a[0] - b[0]) > 180 for a, b in zip(ring, ring[1:])):
        raise ValueError("Split geometries at the antimeridian before persistence")
    return ring


Ring = Annotated[
    tuple[Position, ...], Field(min_length=4, max_length=2000), AfterValidator(check_ring)
]
Rings = Annotated[tuple[Ring, ...], Field(min_length=1, max_length=16)]


def validate_polygons(polygons: tuple[Rings, ...]) -> None:
    if sum(len(ring) for polygon in polygons for ring in polygon) > 20000:
        raise ValueError("Footprint exceeds the vertex budget")
    parts = [ShapePolygon(shape[0], shape[1:]) for shape in polygons]
    geometry = parts[0] if len(parts) == 1 else ShapeMultiPolygon(parts)
    if not geometry.is_valid or geometry.is_empty:
        raise ValueError("Invalid or empty polygon topology")


class GeoPoint(Contract):
    type: Literal["Point"]
    coordinates: Position


class GeoPolygon(Contract):
    type: Literal["Polygon"]
    coordinates: Rings

    @model_validator(mode="after")
    def valid_polygon(self) -> Self:
        validate_polygons((self.coordinates,))
        return self


class GeoMultiPolygon(Contract):
    type: Literal["MultiPolygon"]
    coordinates: Annotated[tuple[Rings, ...], Field(min_length=1, max_length=64)]

    @model_validator(mode="after")
    def valid_multipolygon(self) -> Self:
        validate_polygons(self.coordinates)
        return self


Footprint = Annotated[GeoPolygon | GeoMultiPolygon, Field(discriminator="type")]


class BoundingBox(Contract):
    west: Longitude
    south: Latitude
    east: Longitude
    north: Latitude

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.west >= self.east or self.south >= self.north:
            raise ValueError("Use an ordered non-degenerate bbox without wrapping")
        return self


class SpatialRegion(Contract):
    id: UUID
    key: Text
    version: Text
    name: Text
    boundary_revision_id: UUID
    geometry: Footprint


class GridDefinition(Contract):
    id: UUID
    region_id: UUID
    version: Text
    projected_srid: Literal[32635]
    cell_size_m: Literal[5000, 10000]
    origin_x_m: ScientificNumber
    origin_y_m: ScientificNumber
    clipping: Literal["FULL_CELL", "CLIP_TO_REGION"] = "FULL_CELL"
    algorithm: Literal["PROJECTED_SQUARE_V1"] = "PROJECTED_SQUARE_V1"


class SpatialCell(Contract):
    id: UUID
    grid_id: UUID
    row: StrictInt
    column: StrictInt
    geometry: Footprint

    @model_validator(mode="after")
    def stable_id(self) -> Self:
        if self.id != grid_cell_id(self.grid_id, self.row, self.column):
            raise ValueError("Cell ID must match the grid ID and square coordinates")
        return self


def grid_cell_id(grid_id: UUID, row: int, column: int) -> UUID:
    return uuid5(grid_id, f"{row}:{column}")


class SpatialCoverage(Contract):
    geometry: Footprint | None = None
    bbox: BoundingBox | None = None
