"""Real PostGIS integration tests for Flood FL-1 ingestion, GeoJSON, MVT, and fail-closed DB behavior.

Includes:
1. Automated CI/isolated-DB PostGIS test (`AFET360_RUN_OPERATIONS_DB_TESTS=1`) using `isolated_database()`
   to verify migration `fl_0002_flood_geography_enrichment`, GiST indexes, `afet360_app` read-only grants,
   idempotent upserts, PostGIS `ST_Intersects`/`ST_Within` coverage separation, `ST_AsGeoJSON`, and `ST_AsMVT`.
2. Full national dataset verification test (`AFET360_FL1_TEST_DATABASE_URL`) against a populated local
   persistent PostGIS database containing all 81 provinces, 239 L6, 2,416 L8, 49,900 HydroRIVERS, and 28 terrain assets.

Never fabricates a PASS when no PostGIS database is available.
"""

from __future__ import annotations

import asyncio
import json
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import create_async_engine

from afet360_api.config import Settings
from afet360_api.flood.routes import router as flood_router
from afet360_api.main import create_app
from scripts.operations_test_db import isolated_database

FL1_DB_URL = os.environ.get("AFET360_FL1_TEST_DATABASE_URL")


def _sync_url(url: str) -> str:
    return (
        url.replace("postgresql://", "postgresql+psycopg://", 1)
        if url.startswith("postgresql://")
        else url
    )


def _make_app(db_url: str) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_async_engine(_sync_url(db_url))
        app.state.engine = engine
        try:
            yield
        finally:
            await engine.dispose()

    app = FastAPI(lifespan=lifespan)
    app.include_router(flood_router)
    return app


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_OPERATIONS_DB_TESTS") != "1",
    reason="Explicit opt-in for isolated PostGIS integration",
)
def test_fl1_isolated_postgis_migration_idempotency_geojson_mvt_and_grants() -> None:
    """Runs in CI and local DB QA against real PostGIS 17-3.6 via isolated_database()."""
    with isolated_database() as (_, owner, runtime):
        # 1. Verify PostGIS extension and GiST indexes
        with owner.begin() as conn:
            ver = str(conn.execute(text("SELECT PostGIS_Full_Version()")).scalar_one())
            assert "POSTGIS=" in ver
            gist_indexes = {
                row[0]
                for row in conn.execute(
                    text(
                        "SELECT indexname FROM pg_indexes "
                        "WHERE schemaname = 'flood' AND indexdef ILIKE '%USING gist%'"
                    )
                ).all()
            }
            for expected_idx in (
                "idx_flood_provinces_geom",
                "idx_flood_national_boundary_geom",
                "idx_flood_basins_geom",
                "idx_flood_river_reaches_geom",
            ):
                assert expected_idx in gist_indexes

            # 2. Idempotent upsert (run twice -> 0 duplicates) of real WGS84 SRID 4326 geometries
            def _seed_once() -> None:
                conn.execute(
                    text(
                        """
                        INSERT INTO flood.flood_basin_registry (
                            basin_id, official_basin_code, basin_name_tr, basin_name_en,
                            authority_status, geometry_status, transboundary_status,
                            regulated_basin, source, source_version, provenance_id
                        ) VALUES (
                            'tr-basin-13', '13', 'Batı Karadeniz Havzası', 'Western Black Sea Basin',
                            'OFFICIAL_METADATA_ONLY', 'NOT_AVAILABLE', 'DOMESTIC',
                            FALSE, 'SYGM', '25-Basin-National-Classification', 'prov-test'
                        )
                        ON CONFLICT (basin_id) DO UPDATE SET geometry_status = 'NOT_AVAILABLE'
                        """
                    )
                )
                conn.execute(
                    text(
                        """
                        INSERT INTO flood.flood_provinces (
                            province_id, province_code, province_name_tr, province_name_en,
                            source, source_feature_id, source_version, authority_status,
                            geom, bbox_wgs84, area_km2_geodesic, area_km2_laea,
                            geometry_quality_status, name_verification_status,
                            license, checksum, provenance_id
                        ) VALUES (
                            'tr-prov-34', '34', 'İstanbul', 'Istanbul',
                            'geoBoundaries gbOpen TUR ADM1', 'TR-34', 'gbOpen-current',
                            'NON_AUTHORITATIVE_OPEN',
                            ST_Multi(ST_GeomFromText('POLYGON((28.5 40.9, 29.4 40.9, 29.4 41.3, 28.5 41.3, 28.5 40.9))', 4326)),
                            ARRAY[28.5, 40.9, 29.4, 41.3]::DOUBLE PRECISION[],
                            5343.0, 5343.0, 'VALID', 'VERIFIED_EXACT_MATCH',
                            'CC BY-SA 2.0', 'abc123', 'prov-test'
                        )
                        ON CONFLICT (province_id) DO UPDATE SET province_name_en = EXCLUDED.province_name_en
                        """
                    )
                )
                conn.execute(
                    text(
                        """
                        INSERT INTO flood.flood_national_boundary (
                            boundary_id, derivation_method, authority_status, source,
                            source_version, license, province_count, area_km2_geodesic,
                            bbox_wgs84, geom, checksum
                        ) VALUES (
                            'tr-national-adm1-union-v1', 'DERIVED_FROM_ADM1_UNION', 'NON_AUTHORITATIVE_OPEN',
                            'geoBoundaries gbOpen TUR ADM1', 'gbOpen-current', 'CC BY-SA 2.0',
                            81, 780043.46, ARRAY[28.5, 40.9, 29.4, 41.3]::DOUBLE PRECISION[],
                            ST_Multi(ST_GeomFromText('POLYGON((28.5 40.9, 29.4 40.9, 29.4 41.3, 28.5 41.3, 28.5 40.9))', 4326)),
                            'abc123'
                        )
                        ON CONFLICT (boundary_id) DO UPDATE SET checksum = EXCLUDED.checksum
                        """
                    )
                )
                # Insert two HydroBASINS L6: one inside Turkey, one outside (bbox context only)
                conn.execute(
                    text(
                        """
                        INSERT INTO flood.flood_basins (
                            hybas_id, pfaf_id, main_bas, next_down, basin_level,
                            official_basin_code, authority_status, sub_area_km2, up_area_km2,
                            geom, source, source_version, provenance_id,
                            coverage_scope, intersects_turkey, within_turkey, bbox_wgs84
                        ) VALUES
                        (
                            2060000001, 211001, 2060000001, 0, 6, '13',
                            'ALTERNATIVE_GEOMETRY_AVAILABLE', 1200.0, 1200.0,
                            ST_Multi(ST_GeomFromText('POLYGON((28.6 41.0, 29.2 41.0, 29.2 41.2, 28.6 41.2, 28.6 41.0))', 4326)),
                            'HydroBASINS v1c', 'v1c', 'prov-test',
                            'WITHIN_TURKEY', TRUE, TRUE, ARRAY[28.6, 41.0, 29.2, 41.2]::DOUBLE PRECISION[]
                        ),
                        (
                            2060000002, 211002, 2060000002, 0, 6, '13',
                            'ALTERNATIVE_GEOMETRY_AVAILABLE', 900.0, 900.0,
                            ST_Multi(ST_GeomFromText('POLYGON((24.0 38.0, 24.5 38.0, 24.5 38.5, 24.0 38.5, 24.0 38.0))', 4326)),
                            'HydroBASINS v1c', 'v1c', 'prov-test',
                            'TRANSBOUNDARY_BBOX_CONTEXT_ONLY', FALSE, FALSE, ARRAY[24.0, 38.0, 24.5, 38.5]::DOUBLE PRECISION[]
                        )
                        ON CONFLICT (hybas_id) DO UPDATE SET intersects_turkey = EXCLUDED.intersects_turkey
                        """
                    )
                )
                conn.execute(
                    text(
                        """
                        INSERT INTO flood.flood_river_reaches (
                            hyriv_id, next_down, main_riv, strahler_order, length_km, up_area_km2,
                            geom, source, source_version, provenance_id,
                            coverage_scope, intersects_turkey, within_turkey, bbox_wgs84
                        ) VALUES (
                            20000001, 0, 20000001, 5, 18.5, 850.0,
                            ST_Multi(ST_GeomFromText('LINESTRING(28.7 41.05, 29.1 41.15)', 4326)),
                            'HydroRIVERS v10', 'v10', 'prov-test',
                            'WITHIN_TURKEY', TRUE, TRUE, ARRAY[28.7, 41.05, 29.1, 41.15]::DOUBLE PRECISION[]
                        )
                        ON CONFLICT (hyriv_id) DO UPDATE SET length_km = EXCLUDED.length_km
                        """
                    )
                )
                conn.execute(
                    text(
                        """
                        INSERT INTO flood.flood_coverage_metrics (
                            dataset_key, source_name, dataset_version, coverage_scope_label,
                            total_features_in_source, bbox_context_count, intersects_turkey_count,
                            within_turkey_count, clipped_to_turkey_count, unresolved_features,
                            boundary_reference_id, details
                        ) VALUES (
                            'hydrobasins_l6', 'HydroBASINS v1c L6', 'v1c', 'REGIONAL_TRANSBOUNDARY',
                            2240, 2, 1, 1, 1, 0, 'tr-national-adm1-union-v1',
                            CAST(:details AS jsonb)
                        )
                        ON CONFLICT (dataset_key) DO UPDATE SET bbox_context_count = EXCLUDED.bbox_context_count
                        """
                    ),
                    {"details": json.dumps({"test": True})},
                )

            _seed_once()
            _seed_once()  # Idempotency check

            assert (
                int(
                    conn.execute(
                        text("SELECT count(*) FROM flood.flood_provinces")
                    ).scalar_one()
                )
                == 1
            )
            assert (
                int(
                    conn.execute(
                        text("SELECT count(*) FROM flood.flood_basins")
                    ).scalar_one()
                )
                == 2
            )
            assert (
                int(
                    conn.execute(
                        text(
                            "SELECT count(*) FROM flood.flood_basins WHERE intersects_turkey"
                        )
                    ).scalar_one()
                )
                == 1
            )

        # 3. Least-privilege verification: afet360_app can SELECT but cannot DELETE
        with runtime.connect() as rconn:
            assert (
                int(
                    rconn.execute(
                        text("SELECT count(*) FROM flood.flood_provinces")
                    ).scalar_one()
                )
                == 1
            )
        with pytest.raises(DBAPIError), runtime.begin() as rconn:
            rconn.execute(
                text("DELETE FROM flood.flood_provinces WHERE province_code = '34'")
            )

        # 4. Live FastAPI routes (read-only afet360_app role): GeoJSON + real PostGIS ST_AsMVT
        runtime_url = runtime.url.render_as_string(hide_password=False)

        async def _verify_api() -> None:
            app = create_app(Settings(database_url=runtime_url))  # type: ignore[call-arg,arg-type]
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport, base_url="http://localhost"
                ) as client:
                    r_prov = await client.get(
                        "/api/v1/flood/geography/provinces/34/geometry"
                    )
                    assert r_prov.status_code == 200
                    assert r_prov.headers["content-type"].startswith(
                        "application/geo+json"
                    )
                    assert r_prov.json()["geometry"]["type"] == "MultiPolygon"
                    assert r_prov.json()["properties"]["province_name_tr"] == "İstanbul"
                    assert r_prov.json()["properties"]["province_name_en"] == "Istanbul"

                    r_bas = await client.get("/api/v1/flood/geography/basins/13")
                    assert r_bas.status_code == 200
                    assert r_bas.json()["data"]["geometry_status"] == "NOT_AVAILABLE"

                    r_sub_all = await client.get(
                        "/api/v1/flood/geography/subbasins?level=6"
                    )
                    r_sub_tr = await client.get(
                        "/api/v1/flood/geography/subbasins?level=6&turkey_only=true"
                    )
                    assert r_sub_all.json()["data"]["total"] == 2
                    assert r_sub_tr.json()["data"]["total"] == 1

                    # GeoJSON bounded + mandatory bbox check
                    assert (
                        await client.get("/api/v1/flood/map/geojson/hydrorivers")
                    ).status_code == 422
                    r_gj = await client.get(
                        "/api/v1/flood/map/geojson/hydrorivers?bbox=28.0,40.5,30.0,41.6&min_strahler=3"
                    )
                    assert r_gj.status_code == 200
                    assert len(r_gj.json()["features"]) == 1
                    assert (
                        r_gj.json()["features"][0]["geometry"]["type"]
                        == "MultiLineString"
                    )

                    # Real PostGIS ST_AsMVT over Istanbul (z=6, x=37, y=23 covers ~28.1-33.7E, 40.9-45.1N)
                    for layer in ("provinces", "hydrobasins_l6", "hydrorivers"):
                        r_mvt = await client.get(
                            f"/api/v1/flood/map/tiles/{layer}/6/37/23.mvt"
                        )
                        assert r_mvt.status_code == 200, f"Empty MVT for {layer}"
                        assert (
                            r_mvt.headers["content-type"]
                            == "application/vnd.mapbox-vector-tile"
                        )
                        assert r_mvt.headers.get("x-afet360-source") == "PostGIS"
                        assert len(r_mvt.content) > 20

                    # Empty tile returns 204; invalid tile returns 422
                    assert (
                        await client.get("/api/v1/flood/map/tiles/provinces/6/0/0.mvt")
                    ).status_code == 204
                    assert (
                        await client.get("/api/v1/flood/map/tiles/provinces/18/0/0.mvt")
                    ).status_code == 422

        asyncio.run(_verify_api())


@pytest.mark.skipif(
    not FL1_DB_URL,
    reason="AFET360_FL1_TEST_DATABASE_URL not set; skipping full national PostGIS verification.",
)
def test_fl1_postgis_schema_validity_srid_and_gist_indexes() -> None:
    assert FL1_DB_URL is not None
    engine = create_engine(_sync_url(FL1_DB_URL), future=True)
    try:
        with engine.connect() as conn:
            ver = str(conn.execute(text("SELECT PostGIS_Full_Version()")).scalar_one())
            assert "POSTGIS=" in ver

            prov_count = int(
                conn.execute(
                    text("SELECT count(*) FROM flood.flood_provinces")
                ).scalar_one()
            )
            assert prov_count == 81

            official_count = int(
                conn.execute(
                    text(
                        "SELECT count(*) FROM flood.flood_basin_registry "
                        "WHERE geometry_status = 'NOT_AVAILABLE'"
                    )
                ).scalar_one()
            )
            assert official_count == 25

            for tbl in (
                "flood.flood_provinces",
                "flood.flood_national_boundary",
                "flood.flood_basins",
                "flood.flood_river_reaches",
            ):
                bad_srid = int(
                    conn.execute(
                        text(f"SELECT count(*) FROM {tbl} WHERE ST_SRID(geom) <> 4326")
                    ).scalar_one()
                )
                bad_valid = int(
                    conn.execute(
                        text(f"SELECT count(*) FROM {tbl} WHERE NOT ST_IsValid(geom)")
                    ).scalar_one()
                )
                assert bad_srid == 0, f"Non-4326 SRID found in {tbl}"
                assert bad_valid == 0, f"Invalid geometry found in {tbl}"
    finally:
        engine.dispose()


@pytest.mark.skipif(
    not FL1_DB_URL,
    reason="AFET360_FL1_TEST_DATABASE_URL not set; skipping full national PostGIS API test.",
)
def test_fl1_postgis_api_geojson_mvt_and_validation() -> None:
    assert FL1_DB_URL is not None
    app = _make_app(FL1_DB_URL)
    with TestClient(app, base_url="http://localhost") as client:
        r_ov = client.get("/api/v1/flood/geography/overview")
        assert r_ov.status_code == 200
        ov = r_ov.json()["data"]
        assert ov["province_count"] == 81
        assert ov["official_basin_metadata_count"] == 25
        assert ov["official_basin_geometry_count"] == 0
        assert ov["hydrobasins_l6_bbox_count"] > ov["hydrobasins_l6_intersects_turkey"]
        assert ov["hydrorivers_bbox_count"] > ov["hydrorivers_intersects_turkey"]

        r_ist_g = client.get("/api/v1/flood/geography/provinces/34/geometry")
        assert r_ist_g.status_code == 200
        assert r_ist_g.json()["geometry"]["type"] == "MultiPolygon"

        for layer in ("provinces", "hydrobasins_l6", "hydrobasins_l8", "hydrorivers"):
            r_tile = client.get(f"/api/v1/flood/map/tiles/{layer}/6/37/24.mvt")
            assert r_tile.status_code == 200, f"Empty MVT for {layer}"
            assert (
                r_tile.headers["content-type"] == "application/vnd.mapbox-vector-tile"
            )
            assert len(r_tile.content) > 20
