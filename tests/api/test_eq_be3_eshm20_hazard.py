"""EQ-BE3 ESHM20 Numerical Seismic Hazard Source Access, Scientific Validation, Archive Safety & API Tests."""

from __future__ import annotations

from datetime import UTC, datetime
from hashlib import sha256
import math
from pathlib import Path
import ssl
import zipfile

from fastapi.testclient import TestClient
import httpx
import pytest

from afet360_api.config import Settings
from afet360_api.earthquake.eshm20 import (
    ESHM20_ATTRIBUTION,
    ESHM20_MODEL_ID,
    ESHM20_NODATA_VALUE,
    ESHM20_REFERENCE_SOIL_TYPE,
    ArchiveSecurityError,
    HazardValidationError,
    SourceAccessError,
    TransferLedger,
    build_native_hazard_cog,
    build_strict_ssl_context,
    derive_poisson_quantities,
    fetch_eshm20_json,
    interpolate_iml_at_poe50,
    normalize_imt_code,
    sample_hazard_cog_windowed,
    validate_and_build_hazard_curve,
    validate_eshm20_url,
    validate_zip_archive_safety,
    verify_license_metadata,
    verify_sha256_bytes,
)
from afet360_api.earthquake.hazard import evaluate_akkar2014_pga
from afet360_api.main import create_app


def _sample_valid_raw_curve(
    *,
    imt: str = "PGA",
    soil: str = ESHM20_REFERENCE_SOIL_TYPE,
    points: list[dict[str, float]] | None = None,
) -> dict[str, object]:
    return {
        "lon": 28.3821339,
        "lat": 37.2,
        "model_id": ESHM20_MODEL_ID,
        "model_name": "European Seismic hazard Model 2020 (ESHM20)",
        "imt": imt,
        "sa_period": None,
        "sa_damping": None,
        "aggregation_type": "arithmetic",
        "aggregation_level": 0.5,
        "soil_type": soil,
        "investigation_time": 50,
        "points": points
        or [
            {"iml": 0.01, "poe": 1.0},
            {"iml": 0.05, "poe": 0.80},
            {"iml": 0.15, "poe": 0.30},
            {"iml": 0.30, "poe": 0.10},
            {"iml": 0.60, "poe": 0.02},
            {"iml": 1.20, "poe": 0.002},
        ],
    }


# ---------------------------------------------------------------------------
# 1. Source Access & Security Tests (Section 49)
# ---------------------------------------------------------------------------


def test_strict_tls_context_enforces_verification():
    ctx = build_strict_ssl_context()
    assert ctx.verify_mode == ssl.CERT_REQUIRED
    assert ctx.check_hostname is True
    assert ctx.minimum_version >= ssl.TLSVersion.TLSv1_2


def test_url_allowlist_rejects_http_untrusted_host_and_credentials():
    assert validate_eshm20_url("https://efehr-services.ethz.ch/hazard/api/v1/curves")
    assert validate_eshm20_url("https://api.datacite.org/dois/10.12686/eshm20-main-datasets")
    assert validate_eshm20_url("https://gitlab.seismo.ethz.ch/efehr/eshm20")

    for bad_url in (
        "http://efehr-services.ethz.ch/hazard/api/v1/curves",
        "https://evil-mirror.example.org/eshm20.json",
        "https://127.0.0.1/hazard/api/v1/curves",
        "https://efehr-services.ethz.ch:8443/hazard/api/v1/curves",
        "https://user:pass@efehr-services.ethz.ch/hazard/api/v1/curves",
        "https://efehr-services.ethz.ch/hazard/api/v1/curves#frag",
    ):
        with pytest.raises(SourceAccessError):
            validate_eshm20_url(bad_url)


def test_official_redirect_allowed_but_untrusted_redirect_rejected():
    def handler_ok(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/old":
            return httpx.Response(
                301, headers={"Location": "https://efehr-services.ethz.ch/hazard/api/v1/curves"}
            )
        return httpx.Response(
            200,
            headers={"Content-Type": "application/json"},
            content=b'{"curves":[]}',
        )

    with httpx.Client(transport=httpx.MockTransport(handler_ok)) as client:
        payload, raw, digest = fetch_eshm20_json(
            "https://efehr-services.ethz.ch/old", client=client
        )
        assert payload == {"curves": []}
        assert digest == sha256(raw).hexdigest()

    def handler_bad_redirect(req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            302, headers={"Location": "https://untrusted-mirror.example.com/data.json"}
        )

    with httpx.Client(transport=httpx.MockTransport(handler_bad_redirect)) as client:
        with pytest.raises(SourceAccessError, match="Untrusted host"):
            fetch_eshm20_json("https://efehr-services.ethz.ch/old", client=client)


def test_transfer_cap_partial_transfer_checksum_and_license_gates():
    with pytest.raises(SourceAccessError, match="license"):
        verify_license_metadata(None, ESHM20_ATTRIBUTION)
    with pytest.raises(SourceAccessError, match="license"):
        verify_license_metadata("PROPRIETARY", ESHM20_ATTRIBUTION)
    with pytest.raises(SourceAccessError, match="attribution"):
        verify_license_metadata("CC-BY-4.0", "")

    with pytest.raises(SourceAccessError, match="mismatch"):
        verify_sha256_bytes(b"hello", "0" * 64)

    # Transfer cap enforcement
    def handler_large(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"Content-Type": "application/json"},
            content=b'{"x":"' + (b"a" * 2048) + b'"}',
        )

    ledger = TransferLedger(global_cap_bytes=512)
    with httpx.Client(transport=httpx.MockTransport(handler_large)) as client:
        with pytest.raises(SourceAccessError, match="Transfer budget exceeded"):
            fetch_eshm20_json(
                "https://efehr-services.ethz.ch/hazard/api/v1/curves",
                ledger=ledger,
                client=client,
            )

    # Partial transfer detection (Content-Length mismatch)
    def handler_partial(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"Content-Type": "application/json", "Content-Length": "9999"},
            content=b'{"ok":true}',
        )

    with httpx.Client(transport=httpx.MockTransport(handler_partial)) as client:
        with pytest.raises(SourceAccessError, match="Partial transfer"):
            fetch_eshm20_json(
                "https://efehr-services.ethz.ch/hazard/api/v1/curves",
                client=client,
            )


def test_archive_security_rejects_traversal_symlink_duplicates_and_bombs(tmp_path: Path):
    # Safe ZIP passes
    safe_zip = tmp_path / "safe.zip"
    with zipfile.ZipFile(safe_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("eshm20/data.json", '{"ok": true}')
    res = validate_zip_archive_safety(safe_zip)
    assert res["status"] == "SAFE"
    assert res["member_count"] == 1

    # Checksum mismatch rejected
    with pytest.raises(ArchiveSecurityError, match="SHA-256"):
        validate_zip_archive_safety(safe_zip, expected_sha256="f" * 64)

    # Path traversal rejected
    trav_zip = tmp_path / "trav.zip"
    with zipfile.ZipFile(trav_zip, "w") as zf:
        zf.writestr("../escape.txt", "boom")
    with pytest.raises(ArchiveSecurityError, match="Path traversal"):
        validate_zip_archive_safety(trav_zip)

    # Symlink rejected
    sym_zip = tmp_path / "sym.zip"
    with zipfile.ZipFile(sym_zip, "w") as zf:
        zi = zipfile.ZipInfo("link.txt")
        zi.external_attr = (0o120777 << 16)
        zf.writestr(zi, "/etc/passwd")
    with pytest.raises(ArchiveSecurityError, match="Symlink"):
        validate_zip_archive_safety(sym_zip)

    # Duplicate entry rejected
    dup_zip = tmp_path / "dup.zip"
    with zipfile.ZipFile(dup_zip, "w") as zf:
        zf.writestr("a.txt", "1")
        zf.writestr("a.txt", "2")
    with pytest.raises(ArchiveSecurityError, match="Duplicate"):
        validate_zip_archive_safety(dup_zip)

    # Compression ratio bomb rejected
    bomb_zip = tmp_path / "bomb.zip"
    with zipfile.ZipFile(bomb_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("zeros.bin", b"\x00" * (2 * 1024 * 1024))
    with pytest.raises(ArchiveSecurityError, match="Compression ratio"):
        validate_zip_archive_safety(bomb_zip, max_compression_ratio=50.0)


# ---------------------------------------------------------------------------
# 2. Scientific Validation Tests (Section 50)
# ---------------------------------------------------------------------------


def test_hazard_curve_validation_monotonicity_poisson_and_site_condition():
    now = datetime.now(UTC)
    raw = _sample_valid_raw_curve(imt="SA[0.20s]")
    cv = validate_and_build_hazard_curve(
        raw,
        aoi_code="eq-aoi-mugla-offshore-v1",
        location_label="mugla_center_ref",
        requested_lat=37.2153,
        requested_lon=28.3636,
        source_url="https://efehr-services.ethz.ch/hazard/api/v1/curves",
        source_sha256="a" * 64,
        acquired_at=now,
    )
    assert cv.intensity_measure_type == "SA_0_2S"
    assert cv.oscillator_period_s == 0.20
    assert cv.reference_vs30_m_s == 800.0
    assert cv.monotonicity_verified is True
    assert cv.research_only is True
    assert cv.official_warning is False
    assert cv.as_of_eligible is False

    # Boundary PoE=1.0 has None derived Poisson values; PoE=0.10 -> ~474.56 yr
    assert cv.derived_poisson_points[0].annual_exceedance_rate is None
    p1, lam, tr = derive_poisson_quantities(0.10, horizon_years=50)
    assert p1 is not None and lam is not None and tr is not None
    assert math.isclose(tr, 474.56, abs_tol=0.1)

    # Cross-check log-linear interpolation at P_50=0.10 matches exact point 0.30 g
    interp = interpolate_iml_at_poe50(cv, 0.10)
    assert interp is not None and math.isclose(interp, 0.30, rel_tol=1e-6)

    # Non-monotonic curve MUST be rejected (never silently repaired)
    bad_nonmono = _sample_valid_raw_curve(
        points=[
            {"iml": 0.01, "poe": 0.80},
            {"iml": 0.05, "poe": 0.40},
            {"iml": 0.10, "poe": 0.55},  # violation!
        ]
    )
    with pytest.raises(HazardValidationError, match="Non-monotonic"):
        validate_and_build_hazard_curve(
            bad_nonmono,
            aoi_code="eq-aoi-mugla-offshore-v1",
            location_label="mugla_center_ref",
            requested_lat=37.2153,
            requested_lon=28.3636,
            source_url="https://efehr-services.ethz.ch/hazard/api/v1/curves",
            source_sha256="a" * 64,
            acquired_at=now,
        )

    # Wrong site condition MUST NOT be relabeled as Vs30=800 m/s
    bad_soil = _sample_valid_raw_curve(soil="soil_vs30_300ms-1")
    with pytest.raises(HazardValidationError, match="site condition"):
        validate_and_build_hazard_curve(
            bad_soil,
            aoi_code="eq-aoi-mugla-offshore-v1",
            location_label="mugla_center_ref",
            requested_lat=37.2153,
            requested_lon=28.3636,
            source_url="https://efehr-services.ethz.ch/hazard/api/v1/curves",
            source_sha256="a" * 64,
            acquired_at=now,
        )

    assert normalize_imt_code("PGA") == ("PGA", None)
    assert normalize_imt_code("SA[1.00s]") == ("SA_1_0S", 1.00)
    with pytest.raises(HazardValidationError):
        normalize_imt_code("PGV")


def test_native_cog_builder_aoi_clipping_nodata_and_path_traversal(tmp_path: Path):
    # Create a small synthetic regular 0.1 deg grid inside Mugla Offshore AOI + 1 outside point
    pts = [
        {"lon": 28.0821339, "lat": 37.0, "value": 0.45},
        {"lon": 28.1821339, "lat": 37.0, "value": 0.42},
        {"lon": 28.0821339, "lat": 37.1, "value": 0.48},
        # Intentionally leave (28.1821339, 37.1) missing -> must become NoData (-9999.0), NOT 0!
        {"lon": 25.1000000, "lat": 39.5, "value": 0.30},  # Outside Mugla Offshore AOI -> clipped out
    ]
    cog_path = tmp_path / "cogs" / "test_mugla.cog.tif"
    meta = build_native_hazard_cog(
        pts, aoi_code="eq-aoi-mugla-offshore-v1", output_path=cog_path
    )
    assert meta["crs"] == "EPSG:4326"
    assert meta["native_resolution_deg"] == 0.1
    assert meta["width"] == 2 and meta["height"] == 2
    assert meta["valid_cell_count"] == 3
    assert meta["total_cell_count"] == 4
    assert meta["nodata_value"] == ESHM20_NODATA_VALUE
    assert meta["is_cog"] is True and meta["cog_valid"] is True

    # Valid cell sample
    s_ok = sample_hazard_cog_windowed(
        cog_path, allowed_root=tmp_path, lat=37.0, lon=28.0821339
    )
    assert s_ok["is_nodata"] is False
    assert math.isclose(float(s_ok["value"]), 0.45, rel_tol=1e-4)

    # Missing cell returns is_nodata=True, value=None (NEVER 0.0)
    s_nd = sample_hazard_cog_windowed(
        cog_path, allowed_root=tmp_path, lat=37.1, lon=28.1821339
    )
    assert s_nd["is_nodata"] is True
    assert s_nd["value"] is None

    # Path traversal rejected
    outside = tmp_path.parent / "outside.tif"
    with pytest.raises(SourceAccessError, match="Path traversal"):
        sample_hazard_cog_windowed(outside, allowed_root=tmp_path, lat=37.0, lon=28.08)


def test_gmm_vs_psha_distinction_preserved():
    # EQ-7R ASB14 GMM fail-closed guard remains untouched by EQ-BE3
    gmm_est = evaluate_akkar2014_pga(
        mw=6.8,
        distance_km=20.0,
        distance_metric="R_EPI_KM",
        style_of_faulting="NORMAL",
        vs30_m_s=800.0,
    )
    assert gmm_est.applicability_status == "INSUFFICIENT_GROUND_MOTION_INPUTS"
    assert gmm_est.median_pga_g is None


# ---------------------------------------------------------------------------
# 3. OpenAPI Contract & Additive Route Count Regression (Section 51-52)
# ---------------------------------------------------------------------------


def test_openapi_preserves_71_endpoints_and_adds_5_eq_be3_read_only_routes():
    settings = Settings(
        env="test",
        database_url="postgresql+psycopg://afet360_app:localdev@127.0.0.1:55439/afet360_eq_runtime",
    )
    app = create_app(settings)
    client = TestClient(app, base_url="http://127.0.0.1")
    spec = client.get("/openapi.json").json()
    eq_paths = {
        p: list(ops.keys())
        for p, ops in spec["paths"].items()
        if p.startswith("/api/v1/earthquakes")
    }
    # All earthquake endpoints remain strictly read-only GET
    for path, methods in eq_paths.items():
        assert methods == ["get"], f"Non-GET method on {path}: {methods}"
    assert len(eq_paths) == 76
    for expected in (
        "/api/v1/earthquakes/hazard/products",
        "/api/v1/earthquakes/hazard/numerical-curves",
        "/api/v1/earthquakes/hazard/numerical-curves/{curve_id}",
        "/api/v1/earthquakes/hazard/rasters",
        "/api/v1/earthquakes/hazard/rasters/{raster_id}/sample",
    ):
        assert expected in eq_paths


# ---------------------------------------------------------------------------
# 4. Isolated PostGIS Persistence, Idempotency, Conflict & Live API Test (CI)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    __import__("os").environ.get("AFET360_RUN_SCIENCE_DB_TESTS") != "1",
    reason="Requires isolated PostGIS database (AFET360_RUN_SCIENCE_DB_TESTS=1)",
)
def test_eq_be3_isolated_postgis_persistence_conflict_and_api(tmp_path: Path):
    import asyncio
    import os

    from scripts.operations_test_db import isolated_database

    from afet360_api.earthquake.eshm20 import (
        ESHM20_ATTRIBUTION,
        ESHM20_DATASET_KEY,
        ESHM20_LICENSE_SPDX,
        ESHM20_MODEL_ID,
        ESHM20_MODEL_NAME,
        ESHM20_REFERENCE_SOIL_TYPE,
        ESHM20_REFERENCE_VS30_M_S,
        ESHM20_SOURCE_REVISION,
        persist_eshm20_numerical_bundle,
    )

    with isolated_database() as (_name, owner_engine, app_engine):
        now = datetime.now(UTC)
        cv = validate_and_build_hazard_curve(
            _sample_valid_raw_curve(imt="PGA"),
            aoi_code="eq-aoi-mugla-offshore-v1",
            location_label="mugla_center_ref",
            requested_lat=37.2153,
            requested_lon=28.3636,
            source_url="https://efehr-services.ethz.ch/hazard/api/v1/curves",
            source_sha256="a" * 64,
            acquired_at=now,
        )
        cog_path = tmp_path / "cogs" / "pga_475_mugla.cog.tif"
        pts = [
            {"lon": 28.0821339, "lat": 37.0, "value": 0.45},
            {"lon": 28.1821339, "lat": 37.0, "value": 0.42},
            {"lon": 28.0821339, "lat": 37.1, "value": 0.48},
        ]
        cog_meta = build_native_hazard_cog(
            pts, aoi_code="eq-aoi-mugla-offshore-v1", output_path=cog_path
        )
        bundle = {
            "schema_version": "eq_be3.eshm20_numerical_bundle.v1",
            "dataset_key": ESHM20_DATASET_KEY,
            "model_id": ESHM20_MODEL_ID,
            "model_name": ESHM20_MODEL_NAME,
            "source_revision": ESHM20_SOURCE_REVISION,
            "license_spdx": ESHM20_LICENSE_SPDX,
            "attribution": ESHM20_ATTRIBUTION,
            "curves": [cv.model_dump(mode="json")],
            "rasters": [
                {
                    "dataset_key": ESHM20_DATASET_KEY,
                    "source_model_id": ESHM20_MODEL_ID,
                    "source_revision": ESHM20_SOURCE_REVISION,
                    "aoi_code": "eq-aoi-mugla-offshore-v1",
                    "product_key": "eshm20_pga_475yr_rock800_mean__mugla_offshore",
                    "intensity_measure_type": "PGA",
                    "oscillator_period_s": None,
                    "unit": "g",
                    "return_period_years_nominal": 475,
                    "return_period_years_exact": 475.01,
                    "annual_exceedance_probability": 0.002103,
                    "exceedance_probability_50yr": 0.1,
                    "reference_site_condition": ESHM20_REFERENCE_SOIL_TYPE,
                    "reference_vs30_m_s": ESHM20_REFERENCE_VS30_M_S,
                    "aggregation_type": "arithmetic",
                    "aggregation_level": 0.5,
                    **cog_meta,
                    "object_ref": "cogs/pga_475_mugla.cog.tif",
                    "raw_sha256": "b" * 64,
                    "source_url": "https://efehr-services.ethz.ch/hazard/api/v1/maps/area",
                    "source_license": ESHM20_LICENSE_SPDX,
                    "attribution": ESHM20_ATTRIBUTION,
                    "rights_status": "OPEN_CC_BY_4_0",
                    "availability_status": "VERIFIED_AVAILABLE",
                    "acquired_at": now.isoformat(),
                    "legend_metadata": {"unit": "g"},
                    "limitations": "Reference rock only.",
                }
            ],
        }

        with owner_engine.begin() as conn:
            # 1. Atomic insert
            r1 = persist_eshm20_numerical_bundle(conn, bundle, bundle_dir=tmp_path)
            assert r1 == {
                "curves_inserted": 1,
                "curves_skipped": 0,
                "rasters_inserted": 1,
                "rasters_skipped": 0,
            }
            # 2. Idempotent replay
            r2 = persist_eshm20_numerical_bundle(conn, bundle, bundle_dir=tmp_path)
            assert r2 == {
                "curves_inserted": 0,
                "curves_skipped": 1,
                "rasters_inserted": 0,
                "rasters_skipped": 1,
            }
            # 3. Duplicate version conflict MUST fail-closed
            bad_bundle = {
                **bundle,
                "curves": [{**bundle["curves"][0], "content_sha256": "f" * 64}],
            }
            with pytest.raises(HazardValidationError, match="conflict"):
                persist_eshm20_numerical_bundle(conn, bad_bundle, bundle_dir=tmp_path)

        # 4. Read-only API verification via afet360_app
        prev_dir = os.environ.get("AFET360_ESHM20_HAZARD_DIR")
        os.environ["AFET360_ESHM20_HAZARD_DIR"] = str(tmp_path)
        try:
            settings = Settings(
                _env_file=None,
                env="development",
                database_url=app_engine.url.render_as_string(hide_password=False),
            )
            app = create_app(settings)

            async def _check_api() -> None:
                async with (
                    app.router.lifespan_context(app),
                    httpx.AsyncClient(
                        transport=httpx.ASGITransport(app=app),
                        base_url="http://127.0.0.1",
                    ) as client,
                ):
                    p_resp = await client.get("/api/v1/earthquakes/hazard/products")
                    assert p_resp.status_code == 200
                    assert p_resp.json()["count"] == 6

                    c_resp = await client.get("/api/v1/earthquakes/hazard/numerical-curves")
                    assert c_resp.status_code == 200
                    assert c_resp.json()["total_count"] == 1
                    cid = c_resp.json()["curves"][0]["id"]

                    cd_resp = await client.get(
                        f"/api/v1/earthquakes/hazard/numerical-curves/{cid}"
                    )
                    assert cd_resp.status_code == 200
                    assert cd_resp.json()["curve"]["monotonicity_verified"] is True

                    r_resp = await client.get("/api/v1/earthquakes/hazard/rasters")
                    assert r_resp.status_code == 200
                    assert r_resp.json()["count"] == 1
                    rid = r_resp.json()["rasters"][0]["id"]

                    s_resp = await client.get(
                        f"/api/v1/earthquakes/hazard/rasters/{rid}/sample?lat=37.0&lon=28.0821339"
                    )
                    assert s_resp.status_code == 200
                    assert s_resp.json()["sample"]["is_nodata"] is False
                    assert math.isclose(s_resp.json()["sample"]["value"], 0.45, rel_tol=1e-4)

                    nd_resp = await client.get(
                        f"/api/v1/earthquakes/hazard/rasters/{rid}/sample?lat=37.1&lon=28.1821339"
                    )
                    assert nd_resp.status_code == 200
                    assert nd_resp.json()["sample"]["is_nodata"] is True
                    assert nd_resp.json()["sample"]["value"] is None

            asyncio.run(_check_api())
        finally:
            if prev_dir is None:
                os.environ.pop("AFET360_ESHM20_HAZARD_DIR", None)
            else:
                os.environ["AFET360_ESHM20_HAZARD_DIR"] = prev_dir
