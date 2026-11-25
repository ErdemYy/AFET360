"""Deterministic synthetic raster, Horn derivative, circular aspect, COG, and security unit tests."""

from __future__ import annotations

import math
from pathlib import Path
from uuid import uuid4

import numpy as np
import pytest
import rasterio
from rasterio.transform import Affine
from shapely.geometry import MultiPolygon, Polygon, box

from afet360_api.terrain.catalog import (
    ASPECT_NODATA,
    COPERNICUS_GLO30_SPEC,
    ELEVATION_NODATA,
    HILLSHADE_NODATA,
    SLOPE_NODATA,
    build_acquisition_plan,
    format_glo30_tile_id,
    required_tile_ids_for_bounds,
)
from afet360_api.terrain.download import TerrainDownloadError, validate_dem_url
from afet360_api.terrain.processing import (
    TerrainProcessingError,
    build_mosaic,
    compute_hillshade,
    compute_slope_aspect_horn,
    compute_slope_aspect_windowed,
    derive_mugla_terrain_rasters,
    project_geometry,
    slope_degrees_to_percent,
    validate_cog,
    validate_raster_file,
)
from afet360_api.terrain.sampling import (
    UnsafeObjectRefError,
    resolve_safe_asset_path,
    sample_terrain_point,
)
from afet360_api.terrain.zonal import (
    compute_circular_aspect_stats,
    summarize_grid_cells,
    verify_parent_child_consistency,
)


def _write_geotiff(
    path: Path,
    arr: np.ndarray,
    *,
    transform: Affine,
    crs: str = "EPSG:4326",
    nodata: float = ELEVATION_NODATA,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=arr.shape[0],
        width=arr.shape[1],
        count=1,
        dtype=str(arr.dtype),
        crs=crs,
        transform=transform,
        nodata=nodata,
    ) as dst:
        dst.write(arr, 1)
    return path


def test_flat_plane_slope_zero_and_aspect_undefined() -> None:
    z = np.full((12, 12), 125.0, dtype=np.float32)
    slope, aspect, flat = compute_slope_aspect_horn(z, pixel_size_x=30.0, pixel_size_y=30.0)
    inner_s = slope[1:-1, 1:-1]
    inner_a = aspect[1:-1, 1:-1]
    inner_f = flat[1:-1, 1:-1]
    assert np.allclose(inner_s, 0.0, atol=1e-6)
    assert np.all(inner_f)
    # Flat pixels must NEVER be labeled 0 deg (North)
    assert np.all(inner_a == ASPECT_NODATA)


@pytest.mark.parametrize(
    ("dz_dx_val", "dz_dy_val", "expected_aspect"),
    [
        (0.0, -1.0, 0.0),    # North-facing (south is higher -> downslope North = 0 deg)
        (-1.0, 0.0, 90.0),   # East-facing (west is higher -> downslope East = 90 deg)
        (0.0, 1.0, 180.0),   # South-facing (north is higher -> downslope South = 180 deg)
        (1.0, 0.0, 270.0),   # West-facing (east is higher -> downslope West = 270 deg)
    ],
)
def test_cardinal_ramps_exact_slope_and_aspect(
    dz_dx_val: float, dz_dy_val: float, expected_aspect: float
) -> None:
    px = 30.0
    rows, cols = np.mgrid[0:10, 0:10]
    # North is row 0 (y increases upward -> y = (9 - rows) * px)
    x = cols * px
    y = (9 - rows) * px
    z = (500.0 + dz_dx_val * x + dz_dy_val * y).astype(np.float32)

    slope, aspect, flat = compute_slope_aspect_horn(z, pixel_size_x=px, pixel_size_y=px)
    assert np.allclose(slope[1:-1, 1:-1], 45.0, atol=1e-4)
    assert math.isclose(slope_degrees_to_percent(45.0), 100.0, rel_tol=1e-6)
    assert not np.any(flat[1:-1, 1:-1])
    assert np.allclose(aspect[1:-1, 1:-1], expected_aspect, atol=1e-4)


def test_nodata_hole_and_valid_zero_and_negative_elevation() -> None:
    z = np.zeros((10, 10), dtype=np.float32)
    z[:, 5:] = -15.0  # Valid below-sea-level elevation
    z[4, 4] = ELEVATION_NODATA
    slope, aspect, _flat = compute_slope_aspect_horn(z, pixel_size_x=30.0, pixel_size_y=30.0)
    # 3x3 neighborhood around (4, 4) must all be SLOPE_NODATA / ASPECT_NODATA
    assert np.all(slope[3:6, 3:6] == SLOPE_NODATA)
    assert np.all(aspect[3:6, 3:6] == ASPECT_NODATA)
    # Pixels away from the hole (with valid 0 m and -15 m) must have finite valid slopes
    assert slope[2, 2] == 0.0
    assert slope[2, 7] == 0.0


def test_windowed_horn_matches_full_array_exactly() -> None:
    rng = np.random.default_rng(42)
    z = (200.0 + rng.normal(0.0, 25.0, size=(70, 65))).astype(np.float32)
    z[15, 16] = ELEVATION_NODATA
    s_full, a_full, f_full = compute_slope_aspect_horn(z, pixel_size_x=30.0, pixel_size_y=30.0)
    s_win, a_win, f_win = compute_slope_aspect_windowed(
        z, pixel_size_x=30.0, pixel_size_y=30.0, block_size=16
    )
    assert np.array_equal(s_full, s_win)
    assert np.array_equal(a_full, a_win)
    assert np.array_equal(f_full, f_win)


def test_hillshade_reserves_zero_for_nodata() -> None:
    rows, cols = np.mgrid[0:10, 0:10]
    z = (100.0 + cols * 50.0).astype(np.float32)
    z[5, 5] = ELEVATION_NODATA
    hs = compute_hillshade(z, pixel_size_x=30.0, pixel_size_y=30.0)
    assert hs.dtype == np.uint8
    assert hs[0, 0] == HILLSHADE_NODATA
    assert np.all(hs[4:7, 4:7] == HILLSHADE_NODATA)
    valid = hs[1:-1, 1:-1]
    assert np.all(valid[valid != HILLSHADE_NODATA] >= 1)
    assert np.all(valid[valid != HILLSHADE_NODATA] <= 255)


def test_circular_aspect_wraparound_and_cancellation() -> None:
    # 359 deg and 1 deg must average to 0 deg (North), NOT 180 deg!
    wrap = compute_circular_aspect_stats(np.array([359.0, 1.0], dtype=np.float64))
    assert wrap.circular_mean_deg is not None
    assert wrap.circular_mean_deg < 0.01 or wrap.circular_mean_deg > 359.99
    assert wrap.mean_resultant_length is not None and wrap.mean_resultant_length > 0.999
    assert wrap.dominant_sector == "N"
    assert wrap.reliable is True

    # Perfectly opposing aspects (0 and 180) cancel out -> R == 0, unreliable
    cancel = compute_circular_aspect_stats(np.array([0.0, 180.0], dtype=np.float64))
    assert cancel.mean_resultant_length == 0.0
    assert cancel.circular_mean_deg is None
    assert cancel.dominant_sector is None
    assert cancel.reliable is False


def test_mosaic_reprojection_cog_zonal_and_sampling_end_to_end(tmp_path: Path) -> None:
    # Two adjacent synthetic WGS84 tiles covering [28.0..28.2, 37.0..37.1]
    res = 0.001
    cols, rows = 100, 100
    r_idx, c_idx = np.mgrid[0:rows, 0:cols]
    # Gentle east-rising slope across both tiles seamlessly
    arr1 = (100.0 + c_idx * 2.0 + (rows - r_idx) * 1.0).astype(np.float32)
    arr2 = (100.0 + (cols + c_idx) * 2.0 + (rows - r_idx) * 1.0).astype(np.float32)

    t1 = _write_geotiff(
        tmp_path / "raw" / "tile_w.tif",
        arr1,
        transform=Affine(res, 0.0, 28.0, 0.0, -res, 37.1),
    )
    t2 = _write_geotiff(
        tmp_path / "raw" / "tile_e.tif",
        arr2,
        transform=Affine(res, 0.0, 28.1, 0.0, -res, 37.1),
    )

    mosaic_path = tmp_path / "temp" / "mosaic.tif"
    m_meta = build_mosaic([t1, t2], mosaic_path, vertical_datum="EGM2008")
    assert m_meta.width == 200
    assert m_meta.height == 100
    assert m_meta.crs == "EPSG:4326"
    assert m_meta.vertical_datum == "EGM2008"

    # MultiPolygon with hole inside the mosaic
    outer = Polygon(
        [(28.02, 37.02), (28.18, 37.02), (28.18, 37.08), (28.02, 37.08), (28.02, 37.02)],
        holes=[[(28.08, 37.04), (28.10, 37.04), (28.10, 37.06), (28.08, 37.06), (28.08, 37.04)]],
    )
    aoi_wgs84 = MultiPolygon([outer])
    out_dir = tmp_path / "processed"
    derived = derive_mugla_terrain_rasters(
        mosaic_path=mosaic_path,
        aoi_wgs84=aoi_wgs84,
        output_dir=out_dir,
        temp_dir=tmp_path / "temp",
        pixel_size_m=60.0,
    )
    assert set(derived.keys()) == {"ELEVATION", "SLOPE", "ASPECT", "HILLSHADE"}
    for role, meta in derived.items():
        ok, issues = validate_cog(meta.path)
        assert ok, f"{role} failed COG validation: {issues}"
        assert meta.crs == "EPSG:32635"
        assert meta.vertical_datum == "EGM2008"
        assert meta.valid_pixel_count > 0

    # Offline regeneration determinism check (content_sha256 must match exactly)
    derived_replay = derive_mugla_terrain_rasters(
        mosaic_path=mosaic_path,
        aoi_wgs84=aoi_wgs84,
        output_dir=tmp_path / "processed_replay",
        temp_dir=tmp_path / "temp_replay",
        pixel_size_m=60.0,
    )
    for role in derived:
        assert derived[role].content_sha256 == derived_replay[role].content_sha256

    # Zonal summaries: parent cell, two child halves, and tiny sliver outside
    aoi_proj = project_geometry(aoi_wgs84)
    minx, miny, maxx, maxy = aoi_proj.bounds
    midx = (minx + maxx) / 2.0
    p_id = uuid4()
    c1_id = uuid4()
    c2_id = uuid4()
    empty_id = uuid4()
    sliver = box(minx - 5000.0, miny - 5000.0, minx - 4990.0, miny - 4990.0)

    parent_sums = summarize_grid_cells(
        cells=[(p_id, aoi_proj), (empty_id, sliver)],
        elevation_path=derived["ELEVATION"].path,
        slope_path=derived["SLOPE"].path,
        aspect_path=derived["ASPECT"].path,
    )
    child_sums = summarize_grid_cells(
        cells=[
            (c1_id, aoi_proj.intersection(box(minx, miny, midx, maxy))),
            (c2_id, aoi_proj.intersection(box(midx, miny, maxx, maxy))),
        ],
        elevation_path=derived["ELEVATION"].path,
        slope_path=derived["SLOPE"].path,
        aspect_path=derived["ASPECT"].path,
    )
    p_map = {s.cell_id: s for s in parent_sums}
    c_map = {s.cell_id: s for s in child_sums}
    assert p_map[p_id].quality_status == "AVAILABLE"
    assert p_map[p_id].elev_mean_m is not None
    assert p_map[empty_id].quality_status == "NO_VALID_PIXELS"
    assert p_map[empty_id].elev_mean_m is None
    assert p_map[empty_id].slope_mean_deg is None

    consistency = verify_parent_child_consistency(
        {p_id: p_map[p_id]}, c_map, {c1_id: p_id, c2_id: p_id}
    )
    assert consistency["compared_parents"] == 1
    assert consistency["max_mean_elevation_diff_m"] < 0.5

    # Point sampling: inside AOI, inside hole (NO_DATA), outside AOI
    s_in = sample_terrain_point(
        longitude=28.05,
        latitude=37.05,
        elevation_path=derived["ELEVATION"].path,
        slope_path=derived["SLOPE"].path,
        aspect_path=derived["ASPECT"].path,
        inside_aoi=True,
        method="bilinear",
    )
    assert s_in.status == "AVAILABLE"
    assert s_in.elevation_m is not None
    assert s_in.aspect_method == "nearest_only"

    s_hole = sample_terrain_point(
        longitude=28.09,
        latitude=37.05,
        elevation_path=derived["ELEVATION"].path,
        slope_path=derived["SLOPE"].path,
        aspect_path=derived["ASPECT"].path,
        inside_aoi=True,
        method="nearest",
    )
    assert s_hole.status == "NO_DATA"
    assert s_hole.elevation_m is None

    s_out = sample_terrain_point(
        longitude=27.0,
        latitude=36.0,
        elevation_path=derived["ELEVATION"].path,
        slope_path=derived["SLOPE"].path,
        aspect_path=derived["ASPECT"].path,
        inside_aoi=False,
    )
    assert s_out.status == "OUTSIDE_AOI"
    assert s_out.elevation_m is None


def test_security_allowlist_path_traversal_and_tile_planning(tmp_path: Path) -> None:
    assert validate_dem_url("https://copernicus-dem-30m.s3.amazonaws.com/tileList.txt")
    with pytest.raises(TerrainDownloadError):
        validate_dem_url("http://copernicus-dem-30m.s3.amazonaws.com/tileList.txt")
    with pytest.raises(TerrainDownloadError):
        validate_dem_url("https://evil.example.com/tile.tif")
    with pytest.raises(TerrainDownloadError):
        validate_dem_url("https://user:pass@copernicus-dem-30m.s3.amazonaws.com/tile.tif")

    for bad in ("../secret", "/etc/passwd", "C:\\Windows\\win.ini", "terrain\\raw\\a.tif", ""):
        with pytest.raises(UnsafeObjectRefError):
            resolve_safe_asset_path(tmp_path, bad)

    safe = resolve_safe_asset_path(tmp_path, "terrain/processed/mugla-v1/elevation.cog.tif")
    assert safe.is_relative_to(tmp_path.resolve())

    assert format_glo30_tile_id(37, 28) == "Copernicus_DSM_COG_10_N37_00_E028_00_DEM"
    plan = build_acquisition_plan(
        aoi_id=str(uuid4()),
        aoi_version="1",
        bounds_wgs84=(27.118, 36.235, 29.793, 37.602),
        spec=COPERNICUS_GLO30_SPEC,
    )
    assert plan["tile_count"] == 6
    assert "Copernicus_DSM_COG_10_N37_00_E028_00_DEM" in plan["tile_ids"]

    with pytest.raises(ValueError, match="bounded pilot"):
        required_tile_ids_for_bounds((25.0, 35.0, 45.0, 42.0))

    # CRS mismatch rejection in validate_raster_file
    p = _write_geotiff(
        tmp_path / "bad_crs.tif",
        np.ones((4, 4), dtype=np.float32),
        transform=Affine(30.0, 0.0, 500000.0, 0.0, -30.0, 4100000.0),
        crs="EPSG:32635",
    )
    with pytest.raises(TerrainProcessingError, match="CRS mismatch"):
        validate_raster_file(p, expected_crs="EPSG:4326")
