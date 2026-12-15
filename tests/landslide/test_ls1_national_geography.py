"""LS-1 National Landslide Geography, CRS geodesic, API, and isolated PostGIS tests."""

from __future__ import annotations

import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from afet360_api.config import Settings
from afet360_api.landslide.crs_analysis import compute_crs_comparison_report
from afet360_api.landslide.provinces_ref import (
    PROVINCES_BY_CODE,
    TURKEY_PROVINCES_81,
    lookup_province,
)
from afet360_api.main import create_app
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

    # Equal-area candidates stay within 0.05% of WGS84 geodesic across all of Türkiye
    for b in report.benchmarks:
        assert abs(b.epsg_3035_error_pct) < 0.05
        assert abs(b.turkey_laea_error_pct) < 0.05
        assert abs(b.local_utm_error_pct) < 0.25

    # Single-zone Muğla EPSG:32635 distorts eastern Türkiye by >3% to >5%
    assert abs(mugla.mugla_utm35n_error_pct) < 0.1
    assert rize.mugla_utm35n_error_pct > 3.0
    assert hakkari.mugla_utm35n_error_pct > 5.0


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/landslide/geography/provinces",
        "/api/v1/landslide/geography/provinces/TR-53",
        "/api/v1/landslide/geography/provinces/TR-53/geometry",
        "/api/v1/landslide/geography/coverage",
        "/api/v1/landslide/geography/pilot-areas",
        "/api/v1/landslide/geography/crs-zones",
        "/api/v1/landslide/geography/crosswalk",
        "/api/v1/landslide/map/layers",
    ],
)
def test_ls1_geographic_endpoints_contract_and_safety_invariants(
    client: TestClient, path: str
) -> None:
    resp = client.get(path)
    assert resp.status_code == 200
    body = resp.json()
    assert body["module"] == "landslide"
    assert body["research_only"] is True
    assert body["official_warning"] is False
    assert body["forecast_active"] is False


def test_ls1_provinces_filtering_limits_and_empty_states(client: TestClient) -> None:
    # Region filter
    resp = client.get("/api/v1/landslide/geography/provinces?region=BLACK_SEA&limit=5")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["total_matching"] == 18
    assert len(data["provinces"]) == 5

    # Bbox filter (Eastern Black Sea)
    resp_bbox = client.get(
        "/api/v1/landslide/geography/provinces?bbox=39.5,40.5,42.0,41.6"
    )
    assert resp_bbox.status_code == 200
    names = {p["name_tr"] for p in resp_bbox.json()["data"]["provinces"]}
    assert "Rize" in names

    # Invalid bbox rejected with 422
    assert (
        client.get("/api/v1/landslide/geography/provinces?bbox=42,40,39,41").status_code
        == 422
    )
    # Oversized bbox rejected with 422
    assert (
        client.get("/api/v1/landslide/geography/provinces?bbox=0,0,50,20").status_code
        == 422
    )
    # Limit > 100 rejected with 422
    assert (
        client.get("/api/v1/landslide/geography/provinces?limit=500").status_code == 422
    )
    # Unknown province -> 404
    assert client.get("/api/v1/landslide/geography/provinces/TR-99").status_code == 404

    # Geometry & crosswalk honestly report NOT_AVAILABLE when unpopulated
    geom = client.get("/api/v1/landslide/geography/provinces/TR-53/geometry").json()
    assert geom["capability_state"] == "NOT_AVAILABLE"
    assert geom["data"]["geometry_available"] is False

    cw = client.get("/api/v1/landslide/geography/crosswalk").json()
    assert cw["capability_state"] == "NOT_AVAILABLE"
    assert cw["data"]["database_populated"] is False


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_OPERATIONS_DB_TESTS") != "1",
    reason="Explicit opt-in for isolated PostGIS integration",
)
def test_ls1_landslide_schema_migration_constraints_and_readonly_app_role() -> None:
    with isolated_database() as (_, owner, runtime):
        # 1. Fail-closed license CHECK constraint rejects ineligible source marked eligible
        with pytest.raises(DBAPIError):
            with owner.begin() as conn:
                conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_source_registry (
                            dataset_id, provider, dataset_title, scope, turkey_coverage,
                            license_status, acquisition_status, production_ingestion_eligible,
                            official_url, license_text, attribution
                        ) VALUES (
                            'bad-source', 'Test', 'Test', 'TURKEY_NATIONAL', 'NATIONAL',
                            'LICENSE_REVIEW_REQUIRED', 'LICENSE_REVIEW_REQUIRED', TRUE,
                            'https://example.org', 'Unverified', 'Test'
                        )
                        """
                    )
                )

        # 2. Valid source + revision + province insert succeeds as owner
        rev_id = str(uuid4())
        with owner.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO landslide.landslide_source_registry (
                        dataset_id, provider, dataset_title, scope, turkey_coverage,
                        license_status, acquisition_status, production_ingestion_eligible,
                        official_url, license_text, attribution
                    ) VALUES (
                        'geoboundaries-tur-adm1', 'geoBoundaries', 'TUR ADM1',
                        'TURKEY_NATIONAL', 'NATIONAL', 'OPEN_WITH_ATTRIBUTION',
                        'REUSED_FROM_CORE_PLATFORM', TRUE,
                        'https://www.geoboundaries.org/', 'CC BY-SA 2.0', 'geoBoundaries'
                    )
                    """
                )
            )
            conn.execute(
                text(
                    """
                    INSERT INTO landslide.landslide_source_revisions (
                        revision_id, dataset_id, version_label, content_sha256,
                        retrieved_at, byte_size, manifest_json
                    ) VALUES (
                        :rev_id, 'geoboundaries-tur-adm1', 'gbOpen-2023',
                        '7f2bd35a9229932f484e1fd4a630073b502a2342b7037ed48c78efa95111f938',
                        now(), 1024, '{}'::jsonb
                    )
                    """
                ),
                {"rev_id": rev_id},
            )
            conn.execute(
                text(
                    """
                    INSERT INTO landslide.landslide_provinces (
                        province_id, province_code, iso_code, name_tr, name_en,
                        region, utm_crs, turef_tm_crs, pilot_role, authority_status,
                        source_revision_id, license_text, area_km2_geodesic, geom
                    ) VALUES (
                        'TR-53', '53', 'TR-53', 'Rize', 'Rize', 'BLACK_SEA',
                        'EPSG:32637', 'EPSG:5257', 'PRIMARY_RAINFALL_PILOT_CANDIDATE',
                        'NON_AUTHORITATIVE_OPEN', :rev_id, 'CC BY-SA 2.0', 3837.10,
                        ST_Multi(ST_GeomFromText('POLYGON((40.4 40.9, 41.0 40.9, 41.0 41.2, 40.4 41.2, 40.4 40.9))', 4326))
                    )
                    """
                ),
                {"rev_id": rev_id},
            )

        # 3. Runtime app role (afet360_app) can SELECT, but CANNOT INSERT/DELETE
        with runtime.connect() as conn:
            count = conn.execute(
                text("SELECT count(*) FROM landslide.landslide_provinces")
            ).scalar_one()
            assert count == 1

        with pytest.raises(DBAPIError):
            with runtime.begin() as conn:
                conn.execute(text("DELETE FROM landslide.landslide_provinces"))
