"""EQ-7 Backend Integration, Capability Matrix, OpenAPI Inventory, Scientific Hardening & Security Tests."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
import os

import httpx
import pytest
from sqlalchemy import text

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.earthquake.aftershocks import (
    evaluate_models_chronologically,
    simulate_omori_sequence,
)
from afet360_api.earthquake.clustering import run_hdbscan
from afet360_api.earthquake.hazard import build_historical_gmm_scenario
from afet360_api.earthquake.seismicity import AnalysisEvent


def _make_test_app():
    return create_app(
        Settings(
            _env_file=None,
            env="development",
            database_url="postgresql+psycopg://afet360_app:unit_test_unused@127.0.0.1:5432/afet360_unit",
        )
    )


def test_capabilities_endpoint_contract_and_disclaimers() -> None:
    """Verify GET /api/v1/earthquakes/capabilities exposes all 23 capabilities and TR/EN disclaimers."""
    app = _make_test_app()

    async def _run() -> httpx.Response:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1"
        ) as client:
            return await client.get("/api/v1/earthquakes/capabilities")

    resp = asyncio.run(_run())
    assert resp.status_code == 200
    body = resp.json()
    assert body["module"] == "afet360_earthquake_backend"
    assert body["phase"] == "EQ-7"
    assert body["automatic_collection_enabled"] is False
    assert body["official_warning"] is False
    assert body["official_early_warning"] is False
    assert body["as_of_eligible"] is False
    assert len(body["capabilities"]) == 23

    caps = body["capabilities"]
    assert caps["earthquake_catalogue"]["status"] == "IMPLEMENTED_AND_VALIDATED"
    assert caps["active_faults"]["status"] == "IMPLEMENTED_AND_VALIDATED"
    assert caps["exact_hdbscan"]["status"] == "IMPLEMENTED_AND_VALIDATED"
    assert caps["approximate_hdbscan"]["status"] == "RESEARCH_ONLY"
    assert caps["temporal_etas"]["status"] == "RESEARCH_ONLY"
    assert caps["spatiotemporal_etas"]["status"] == "FEASIBILITY_ONLY"
    assert caps["gmm"]["status"] == "RESEARCH_ONLY"
    assert caps["psha"]["status"] == "FEASIBILITY_ONLY"
    assert caps["official_early_warning"]["status"] == "NOT_IMPLEMENTED"

    gates = body["source_gates"]
    assert gates["mta"] == "BLOCKED_REDISTRIBUTION_RESTRICTED"
    assert gates["afad"] == "BLOCKED_RIGHTS_UNKNOWN"
    assert gates["koeri"] == "BLOCKED_NO_HTTPS"
    assert gates["efehr_portal"] == "BLOCKED_TLS_CHAIN"

    assert "tr" in body["mandatory_disclaimers"]
    assert "en" in body["mandatory_disclaimers"]
    assert len(body["mandatory_disclaimers"]["tr"]) >= 5
    assert len(body["mandatory_disclaimers"]["en"]) >= 5


def test_openapi_earthquake_route_inventory_count() -> None:
    """Verify OpenAPI schema contains all 63 earthquake endpoints with unique operationIds."""
    app = _make_test_app()
    schema = app.openapi()
    eq_paths = {
        path: methods
        for path, methods in schema["paths"].items()
        if path.startswith("/api/v1/earthquakes")
    }
    assert len(eq_paths) == 82  # 63 EQ-7 + 8 EQ-BE2 + 5 EQ-BE3 + 6 additive EQ-BE4 read-only GET endpoints
    op_ids: list[str] = []
    for path, methods in eq_paths.items():
        for method, op in methods.items():
            assert method.lower() == "get", (
                f"Unexpected non-GET method {method} on {path}"
            )
            assert "operationId" in op
            op_ids.append(op["operationId"])
    assert len(op_ids) == len(set(op_ids))


def test_eq6_review_etas_conditional_semantics_and_half_open_boundary() -> None:
    """Verify ETAS evaluation semantics field and boundary event non-double-counting."""
    aft_times = simulate_omori_sequence(
        k=45.0, c=0.05, p=1.1, t_start=0.0, t_end=60.0, seed=7
    )
    # Inject an explicit boundary event exactly at t = 14.0 days (train_end_days)
    all_times = sorted([0.0, *aft_times, 14.0])
    mags = [6.6, *[round(2.5 + (i % 20) * 0.1, 2) for i in range(len(all_times) - 1)]]
    _pois, _omori, _etas, ev_run = evaluate_models_chronologically(
        all_times,
        mags,
        sequence_key="test-boundary-seq",
        snapshot_label="test-eq7",
        train_window=(0.0, 14.0),
        eval_window=(14.0, 60.0),
        mc_threshold=2.5,
        b_value_assumed=1.0,
    )
    assert (
        ev_run.etas_evaluation_semantics == "CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD"
    )
    assert ev_run.fixed_origin_multistep_forecast is False
    # Total count of train + eval must equal events with t > 0 (boundary at t=14.0 counted once)
    positive_events = sum(1 for t in all_times if 0.0 <= t <= 60.0)
    assert ev_run.train_event_count + ev_run.eval_event_count == positive_events


def test_eq6_review_gmm_illustrative_status_and_hdbscan_exact_prim() -> None:
    """Verify GMM illustrative rock status and HDBSCAN EXACT_PRIM_MST metadata."""
    gmm_ok = build_historical_gmm_scenario(
        scenario_key="test-bodrum-rock",
        reference_event_label="Test 2017 Bodrum-Kos Mw 6.6",
        source_provenance="test-eq7",
        mw=6.6,
        style_of_faulting="NORMAL",
        rupture_geometry_verified=True,
        is_illustrative_parametric_distances=True,
        site_rjb_distances_km=[("R_JB_10km", 10.0), ("R_JB_30km", 30.0)],
    )
    assert gmm_ok.scientific_status == "ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO"
    assert gmm_ok.is_illustrative_parametric_distances is True
    assert gmm_ok.official_warning is False
    assert gmm_ok.official_early_warning is False

    gmm_missing = build_historical_gmm_scenario(
        scenario_key="test-missing-rupture",
        reference_event_label="Test Missing Rupture Geometry",
        source_provenance="test-eq7",
        mw=6.6,
        style_of_faulting="NORMAL",
        rupture_geometry_verified=False,
        site_rjb_distances_km=[("R_JB_10km", 10.0)],
    )
    assert gmm_missing.scientific_status == "INSUFFICIENT_GROUND_MOTION_INPUTS"

    t0 = datetime(2020, 1, 1, tzinfo=UTC)
    pts = [
        AnalysisEvent(
            event_id=f"c-{i}",
            provider="emsc",
            origin_time=t0 + timedelta(hours=i),
            latitude=36.9 + (0.01 if i < 12 else 0.5) + (i % 4) * 0.002,
            longitude=27.4 + (0.01 if i < 12 else 0.5) + (i % 3) * 0.002,
            depth_km=10.0,
            depth_fixed=False,
            magnitude=3.0,
            magnitude_type="ML",
        )
        for i in range(24)
    ]
    hdb = run_hdbscan(
        pts,
        snapshot_label="test-eq7",
        aoi_code="eq-aoi-mugla-offshore-v1",
        provider_cohort="emsc",
        magnitude_threshold=2.5,
        mc_status="COMPLETENESS_VERIFIED",
        min_cluster_size=5,
        min_samples=3,
    )
    assert hdb.configuration.approximation_status == "EXACT_PRIM_MST"


def test_security_input_validation_and_error_handling_without_leaks() -> None:
    """Verify invalid UUIDs, pagination bounds, and unknown routes fail cleanly with no leak."""
    from afet360_api.operational.routes import Database

    app = _make_test_app()
    db_dep = Database.__metadata__[0].dependency

    async def _dummy_db():
        yield None

    app.dependency_overrides[db_dep] = _dummy_db

    async def _run() -> list[tuple[str, int, str]]:
        cases = [
            (
                "invalid_uuid_cluster",
                "/api/v1/earthquakes/clustering/clusters/not-a-uuid/members",
            ),
            ("oversized_limit", "/api/v1/earthquakes/canonical-events?limit=99999"),
            ("negative_offset", "/api/v1/earthquakes/canonical-events?offset=-5"),
            (
                "oversized_geojson_limit",
                "/api/v1/earthquakes/faults/geojson?limit=9999",
            ),
            ("unknown_route", "/api/v1/earthquakes/does-not-exist-eq7"),
        ]
        out: list[tuple[str, int, str]] = []
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1"
        ) as client:
            for name, url in cases:
                r = await client.get(url)
                out.append((name, r.status_code, r.text))
        return out

    results = asyncio.run(_run())
    for name, status, body in results:
        assert "Traceback" not in body, f"Stack trace leaked in {name}"
        if name == "unknown_route":
            assert status == 404
        else:
            assert status == 422, f"Expected 422 for {name}, got {status}"


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_SCIENCE_DB_TESTS") != "1",
    reason="Requires isolated PostGIS database (AFET360_RUN_SCIENCE_DB_TESTS=1)",
)
def test_eq7_isolated_postgis_readonly_role_and_capabilities_api() -> None:
    """Verify read-only afet360_app cannot mutate science tables and serves capabilities endpoint."""
    from scripts.operations_test_db import isolated_database

    with isolated_database() as (_name, _owner_engine, app_engine):
        with pytest.raises(Exception):
            with app_engine.begin() as conn:
                conn.execute(text("DELETE FROM science.earthquake_sequences"))

        settings = Settings(
            _env_file=None,
            env="development",
            database_url=app_engine.url.render_as_string(hide_password=False),
        )
        app = create_app(settings)

        async def _run() -> list[int]:
            async with (
                app.router.lifespan_context(app),
                httpx.AsyncClient(
                    transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1"
                ) as client,
            ):
                urls = [
                    "/api/v1/earthquakes/capabilities",
                    "/api/v1/earthquakes/canonical-events?snapshot_label=eq4-mugla-offshore-lowmag-v2&limit=5",
                    "/api/v1/earthquakes/reconciliation/runs?snapshot_label=eq2-aegean-v1",
                    "/api/v1/earthquakes/reconciliation/ambiguous-queue?snapshot_label=eq2-aegean-v1",
                ]
                return [(await client.get(u)).status_code for u in urls]

        assert asyncio.run(_run()) == [200, 200, 200, 200]


def test_eq7r_capabilities_snapshots_and_openapi_snapshot_params() -> None:
    """Verify EQ-7R 3-snapshot disclosure, default frontend snapshot, and snapshot_label OpenAPI params."""
    app = _make_test_app()
    schema = app.openapi()
    for path in (
        "/api/v1/earthquakes/canonical-events",
        "/api/v1/earthquakes/reconciliation/runs",
        "/api/v1/earthquakes/reconciliation/ambiguous-queue",
        "/api/v1/earthquakes/analytics/runs",
        "/api/v1/earthquakes/clustering/runs",
        "/api/v1/earthquakes/aftershocks/sequences",
    ):
        params = {p["name"] for p in schema["paths"][path]["get"].get("parameters", [])}
        assert "snapshot_label" in params, (
            f"Missing snapshot_label query param on {path}"
        )

    async def _get_caps() -> dict[str, object]:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1"
        ) as client:
            return (await client.get("/api/v1/earthquakes/capabilities")).json()

    caps = asyncio.run(_get_caps())
    cat = caps["capabilities"]["earthquake_catalogue"]  # type: ignore[index]
    assert cat["snapshots"] == [
        "eq2-aegean-v1",
        "eq4-mugla-offshore-lowmag-v1",
        "eq4-mugla-offshore-lowmag-v2",
    ]
    assert cat["default_frontend_snapshot"] == "eq4-mugla-offshore-lowmag-v2"
    assert cat["aegean_regional_snapshot"] == "eq2-aegean-v1"


def test_eq7r_importer_table_coverage_and_runtime_cli_contract() -> None:
    """Verify full 28-table archive importer contract and isolated runtime CLI defaults."""
    from scripts import earthquake_runtime, import_earthquake_archives

    assert (
        len(import_earthquake_archives.ALL_EARTHQUAKE_TABLES) == 34
    )  # 28 EQ-7R + 3 EQ-BE2 + 2 EQ-BE3 + 1 EQ-BE4
    for required in (
        "earthquake_provider_records",
        "source_revisions",
        "provenance_records",
        "observations",
        "canonical_earthquake_events",
        "earthquake_fault_proximity_results",
        "earthquake_sequences",
        "earthquake_aftershock_model_runs",
    ):
        assert required in import_earthquake_archives.ALL_EARTHQUAKE_TABLES
    assert callable(import_earthquake_archives.compute_content_checksums)
    assert earthquake_runtime.DEFAULT_PG_PORT == 55439
    assert earthquake_runtime.DEFAULT_API_PORT == 18087
    assert earthquake_runtime.DEFAULT_CONTAINER == "afet360-eq-runtime-postgis"
