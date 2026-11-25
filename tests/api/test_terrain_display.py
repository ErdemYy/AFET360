"""Unit tests for Terrarium RGB encoding, display colormaps, tile cache, profile, and contours."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import rasterio
from rasterio.transform import Affine
from shapely.geometry import Polygon

from afet360_api.terrain.catalog import ASPECT_NODATA, ELEVATION_NODATA, HILLSHADE_NODATA, SLOPE_NODATA
from afet360_api.terrain.display import (
    colorize_aspect,
    colorize_elevation,
    colorize_hillshade,
    colorize_slope,
    decode_terrarium_rgb,
    encode_png,
    encode_terrarium_rgb,
    generate_contours_geojson,
    render_display_tile,
    sample_elevation_profile,
    tile_intersects_bounds,
)
from afet360_api.terrain.processing import derive_mugla_terrain_rasters


def test_terrarium_rgb_roundtrip_and_nodata_baseline() -> None:
    vals = np.array(
        [[-3.258, 0.0, 418.423, 3012.471, ELEVATION_NODATA]],
        dtype=np.float32,
    )
    rgb = encode_terrarium_rgb(vals, nodata=ELEVATION_NODATA)
    assert rgb.dtype == np.uint8
    assert rgb.shape == (1, 5, 3)
    # NoData must map to flat 0.0 m baseline (128, 0, 0), never -9999 m spike
    assert tuple(int(c) for c in rgb[0, 4]) == (128, 0, 0)

    decoded = decode_terrarium_rgb(rgb)
    for idx, expected in enumerate((-3.258, 0.0, 418.423, 3012.471, 0.0)):
        assert abs(float(decoded[0, idx]) - expected) <= 0.0025

    png = encode_png(rgb)
    assert png.startswith(b"\x89PNG\r\n\x1a\n")


def test_thematic_colormaps_nodata_cyclic_aspect_and_flat() -> None:
    e_rgba = colorize_elevation(np.array([[0.0, 1500.0, ELEVATION_NODATA]], dtype=np.float32))
    assert e_rgba[0, 0, 3] == 255
    assert e_rgba[0, 1, 3] == 255
    assert e_rgba[0, 2, 3] == 0

    s_rgba = colorize_slope(np.array([[0.0, 45.0, SLOPE_NODATA]], dtype=np.float32))
    assert s_rgba[0, 0, 3] == 255
    assert s_rgba[0, 2, 3] == 0

    # Aspect 0 deg and 360 deg must have identical RGB; flat (valid elev, ASPECT_NODATA) must be neutral slate
    asp = np.array([[0.0, 360.0, ASPECT_NODATA, ASPECT_NODATA]], dtype=np.float32)
    elev = np.array([[500.0, 500.0, 500.0, ELEVATION_NODATA]], dtype=np.float32)
    a_rgba = colorize_aspect(asp, elev)
    assert np.array_equal(a_rgba[0, 0], a_rgba[0, 1])
    # Flat pixel: neutral slate (123, 138, 151, 185), distinct from North and from NoData
    assert tuple(int(c) for c in a_rgba[0, 2]) == (123, 138, 151, 185)
    assert not np.array_equal(a_rgba[0, 2, :3], a_rgba[0, 0, :3])
    # True NoData pixel: fully transparent
    assert a_rgba[0, 3, 3] == 0

    h_rgba = colorize_hillshade(np.array([[HILLSHADE_NODATA, 1, 200]], dtype=np.uint8))
    assert h_rgba[0, 0, 3] == 0
    assert h_rgba[0, 1, 3] == 255
    assert h_rgba[0, 2, 0] == 200


def test_tile_bounds_render_cache_profile_and_contours(tmp_path: Path) -> None:
    mugla_bounds = (27.118, 36.235, 29.793, 37.602)
    # z=8 tile covering central Muğla (28.365, 37.216) -> x=148, y=99
    assert tile_intersects_bounds(8, 148, 99, mugla_bounds) is True
    assert tile_intersects_bounds(8, 0, 0, mugla_bounds) is False
    assert tile_intersects_bounds(8, -1, 99, mugla_bounds) is False

    # Build a tiny synthetic mosaic + derived COGs
    res = 0.002
    rows, cols = 100, 100
    r_idx, c_idx = np.mgrid[0:rows, 0:cols]
    arr = (100.0 + c_idx * 4.0 + (rows - r_idx) * 3.0).astype(np.float32)
    mosaic = tmp_path / "temp" / "mosaic.tif"
    mosaic.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(
        mosaic,
        "w",
        driver="GTiff",
        height=rows,
        width=cols,
        count=1,
        dtype="float32",
        crs="EPSG:4326",
        transform=Affine(res, 0.0, 28.0, 0.0, -res, 37.2),
        nodata=ELEVATION_NODATA,
    ) as dst:
        dst.write(arr, 1)

    aoi = Polygon([(28.02, 37.02), (28.18, 37.02), (28.18, 37.18), (28.02, 37.18), (28.02, 37.02)])
    derived = derive_mugla_terrain_rasters(
        mosaic_path=mosaic,
        aoi_wgs84=aoi,
        output_dir=tmp_path / "processed",
        temp_dir=tmp_path / "temp",
        pixel_size_m=60.0,
    )
    asset_paths = {role: meta.path for role, meta in derived.items()}

    # Render all 5 layers and verify cache MISS -> HIT
    for layer in ("dem-terrarium", "elevation", "slope", "aspect", "hillshade"):
        png1, hit1 = render_display_tile(
            layer=layer,  # type: ignore[arg-type]
            z=9,
            x=296,
            y=199,
            storage_root=tmp_path,
            dataset_id="696da7d2-3bf6-5fe6-bc1a-732c8574a8a6",
            asset_paths=asset_paths,
        )
        png2, hit2 = render_display_tile(
            layer=layer,  # type: ignore[arg-type]
            z=9,
            x=296,
            y=199,
            storage_root=tmp_path,
            dataset_id="696da7d2-3bf6-5fe6-bc1a-732c8574a8a6",
            asset_paths=asset_paths,
        )
        assert hit1 is False and hit2 is True
        assert png1 == png2
        assert png1.startswith(b"\x89PNG\r\n\x1a\n")

    # Elevation profile
    prof = sample_elevation_profile(
        start_lon=28.04,
        start_lat=37.05,
        end_lon=28.16,
        end_lat=37.15,
        samples=20,
        elevation_path=asset_paths["ELEVATION"],
        slope_path=asset_paths["SLOPE"],
    )
    assert prof["sample_count"] == 20
    assert prof["valid_samples"] > 10
    assert prof["total_distance_m"] > 10_000
    assert prof["max_elevation_m"] > prof["min_elevation_m"]

    with pytest.raises(ValueError, match="exceeds limit"):
        sample_elevation_profile(
            start_lon=27.0,
            start_lat=36.0,
            end_lon=33.0,
            end_lat=40.0,
            samples=10,
            elevation_path=asset_paths["ELEVATION"],
            slope_path=asset_paths["SLOPE"],
        )

    # Contours
    contours = generate_contours_geojson(
        elevation_path=asset_paths["ELEVATION"],
        storage_root=tmp_path,
        dataset_id="696da7d2-3bf6-5fe6-bc1a-732c8574a8a6",
        interval_m=100,
    )
    assert contours["type"] == "FeatureCollection"
    assert len(contours["features"]) > 0
