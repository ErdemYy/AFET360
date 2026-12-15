"""LS-1 & LS-1R National Landslide Geography, CRS geodesic, ingestion, API, and isolated PostGIS tests."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
from shapely import wkb  # type: ignore[import-untyped]
from shapely.geometry import MultiPolygon, Polygon  # type: ignore[import-untyped]
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from afet360_api.config import Settings
from afet360_api.landslide.contracts import (
    CanonicalLandslideEvent,
    DatePrecision,
    GeometryPrecision,
    LandslideConceptClass,
)
from afet360_api.landslide.crs_analysis import compute_crs_comparison_report
from afet360_api.landslide.geo_ingestion import (
    CrosswalkLinkPayload,
    ProvinceGeometryPayload,
    classify_sliver,
    ingest_landslide_national_geography,
    parse_geoboundaries_provinces,
)
from afet360_api.landslide.provinces_ref import (
    GEOBOUNDARIES_TUR_ADM1_SHA256,
    PROVINCES_BY_CODE,
    TURKEY_PROVINCES_81,
    lookup_province,
)
from afet360_api.main import create_app
from afet360_api.science.common import DataOrigin
from scripts.operations_test_db import isolated_database


@pytest.fixture()
def client() -> TestClient:
    app = create_app(
        Settings(
            env="test",
            database_url=SecretStr(
                "postgresql+psycopg://testuser:testpass@127.0.0.1:5432/afet360_test"
            ),
        )
    )
    return TestClient(app, base_url="http://localhost")


def test_81_provinces_registry_completeness_and_lookup() -> None:
    assert len(TURKEY_PROVINCES_81) == 81
    codes = {p.province_code for p in TURKEY_PROVINCES_81}
    assert codes == {f"{i:02d}" for i in range(1, 82)}
    assert len(PROVINCES_BY_CODE) == 81

    rize = lookup_province("TR-53")
    assert rize is not None
    assert rize.name_tr == "Rize"
    assert rize.region == "BLACK_SEA"
    assert rize.utm_crs == "EPSG:32637"
    assert rize.pilot_role == "PRIMARY_RAINFALL_PILOT_CANDIDATE"

    assert lookup_province("53") == rize
    assert lookup_province("TR-PROV-53") == rize
    assert lookup_province("TR-99") is None

    total_area = sum(p.area_km2_geodesic for p in TURKEY_PROVINCES_81)
    assert 770_000.0 <= total_area <= 795_000.0


def test_crs_geodesic_area_comparison_proves_utm35n_east_distortion() -> None:
    report = compute_crs_comparison_report()
    assert report.storage_crs == "EPSG:4326"
    assert len(report.zones) >= 8
    assert all(not z.recommended_for_national_metric for z in report.zones)

    by_label = {b.region_label: b for b in report.benchmarks}
    hakkari = by_label["Hakkâri (Far East / UTM 38N)"]
    rize = by_label["Rize–Trabzon (Eastern Black Sea / UTM 37N)"]
    mugla = by_label["Muğla (West / UTM 35N)"]

    for b in report.benchmarks:
        assert abs(b.epsg_3035_error_pct) < 0.05
        assert abs(b.turkey_laea_error_pct) < 0.05
        assert abs(b.local_utm_error_pct) < 0.25

    assert abs(mugla.mugla_utm35n_error_pct) < 0.1
    assert rize.mugla_utm35n_error_pct > 3.0
    assert hakkari.mugla_utm35n_error_pct > 5.0


def test_canonical_event_ls1r_hardened_verification_invariants() -> None:
    digest = "c" * 64
    # Hash alone without geometry_verified=True must be rejected for EXACT_FOOTPRINT
    with pytest.raises(ValidationError):
        CanonicalLandslideEvent(
            event_id="evt-unverified-geom",
            source_record_ids=("rec-1",),
            data_origin=DataOrigin.SYNTHETIC,
            concept_class=LandslideConceptClass.LANDSLIDE_INVENTORY_GEOMETRY,
            occurrence_date_precision=DatePrecision.UNKNOWN,
            geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
            geometry_sha256=digest,
            geometry_verified=False,
        )

    # confirmed_independent_event=True cannot rely on default deduplication_method
    with pytest.raises(ValidationError):
        CanonicalLandslideEvent(
            event_id="evt-unverified-dedup",
            source_record_ids=("rec-1",),
            data_origin=DataOrigin.SYNTHETIC,
            concept_class=LandslideConceptClass.LANDSLIDE_INVENTORY_GEOMETRY,
            occurrence_date_precision=DatePrecision.UNKNOWN,
            confirmed_independent_event=True,
            deduplication_verified=True,
        )

    valid_evt = CanonicalLandslideEvent(
        event_id="evt-verified",
        source_record_ids=("rec-1", "rec-2"),
        data_origin=DataOrigin.SYNTHETIC,
        concept_class=LandslideConceptClass.LANDSLIDE_INVENTORY_GEOMETRY,
        occurrence_date_precision=DatePrecision.UNKNOWN,
        geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
        geometry_sha256=digest,
        geometry_verified=True,
        deduplication_method="MANUAL_EXPERT_CROSSCHECK_V1",
        deduplication_verified=True,
        confirmed_independent_event=True,
    )
    assert valid_evt.confirmed_independent_event is True


def test_sliver_classification_rules() -> None:
    assert classify_sliver(2.5, 0.5) is True
    assert classify_sliver(10.0, 0.8) is True
    assert classify_sliver(4.0, 2.0) is True
    assert classify_sliver(250.0, 15.0) is False


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/landslide/geography/provinces",
        "/api/v1/landslide/geography/provinces/TR-53",
        "/api/v1/landslide/geography/coverage",
        "/api/v1/landslide/geography/pilot-areas",
        "/api/v1/landslide/geography/crs-zones",
        "/api/v1/landslide/map/layers",
    ],
)
def test_ls1_geographic_endpoints_phase_and_safety_invariants(
    client: TestClient, path: str
) -> None:
    resp = client.get(path)
    assert resp.status_code == 200
    body = resp.json()
    assert body["module"] == "landslide"
    assert body["phase"] == "LS-1"
    assert body["research_only"] is True
    assert body["official_warning"] is False
    assert body["forecast_active"] is False


def test_ls1_db_backed_endpoints_return_503_when_db_unavailable(
    client: TestClient,
) -> None:
    # No live engine attached to TestClient without lifespan/DB -> 503
    assert (
        client.get("/api/v1/landslide/geography/provinces/TR-53/geometry").status_code
        == 503
    )
    assert client.get("/api/v1/landslide/geography/crosswalk").status_code == 503

    # Coverage endpoint gracefully reports database_availability=UNAVAILABLE
    cov = client.get("/api/v1/landslide/geography/coverage").json()["data"]
    assert cov["reference_provinces_registered"] == 81
    assert cov["database_availability"] == "UNAVAILABLE"
    assert cov["persisted_province_records"] is None


def test_ls1_provinces_filtering_and_limits(client: TestClient) -> None:
    resp = client.get("/api/v1/landslide/geography/provinces?region=BLACK_SEA&limit=5")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["total_matching"] == 18
    assert len(data["provinces"]) == 5

    resp_bbox = client.get(
        "/api/v1/landslide/geography/provinces?bbox=39.5,40.5,42.0,41.6"
    )
    assert resp_bbox.status_code == 200
    names = {p["name_tr"] for p in resp_bbox.json()["data"]["provinces"]}
    assert "Rize" in names

    assert (
        client.get("/api/v1/landslide/geography/provinces?bbox=42,40,39,41").status_code
        == 422
    )
    assert (
        client.get("/api/v1/landslide/geography/provinces?bbox=0,0,50,20").status_code
        == 422
    )
    assert (
        client.get("/api/v1/landslide/geography/provinces?limit=500").status_code == 422
    )
    assert client.get("/api/v1/landslide/geography/provinces/TR-99").status_code == 404


def test_real_geoboundaries_offline_read_only_verification_if_present() -> None:
    raw_path = Path(
        r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1\raw\geoBoundaries-TUR-ADM1.geojson"
    )
    if not raw_path.is_file():
        pytest.skip("Local read-only Flood geoBoundaries artifact not present in CI")
    sha, provinces = parse_geoboundaries_provinces(
        raw_path, expected_sha256=GEOBOUNDARIES_TUR_ADM1_SHA256
    )
    assert sha == GEOBOUNDARIES_TUR_ADM1_SHA256
    assert len(provinces) == 81
    assert len({p.province_code for p in provinces}) == 81
    assert all(p.area_km2_geodesic > 0 for p in provinces)


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_OPERATIONS_DB_TESTS") != "1",
    reason="Explicit opt-in for isolated PostGIS integration",
)
def test_ls1r_allowlist_idempotent_ingestion_and_populated_empty_api() -> None:
    with isolated_database() as (urls, owner, runtime):
        # 1. Explicit allowlist rejects unknown/typo license_status
        with pytest.raises(DBAPIError):
            with owner.begin() as conn:
                conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_source_registry (
                            dataset_id, provider, dataset_title, scope, turkey_coverage,
                            license_status, acquisition_status, production_ingestion_eligible,
                            redistribution_eligible, official_url, license_text, attribution
                        ) VALUES (
                            'typo-license', 'Test', 'Test', 'TURKEY_NATIONAL', 'NATIONAL',
                            'OPEN_TYPO_INVALID', 'METADATA_PROBED_ONLY', TRUE, FALSE,
                            'https://example.org', 'Typo', 'Test'
                        )
                        """
                    )
                )

        # 2. Non-commercial / research-only source CANNOT be marked redistribution_eligible=TRUE
        with pytest.raises(DBAPIError):
            with owner.begin() as conn:
                conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_source_registry (
                            dataset_id, provider, dataset_title, scope, turkey_coverage,
                            license_status, acquisition_status, production_ingestion_eligible,
                            redistribution_eligible, official_url, license_text, attribution
                        ) VALUES (
                            'noncomm-redist', 'HydroSHEDS', 'Test', 'INTERNATIONAL', 'NATIONAL',
                            'OPEN_NON_COMMERCIAL_OR_RESTRICTED', 'REUSED_FROM_CORE_PLATFORM',
                            TRUE, TRUE, 'https://example.org', 'WWF', 'Test'
                        )
                        """
                    )
                )

        # 3. Empty DB state via live API -> CONNECTED_EMPTY (NOT_AVAILABLE, 200)
        app = create_app(Settings(env="test", database_url=SecretStr(urls.runtime)))

        async def _query_api() -> tuple[dict, dict, dict]:
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport, base_url="http://localhost"
                ) as ac:
                    g = (
                        await ac.get(
                            "/api/v1/landslide/geography/provinces/TR-53/geometry"
                        )
                    ).json()
                    cw = (await ac.get("/api/v1/landslide/geography/crosswalk")).json()
                    cov = (await ac.get("/api/v1/landslide/geography/coverage")).json()
                    return g, cw, cov

        g_empty, cw_empty, cov_empty = asyncio.run(_query_api())
        assert g_empty["capability_state"] == "NOT_AVAILABLE"
        assert g_empty["data"]["database_status"] == "CONNECTED_EMPTY"
        assert cw_empty["capability_state"] == "NOT_AVAILABLE"
        assert cw_empty["data"]["database_status"] == "CONNECTED_EMPTY"
        assert cov_empty["data"]["database_availability"] == "AVAILABLE"
        assert cov_empty["data"]["persisted_province_records"] == 0

        # 4. Idempotent ingestion (run twice -> identical 1 province + 1 crosswalk row)
        rize_poly = MultiPolygon(
            [
                Polygon(
                    [
                        (40.4, 40.9),
                        (41.0, 40.9),
                        (41.0, 41.2),
                        (40.4, 41.2),
                        (40.4, 40.9),
                    ]
                )
            ]
        )
        rize_wkb = wkb.dumps(rize_poly, hex=False)
        prov_payload = ProvinceGeometryPayload(
            province_id="TR-53",
            province_code="53",
            iso_code="TR-53",
            name_tr="Rize",
            name_en="Rize",
            region="BLACK_SEA",
            utm_crs="EPSG:32637",
            turef_tm_crs="EPSG:5257",
            pilot_role="PRIMARY_RAINFALL_PILOT_CANDIDATE",
            authority_status="NON_AUTHORITATIVE_OPEN",
            license_text="CC BY-SA 2.0",
            area_km2_geodesic=3837.10,
            wkb_hex=rize_wkb.hex(),
            geometry_sha256="d" * 64,
            was_repaired=False,
        )
        cw_payload = CrosswalkLinkPayload(
            province_id="TR-53",
            hybas_id=2060012345,
            hybas_level=6,
            overlap_area_km2=2100.5,
            province_share_pct=54.74,
            is_sliver=False,
        )
        for _ in range(2):
            with owner.begin() as conn:
                ingest_landslide_national_geography(
                    conn,
                    provinces=[prov_payload],
                    source_sha256=GEOBOUNDARIES_TUR_ADM1_SHA256,
                    crosswalk_links=[cw_payload],
                )

        # 5. Populated DB state via live API -> AVAILABLE + real GeoJSON & crosswalk link
        g_pop, cw_pop, cov_pop = asyncio.run(_query_api())
        assert g_pop["capability_state"] == "AVAILABLE"
        assert g_pop["data"]["database_status"] == "CONNECTED_POPULATED"
        assert g_pop["data"]["geometry"]["type"] == "MultiPolygon"
        assert cw_pop["capability_state"] == "AVAILABLE"
        assert cw_pop["data"]["total_matching"] == 1
        assert cw_pop["data"]["links"][0]["hybas_id"] == 2060012345
        assert cov_pop["data"]["persisted_province_records"] == 1
        assert cov_pop["data"]["valid_persisted_geometries"] == 1
        assert cov_pop["data"]["persisted_crosswalk_relations"] == 1

        # 6. Runtime app role remains strictly read-only
        with pytest.raises(DBAPIError):
            with runtime.begin() as conn:
                conn.execute(text("DELETE FROM landslide.landslide_provinces"))
