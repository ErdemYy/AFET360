"""LS-4 Dynamic Triggering Factors, Episode Temporal Evidence, Spatiotemporal Analysis & Isolated PostGIS Tests."""

from __future__ import annotations

import asyncio
import json
import os
import uuid
from datetime import timedelta
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import create_async_engine

from afet360_api.config import Settings
from afet360_api.landslide.contracts import DatePrecision
from afet360_api.landslide.spatiotemporal_analysis import (
    EarthquakeTriggerCandidateContract,
    compute_episode_distribution_summary,
    evaluate_ls5_model_readiness,
)
from afet360_api.landslide.trigger_episodes import (
    EPISODE_BY_ID,
    EPISODE_TEMPORAL_REGISTRY,
    EpisodeTemporalEvidence,
    compute_antecedent_features,
)
from afet360_api.main import create_app
from scripts.operations_test_db import isolated_database

REPO_ROOT = Path(__file__).resolve().parents[2]
_TRIGGER_CANDIDATES = (
    REPO_ROOT / ".local" / "landslide" / "triggers",
    REPO_ROOT.parent / "AFET360" / ".local" / "landslide" / "triggers",
)
LOCAL_TRIGGER_DIR = next(
    (p for p in _TRIGGER_CANDIDATES if p.exists()),
    _TRIGGER_CANDIDATES[0],
)
LS4_MANIFEST_PATH = LOCAL_TRIGGER_DIR / "manifests" / "ls4_meteorological_manifest.json"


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
# 1. Episode temporal evidence & YEAR/UNKNOWN blocking
# ---------------------------------------------------------------------------


def test_episode_registry_has_8_episodes_and_blocks_year_only() -> None:
    assert len(EPISODE_TEMPORAL_REGISTRY) == 8
    assert sum(ep.footprint_count for ep in EPISODE_TEMPORAL_REGISTRY) == 10206

    eligible = [
        ep for ep in EPISODE_TEMPORAL_REGISTRY if ep.antecedent_feature_eligible
    ]
    blocked = [
        ep for ep in EPISODE_TEMPORAL_REGISTRY if not ep.antecedent_feature_eligible
    ]
    assert len(eligible) == 5
    assert {ep.episode_id for ep in blocked} == {
        "hopa_2012",
        "kaptanpasa_2015",
        "of_2020",
    }
    for ep in blocked:
        assert ep.date_precision == DatePrecision.YEAR
        assert ep.reference_cutoff_utc is None

    # Model validator must reject marking a YEAR-only episode as antecedent-eligible
    with pytest.raises(ValueError, match="cannot be eligible"):
        EpisodeTemporalEvidence(
            episode_id="bad_year",
            folder_name="Bad",
            province_id="TR-53",
            province_name_tr="Rize",
            footprint_count=10,
            footprint_share_pct=0.1,
            centroid_lon=40.5,
            centroid_lat=41.0,
            date_precision=DatePrecision.YEAR,
            antecedent_feature_eligible=True,
            evidence_classification="FILENAME_YEAR_ONLY_UNCORROBORATED_DAY",
            temporal_uncertainty_note="invalid",
        )


def test_antecedent_cutoff_prevents_event_period_leakage_and_never_zero_fills() -> None:
    ep = EPISODE_BY_ID["hopa_2015"]
    assert ep.reference_cutoff_utc is not None
    cutoff = ep.reference_cutoff_utc

    # Build synthetic hourly payload spanning [cutoff - 31d, cutoff + 48h]
    # Put 1.0 mm/h strictly before cutoff, 100.0 mm/h AT and AFTER cutoff (event period!),
    # and set 12 hours in the 24h window to None to verify NO zero-filling!
    times: list[str] = []
    precip: list[float | None] = []
    start = cutoff - timedelta(days=31)
    total_hours = 33 * 24
    for h in range(total_hours):
        ts = start + timedelta(hours=h)
        times.append(ts.strftime("%Y-%m-%dT%H:%M"))
        if ts >= cutoff:
            precip.append(
                100.0
            )  # event-period storm — MUST NOT leak into 24h/72h/7d/30d!
        elif cutoff - timedelta(hours=12) <= ts < cutoff:
            precip.append(None)  # missing hours — MUST NOT become 0.0!
        else:
            precip.append(1.0)

    payload = {
        "latitude": 41.5,
        "longitude": 41.5,
        "hourly": {"time": times, "precipitation": precip},
    }
    bundle = compute_antecedent_features(ep, payload)

    assert bundle.as_of_eligible is False
    assert bundle.is_station_observation is False
    assert bundle.independent_meteorological_sample_count == 1
    assert bundle.footprint_count_sharing_grid_cell == 1367

    # 24h window: 12 valid hours @ 1.0 mm = 12.0 mm, 12 missing hours -> 0.5 completeness -> PARTIAL!
    w24 = bundle.windows["24h"]
    assert w24.expected_hours == 24
    assert w24.valid_hours == 12
    assert w24.missing_hours == 12
    assert w24.completeness_fraction == 0.5
    assert w24.status == "PARTIAL_BELOW_THRESHOLD"
    assert w24.precip_sum_mm == 12.0  # ZERO leakage from 100.0 mm/h at cutoff!

    # Event period cleanly captures the 100.0 mm/h storm separately
    assert bundle.event_period_window.max_hourly_precip_mm == 100.0
    assert (
        bundle.event_period_window.precip_sum_mm is not None
        and bundle.event_period_window.precip_sum_mm >= 4800.0
    )

    # YEAR-only episode MUST raise ValueError
    with pytest.raises(ValueError, match="BLOCKED"):
        compute_antecedent_features(EPISODE_BY_ID["of_2020"], payload)


# ---------------------------------------------------------------------------
# 2. Spatiotemporal pseudo-replication guard, earthquake prep & readiness gates
# ---------------------------------------------------------------------------


def test_episode_distribution_enforces_pseudo_replication_guard() -> None:
    dist = compute_episode_distribution_summary()
    assert dist["total_footprints"] == 10206
    assert dist["effective_independent_episode_count"] == 8
    assert dist["dogankent_2020_footprint_count"] == 5957
    assert dist["dogankent_2020_share_pct"] == 58.37
    assert dist["inferential_statistics_status"] == "EXPLORATORY_NOT_VALIDATED"


def test_earthquake_trigger_contract_and_model_readiness_fail_closed() -> None:
    eq = EarthquakeTriggerCandidateContract(
        earthquake_event_id="us6000jllz",
        source_provider="USGS",
        magnitude=7.8,
        magnitude_type="mww",
        event_timestamp_utc="2023-02-06T01:17:35Z",
        epicentral_distance_km=25.0,
        hypocentral_distance_km=27.0,
        spatial_relationship="WITHIN_CANDIDATE_RADIUS",
        temporal_relationship="POST_EARTHQUAKE_WINDOW",
    )
    assert eq.causal_claim_allowed is False
    assert eq.ground_motion_available is False
    assert eq.kahramanmaras_inventory_status == "LICENSE_REVIEW_REQUIRED"

    readiness = evaluate_ls5_model_readiness()
    assert readiness.overall_readiness == "NOT_MODEL_READY"
    assert readiness.model_status == "MODEL_NOT_TRAINED"
    assert readiness.forecast_active is False
    assert readiness.official_warning is False
    assert readiness.negative_label_count == 0
    assert len(readiness.dimensions) == 13
    assert readiness.blocked_dimension_count >= 5


# ---------------------------------------------------------------------------
# 3. All 11 LS-4 Read-only API endpoints
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/landslide/episodes",
        "/api/v1/landslide/episodes/hopa_2015",
        "/api/v1/landslide/episodes/hopa_2015/temporal-evidence",
        "/api/v1/landslide/analysis/spatiotemporal",
        "/api/v1/landslide/analysis/episode-distribution",
        "/api/v1/landslide/analysis/terrain-associations",
        "/api/v1/landslide/analysis/trigger-associations",
        "/api/v1/landslide/analysis/readiness",
        "/api/v1/landslide/analysis/limitations",
    ],
)
def test_ls4_metadata_endpoints_preserve_safety_boundaries(path: str) -> None:
    client = _make_client_no_db()
    resp = client.get(path)
    assert resp.status_code == 200
    body = resp.json()
    assert body["phase"] == "LS-4"
    assert body["forecast_active"] is False
    assert body["official_warning"] is False


def test_ls4_db_endpoints_return_503_when_db_unavailable_and_404_for_unknown_ep() -> (
    None
):
    client = _make_client_no_db()
    assert client.get("/api/v1/landslide/episodes/hopa_2015/weather").status_code == 503
    assert (
        client.get(
            "/api/v1/landslide/episodes/hopa_2015/antecedent-factors"
        ).status_code
        == 503
    )
    assert client.get("/api/v1/landslide/episodes/nonexistent").status_code == 404


# ---------------------------------------------------------------------------
# 4. Real local Open-Meteo ERA5 manifest verification (skipped in CI)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not LS4_MANIFEST_PATH.exists(),
    reason="Local LS-4 meteorological manifest is excluded from Git/CI",
)
def test_real_ls4_meteorological_manifest_and_completeness() -> None:
    m = json.loads(LS4_MANIFEST_PATH.read_text(encoding="utf-8"))
    assert m["acquired_episode_count"] == 5
    assert m["blocked_episode_count"] == 3
    assert m["within_budget"] is True
    assert m["as_of_eligible"] is False
    assert m["is_station_observation"] is False
    for ep in m["episodes"]:
        w = ep["features"]["windows"]
        for k in ("24h", "72h", "7d", "30d"):
            assert w[k]["completeness_fraction"] == 1.0
            assert w[k]["status"] == "COMPLETE"


# ---------------------------------------------------------------------------
# 5. Isolated PostGIS integration test (runs in CI when AFET360_RUN_OPERATIONS_DB_TESTS=1)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_OPERATIONS_DB_TESTS") != "1",
    reason="Requires isolated PostGIS database with ls_0006_spatiotemporal_triggers applied",
)
def test_ls4_isolated_postgis_constraints_and_readonly_api() -> None:
    async def _run(owner_url: str, runtime_url: str) -> None:
        engine = create_async_engine(owner_url)
        rev_inv_id = str(uuid.uuid4())
        rev_met_id = str(uuid.uuid4())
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
                        ('ls4_test_zenodo', 'Zenodo', 'EBS Inventory', 'TURKEY_REGIONAL', 'REGIONAL_ONLY',
                         'OPEN_VERIFIED', 'METADATA_PROBED_ONLY', TRUE, TRUE,
                         'https://zenodo.org/records/15017591', 'CC BY 4.0', 'Comert et al.'),
                        ('ls4_test_openmeteo', 'Open-Meteo', 'ERA5 Archive', 'INTERNATIONAL', 'NATIONAL',
                         'OPEN_WITH_ATTRIBUTION', 'REUSED_FROM_CORE_PLATFORM', TRUE, TRUE,
                         'https://archive-api.open-meteo.com/v1/archive', 'CC BY 4.0', 'Open-Meteo/ECMWF')
                        ON CONFLICT (dataset_id) DO NOTHING
                        """
                    )
                )
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_source_revisions (
                            revision_id, dataset_id, version_label, content_sha256, retrieved_at,
                            byte_size, manifest_json
                        ) VALUES
                        (CAST(:r1 AS uuid), 'ls4_test_zenodo', 'v1', :h1, now(), 5677777, '{}'::jsonb),
                        (CAST(:r2 AS uuid), 'ls4_test_openmeteo', 'era5-v1', :h2, now(), 49837, '{}'::jsonb)
                        ON CONFLICT (revision_id) DO NOTHING
                        """
                    ),
                    {
                        "r1": rev_inv_id,
                        "r2": rev_met_id,
                        "h1": "a" * 64,
                        "h2": "b" * 64,
                    },
                )

                # SQL CHECK must reject YEAR-only episode marked antecedent_feature_eligible=TRUE
                with pytest.raises(IntegrityError):
                    async with conn.begin_nested():
                        await conn.execute(
                            text(
                                """
                                INSERT INTO landslide.landslide_rainfall_episodes (
                                    episode_id, source_dataset_id, source_revision_id,
                                    footprint_count, footprint_share_pct, centroid_lon, centroid_lat,
                                    date_precision, antecedent_feature_eligible
                                ) VALUES (
                                    'bad_year_ep', 'ls4_test_zenodo', CAST(:r1 AS uuid),
                                    26, 0.25, 41.4, 41.37, 'YEAR', TRUE
                                )
                                """
                            ),
                            {"r1": rev_inv_id},
                        )

                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_rainfall_episodes (
                            episode_id, source_dataset_id, source_revision_id,
                            footprint_count, footprint_share_pct, centroid_lon, centroid_lat,
                            date_precision, source_reported_start_utc, source_reported_end_utc,
                            reference_cutoff_utc, antecedent_feature_eligible
                        ) VALUES (
                            'hopa_2015', 'ls4_test_zenodo', CAST(:r1 AS uuid),
                            1367, 13.39, 41.41246, 41.37673, 'EXACT_DATE',
                            '2015-08-24T00:00:00Z', '2015-08-25T23:00:00Z',
                            '2015-08-24T00:00:00Z', TRUE
                        ) ON CONFLICT (episode_id) DO NOTHING
                        """
                    ),
                    {"r1": rev_inv_id},
                )
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_meteorological_assets (
                            asset_id, episode_id, source_dataset_id, source_revision_id,
                            source_model, native_spatial_resolution_deg, grid_cell_lat, grid_cell_lon,
                            is_station_observation, as_of_eligible, logical_artifact_name,
                            sha256_digest, byte_size
                        ) VALUES (
                            'ls4-asset-hopa2015', 'hopa_2015', 'ls4_test_openmeteo', CAST(:r2 AS uuid),
                            'era5', 0.25, 41.5, 41.5, FALSE, FALSE,
                            'triggers/raw/hopa_2015_openmeteo_era5.json', :h2, 49837
                        ) ON CONFLICT (asset_id) DO NOTHING
                        """
                    ),
                    {"r2": rev_met_id, "h2": "c" * 64},
                )

                # SQL CHECK must reject antecedent window ending AFTER reference_cutoff_utc (leakage!)
                with pytest.raises(IntegrityError):
                    async with conn.begin_nested():
                        await conn.execute(
                            text(
                                """
                                INSERT INTO landslide.landslide_antecedent_features (
                                    feature_id, episode_id, asset_id, reference_cutoff_utc,
                                    window_label, window_start_utc, window_end_utc,
                                    expected_hours, valid_hours, missing_hours, completeness_fraction,
                                    precip_sum_mm, window_status, as_of_eligible
                                ) VALUES (
                                    'ls4-leak-test', 'hopa_2015', 'ls4-asset-hopa2015',
                                    '2015-08-24T00:00:00Z', '24h',
                                    '2015-08-23T12:00:00Z', '2015-08-24T12:00:00Z',
                                    24, 24, 0, 1.0, 50.0, 'COMPLETE', FALSE
                                )
                                """
                            )
                        )

                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_trigger_time_series (
                            series_id, episode_id, asset_id, valid_time_utc, period_class,
                            precipitation_mm, temperature_2m_c
                        ) VALUES (
                            'ls4-ts-1', 'hopa_2015', 'ls4-asset-hopa2015',
                            '2015-08-23T23:00:00Z', 'PRE_EVENT_ANTECEDENT', 1.2, 21.5
                        ) ON CONFLICT (series_id) DO NOTHING
                        """
                    )
                )
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_antecedent_features (
                            feature_id, episode_id, asset_id, reference_cutoff_utc,
                            window_label, window_start_utc, window_end_utc,
                            expected_hours, valid_hours, missing_hours, completeness_fraction,
                            precip_sum_mm, window_status, as_of_eligible
                        ) VALUES (
                            'ls4-af-hopa-24h', 'hopa_2015', 'ls4-asset-hopa2015',
                            '2015-08-24T00:00:00Z', '24h',
                            '2015-08-23T00:00:00Z', '2015-08-24T00:00:00Z',
                            24, 24, 0, 1.0, 4.4, 'COMPLETE', FALSE
                        ) ON CONFLICT (feature_id) DO NOTHING
                        """
                    )
                )

                # SQL CHECK must reject MODEL_READY in readiness assessments
                with pytest.raises(IntegrityError):
                    async with conn.begin_nested():
                        await conn.execute(
                            text(
                                """
                                INSERT INTO landslide.landslide_model_readiness_assessments (
                                    assessment_id, overall_readiness, model_status,
                                    negative_label_count, passed_dimensions, partial_dimensions, blocked_dimensions
                                ) VALUES (
                                    'ls4-bad-ready', 'MODEL_READY', 'MODEL_NOT_TRAINED', 0, 13, 0, 0
                                )
                                """
                            )
                        )

            app = create_app(Settings(env="test", database_url=SecretStr(runtime_url)))
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport, base_url="http://localhost"
                ) as ac:
                    w_resp = await ac.get(
                        "/api/v1/landslide/episodes/hopa_2015/weather"
                    )
                    assert w_resp.status_code == 200
                    assert w_resp.json()["record_count"] == 1

                    af_resp = await ac.get(
                        "/api/v1/landslide/episodes/hopa_2015/antecedent-factors"
                    )
                    assert af_resp.status_code == 200
                    assert af_resp.json()["record_count"] == 1

                    blk_resp = await ac.get(
                        "/api/v1/landslide/episodes/of_2020/antecedent-factors"
                    )
                    assert blk_resp.status_code == 200
                    assert (
                        blk_resp.json()["data"]["status"]
                        == "BLOCKED_INSUFFICIENT_TEMPORAL_PRECISION"
                    )
        finally:
            await engine.dispose()

    with isolated_database() as (urls, _owner, _runtime):
        asyncio.run(_run(urls.owner, urls.runtime))
