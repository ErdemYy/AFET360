"""Unit, precision-aware clustering, leakage-guard, portable script, and PostGIS API tests for FL-3R."""

from __future__ import annotations

import asyncio
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from afet360_api.config import Settings
from afet360_api.flood.analysis import (
    AnalysisOutputClass,
    ClusteringAnalysisStatus,
    GeoEventPoint,
    ModelReadinessState,
    PrecisionCohort,
    evaluate_data_adequacy,
    run_coarse_region_descriptive_analysis,
    run_haversine_dbscan,
    run_precision_aware_point_clustering,
    temporal_group_split_no_leakage,
    validate_feature_set_no_post_event_leakage,
)
from afet360_api.flood.routes import router as flood_router
from afet360_api.main import create_app
from scripts.flood_fl3_analyze import (
    analyze_events,
    load_events_from_json,
    resolve_input_path,
)
from scripts.operations_test_db import isolated_database


def test_adequacy_blocks_training_and_reports_canonical_ambiguity() -> None:
    rep = evaluate_data_adequacy(
        total_real_events=63,
        source_record_count=63,
        confirmed_independent_events=None,
        canonical_event_ambiguity_status="UNRESOLVED_MANUAL_REVIEW",
        unresolved_duplicate_count=1,
        exact_geometry_events=0,
        cross_source_verified_events=0,
        verified_negative_labels=0,
        hydromet_covariates_aligned=False,
    )
    assert rep.supervised_training_permitted is False
    assert rep.model_readiness == ModelReadinessState.EXPLORATORY_ONLY
    assert rep.confirmed_independent_events is None
    assert rep.canonical_event_ambiguity_status == "UNRESOLVED_MANUAL_REVIEW"
    assert len(rep.criteria) == 5
    assert len(rep.unmet_reasons) == 5
    assert "AMBIGUOUS" in rep.criteria[0].observed_value
    assert "negative label" in rep.negative_label_policy.lower()


def test_precision_aware_dbscan_excludes_coarse_basin_missing_and_separates_cohorts() -> (
    None
):
    # 3 EXACT_POINT cluster + 1 EXACT_POINT noise + COARSE_REGION + BASIN_AREA + APPROXIMATE_POINT + UNKNOWN + ACTIVATION_AOI
    pts = [
        GeoEventPoint(
            "ex1",
            29.0,
            41.0,
            datetime(2020, 6, 1, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
        ),
        GeoEventPoint(
            "ex2",
            29.1,
            41.05,
            datetime(2021, 7, 1, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
        ),
        GeoEventPoint(
            "ex3",
            29.2,
            41.1,
            datetime(2022, 8, 1, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
        ),
        GeoEventPoint(
            "ex_noise",
            43.0,
            38.5,
            datetime(2019, 5, 1, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
        ),
        GeoEventPoint(
            "coarse1",
            29.05,
            41.02,
            datetime(2020, 6, 2, tzinfo=timezone.utc),
            "UNKNOWN",
            "COARSE_REGION",
            geometry_role="COARSE_REGION_POLYGON",
        ),
        GeoEventPoint(
            "basin1",
            29.06,
            41.03,
            datetime(2020, 6, 3, tzinfo=timezone.utc),
            "UNKNOWN",
            "BASIN_AREA",
        ),
        GeoEventPoint(
            "approx1",
            29.07,
            41.04,
            datetime(2020, 6, 4, tzinfo=timezone.utc),
            "UNKNOWN",
            "APPROXIMATE_POINT",
            geometry_role="ACTIVATION_CENTROID",
        ),
        GeoEventPoint(
            "unknown1",
            29.08,
            41.05,
            datetime(2020, 6, 5, tzinfo=timezone.utc),
            "UNKNOWN",
            "UNKNOWN",
        ),
        GeoEventPoint(
            "aoi1",
            29.09,
            41.06,
            datetime(2020, 6, 6, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
            geometry_role="ACTIVATION_AOI",
        ),
    ]
    res = run_haversine_dbscan(
        pts, eps_km=50.0, min_samples=3, cohort=PrecisionCohort.EXACT_POINT
    )
    assert res.output_class == AnalysisOutputClass.EXPLORATORY_CLUSTERING
    assert res.analysis_status == ClusteringAnalysisStatus.COMPLETED.value
    assert res.eligible_count == 4
    assert res.excluded_count == 5
    assert res.cluster_count == 1
    assert res.noise_count == 1
    assert res.clusters[0]["event_count"] == 3
    assert "EXCLUDED_GEOMETRY_ROLE_COARSE_REGION_POLYGON" in res.exclusion_reasons
    assert "BASIN_AREA_EXCLUDED_FROM_POINT_CLUSTERING" in res.exclusion_reasons
    assert "MISSING_OR_UNKNOWN_PRECISION_FAIL_CLOSED" in res.exclusion_reasons
    assert "EXCLUDED_GEOMETRY_ROLE_ACTIVATION_AOI" in res.exclusion_reasons
    assert (
        "COHORT_MISMATCH_EXPECTED_EXACT_POINT_GOT_APPROXIMATE_POINT"
        in res.exclusion_reasons
    )

    # Determinism check: reversed input yields identical result
    res_rev = run_haversine_dbscan(
        list(reversed(pts)),
        eps_km=50.0,
        min_samples=3,
        cohort=PrecisionCohort.EXACT_POINT,
    )
    assert res_rev.clusters == res.clusters
    assert res_rev.noise_count == res.noise_count


def test_fl3r_snapshot_zero_exact_two_approximate_returns_clustering_not_run() -> None:
    # Mirrors real FL-2C snapshot: 61 COARSE_REGION + 2 APPROXIMATE_POINT + 0 EXACT_POINT
    pts = [
        GeoEventPoint(
            f"dfo-{i}",
            35.0,
            39.0,
            datetime(2020, 1, 1, tzinfo=timezone.utc),
            "UNKNOWN",
            "COARSE_REGION",
            geometry_role="COARSE_REGION_POLYGON",
        )
        for i in range(61)
    ] + [
        GeoEventPoint(
            "EMSR364",
            40.004,
            40.754,
            None,
            "UNKNOWN",
            "APPROXIMATE_POINT",
            geometry_role="ACTIVATION_CENTROID",
        ),
        GeoEventPoint(
            "EMSR277",
            27.390,
            41.095,
            None,
            "UNKNOWN",
            "APPROXIMATE_POINT",
            geometry_role="ACTIVATION_CENTROID",
        ),
    ]
    bundle = run_precision_aware_point_clustering(pts, eps_km=120.0, min_samples=3)
    assert (
        bundle["analysis_status"] == ClusteringAnalysisStatus.CLUSTERING_NOT_RUN.value
    )
    assert bundle["status_reason"] == "INSUFFICIENT_PRECISE_LOCATIONS"
    assert bundle["exact_point_cohort"].eligible_count == 0
    assert bundle["exact_point_cohort"].cluster_count == 0
    assert bundle["approximate_point_cohort"].eligible_count == 2
    assert (
        bundle["approximate_point_cohort"].analysis_status
        == ClusteringAnalysisStatus.CLUSTERING_NOT_RUN.value
    )
    assert "SUPERSEDED" in bundle["superseded_legacy_artifact_note"]


def test_coarse_region_descriptive_analysis_never_claims_hotspots_or_forecasts() -> (
    None
):
    recs = [
        {
            "source_id": "dfo_global_flood_records_2026",
            "spatial_precision": "COARSE_REGION",
            "geometry_role": "COARSE_REGION_POLYGON",
            "start_time": "2019-06-18T00:00:00+00:00",
            "province_codes": ["61"],
            "raw_metadata": {"hydrobasins_l6_candidates": [2060012345]},
        },
        {
            "source_id": "cems_rapid_mapping",
            "spatial_precision": "APPROXIMATE_POINT",
            "geometry_role": "ACTIVATION_CENTROID",
            "start_time": None,
            "province_codes": ["61"],
            "raw_metadata": {"hydrobasins_l6_candidates": [2060012345]},
        },
    ]
    desc = run_coarse_region_descriptive_analysis(recs)
    assert desc["eligible_count"] == 1
    assert desc["excluded_count"] == 1
    assert desc["candidate_province_intersections"]["verified_affected_provinces"] == 0
    assert (
        desc["alternative_basin_intersections"][
            "authoritative_official_basins_assigned"
        ]
        == 0
    )
    assert "actual_flood_hotspot" in desc["prohibited_interpretations"]
    assert "forecast" in desc["prohibited_interpretations"]


def test_portable_fl3_analyze_script_supports_cli_env_and_fails_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Missing input fails cleanly with FileNotFoundError
    monkeypatch.delenv("AFET360_FL2_EVENTS_PATH", raising=False)
    with pytest.raises(FileNotFoundError):
        resolve_input_path(tmp_path / "does_not_exist.json")

    # Valid JSON via env var works without any sibling worktree assumption
    sample_file = tmp_path / "sample_events.json"
    sample_file.write_text(
        json.dumps(
            {
                "events": [
                    {
                        "source_id": "cems_rapid_mapping",
                        "source_event_id": "EMSR364",
                        "event_type": "UNKNOWN",
                        "start_time": None,
                        "spatial_precision": "APPROXIMATE_POINT",
                        "geometry_role": "ACTIVATION_CENTROID",
                        "geometry_geojson": {
                            "type": "Point",
                            "coordinates": [40.004, 40.754],
                        },
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("AFET360_FL2_EVENTS_PATH", str(sample_file))
    resolved = resolve_input_path(None)
    assert resolved == sample_file
    events = load_events_from_json(resolved)
    out = analyze_events(events, unresolved_duplicate_count=0)
    assert out["point_clustering"]["analysis_status"] == "CLUSTERING_NOT_RUN"
    assert out["adequacy"]["supervised_training_permitted"] is False


def test_temporal_split_prevents_leakage_and_rejects_post_event_features() -> None:
    pts = [
        GeoEventPoint(
            "ev-1",
            29.0,
            41.0,
            datetime(2015, 1, 1, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
        ),
        GeoEventPoint(
            "ev-2",
            29.1,
            41.0,
            datetime(2021, 8, 11, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
        ),
    ]
    train, test = temporal_group_split_no_leakage(pts, cutoff_year=2018)
    assert [e.event_uid for e in train] == ["ev-1"]
    assert [e.event_uid for e in test] == ["ev-2"]

    leaking = [
        GeoEventPoint(
            "same-uid",
            29.0,
            41.0,
            datetime(2015, 1, 1, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
        ),
        GeoEventPoint(
            "same-uid",
            29.0,
            41.0,
            datetime(2021, 1, 1, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
        ),
    ]
    with pytest.raises(ValueError, match="Data leakage"):
        temporal_group_split_no_leakage(leaking, cutoff_year=2018)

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
                    st_data = r_st.json()["data"]
                    assert (
                        st_data["output_classification"]
                        == AnalysisOutputClass.DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS.value
                    )
                    assert st_data["analysis_status"] == "CLUSTERING_NOT_RUN"
                    for req_field in (
                        "analysis_status",
                        "precision_filter",
                        "spatial_precision_distribution",
                        "eligible_count",
                        "excluded_count",
                        "exclusion_reasons",
                        "source_record_count",
                        "canonical_event_status",
                        "source_provenance",
                        "relation_semantics",
                        "analysis_limitations",
                        "deterministic_result_metadata",
                    ):
                        assert req_field in st_data

                    r_ms = await client.get("/api/v1/flood/analysis/model-status")
                    assert r_ms.status_code == 200
                    assert (
                        r_ms.json()["data"]["model_status"]
                        == ModelReadinessState.MODEL_NOT_TRAINED.value
                    )
                    assert r_ms.json()["data"]["forecast_active"] is False

        asyncio.run(_verify())
