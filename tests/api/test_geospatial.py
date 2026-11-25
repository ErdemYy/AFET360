"""Synthetic geospatial regression fixtures. Real pilot geometry remains local."""

import asyncio
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from uuid import UUID, uuid4

import httpx
import pytest
from shapely.geometry import shape
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from afet360_api.config import Settings
from afet360_api.geospatial_routes import parse_bbox
from afet360_api.main import create_app
from scripts.geospatial import run, validate_geometry
from scripts.operations_test_db import isolated_database

SHELL = [[28, 36.9], [28.32, 36.9], [28.32, 37.16], [28, 37.16], [28, 36.9]]
HOLE = [[28.09, 37.02], [28.15, 37.02], [28.15, 37.08], [28.09, 37.08], [28.09, 37.02]]


def polygon():
    return validate_geometry(
        json.dumps({"type": "Polygon", "coordinates": [SHELL, HOLE]}).encode()
    )


@pytest.mark.parametrize(
    "body",
    [
        b"null",
        b'{"type":"Polygon","coordinates":[]}',
        b'{"type":"Point","coordinates":[28,37]}',
        b'{"type":"Polygon","coordinates":[[[28,37],[29,38],[29,37],[28,38],[28,37]]]}',
        b'{"type":"Polygon","coordinates":[[[28,37],[29,38],[29,37],[28,38]]]}',
        b'{"type":"Polygon","coordinates":[[[28,37,4],[29,38],[29,37],[28,37]]]}',
        b'{"type":"Polygon","coordinates":[[[NaN,37],[29,38],[29,37],[28,37]]]}',
        b'{"type":"Polygon","coordinates":[[[181,37],[29,38],[29,37],[181,37]]]}',
    ],
)
def test_geometry_rejects_invalid_input(body):
    with pytest.raises(ValueError, match="Invalid two-dimensional"):
        validate_geometry(body)


def test_geometry_preserves_hole_and_multipart():
    result = polygon()
    assert len(result.coordinates) == 2
    island = [[28.4, 37], [28.41, 37], [28.41, 37.01], [28.4, 37]]
    multipart = validate_geometry(
        json.dumps(
            {"type": "MultiPolygon", "coordinates": [[SHELL, HOLE], [island]]}
        ).encode()
    )
    assert len(multipart.coordinates) == 2
    assert parse_bbox("28,36.9,28.32,37.16")["east"] == 28.32


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_OPERATIONS_DB_TESTS") != "1",
    reason="Explicit opt-in for isolated PostGIS integration",
)
def test_geospatial_generation_regeneration_and_read_routes(monkeypatch):
    with isolated_database() as (_, owner, runtime):
        geometry = polygon()

        def generate():
            with owner.begin() as connection:
                return run(connection, geometry, write=True)

        with (
            pytest.raises(RuntimeError, match="test rollback"),
            owner.begin() as connection,
        ):
            run(connection, geometry, write=True)
            raise RuntimeError("test rollback")
        with runtime.connect() as connection:
            assert (
                connection.scalar(text("SELECT count(*) FROM science.grid_manifests"))
                == 0
            )
        with ThreadPoolExecutor(max_workers=2) as pool:
            first, second = tuple(pool.map(lambda _: generate(), range(2)))
        assert first == second
        with runtime.connect() as connection:
            assert run(connection, geometry, write=False) == first

        parent, child = (item["manifest"]["grid_id"] for item in first["grids"])
        assert first["grids"][0]["verification"]["partial"] > 0
        with runtime.connect() as connection:
            assert (
                connection.scalar(
                    text("""
                SELECT count(*) FROM science.grid_cell_metrics m
                JOIN science.spatial_cells c ON c.id=m.cell_id
                JOIN science.spatial_cells p ON p.id=m.parent_cell_id
                WHERE c.grid_id=:child AND (p.grid_id<>:parent OR
                    p."row"<>floor(c."row"/2.0) OR p."column"<>floor(c."column"/2.0))
            """),
                    {"child": UUID(child), "parent": UUID(parent)},
                )
                == 0
            )
            corner = connection.execute(
                text("""
                SELECT ST_X(point),ST_Y(point),c.id FROM science.spatial_cells c
                JOIN science.grid_cell_metrics m ON m.cell_id=c.id
                CROSS JOIN LATERAL ST_Transform(
                    ST_SetSRID(ST_MakePoint(c."column"*5000,c."row"*5000),32635),4326
                ) point
                WHERE c.grid_id=:child AND m.fraction=1 ORDER BY c."row",c."column" LIMIT 1
            """),
                {"child": UUID(child)},
            ).one()
            assert (
                connection.scalar(
                    text("""
                SELECT count(*) FROM pg_indexes WHERE schemaname='science'
                    AND indexname IN ('ix_cell_geometry','ix_spatial_association_location')
                    AND indexdef LIKE '%USING gist%'
            """)
                )
                == 2
            )
            assert not connection.scalar(
                text("""
                SELECT has_table_privilege('afet360_ops_worker','science.spatial_associations','INSERT')
            """)
            )
        with (
            pytest.raises(DBAPIError, match="Managed grid"),
            runtime.begin() as connection,
        ):
            connection.execute(
                text("""
                INSERT INTO science.spatial_cells (id,grid_id,"row","column",geometry)
                SELECT :id,grid_id,0,0,geometry FROM science.spatial_cells WHERE grid_id=:child LIMIT 1
            """),
                {"id": uuid4(), "child": UUID(child)},
            )
        with pytest.raises(DBAPIError), owner.begin() as connection:
            connection.execute(text("DELETE FROM science.grid_manifests"))

        app = create_app(
            Settings(database_url=runtime.url.render_as_string(hide_password=False))
        )

        async def exercise():
            prefix = "/api/v1/geospatial"
            async with (
                app.router.lifespan_context(app),
                httpx.AsyncClient(
                    transport=httpx.ASGITransport(app=app),
                    base_url="http://localhost",
                ) as client,
            ):

                async def get(path, status=200, **params):
                    result = await client.get(prefix + path, params=params)
                    assert result.status_code == status, (path, result.text)
                    return result.json()

                readiness = await get("/status")
                assert (
                    readiness["aois"],
                    readiness["grids"],
                    readiness["observation_coverage"],
                ) == (1, 2, "UNKNOWN")
                references = await get("/reference-boundaries")
                assert (
                    references["features"][0]["properties"]["details"]["relation"]
                    == 223136
                )
                aoi = (await get("/aois"))["features"][0]
                assert aoi == await get(f"/aois/{aoi['id']}")
                assert aoi["id"] != aoi["properties"]["boundary_revision_id"]
                assert not shape(aoi["geometry"]).covers(
                    shape({"type": "Point", "coordinates": [28.12, 37.05]})
                )
                assert (
                    aoi["properties"]["details"]["attribution"]
                    == "© OpenStreetMap contributors"
                )
                assert aoi["properties"]["details"]["license"] == "ODbL 1.0"
                definitions = await get("/grids", resolution=5000)
                assert definitions["items"][0] == await get(f"/grids/{child}")
                assert definitions["items"][0]["details"]["parent_grid_id"] == parent

                path = f"/grids/{child}/cells"
                page = await get(path, limit=1)
                item = page["features"][0]
                assert (
                    item["id"]
                    != (await get(path, limit=1, offset=1))["features"][0]["id"]
                )
                filtered = await get(path, bbox="28.001,36.901,28.002,36.902")
                assert (
                    0
                    < len(filtered["features"])
                    < first["grids"][1]["manifest"]["cell_count"]
                )
                assert not (await get(path, bbox="29,38,29.01,38.01"))["features"]
                detail = await get(f"{path}/{item['id']}")
                assert shape(detail["geometry"]).is_valid
                assert detail["properties"]["full_area_m2"] == 25_000_000
                assert shape(detail["geometry"]).covers(
                    shape(detail["properties"]["representative_point"])
                )
                cell_data = await get(f"{path}/{item['id']}/summary")
                assert cell_data["weather_sampling"] == "NOT_SAMPLED"
                assert (
                    cell_data["firms_detections"] == 0
                    and cell_data["observation_coverage"] == "UNKNOWN"
                )

                assigned = await get(
                    "/lookup", grid_id=child, longitude=corner[0], latitude=corner[1]
                )
                assert assigned["cell_id"] == str(corner[2])
                outside = await get(
                    "/lookup", grid_id=child, longitude=28.12, latitude=37.05
                )
                assert outside["status"] == "OUTSIDE_AOI" and outside["cell_id"] is None
                boundary = await get(
                    "/lookup", grid_id=child, longitude=28, latitude=36.9
                )
                assert boundary["inside_aoi"] and boundary["status"] == "ASSIGNED"

                manifest = await get("/layers", grid_id=child)
                modes = {item["id"]: item["mode"] for item in manifest["items"]}
                assert (
                    modes["firms-historical"] == "HISTORICAL"
                    and modes["firms-live"] == "LIVE"
                )
                window = {
                    "start": "2026-10-01T00:00:00Z",
                    "end": "2026-11-01T00:00:00Z",
                }
                layer = "/layers/firms-historical/features"
                empty = await get(layer, grid_id=child, **window)
                assert not empty["features"] and not empty["metadata"]["as_of_eligible"]
                await get("/layers/afad/features", 422, grid_id=child, **window)
                await get(
                    layer, 422, grid_id=child, start=window["end"], end=window["start"]
                )
                await get(
                    layer,
                    422,
                    grid_id=child,
                    **window,
                    radius_m=100,
                    longitude=28,
                    latitude=999,
                )
                await get(
                    layer,
                    422,
                    grid_id=child,
                    **window,
                    radius_m=55000,
                    longitude=28,
                    latitude=37,
                )
                await get(layer, 422, grid_id=child, **window, longitude=28)
                await get("/lookup", 422, grid_id=child, longitude="NaN", latitude=28)
                await get(path, 422, bbox="28,36,27,37")
                await get(path, 422, bbox="-180,-90,180,90")
                await get(path, 422, limit=101)
                await get("/grids", 422, resolution=1)
                await get(f"/grids/{uuid4()}", 404)
                await get(f"/aois/{uuid4()}", 404)
                await get(f"{path}/{uuid4()}", 404)
                assert (
                    await client.post(prefix + "/status", json={"geometry": "test"})
                ).status_code == 413
                monkeypatch.setattr(
                    "afet360_api.geospatial_routes.MAX_RESPONSE_BYTES", 32
                )
                await get(path, 413)

        with asyncio.Runner(
            loop_factory=asyncio.SelectorEventLoop if sys.platform == "win32" else None
        ) as runner:
            runner.run(exercise())
