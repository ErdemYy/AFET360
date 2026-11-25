"""Isolated PostGIS DB persistence, immutability, least-privilege, and Terrain API tests."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path
from uuid import UUID, uuid4

import httpx
import numpy as np
import pytest
import rasterio
from rasterio.transform import Affine
from shapely import wkb
from shapely.geometry import shape
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.terrain.catalog import (
    COPERNICUS_GLO30_SPEC,
    ELEVATION_NODATA,
    build_acquisition_plan,
)
from afet360_api.terrain.persistence import persist_terrain_catalog
from afet360_api.terrain.processing import (
    derive_mugla_terrain_rasters,
    validate_cog,
)
from afet360_api.terrain.zonal import summarize_grid_cells
from scripts.geospatial import run as run_geospatial
from scripts.geospatial import validate_geometry
from scripts.operations_test_db import isolated_database

SHELL = [[28.0, 36.9], [28.25, 36.9], [28.25, 37.12], [28.0, 37.12], [28.0, 36.9]]
HOLE = [[28.08, 36.98], [28.14, 36.98], [28.14, 37.04], [28.08, 37.04], [28.08, 36.98]]


def _synthetic_aoi():
    return validate_geometry(
        json.dumps({"type": "Polygon", "coordinates": [SHELL, HOLE]}).encode()
    )


def _write_synthetic_mosaic(path: Path) -> Path:
    res = 0.002
    rows, cols = 140, 160
    r_idx, c_idx = np.mgrid[0:rows, 0:cols]
    arr = (150.0 + c_idx * 3.0 + (rows - r_idx) * 2.0).astype(np.float32)
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=rows,
        width=cols,
        count=1,
        dtype="float32",
        crs="EPSG:4326",
        transform=Affine(res, 0.0, 27.98, 0.0, -res, 37.16),
        nodata=ELEVATION_NODATA,
    ) as dst:
        dst.write(arr, 1)
    return path


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_OPERATIONS_DB_TESTS") != "1",
    reason="Explicit opt-in for isolated PostGIS integration",
)
def test_terrain_persistence_immutability_and_api(tmp_path: Path) -> None:
    with isolated_database() as (_, owner, runtime):
        geometry = _synthetic_aoi()
        with owner.begin() as conn:
            run_geospatial(conn, geometry, write=True)
            region_id = UUID(
                str(conn.execute(text("SELECT region_id FROM science.aoi_manifests LIMIT 1")).scalar_one())
            )
        aoi_geom = shape(geometry.model_dump())
        mosaic = _write_synthetic_mosaic(tmp_path / "temp" / "mosaic.tif")
        out_dir = tmp_path / "terrain" / "processed" / "test-v1"
        derived = derive_mugla_terrain_rasters(
            mosaic_path=mosaic,
            aoi_wgs84=aoi_geom,
            output_dir=out_dir,
            temp_dir=tmp_path / "temp",
            pixel_size_m=120.0,
        )
        derived_for_db = {}
        for role, meta in derived.items():
            ok, issues = validate_cog(meta.path)
            assert ok, f"{role}: {issues}"
            derived_for_db[role] = (f"terrain/processed/test-v1/{meta.path.name}", meta, ok)

        with owner.connect() as conn:
            grids = conn.execute(
                text(
                    "SELECT id, cell_size_m FROM science.grid_definitions "
                    "WHERE region_id = :rid ORDER BY cell_size_m DESC"
                ),
                {"rid": region_id},
            ).mappings().all()
            summaries_by_grid = {}
            for g in grids:
                gid = UUID(str(g["id"]))
                rows = conn.execute(
                    text(
                        "SELECT c.id, ST_AsBinary(m.clipped) AS wkb "
                        "FROM science.spatial_cells c "
                        "JOIN science.grid_cell_metrics m ON m.cell_id = c.id "
                        "WHERE c.grid_id = :gid"
                    ),
                    {"gid": gid},
                ).mappings().all()
                cells = [(UUID(str(r["id"])), wkb.loads(bytes(r["wkb"]))) for r in rows]
                summaries_by_grid[gid] = summarize_grid_cells(
                    cells=cells,
                    elevation_path=derived["ELEVATION"].path,
                    slope_path=derived["SLOPE"].path,
                    aspect_path=derived["ASPECT"].path,
                )

        plan = build_acquisition_plan(
            aoi_id=str(region_id),
            aoi_version="1",
            bounds_wgs84=(28.0, 36.9, 28.25, 37.12),
            spec=COPERNICUS_GLO30_SPEC,
        )
        raw_receipts = [
            {
                "tile_id": "SYNTHETIC_N36_E028",
                "object_ref": "terrain/raw/synthetic.tif",
                "file_size_bytes": mosaic.stat().st_size,
                "sha256": "a" * 64,
            }
        ]

        # 1. Persist first time
        with owner.begin() as conn:
            res1 = persist_terrain_catalog(
                conn,
                region_id=region_id,
                raw_tile_receipts=raw_receipts,
                derived_assets=derived_for_db,
                grid_summaries=summaries_by_grid,
                acquisition_plan=plan,
            )
        assert res1["inserted_dataset"] == 1
        assert res1["inserted_assets"] == 4
        assert res1["inserted_summaries"] > 0
        assert res1["idempotent_replay"] is False

        # 2. Idempotent replay (must insert 0 duplicates)
        with owner.begin() as conn:
            res2 = persist_terrain_catalog(
                conn,
                region_id=region_id,
                raw_tile_receipts=raw_receipts,
                derived_assets=derived_for_db,
                grid_summaries=summaries_by_grid,
                acquisition_plan=plan,
            )
        assert res2["idempotent_replay"] is True
        assert res2["raster_dataset_id"] == res1["raster_dataset_id"]

        # 3. Immutability trigger & least-privilege enforcement
        with pytest.raises(DBAPIError), owner.begin() as conn:
            conn.execute(text("DELETE FROM science.raster_datasets"))
        with pytest.raises(DBAPIError), runtime.begin() as conn:
            conn.execute(text("DELETE FROM science.grid_terrain_summaries"))

        # 4. Read-only Terrain API checks
        settings = Settings(database_url=runtime.url.render_as_string(hide_password=False))
        app = create_app(settings)
        app.state.terrain_storage_root = tmp_path

        async def _exercise_api() -> None:
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport, base_url="http://127.0.0.1"
                ) as client:
                    st = await client.get("/api/v1/terrain/status")
                    assert st.status_code == 200
                    st_body = st.json()
                    assert st_body["status"] == "TERRAIN_AVAILABLE"
                    assert st_body["automatic_collection_enabled"] is False
                    assert st_body["assets_present_on_disk"] == 4

                    ds_list = await client.get("/api/v1/terrain/datasets")
                    assert ds_list.status_code == 200
                    assert ds_list.json()["total"] == 1

                    ds_id = res1["raster_dataset_id"]
                    ds_one = await client.get(f"/api/v1/terrain/datasets/{ds_id}")
                    assert ds_one.status_code == 200
                    assert ds_one.json()["surface_type"] == "DSM"
                    assert ds_one.json()["vertical_datum"] == "EGM2008"

                    assert (await client.get(f"/api/v1/terrain/datasets/{uuid4()}")).status_code == 404

                    assets = await client.get("/api/v1/terrain/assets")
                    assert assets.status_code == 200
                    assert assets.json()["total"] == 4
                    # Never expose absolute host paths in API responses
                    assert str(tmp_path) not in assets.text

                    primary_gid = str(grids[0]["id"])
                    sums = await client.get(f"/api/v1/terrain/grids/{primary_gid}/summaries")
                    assert sums.status_code == 200
                    s_items = sums.json()["items"]
                    assert len(s_items) > 0
                    first_cell = s_items[0]["cell_id"]

                    cell_resp = await client.get(
                        f"/api/v1/terrain/grids/{primary_gid}/cells/{first_cell}"
                    )
                    assert cell_resp.status_code == 200
                    assert cell_resp.json()["vertical_datum"] == "EGM2008"

                    # Point sampling: inside AOI, outside AOI, invalid coords
                    samp_in = await client.get(
                        "/api/v1/terrain/sample",
                        params={"longitude": 28.04, "latitude": 36.95, "method": "bilinear"},
                    )
                    assert samp_in.status_code == 200
                    assert samp_in.json()["status"] == "AVAILABLE"
                    assert samp_in.json()["elevation_m"] is not None

                    samp_out = await client.get(
                        "/api/v1/terrain/sample",
                        params={"longitude": 27.0, "latitude": 36.0},
                    )
                    assert samp_out.status_code == 200
                    assert samp_out.json()["status"] == "OUTSIDE_AOI"

                    bad_coord = await client.get(
                        "/api/v1/terrain/sample",
                        params={"longitude": 999.0, "latitude": 37.0},
                    )
                    assert bad_coord.status_code == 422

                    # Missing-asset detection (recovery check)
                    derived["HILLSHADE"].path.unlink()
                    st_missing = await client.get("/api/v1/terrain/status")
                    assert st_missing.status_code == 200
                    assert st_missing.json()["status"] == "ASSET_MISSING"
                    assert st_missing.json()["assets_missing_on_disk"] == 1

        if sys.platform == "win32":
            asyncio.run(_exercise_api(), loop_factory=asyncio.SelectorEventLoop)
        else:
            asyncio.run(_exercise_api())
