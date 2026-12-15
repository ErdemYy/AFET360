"""LS-2 Historical Landslide Inventory unit, API, archive-safety, and isolated PostGIS tests."""

from __future__ import annotations

import asyncio
import json
import os
import stat
import uuid
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from shapely.geometry import Point, Polygon  # type: ignore[import-untyped]
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from afet360_api.config import Settings
from afet360_api.landslide.contracts import DatePrecision, GeometryPrecision
from afet360_api.landslide.inventory_normalization import (
    CanonicalAccountingSummary,
    DataQualityCheckResult,
    DataQualityStatus,
    DuplicateDecisionStatus,
    GeometryRole,
    evaluate_duplicate_candidate,
    ingest_ls2_inventory_bundle,
    normalize_inventory_geometry,
    validate_zip_archive_safety,
    verify_file_checksums,
)
from afet360_api.main import create_app
from scripts.operations_test_db import isolated_database

REPO_ROOT = Path(__file__).resolve().parents[2]
_QUARANTINE_CANDIDATES = (
    REPO_ROOT / ".local" / "landslide" / "quarantine",
    REPO_ROOT.parent / "AFET360" / ".local" / "landslide" / "quarantine",
)
LOCAL_QUARANTINE = next(
    (p for p in _QUARANTINE_CANDIDATES if p.exists()),
    _QUARANTINE_CANDIDATES[0],
)
ZENODO_15017591_ZIP = (
    LOCAL_QUARANTINE / "zenodo_15017591" / "Turkiye_Eastern_Black_Sea_LSE_Database.zip"
)
SOILGRIDS_REPORT = (
    LOCAL_QUARANTINE / "soilgrids_2_0_ebs_pilot" / "soilgrids_quality_report.json"
)


def _make_client_no_db() -> TestClient:
    app = create_app(
        Settings(
            env="test",
            database_url=SecretStr(
                "postgresql+psycopg://testuser:testpass@127.0.0.1:5432/afet360_test"
            ),
        )
    )
    app.state.engine = None
    return TestClient(app, base_url="http://localhost")


# ---------------------------------------------------------------------------
# 1. Archive safety & checksum verification
# ---------------------------------------------------------------------------


def test_archive_safety_rejects_path_traversal(tmp_path: Path) -> None:
    bad_zip = tmp_path / "traversal.zip"
    with zipfile.ZipFile(bad_zip, "w") as zf:
        zf.writestr("../escape.txt", "blocked")
    report = validate_zip_archive_safety(bad_zip)
    assert not report.is_safe
    assert any(v.startswith("path_traversal:") for v in report.violations)


def test_archive_safety_rejects_symlink(tmp_path: Path) -> None:
    sym_zip = tmp_path / "symlink.zip"
    with zipfile.ZipFile(sym_zip, "w") as zf:
        info = zipfile.ZipInfo("link.txt")
        info.create_system = 3  # Unix
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        zf.writestr(info, "/etc/passwd")
    report = validate_zip_archive_safety(sym_zip)
    assert not report.is_safe
    assert any(v.startswith("symlink_member:") for v in report.violations)


def test_archive_safety_rejects_oversized_uncompressed(tmp_path: Path) -> None:
    big_zip = tmp_path / "oversized.zip"
    with zipfile.ZipFile(big_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("zeros.bin", b"\x00" * 50_000)
    report = validate_zip_archive_safety(big_zip, max_uncompressed_bytes=10_000)
    assert not report.is_safe
    assert any(v.startswith("uncompressed_size_exceeded:") for v in report.violations)


def test_archive_safety_accepts_clean_zip(tmp_path: Path) -> None:
    clean_zip = tmp_path / "clean.zip"
    with zipfile.ZipFile(clean_zip, "w") as zf:
        zf.writestr(
            "data/inventory.geojson", '{"type":"FeatureCollection","features":[]}'
        )
    report = validate_zip_archive_safety(clean_zip)
    assert report.is_safe
    assert report.member_count == 1
    assert report.violations == ()


def test_checksum_verification_fail_closed(tmp_path: Path) -> None:
    sample = tmp_path / "sample.bin"
    sample.write_bytes(b"afet360-landslide-ls2")
    ok = verify_file_checksums(sample)
    assert ok.passed
    assert len(ok.md5) == 32
    assert len(ok.sha256) == 64

    bad_md5 = verify_file_checksums(sample, expected_md5="0" * 32)
    assert not bad_md5.passed
    assert not bad_md5.md5_verified

    bad_sha = verify_file_checksums(sample, expected_sha256="f" * 64)
    assert not bad_sha.passed
    assert not bad_sha.sha256_verified


# ---------------------------------------------------------------------------
# 2. Geometry normalization, precision & footprint vs coverage separation
# ---------------------------------------------------------------------------


def test_geometry_normalization_repairs_bowtie_and_reprojects() -> None:
    # Bow-tie self-intersecting polygon in UTM Zone 37N (Rize area)
    bowtie_utm = Polygon(
        [
            (630000, 4540000),
            (630500, 4540500),
            (630500, 4540000),
            (630000, 4540500),
            (630000, 4540000),
        ]
    )
    norm = normalize_inventory_geometry(
        geometry_id="geom-bowtie-1",
        geom_input=bowtie_utm,
        source_crs="EPSG:32637",
        geometry_role=GeometryRole.LANDSLIDE_FOOTPRINT,
        geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
    )
    assert not norm.quarantined
    assert norm.was_repaired
    assert norm.repair_method == "shapely.validation.make_valid"
    assert norm.before_repair_sha256 != norm.after_repair_sha256
    assert norm.area_km2_geodesic is not None and norm.area_km2_geodesic > 0.0


def test_geometry_quarantines_empty_geometry() -> None:
    norm = normalize_inventory_geometry(
        geometry_id="geom-empty-1",
        geom_input=Polygon(),
        source_crs="EPSG:4326",
        geometry_role=GeometryRole.LANDSLIDE_FOOTPRINT,
        geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
    )
    assert norm.quarantined
    assert norm.quarantine_reason == "EMPTY_GEOMETRY"


def test_coverage_polygon_rejected_as_exact_footprint() -> None:
    poly = Polygon([(40.5, 41.0), (40.6, 41.0), (40.6, 41.1), (40.5, 41.1)])
    with pytest.raises(ValueError, match="EXACT_FOOTPRINT"):
        normalize_inventory_geometry(
            geometry_id="cov-1",
            geom_input=poly,
            source_crs="EPSG:4326",
            geometry_role=GeometryRole.MAPPING_COVERAGE,
            geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
        )


def test_point_cannot_be_buffered_or_marked_exact_footprint() -> None:
    poly = Polygon([(40.5, 41.0), (40.6, 41.0), (40.6, 41.1), (40.5, 41.1)])
    with pytest.raises(ValueError, match="APPROXIMATE_POINT"):
        normalize_inventory_geometry(
            geometry_id="pt-poly-1",
            geom_input=poly,
            source_crs="EPSG:4326",
            geometry_role=GeometryRole.APPROXIMATE_POINT,
            geometry_precision=GeometryPrecision.APPROXIMATE_POINT,
        )
    with pytest.raises(ValueError, match="Point geometries"):
        normalize_inventory_geometry(
            geometry_id="pt-fp-1",
            geom_input=Point(40.55, 41.05),
            source_crs="EPSG:4326",
            geometry_role=GeometryRole.LANDSLIDE_FOOTPRINT,
            geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
        )


# ---------------------------------------------------------------------------
# 3. Duplicate ambiguity & canonical accounting
# ---------------------------------------------------------------------------


def test_duplicate_candidate_never_auto_merges() -> None:
    p1 = Polygon([(40.50, 41.00), (40.52, 41.00), (40.52, 41.02), (40.50, 41.02)])
    p2 = Polygon(
        [(40.505, 41.005), (40.525, 41.005), (40.525, 41.025), (40.505, 41.025)]
    )
    p3 = Polygon([(41.00, 41.00), (41.02, 41.00), (41.02, 41.02), (41.00, 41.02)])

    dup = evaluate_duplicate_candidate(
        relation_id="dup-1",
        record_id_a="rec-a",
        record_id_b="rec-b",
        geom_a=p1,
        geom_b=p2,
        window_a=(datetime(2021, 7, 14, tzinfo=UTC), datetime(2021, 7, 15, tzinfo=UTC)),
        window_b=(datetime(2021, 7, 14, tzinfo=UTC), datetime(2021, 7, 16, tzinfo=UTC)),
    )
    assert dup.decision_status == DuplicateDecisionStatus.POSSIBLE_DUPLICATE
    assert dup.auto_merged is False
    assert dup.temporal_overlap is True

    distinct = evaluate_duplicate_candidate(
        relation_id="dup-2",
        record_id_a="rec-a",
        record_id_b="rec-c",
        geom_a=p1,
        geom_b=p3,
    )
    assert distinct.decision_status == DuplicateDecisionStatus.DISTINCT
    assert distinct.auto_merged is False


def test_canonical_accounting_requires_verified_dedup_for_independent_count() -> None:
    with pytest.raises(ValueError, match="confirmed_independent_event_count"):
        CanonicalAccountingSummary(
            source_dataset_id="zenodo_15017591",
            acquired_record_count=100,
            parsed_record_count=100,
            accepted_record_count=95,
            rejected_record_count=5,
            excluded_record_count=0,
            unresolved_record_count=0,
            footprint_feature_count=95,
            rainfall_episode_count=12,
            candidate_event_count=95,
            deduplication_verified=False,
            confirmed_independent_event_count=95,
        )

    valid = CanonicalAccountingSummary(
        source_dataset_id="zenodo_15017591",
        acquired_record_count=100,
        parsed_record_count=100,
        accepted_record_count=95,
        rejected_record_count=5,
        excluded_record_count=0,
        unresolved_record_count=0,
        footprint_feature_count=95,
        rainfall_episode_count=12,
        candidate_event_count=95,
        deduplication_verified=False,
        confirmed_independent_event_count=None,
    )
    assert valid.negative_label_count == 0
    assert valid.confirmed_independent_event_count is None


# ---------------------------------------------------------------------------
# 4. API unavailable (503) & query validation across all 11 LS-2 endpoints
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/landslide/events",
        "/api/v1/landslide/events/statistics",
        "/api/v1/landslide/events/geojson",
        "/api/v1/landslide/events/evt-1",
        "/api/v1/landslide/events/evt-1/sources",
        "/api/v1/landslide/events/evt-1/geometry",
        "/api/v1/landslide/inventory",
        "/api/v1/landslide/inventory/statistics",
        "/api/v1/landslide/inventory/rec-1",
        "/api/v1/landslide/coverage",
        "/api/v1/landslide/data-quality",
    ],
)
def test_ls2_endpoints_return_503_when_db_unavailable(path: str) -> None:
    client = _make_client_no_db()
    resp = client.get(path)
    assert resp.status_code == 503


def test_ls2_endpoints_enforce_bbox_and_pagination_limits() -> None:
    from afet360_api.landslide.geography_routes import landslide_connection

    app = create_app(
        Settings(
            env="test",
            database_url=SecretStr(
                "postgresql+psycopg://testuser:testpass@127.0.0.1:5432/afet360_test"
            ),
        )
    )

    async def _dummy_conn() -> object:
        yield object()

    app.dependency_overrides[landslide_connection] = _dummy_conn
    client = TestClient(app, base_url="http://localhost")
    assert client.get("/api/v1/landslide/events?limit=500").status_code == 422
    assert client.get("/api/v1/landslide/events?sort_by=DROP_TABLE").status_code == 422
    assert client.get("/api/v1/landslide/events/geojson?limit=999").status_code == 422
    assert client.get("/api/v1/landslide/inventory?limit=500").status_code == 422


# ---------------------------------------------------------------------------
# 5. Real local artifact verification (skipped cleanly in CI when local cache absent)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not ZENODO_15017591_ZIP.exists(),
    reason="Local quarantined Zenodo 15017591 ZIP is excluded from Git/CI",
)
def test_real_zenodo_15017591_checksum_and_archive_safety() -> None:
    chk = verify_file_checksums(
        ZENODO_15017591_ZIP,
        expected_md5="7f3f6f0b1aea228962df140f50408a97",
    )
    assert chk.passed
    assert chk.size_bytes == 5_677_777
    safety = validate_zip_archive_safety(ZENODO_15017591_ZIP)
    assert safety.is_safe
    assert safety.member_count > 0


@pytest.mark.skipif(
    not SOILGRIDS_REPORT.exists(),
    reason="Local quarantined SoilGrids 2.0 pilot report is excluded from Git/CI",
)
def test_real_soilgrids_pilot_report_texture_closure() -> None:
    report = json.loads(SOILGRIDS_REPORT.read_text(encoding="utf-8"))
    assert len(report["rasters"]) == 24
    for depth in ("0-5cm", "30-60cm"):
        chk = report["texture_sum_checks"][depth]
        assert chk["valid_joint_pixels"] == 44255
        assert 99.5 <= chk["sum_pct_max"] <= 100.5


# ---------------------------------------------------------------------------
# 6. Isolated PostGIS integration test (runs in CI when AFET360_RUN_OPERATIONS_DB_TESTS=1)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_OPERATIONS_DB_TESTS") != "1",
    reason="Requires isolated PostGIS database with ls_0003_historical_inventory applied",
)
def test_ls2_isolated_postgis_ingestion_and_api() -> None:
    async def _run(owner_url: str, runtime_url: str) -> None:
        engine = create_async_engine(owner_url)
        rev_open_id = str(uuid.uuid4())
        rev_restricted_id = str(uuid.uuid4())

        try:
            async with engine.begin() as conn:
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_source_registry (
                            dataset_id, provider, dataset_title, scope, turkey_coverage,
                            license_status, acquisition_status, production_ingestion_eligible,
                            redistribution_eligible, official_url, license_text, attribution
                        ) VALUES
                        ('ls2_test_open_ccby4', 'Zenodo Test', 'Open CC BY 4.0 Inventory', 'TURKEY_REGIONAL', 'PARTIAL',
                         'OPEN_VERIFIED', 'METADATA_PROBED_ONLY', TRUE, TRUE,
                         'https://zenodo.org/records/15017591', 'CC BY 4.0', 'Test'),
                        ('ls2_test_restricted', 'Restricted Test', 'Restricted Source', 'TURKEY_NATIONAL', 'NATIONAL',
                         'RESTRICTED_INSTITUTIONAL', 'LICENSE_REVIEW_REQUIRED', FALSE, FALSE,
                         'https://example.org/restricted', 'No Redistribution', 'Test')
                        ON CONFLICT (dataset_id) DO NOTHING
                        """
                    )
                )
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_source_revisions (
                            revision_id, dataset_id, version_label, sha256_digest, retrieved_at
                        ) VALUES
                        (CAST(:r1 AS uuid), 'ls2_test_open_ccby4', 'v1-test', :h1, now()),
                        (CAST(:r2 AS uuid), 'ls2_test_restricted', 'v1-rest', :h2, now())
                        ON CONFLICT (revision_id) DO NOTHING
                        """
                    ),
                    {
                        "r1": rev_open_id,
                        "r2": rev_restricted_id,
                        "h1": "a" * 64,
                        "h2": "b" * 64,
                    },
                )

                fp_geom = normalize_inventory_geometry(
                    geometry_id="ls2-test-geom-fp",
                    geom_input=Polygon(
                        [(40.50, 41.00), (40.51, 41.00), (40.51, 41.01), (40.50, 41.01)]
                    ),
                    source_crs="EPSG:4326",
                    geometry_role=GeometryRole.LANDSLIDE_FOOTPRINT,
                    geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
                )
                cov_geom = normalize_inventory_geometry(
                    geometry_id="ls2-test-geom-cov",
                    geom_input=Polygon(
                        [(40.40, 40.90), (40.70, 40.90), (40.70, 41.15), (40.40, 41.15)]
                    ),
                    source_crs="EPSG:4326",
                    geometry_role=GeometryRole.MAPPING_COVERAGE,
                    geometry_precision=GeometryPrecision.COARSE_REGION,
                )

                inv_records = [
                    {
                        "record_id": "ls2-rec-dated-1",
                        "upstream_record_id": "EBS-001",
                        "rainfall_episode_id": "EP-2021-07",
                        "data_origin": "OBSERVED",
                        "license_status": "OPEN_VERIFIED",
                        "trigger_type": "RAINFALL",
                        "occurrence_date_utc": datetime(2021, 7, 14, tzinfo=UTC),
                        "occurrence_date_precision": DatePrecision.EXACT_DATE.value,
                        "geometry_precision": GeometryPrecision.EXACT_FOOTPRINT.value,
                    },
                    {
                        "record_id": "ls2-rec-undated-1",
                        "upstream_record_id": "EBS-002",
                        "data_origin": "OBSERVED",
                        "license_status": "OPEN_VERIFIED",
                        "occurrence_date_utc": None,
                        "occurrence_date_precision": DatePrecision.UNKNOWN.value,
                        "geometry_precision": GeometryPrecision.EXACT_FOOTPRINT.value,
                    },
                    {
                        "record_id": "ls2-rec-synth-1",
                        "upstream_record_id": "SYNTH-001",
                        "data_origin": "SYNTHETIC",
                        "license_status": "OPEN_VERIFIED",
                        "occurrence_date_utc": datetime(2021, 7, 14, tzinfo=UTC),
                        "occurrence_date_precision": DatePrecision.EXACT_DATE.value,
                        "geometry_precision": GeometryPrecision.EXACT_FOOTPRINT.value,
                    },
                ]
                evts_payload = [
                    {
                        "event_id": "ls2-evt-dated-1",
                        "concept_class": "HISTORICAL_LANDSLIDE_OBSERVATION",
                        "data_origin": "OBSERVED",
                        "rainfall_episode_id": "EP-2021-07",
                        "trigger_type": "RAINFALL",
                        "occurrence_date_utc": datetime(2021, 7, 14, tzinfo=UTC),
                        "occurrence_date_precision": DatePrecision.EXACT_DATE.value,
                        "deduplication_method": "UNVERIFIED_DEFAULT",
                        "deduplication_verified": False,
                        "confirmed_independent_event": False,
                    },
                    {
                        "event_id": "ls2-evt-synth-1",
                        "concept_class": "HISTORICAL_LANDSLIDE_OBSERVATION",
                        "data_origin": "SYNTHETIC",
                        "occurrence_date_utc": datetime(2021, 7, 14, tzinfo=UTC),
                        "occurrence_date_precision": DatePrecision.EXACT_DATE.value,
                    },
                ]
                src_links = [
                    {"event_id": "ls2-evt-dated-1", "record_id": "ls2-rec-dated-1"},
                ]
                geom_links: dict[str, tuple[str | None, str | None]] = {
                    "ls2-test-geom-fp": ("ls2-rec-dated-1", "ls2-evt-dated-1"),
                    "ls2-test-geom-cov": ("ls2-rec-dated-1", "ls2-evt-dated-1"),
                }
                trigs = [
                    {
                        "evidence_id": "ls2-trig-1",
                        "event_id": "ls2-evt-dated-1",
                        "trigger_type": "RAINFALL",
                        "rainfall_episode_id": "EP-2021-07",
                        "evidence_class": "CORRELATIONAL_OBSERVATION",
                        "temporal_ordering": "RAINFALL_PRECEDES_MAPPED_SLIDE",
                    }
                ]
                covs = [
                    {
                        "coverage_id": "ls2-cov-1",
                        "coverage_scope": "EASTERN_BLACK_SEA_PILOT",
                        "mapping_method": "HIGH_RES_OPTICAL_INTERPRETATION",
                        "bias_notes": "Event-based mapping; absence does not imply stability.",
                    }
                ]
                dqs = [
                    DataQualityCheckResult(
                        quality_id="ls2-dq-1",
                        source_dataset_id="ls2_test_open_ccby4",
                        check_name="checksum_and_archive_safety",
                        status=DataQualityStatus.PASS,
                        acquired_count=2,
                        parsed_count=2,
                        accepted_count=2,
                    )
                ]

                # Run twice to verify idempotency
                for _ in range(2):
                    await ingest_ls2_inventory_bundle(
                        conn,
                        source_dataset_id="ls2_test_open_ccby4",
                        source_revision_id=rev_open_id,
                        inventory_records=inv_records,
                        events=evts_payload,
                        event_source_links=src_links,
                        geometries=[fp_geom, cov_geom],
                        geometry_links=geom_links,
                        duplicate_relations=[],
                        trigger_evidences=trigs,
                        mapping_coverages=covs,
                        quality_checks=dqs,
                    )

                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_inventory_records (
                            record_id, source_dataset_id, source_revision_id,
                            data_origin, license_status, occurrence_date_precision, geometry_precision
                        ) VALUES (
                            'ls2-rec-restricted-1', 'ls2_test_restricted', CAST(:r2 AS uuid),
                            'OBSERVED', 'RESTRICTED_INSTITUTIONAL', 'UNKNOWN', 'UNKNOWN'
                        ) ON CONFLICT (record_id) DO NOTHING
                        """
                    ),
                    {"r2": rev_restricted_id},
                )

            # Query via read-only afet360_app runtime role
            app = create_app(Settings(env="test", database_url=SecretStr(runtime_url)))
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport, base_url="http://localhost"
                ) as ac:
                    evts = (await ac.get("/api/v1/landslide/events")).json()
                    assert evts["phase"] == "LS-2"
                    assert evts["model_status"] == "MODEL_NOT_TRAINED"
                    assert evts["forecast_active"] is False
                    assert evts["official_warning"] is False
                    evt_ids = [e["event_id"] for e in evts["data"]["events"]]
                    assert "ls2-evt-dated-1" in evt_ids
                    assert "ls2-evt-synth-1" not in evt_ids

                    stats = (await ac.get("/api/v1/landslide/events/statistics")).json()
                    assert stats["data"]["confirmed_independent_event_count"] is None
                    assert stats["data"]["negative_label_count"] == 0

                    gj = (await ac.get("/api/v1/landslide/events/geojson")).json()
                    roles = {
                        f["properties"]["geometry_role"] for f in gj["data"]["features"]
                    }
                    assert "LANDSLIDE_FOOTPRINT" in roles
                    assert "MAPPING_COVERAGE" not in roles

                    assert (
                        await ac.get("/api/v1/landslide/events/ls2-evt-dated-1")
                    ).status_code == 200
                    assert (
                        await ac.get("/api/v1/landslide/events/ls2-evt-synth-1")
                    ).status_code == 404
                    srcs = (
                        await ac.get("/api/v1/landslide/events/ls2-evt-dated-1/sources")
                    ).json()
                    assert srcs["record_count"] == 1
                    g_resp = (
                        await ac.get(
                            "/api/v1/landslide/events/ls2-evt-dated-1/geometry"
                        )
                    ).json()
                    assert all(
                        g["geometry_role"] != "MAPPING_COVERAGE"
                        for g in g_resp["data"]["geometries"]
                    )

                    inv = (await ac.get("/api/v1/landslide/inventory")).json()
                    rec_ids = [r["record_id"] for r in inv["data"]["records"]]
                    assert "ls2-rec-dated-1" in rec_ids
                    assert "ls2-rec-undated-1" in rec_ids
                    assert "ls2-rec-synth-1" not in rec_ids
                    assert "ls2-rec-restricted-1" not in rec_ids
                    assert (
                        await ac.get("/api/v1/landslide/inventory/ls2-rec-restricted-1")
                    ).status_code == 404

                    assert (
                        await ac.get("/api/v1/landslide/inventory/statistics")
                    ).status_code == 200
                    cov = (await ac.get("/api/v1/landslide/coverage")).json()
                    assert cov["data"]["negative_label_generation_allowed"] is False
                    dq = (await ac.get("/api/v1/landslide/data-quality")).json()
                    assert dq["record_count"] >= 1
        finally:
            await engine.dispose()

    with isolated_database("ls2_historical_inventory") as urls:
        asyncio.run(_run(urls.owner, urls.runtime))
