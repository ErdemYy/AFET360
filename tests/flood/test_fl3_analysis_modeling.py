"""Unit, missing-coord fail-closed, canonical accounting, truncation, exploratory override, and PostGIS API tests for FL-3R-FINAL-QA."""

from __future__ import annotations

import asyncio
import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from afet360_api.config import Settings
from afet360_api.flood.analysis import (
    ANALYSIS_ROW_LIMIT,
    PREREGISTERED_BASELINE_MIN_SAMPLES,
    AnalysisOutputClass,
    ClusteringAnalysisStatus,
    GeoEventPoint,
    ModelReadinessState,
    PrecisionCohort,
    assess_point_clustering_scope,
    classify_point_eligibility,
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


def test_missing_coordinates_invalid_ranges_nan_inf_polygon_mismatch_and_valid_zero() -> (
    None
):
    pts = [
        # 1. Valid real (0.0, 0.0) point MUST be accepted (NOT treated as missing!)
        GeoEventPoint(
            "valid-zero",
            0.0,
            0.0,
            datetime(2020, 1, 1, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
            geometry_type="POINT",
            has_geometry=True,
            is_empty_geometry=False,
        ),
        # 2. EXACT_POINT with NULL geometry
        GeoEventPoint(
            "null-geom",
            None,
            None,
            datetime(2020, 1, 2, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
            geometry_type=None,
            has_geometry=False,
        ),
        # 3. APPROXIMATE_POINT with NULL coordinates
        GeoEventPoint(
            "null-coords",
            None,
            40.5,
            datetime(2020, 1, 3, tzinfo=timezone.utc),
            "UNKNOWN",
            "APPROXIMATE_POINT",
            geometry_type="POINT",
            has_geometry=True,
        ),
        # 4. Empty geometry
        GeoEventPoint(
            "empty-geom",
            None,
            None,
            datetime(2020, 1, 4, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
            geometry_type="POINT",
            has_geometry=True,
            is_empty_geometry=True,
        ),
        # 5. Invalid coordinate range
        GeoEventPoint(
            "bad-range",
            190.0,
            -95.0,
            datetime(2020, 1, 5, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
            geometry_type="POINT",
        ),
        # 6. NaN / Inf coordinates
        GeoEventPoint(
            "nan-coord",
            math.nan,
            40.0,
            datetime(2020, 1, 6, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
            geometry_type="POINT",
        ),
        GeoEventPoint(
            "inf-coord",
            35.0,
            math.inf,
            datetime(2020, 1, 7, tzinfo=timezone.utc),
            "UNKNOWN",
            "APPROXIMATE_POINT",
            geometry_type="POINT",
        ),
        # 7. Point precision with Polygon geometry
        GeoEventPoint(
            "poly-as-point",
            35.0,
            39.0,
            datetime(2020, 1, 8, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
            geometry_type="POLYGON",
        ),
        # 8. Missing precision
        GeoEventPoint(
            "missing-prec",
            35.0,
            39.0,
            datetime(2020, 1, 9, tzinfo=timezone.utc),
            "UNKNOWN",
            "",
            geometry_type="POINT",
        ),
        # 9. Role/precision mismatch (EXACT_POINT with ACTIVATION_CENTROID)
        GeoEventPoint(
            "role-mismatch",
            35.0,
            39.0,
            datetime(2020, 1, 10, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
            geometry_role="ACTIVATION_CENTROID",
            geometry_type="POINT",
        ),
    ]

    ok_zero, reason_zero = classify_point_eligibility(
        pts[0], PrecisionCohort.EXACT_POINT
    )
    assert ok_zero is True and reason_zero is None

    scope = assess_point_clustering_scope(pts)
    assert scope["analyzed_count"] == len(pts)
    assert scope["eligible_count"] == 1
    assert scope["excluded_count"] == len(pts) - 1
    # Strict invariants:
    assert scope["analyzed_count"] == scope["eligible_count"] + scope["excluded_count"]
    assert scope["excluded_count"] == sum(scope["exclusion_reasons"].values())

    reasons = scope["exclusion_reasons"]
    assert reasons["MISSING_GEOMETRY"] == 1
    assert reasons["MISSING_COORDINATES"] == 1
    assert reasons["EMPTY_GEOMETRY"] == 1
    assert reasons["INVALID_WGS84_COORDINATES"] == 1
    assert reasons["NON_FINITE_COORDINATES"] == 2
    assert reasons["NON_POINT_GEOMETRY_WITH_POINT_PRECISION"] == 1
    assert reasons["MISSING_OR_UNKNOWN_PRECISION_FAIL_CLOSED"] == 1
    assert reasons["GEOMETRY_ROLE_PRECISION_MISMATCH"] == 1


def test_canonical_independence_not_proven_by_zero_unresolved_duplicates() -> None:
    # Even when unresolved_duplicate_count == 0, confirmed_independent_events stays None!
    rep = evaluate_data_adequacy(
        total_real_events=500,
        persisted_historical_event_rows=500,
        persisted_production_source_records=520,
        source_record_count=520,
        confirmed_independent_events=None,
        unresolved_duplicate_count=0,
        cross_scope_license_blocked_duplicate_links=0,
        exact_geometry_events=500,
        cross_source_verified_events=500,
        verified_negative_labels=100,
        hydromet_covariates_aligned=True,
        assessment_scope="LIVE_POSTGIS_PRODUCTION_SCOPE",
    )
    assert rep.confirmed_independent_events is None
    assert rep.canonical_assessment_status == "UNVERIFIED_CANONICAL_INDEPENDENCE"
    assert rep.criteria[0].passed is False
    assert rep.supervised_training_permitted is False

    # License-blocked cross-scope duplicate link triggers UNRESOLVED_MANUAL_REVIEW
    rep_blocked = evaluate_data_adequacy(
        total_real_events=2,
        persisted_historical_event_rows=2,
        persisted_production_source_records=2,
        confirmed_independent_events=None,
        unresolved_duplicate_count=0,
        cross_scope_license_blocked_duplicate_links=1,
        exact_geometry_events=0,
        cross_source_verified_events=0,
        assessment_scope="LIVE_POSTGIS_PRODUCTION_SCOPE",
    )
    assert rep_blocked.canonical_assessment_status == "UNRESOLVED_MANUAL_REVIEW"
    assert rep_blocked.confirmed_independent_events is None
    assert rep_blocked.supervised_training_permitted is False

    # Empty production DB -> UNASSESSED & MODEL_NOT_TRAINED
    rep_empty = evaluate_data_adequacy(
        total_real_events=0,
        exact_geometry_events=0,
        cross_source_verified_events=0,
        assessment_scope="LIVE_POSTGIS_PRODUCTION_SCOPE",
    )
    assert rep_empty.canonical_assessment_status == "UNASSESSED"
    assert rep_empty.confirmed_independent_events is None
    assert rep_empty.model_readiness == ModelReadinessState.MODEL_NOT_TRAINED
    assert rep_empty.supervised_training_permitted is False


def test_exploratory_min_samples_override_and_cohort_isolation() -> None:
    pts = [
        GeoEventPoint(
            "EMSR364",
            40.004,
            40.754,
            None,
            "UNKNOWN",
            "APPROXIMATE_POINT",
            geometry_role="ACTIVATION_CENTROID",
            geometry_type="POINT",
        ),
        GeoEventPoint(
            "EMSR277",
            40.05,
            40.78,
            None,
            "UNKNOWN",
            "APPROXIMATE_POINT",
            geometry_role="ACTIVATION_CENTROID",
            geometry_type="POINT",
        ),
    ]
    # Default baseline min_samples=3 -> CLUSTERING_NOT_RUN
    base = run_precision_aware_point_clustering(pts)
    assert base["min_samples"] == PREREGISTERED_BASELINE_MIN_SAMPLES == 3
    assert base["exploratory_parameter_override"] is False
    assert base["analysis_status"] == ClusteringAnalysisStatus.CLUSTERING_NOT_RUN.value

    # Exploratory override min_samples=2 -> explicitly flagged, NOT physical flood hotspot
    ov = run_precision_aware_point_clustering(pts, eps_km=120.0, min_samples=2)
    assert ov["exploratory_parameter_override"] is True
    assert ov["override_warning"] is not None
    assert "EXPLORATORY_PARAMETER_OVERRIDE" in ov["override_warning"]
    assert ov["preregistered_baseline"]["min_samples"] == 3
    assert ov["exact_point_cohort"].eligible_count == 0
    assert ov["exact_point_cohort"].analysis_status == "CLUSTERING_NOT_RUN"
    assert (
        ov["approximate_point_cohort"].cohort_classification
        == "EXPLORATORY_APPROXIMATE_CENTROID_ONLY_NOT_PHYSICAL_HOTSPOT"
    )
    assert (
        ov["approximate_point_cohort"].clusters[0]["is_physical_flood_hotspot"] is False
    )


def test_precision_aware_dbscan_excludes_coarse_and_is_deterministic() -> None:
    pts = [
        GeoEventPoint(
            "ex1",
            29.0,
            41.0,
            datetime(2020, 6, 1, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
            geometry_type="POINT",
        ),
        GeoEventPoint(
            "ex2",
            29.1,
            41.05,
            datetime(2021, 7, 1, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
            geometry_type="POINT",
        ),
        GeoEventPoint(
            "ex3",
            29.2,
            41.1,
            datetime(2022, 8, 1, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
            geometry_type="POINT",
        ),
        GeoEventPoint(
            "ex_noise",
            43.0,
            38.5,
            datetime(2019, 5, 1, tzinfo=timezone.utc),
            "UNKNOWN",
            "EXACT_POINT",
            geometry_type="POINT",
        ),
        GeoEventPoint(
            "coarse1",
            None,
            None,
            datetime(2020, 6, 2, tzinfo=timezone.utc),
            "UNKNOWN",
            "COARSE_REGION",
            geometry_role="COARSE_REGION_POLYGON",
            geometry_type="MULTIPOLYGON",
        ),
    ]
    res = run_haversine_dbscan(
        pts, eps_km=50.0, min_samples=3, cohort=PrecisionCohort.EXACT_POINT
    )
    assert res.output_class == AnalysisOutputClass.EXPLORATORY_CLUSTERING
    assert res.analysis_status == ClusteringAnalysisStatus.COMPLETED.value
    assert res.eligible_count == 4
    assert res.excluded_count == 1
    assert res.eligible_count + res.excluded_count == len(pts)
    assert sum(res.exclusion_reasons.values()) == res.excluded_count
    assert res.cluster_count == 1
    assert res.noise_count == 1

    res_rev = run_haversine_dbscan(
        list(reversed(pts)),
        eps_km=50.0,
        min_samples=3,
        cohort=PrecisionCohort.EXACT_POINT,
    )
    assert res_rev.clusters == res.clusters


def test_coarse_region_descriptive_analysis_and_missing_event_time() -> None:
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
    assert desc["missing_event_time_count"] == 1
    assert desc["candidate_province_intersections"]["verified_affected_provinces"] == 0
    assert (
        desc["alternative_basin_intersections"][
            "authoritative_official_basins_assigned"
        ]
        == 0
    )


def test_portable_fl3_analyze_script_offline_scope_and_no_zero_sentinel(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("AFET360_FL2_EVENTS_PATH", raising=False)
    with pytest.raises(FileNotFoundError):
        resolve_input_path(tmp_path / "does_not_exist.json")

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
                    },
                    {
                        "source_id": "cems_rapid_mapping",
                        "source_event_id": "EMSR-MISSING-GEOM",
                        "event_type": "UNKNOWN",
                        "start_time": None,
                        "spatial_precision": "APPROXIMATE_POINT",
                        "geometry_role": "ACTIVATION_CENTROID",
                        "geometry_geojson": None,
                    },
                    {
                        "source_id": "dfo_global_flood_records_2026",
                        "source_event_id": "DFO-4764",
                        "event_type": "UNKNOWN",
                        "start_time": "2019-06-18T00:00:00+00:00",
                        "spatial_precision": "COARSE_REGION",
                        "geometry_role": "COARSE_REGION_POLYGON",
                        "geometry_geojson": {
                            "type": "Polygon",
                            "coordinates": [
                                [
                                    [39.0, 40.0],
                                    [40.0, 40.0],
                                    [40.0, 41.0],
                                    [39.0, 41.0],
                                    [39.0, 40.0],
                                ]
                            ],
                        },
                    },
                ]
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("AFET360_FL2_EVENTS_PATH", str(sample_file))
    resolved = resolve_input_path(None)
    assert resolved == sample_file
    events = load_events_from_json(resolved)
    out = analyze_events(events, unresolved_duplicate_count=1)
    assert out["assessment_scope"] == "OFFLINE_ACQUIRED_RESEARCH_INVENTORY"
    assert out["inventory_accounting"]["acquired_source_records"] == 3
    assert out["inventory_accounting"]["license_blocked_source_records"] == 1
    assert out["inventory_accounting"]["production_eligible_source_records"] == 2
    assert out["inventory_accounting"]["missing_event_time_count"] == 2
    assert out["point_clustering"]["scope_accounting"]["eligible_count"] == 1
    assert out["point_clustering"]["scope_accounting"]["excluded_count"] == 2
    assert (
        out["point_clustering"]["scope_accounting"]["exclusion_reasons"][
            "MISSING_GEOMETRY"
        ]
        == 1
    )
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
def test_fl3_postgis_analysis_endpoints_canonical_cross_scope_and_truncation() -> None:
    with isolated_database() as (_, owner, runtime):
        runtime_url = runtime.url.render_as_string(hide_password=False)

        # 1. Empty production DB check
        async def _verify_empty() -> None:
            app = create_app(Settings(database_url=runtime_url))  # type: ignore[call-arg,arg-type]
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport, base_url="http://localhost"
                ) as client:
                    r_ad = await client.get("/api/v1/flood/analysis/adequacy")
                    assert r_ad.status_code == 200
                    ad = r_ad.json()["data"]
                    assert ad["supervised_training_permitted"] is False
                    assert ad["canonical_assessment_status"] == "UNASSESSED"
                    assert ad["confirmed_independent_events"] is None

                    r_st = await client.get("/api/v1/flood/analysis/spatiotemporal")
                    assert r_st.status_code == 200
                    st = r_st.json()["data"]
                    assert st["analysis_status"] == "CLUSTERING_NOT_RUN"
                    assert st["total_records_in_requested_scope"] == 0
                    assert st["is_truncated"] is False

                    r_ms = await client.get("/api/v1/flood/analysis/model-status")
                    assert r_ms.status_code == 200
                    assert (
                        r_ms.json()["data"]["model_status"]
                        == ModelReadinessState.MODEL_NOT_TRAINED.value
                    )
                    assert r_ms.json()["data"]["forecast_active"] is False

        asyncio.run(_verify_empty())

        # 2. Seed > 2000 production rows + 2 source records for 1 event + 1 license-blocked counterpart duplicate link
        with owner.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO flood.flood_data_sources (
                        source_id, organization, dataset_name, category,
                        geographic_coverage, temporal_coverage, spatial_precision,
                        temporal_precision, access_method, license, redistribution,
                        reliability, ingestion_status
                    ) VALUES
                    ('cems_rapid_mapping', 'CEMS', 'CEMS', 'OFFICIAL_INTERNATIONAL', 'TR', '2012-', 'POINT', 'UNKNOWN', 'API', 'CEMS', 'ALLOWED', 'HIGH', 'READY_FOR_APPROVED_INGESTION'),
                    ('dfo_global_flood_records_2026', 'DFO', 'DFO', 'SCIENTIFIC_RESEARCH', 'TR', '1985-', 'COARSE', 'DAY', 'Zenodo', 'AMBIGUOUS', 'BLOCKED', 'MEDIUM', 'LICENSE_REVIEW_REQUIRED')
                    ON CONFLICT (source_id) DO NOTHING
                    """
                )
            )
            # Insert 2,005 production events (1 with NULL geom, 1 with valid (0,0) EXACT_POINT, 2003 with NULL start_time COARSE_REGION)
            conn.execute(
                text(
                    """
                    INSERT INTO flood.flood_historical_events (
                        event_uid, source_event_id, event_name, event_type,
                        start_time, time_precision, spatial_precision, geometry_role,
                        normalized_geometry, is_synthetic, is_production
                    )
                    SELECT
                        'tr-test-trunc-' || g,
                        'SRC-' || g,
                        'Test Event ' || g,
                        'UNKNOWN',
                        CASE WHEN g <= 10 THEN TIMESTAMPTZ '2021-08-11 00:00:00+00' ELSE NULL END,
                        CASE WHEN g <= 10 THEN 'DAY' ELSE 'UNKNOWN' END,
                        CASE
                            WHEN g = 1 THEN 'EXACT_POINT'
                            WHEN g = 2 THEN 'EXACT_POINT'
                            ELSE 'COARSE_REGION'
                        END,
                        CASE
                            WHEN g = 1 THEN 'POINT_ESTIMATE'
                            WHEN g = 2 THEN 'POINT_ESTIMATE'
                            ELSE 'COARSE_REGION_POLYGON'
                        END,
                        CASE
                            WHEN g = 1 THEN ST_SetSRID(ST_MakePoint(0.0, 0.0), 4326)
                            WHEN g = 2 THEN NULL
                            ELSE ST_SetSRID(ST_GeomFromText('POLYGON((34 41, 35 41, 35 42, 34 42, 34 41))'), 4326)
                        END,
                        FALSE,
                        TRUE
                    FROM generate_series(1, 2005) AS g
                    """
                )
            )
            # Attach TWO source_records to event #1 so persisted_production_source_records (2) != persisted_historical_event_rows (2005)
            ev1_id = int(
                conn.execute(
                    text(
                        "SELECT id FROM flood.flood_historical_events WHERE event_uid = 'tr-test-trunc-1'"
                    )
                ).scalar_one()
            )
            conn.execute(
                text(
                    """
                    INSERT INTO flood.flood_event_source_records (
                        event_id, source_id, source_event_id, record_checksum
                    ) VALUES
                    (:eid, 'cems_rapid_mapping', 'SRC-1A', 'chk-1a'),
                    (:eid, 'cems_rapid_mapping', 'SRC-1B', 'chk-1b')
                    """
                ),
                {"eid": ev1_id},
            )
            # Insert a non-production (license-blocked) counterpart linked via MANUAL_REVIEW to ev1_id
            blocked_id = int(
                conn.execute(
                    text(
                        """
                        INSERT INTO flood.flood_historical_events (
                            event_uid, source_event_id, event_name, event_type,
                            time_precision, spatial_precision, geometry_role,
                            is_synthetic, is_production
                        ) VALUES (
                            'tr-test-blocked-dfo', 'DFO-BLOCKED', 'Blocked DFO', 'UNKNOWN',
                            'UNKNOWN', 'COARSE_REGION', 'COARSE_REGION_POLYGON',
                            FALSE, FALSE
                        ) RETURNING id
                        """
                    )
                ).scalar_one()
            )
            low_id, high_id = min(ev1_id, blocked_id), max(ev1_id, blocked_id)
            conn.execute(
                text(
                    """
                    INSERT INTO flood.flood_event_duplicates (
                        event_id_a, event_id_b, decision, match_score
                    ) VALUES (:a, :b, 'MANUAL_REVIEW', 0.5)
                    """
                ),
                {"a": low_id, "b": high_id},
            )

        async def _verify_truncation_and_cross_scope() -> None:
            app = create_app(Settings(database_url=runtime_url))  # type: ignore[call-arg,arg-type]
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport, base_url="http://localhost"
                ) as client:
                    r_st = await client.get("/api/v1/flood/analysis/spatiotemporal")
                    assert r_st.status_code == 200
                    st = r_st.json()["data"]
                    # Truncation & scope invariants
                    assert st["total_records_in_requested_scope"] == 2005
                    assert st["analysis_row_limit"] == ANALYSIS_ROW_LIMIT == 2000
                    assert st["returned_records"] == 2000
                    assert st["analyzed_records"] == 2000
                    assert st["unanalyzed_records"] == 5
                    assert st["is_truncated"] is True
                    assert (
                        st["total_records_in_requested_scope"]
                        == st["analyzed_records"] + st["unanalyzed_records"]
                    )
                    # Eligibility & exclusion invariants (only g=1 valid (0,0) is eligible!)
                    assert st["eligible_count"] == 1
                    assert st["excluded_count"] == 1999
                    assert (
                        st["analyzed_records"]
                        == st["eligible_count"] + st["excluded_count"]
                    )
                    assert st["excluded_count"] == sum(st["exclusion_reasons"].values())
                    assert st["exclusion_reasons"]["MISSING_GEOMETRY"] == 1
                    # Temporal scope invariant (10 events have start_time, 1990 missing)
                    ts = st["temporal_scope"]
                    assert (
                        ts["temporal_analyzed_records"] + ts["missing_event_time_count"]
                        == st["analyzed_records"]
                    )
                    assert ts["temporal_analyzed_records"] == 10
                    assert ts["missing_event_time_count"] == 1990
                    # Source record count != event row count
                    assert st["persisted_historical_event_rows"] == 2005
                    assert st["persisted_production_source_records"] == 2
                    # Cross-scope license-blocked duplicate link visible as aggregate count!
                    cs = st["canonical_event_status"]
                    assert cs["unresolved_duplicate_count"] == 1
                    assert cs["cross_scope_license_blocked_duplicate_links"] == 1
                    assert (
                        cs["canonical_assessment_status"] == "UNRESOLVED_MANUAL_REVIEW"
                    )
                    assert cs["confirmed_independent_physical_event_count"] is None

                    # Adequacy endpoint also sees cross-scope blocked link & remains fail-closed
                    r_ad = await client.get("/api/v1/flood/analysis/adequacy")
                    assert r_ad.status_code == 200
                    ad = r_ad.json()["data"]
                    assert ad["cross_scope_license_blocked_duplicate_links"] == 1
                    assert (
                        ad["canonical_assessment_status"] == "UNRESOLVED_MANUAL_REVIEW"
                    )
                    assert ad["confirmed_independent_events"] is None
                    assert ad["supervised_training_permitted"] is False

        asyncio.run(_verify_truncation_and_cross_scope())
