"""Unit, leakage-guard, exploratory clustering, and PostGIS API tests for FL-3."""

from __future__ import annotations

import asyncio
import os
from datetime import datetime, timezone

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from afet360_api.config import Settings
from afet360_api.flood.analysis import (
    AnalysisOutputClass,
    GeoEventPoint,
    ModelReadinessState,
    evaluate_data_adequacy,
    run_haversine_dbscan,
    temporal_group_split_no_leakage,
    validate_feature_set_no_post_event_leakage,
)
from afet360_api.flood.routes import router as flood_router
from afet360_api.main import create_app
from scripts.operations_test_db import isolated_database


def test_adequacy_blocks_training_without_verified_negatives_and_sample_size() -> None:
    rep = evaluate_data_adequacy(
        total_real_events=63,
        exact_geometry_events=0,
        cross_source_verified_events=0,
        verified_negative_labels=0,
        hydromet_covariates_aligned=False,
    )
    assert rep.supervised_training_permitted is False
    assert rep.model_readiness == ModelReadinessState.EXPLORATORY_ONLY
    assert len(rep.unmet_reasons) == 5
    assert "negative label" in rep.negative_label_policy.lower()


def test_haversine_dbscan_identifies_cluster_and_noise() -> None:
    pts = [
        GeoEventPoint(
            "e1",
            29.0,
            41.0,
            datetime(2020, 6, 1, tzinfo=timezone.utc),
            "FLASH_FLOOD",
            "BASIN_AREA",
        ),
        GeoEventPoint(
            "e2",
            29.1,
            41.05,
            datetime(2021, 7, 1, tzinfo=timezone.utc),
            "FLASH_FLOOD",
            "BASIN_AREA",
        ),
        GeoEventPoint(
            "e3",
            29.2,
            41.1,
            datetime(2022, 8, 1, tzinfo=timezone.utc),
            "RIVERINE_FLOOD",
            "BASIN_AREA",
        ),
        GeoEventPoint(
            "noise",
            43.0,
            38.5,
            datetime(2019, 5, 1, tzinfo=timezone.utc),
            "RIVERINE_FLOOD",
            "BASIN_AREA",
        ),
    ]
    res = run_haversine_dbscan(pts, eps_km=50.0, min_samples=3)
    assert res.output_class == AnalysisOutputClass.EXPLORATORY_CLUSTERING
    assert res.cluster_count == 1
    assert res.noise_count == 1
    assert res.clusters[0]["event_count"] == 3


def test_temporal_split_prevents_leakage_and_rejects_post_event_features() -> None:
    pts = [
        GeoEventPoint(
            "ev-1",
            29.0,
            41.0,
            datetime(2015, 1, 1, tzinfo=timezone.utc),
            "RIVERINE_FLOOD",
            "BASIN_AREA",
        ),
        GeoEventPoint(
            "ev-2",
            29.1,
            41.0,
            datetime(2021, 8, 11, tzinfo=timezone.utc),
            "FLASH_FLOOD",
            "BASIN_AREA",
        ),
    ]
    train, test = temporal_group_split_no_leakage(pts, cutoff_year=2018)
    assert [e.event_uid for e in train] == ["ev-1"]
    assert [e.event_uid for e in test] == ["ev-2"]

    # Same event_uid across cutoff must raise leakage error
    leaking = [
        GeoEventPoint(
            "same-uid",
            29.0,
            41.0,
            datetime(2015, 1, 1, tzinfo=timezone.utc),
            "FLASH_FLOOD",
            "BASIN_AREA",
        ),
        GeoEventPoint(
            "same-uid",
            29.0,
            41.0,
            datetime(2021, 1, 1, tzinfo=timezone.utc),
            "FLASH_FLOOD",
            "BASIN_AREA",
        ),
    ]
    with pytest.raises(ValueError, match="Data leakage"):
        temporal_group_split_no_leakage(leaking, cutoff_year=2018)

    # Post-event features rejected
    bad = validate_feature_set_no_post_event_leakage(
        ["hand_m", "slope_deg", "fatalities", "economic_loss"]
    )
    assert bad == ["economic_loss", "fatalities"]


def test_fl3_analysis_api_fails_closed_503_without_database() -> None:
    app = FastAPI()
    app.include_router(flood_router)
    client = TestClient(app, base_url="http://localhost")
    for ep in (
        "/api/v1/flood/analysis/adequacy",
        "/api/v1/flood/analysis/spatiotemporal",
        "/api/v1/flood/analysis/model-status",
    ):
        assert client.get(ep).status_code == 503


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_OPERATIONS_DB_TESTS") != "1",
    reason="Explicit opt-in for isolated PostGIS integration",
)
def test_fl3_postgis_analysis_endpoints_honest_model_not_trained() -> None:
    with isolated_database() as (_, _owner, runtime):
        runtime_url = runtime.url.render_as_string(hide_password=False)

        async def _verify() -> None:
            app = create_app(Settings(database_url=runtime_url))  # type: ignore[call-arg,arg-type]
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport, base_url="http://localhost"
                ) as client:
                    r_ad = await client.get("/api/v1/flood/analysis/adequacy")
                    assert r_ad.status_code == 200
                    assert r_ad.json()["data"]["supervised_training_permitted"] is False

                    r_st = await client.get("/api/v1/flood/analysis/spatiotemporal")
                    assert r_st.status_code == 200
                    assert (
                        r_st.json()["data"]["output_classification"]
                        == AnalysisOutputClass.DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS.value
                    )

                    r_ms = await client.get("/api/v1/flood/analysis/model-status")
                    assert r_ms.status_code == 200
                    assert (
                        r_ms.json()["data"]["model_status"]
                        == ModelReadinessState.MODEL_NOT_TRAINED.value
                    )
                    assert r_ms.json()["data"]["forecast_active"] is False

        asyncio.run(_verify())
