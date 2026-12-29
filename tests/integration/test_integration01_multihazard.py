"""INTEGRATION-01: Unified Multi-Hazard Backend Consolidation & Data Integrity Tests."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import sys

import httpx

from afet360_api.config import Settings
from afet360_api.integration.artifact_registry import (
    ArtifactSpec,
    compute_file_sha256,
    verify_artifact,
)
from afet360_api.integration.cross_hazard import (
    CROSS_HAZARD_CONTRACTS,
    list_cross_hazard_contracts,
)
from afet360_api.integration.geography import (
    SPATIAL_SUPPORT_PROFILES,
    get_national_geography_registry,
)
from afet360_api.integration.routes import MODEL_READINESS_MATRIX
from afet360_api.main import create_app


def test_unified_openapi_all_seven_hazards_no_duplicates() -> None:
    app = create_app(
        Settings(
            _env_file=None,
            env="test",
            database_url="postgresql+psycopg://afet360_app:test@127.0.0.1:59999/afet360",
        )
    )
    openapi = app.openapi()
    paths = openapi["paths"]

    # Every route must be GET-only and have zero method/path collisions
    seen: set[tuple[str, str]] = set()
    for path, ops in paths.items():
        for method in ops:
            assert method.upper() == "GET", f"Unexpected non-GET route: {method} {path}"
            key = (method.upper(), path)
            assert key not in seen
            seen.add(key)

    expected_prefixes = (
        "/api/v1/earthquakes/",
        "/api/v1/flood/",
        "/api/v1/landslide/",
        "/api/v1/meteorology/",
        "/api/v1/drought/",
        "/api/v1/avalanche/",
        "/api/v1/tsunami/",
        "/api/v1/integration/",
    )
    for prefix in expected_prefixes:
        count = sum(1 for p in paths if p.startswith(prefix))
        assert count > 0, f"Missing routes for prefix {prefix}"

    non_live_paths = [p for p in paths if not p.startswith("/api/v1/live/")]
    live_paths = [p for p in paths if p.startswith("/api/v1/live/")]
    assert len(non_live_paths) == 742
    assert len(live_paths) == 14
    assert len(paths) == 756


def test_artifact_registry_integrity_and_quarantine_gates(tmp_path: Path) -> None:
    sample = tmp_path / "sample_v2.json"
    sample.write_text(json.dumps({"ok": True}), encoding="utf-8")
    digest = compute_file_sha256(sample)

    # 1. Valid active artifact
    ok = verify_artifact(
        ArtifactSpec(
            hazard_module="drought",
            dataset_id="spi_v2",
            active_revision="V2",
            file_path=sample.as_posix(),
            license_id="CC-BY-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="1991-2025",
            spatial_coverage="Türkiye 0.10 deg",
            method_version="v2",
            expected_sha256=digest,
            target_table="drought.drought_spi_series",
        )
    )
    assert ok.exists is True
    assert ok.status == "VERIFIED"
    assert ok.import_readiness == "READY"
    assert ok.sha256 == digest

    # 2. Missing artifact -> ARTIFACT_NOT_FOUND
    missing = verify_artifact(
        ArtifactSpec(
            hazard_module="drought",
            dataset_id="missing_ds",
            active_revision="V2",
            file_path=(tmp_path / "does_not_exist.json").as_posix(),
            license_id="CC-BY-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="1991-2025",
            spatial_coverage="Türkiye",
            method_version="v2",
        )
    )
    assert missing.exists is False
    assert missing.status == "ARTIFACT_NOT_FOUND"
    assert missing.import_readiness == "NOT_FOUND"

    # 3. SHA-256 mismatch
    mismatch = verify_artifact(
        ArtifactSpec(
            hazard_module="drought",
            dataset_id="spi_v2",
            active_revision="V2",
            file_path=sample.as_posix(),
            license_id="CC-BY-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="1991-2025",
            spatial_coverage="Türkiye",
            method_version="v2",
            expected_sha256="0" * 64,
        )
    )
    assert mismatch.status == "SHA256_MISMATCH"
    assert mismatch.import_readiness == "QUARANTINE_HASH_MISMATCH"

    # 4. Superseded revision excluded
    superseded = verify_artifact(
        ArtifactSpec(
            hazard_module="drought",
            dataset_id="spi_v1",
            active_revision="V1",
            file_path=sample.as_posix(),
            license_id="CC-BY-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="1991-2025",
            spatial_coverage="Türkiye",
            method_version="v1",
            is_superseded=True,
        )
    )
    assert superseded.status == "SUPERSEDED_EXCLUDED"
    assert superseded.import_readiness == "QUARANTINE_SUPERSEDED"

    # 5. Blocked license excluded
    blocked = verify_artifact(
        ArtifactSpec(
            hazard_module="landslide",
            dataset_id="mta_inventory",
            active_revision="V1",
            file_path=sample.as_posix(),
            license_id="MTA PURCHASE_REQUIRED",
            license_status="BLOCKED",
            temporal_coverage="Static",
            spatial_coverage="Türkiye",
            method_version="v1",
        )
    )
    assert blocked.status == "LICENSE_BLOCKED"
    assert blocked.import_readiness == "QUARANTINE_LICENSE"

    # 6. Synthetic excluded
    synthetic = verify_artifact(
        ArtifactSpec(
            hazard_module="tsunami",
            dataset_id="syn_run",
            active_revision="V1",
            file_path=sample.as_posix(),
            license_id="CC-BY-4.0",
            license_status="APPROVED_OPEN",
            temporal_coverage="Synthetic",
            spatial_coverage="Pilot",
            method_version="v1",
            is_synthetic=True,
        )
    )
    assert synthetic.status == "SYNTHETIC_EXCLUDED"
    assert synthetic.import_readiness == "QUARANTINE_SYNTHETIC"


def test_cross_hazard_contracts_scientific_honesty() -> None:
    assert len(CROSS_HAZARD_CONTRACTS) == 11
    pairs = {(c.source_hazard, c.target_hazard) for c in CROSS_HAZARD_CONTRACTS}
    required_pairs = {
        ("meteorology", "flood"),
        ("meteorology", "landslide"),
        ("meteorology", "wildfire"),
        ("meteorology", "avalanche"),
        ("drought", "wildfire"),
        ("drought", "flood"),
        ("drought", "landslide"),
        ("earthquake", "tsunami"),
        ("earthquake", "landslide"),
        ("landslide", "tsunami"),
        ("avalanche", "flood"),
    }
    assert required_pairs.issubset(pairs)
    for c in CROSS_HAZARD_CONTRACTS:
        assert c.causal_claim_prohibited is True
        assert c.official_warning is False
        assert c.forecast_active is False
        assert c.model_readiness in (
            "MODEL_NOT_TRAINED",
            "NOT_MODEL_READY",
            "NOT_CALIBRATED",
        )

    filtered = list_cross_hazard_contracts(source_hazard="drought")
    assert len(filtered) == 3


def test_national_geography_and_model_readiness_honesty() -> None:
    geo = get_national_geography_registry()
    assert geo["national_province_count"] == 81
    assert geo["canonical_horizontal_crs"] == "EPSG:4326"
    assert geo["forced_single_resolution_prohibited"] is True
    assert geo["raster_bytea_storage_prohibited"] is True
    assert len(SPATIAL_SUPPORT_PROFILES) == 7

    for row in MODEL_READINESS_MATRIX:
        assert row["forecast_active"] is False
        assert row["official_warning"] is False
        assert row["calibration_status"] == "NOT_CALIBRATED"


def test_integration_endpoints_metadata_and_genuine_503() -> None:
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    async def _run() -> None:
        settings = Settings(
            _env_file=None,
            env="test",
            database_url="postgresql+psycopg://afet360_app:bad@127.0.0.1:59999/afet360",
        )
        app = create_app(settings)
        async with app.router.lifespan_context(app):
            transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
            async with httpx.AsyncClient(
                transport=transport, base_url="http://localhost"
            ) as client:
                r_xh = await client.get("/api/v1/integration/cross-hazard/contracts")
                assert r_xh.status_code == 200
                assert r_xh.json()["count"] == 11

                r_geo = await client.get("/api/v1/integration/geography/registry")
                assert r_geo.status_code == 200
                assert r_geo.json()["national_province_count"] == 81

                r_mr = await client.get("/api/v1/integration/model-readiness")
                assert r_mr.status_code == 200
                assert r_mr.json()["forecast_active"] is False

                # Genuine DB outage must return HTTP 503, never fake HTTP 200
                r_st = await client.get("/api/v1/integration/status")
                assert r_st.status_code == 503

                r_aud = await client.get("/api/v1/integration/import-audit")
                assert r_aud.status_code == 503

    asyncio.run(_run())
