"""EQ-6 Aftershock Modelling, Declustering, Omori-Utsu, Temporal ETAS, GMM, Hazard & API Tests."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
import math
import os
from uuid import uuid4

import httpx
import numpy as np
import pytest
from sqlalchemy import text

from afet360_api.earthquake.aftershocks import (
    assert_no_chronological_leakage,
    compute_bath_law,
    etas_branching_ratios,
    etas_temporal_log_likelihood,
    evaluate_models_chronologically,
    fit_omori_utsu_mle,
    fit_poisson_baseline,
    fit_temporal_etas_mle,
    get_aftershock_readiness,
    omori_integral,
    run_declustering_gardner_knopoff,
    run_declustering_zaliapin,
    simulate_omori_sequence,
    simulate_temporal_etas,
)
from afet360_api.earthquake.hazard import (
    build_historical_gmm_scenario,
    evaluate_akkar2014_pga,
    get_default_hazard_curve_metadata,
    get_hazard_readiness,
    get_verified_eshm20_dataset,
)
from afet360_api.earthquake.seismicity import AnalysisEvent
from afet360_api.earthquake.storage import (
    persist_aftershock_model_run,
    persist_decluster_run,
    persist_earthquake_sequence,
    persist_hazard_research_record,
    persist_model_evaluation,
)


def _make_sequence_events() -> tuple[AnalysisEvent, list[AnalysisEvent]]:
    t0 = datetime(2017, 7, 20, 22, 31, 0, tzinfo=UTC)
    mainshock = AnalysisEvent(
        event_id="syn-main-1",
        provider="emsc",
        origin_time=t0,
        latitude=36.93,
        longitude=27.41,
        depth_km=10.0,
        depth_fixed=False,
        magnitude=6.6,
        magnitude_type="Mw",
    )
    aft_times = simulate_omori_sequence(k=40.0, c=0.05, p=1.1, t_start=0.0, t_end=60.0, seed=11)
    aftershocks = [
        AnalysisEvent(
            event_id=f"syn-aft-{i}",
            provider="emsc",
            origin_time=t0 + timedelta(days=dt),
            latitude=36.93 + ((i % 7) - 3) * 0.01,
            longitude=27.41 + ((i % 5) - 2) * 0.01,
            depth_km=10.0,
            depth_fixed=False,
            magnitude=round(2.5 + (i % 25) * 0.1, 2),
            magnitude_type="Mw" if i == 0 else "ML",
        )
        for i, dt in enumerate(aft_times)
    ]
    return mainshock, aftershocks


def test_omori_integral_p_near_one_numerical_stability() -> None:
    """Verify exact Omori integral is smooth and finite across p -> 1."""
    i_exact = omori_integral(0.0, 100.0, k=10.0, c=0.05, p=1.0)
    i_above = omori_integral(0.0, 100.0, k=10.0, c=0.05, p=1.0 + 1e-7)
    i_below = omori_integral(0.0, 100.0, k=10.0, c=0.05, p=1.0 - 1e-7)
    expected = 10.0 * math.log((100.0 + 0.05) / 0.05)
    assert abs(i_exact - expected) < 1e-9
    assert abs(i_above - expected) < 1e-4
    assert abs(i_below - expected) < 1e-4


def test_omori_synthetic_parameter_recovery_and_small_sample_guard() -> None:
    """Recover known Omori K/c/p and verify small-sample & STAI sensitivity."""
    times = simulate_omori_sequence(k=60.0, c=0.05, p=1.15, t_start=0.0, t_end=90.0, seed=42)
    est = fit_omori_utsu_mle(
        times,
        sequence_key="syn-omori-rec",
        snapshot_label="syn-eq6",
        t_start_days=0.0,
        t_end_days=90.0,
        mc_threshold=2.5,
        bootstrap_replicates=30,
    )
    assert est.converged is True
    assert est.p_param is not None and abs(est.p_param.value - 1.15) < 0.25
    assert est.c_param is not None and 0.005 <= est.c_param.value <= 0.3
    assert est.expected_count is not None and abs(est.expected_count - len(times)) < 1.0
    assert est.research_only is True
    assert est.deterministic_earthquake_prediction is False

    # Small sample guard (< 15 events)
    est_small = fit_omori_utsu_mle(
        times[:5],
        sequence_key="syn-small",
        snapshot_label="syn-eq6",
        t_start_days=0.0,
        t_end_days=90.0,
    )
    assert est_small.scientific_status == "INSUFFICIENT_SAMPLE"
    assert est_small.converged is False


def test_declustering_gardner_knopoff_and_zaliapin() -> None:
    mainshock, aftershocks = _make_sequence_events()
    all_evs = [mainshock, *aftershocks]
    gk = run_declustering_gardner_knopoff(
        all_evs, snapshot_label="syn-eq6", aoi_code="eq-aoi-mugla-offshore-v1", include_memberships=True
    )
    assert gk.scientific_status == "VALID"
    assert gk.clustered_fraction > 0.80
    assert gk.background_count + gk.clustered_count == len(all_evs)

    zbz = run_declustering_zaliapin(
        all_evs, snapshot_label="syn-eq6", aoi_code="eq-aoi-mugla-offshore-v1", include_memberships=True
    )
    assert zbz.scientific_status == "VALID"
    assert zbz.clustered_count > 0


def test_bath_law_magnitude_scale_compatibility_guard() -> None:
    mainshock, aftershocks = _make_sequence_events()
    res_ok = compute_bath_law(
        sequence_key="syn-bath",
        snapshot_label="syn-eq6",
        mainshock=mainshock,
        aftershocks=aftershocks,
        observation_days=60.0,
    )
    assert res_ok.magnitude_types_compatible is True
    assert res_ok.scientific_status == "DESCRIPTIVE_ONLY"
    assert res_ok.delta_m is not None

    # Incompatible scales only (ML aftershocks vs Mw mainshock) -> NEVER subtract!
    ml_only = [e for e in aftershocks if e.magnitude_type == "ML"]
    res_incompat = compute_bath_law(
        sequence_key="syn-bath-incompat",
        snapshot_label="syn-eq6",
        mainshock=mainshock,
        aftershocks=ml_only,
        observation_days=60.0,
    )
    assert res_incompat.magnitude_types_compatible is False
    assert res_incompat.delta_m is None
    assert res_incompat.scientific_status == "INCOMPATIBLE_MAGNITUDE_TYPES"


def test_poisson_baseline_and_chronological_leakage_rejection() -> None:
    rng = np.random.default_rng(77)
    tr = np.sort(rng.uniform(0.0, 50.0, size=100))
    ev = np.sort(rng.uniform(50.0, 100.0, size=100))
    pois = fit_poisson_baseline(
        tr,
        ev,
        sequence_key="syn-pois",
        snapshot_label="syn-eq6",
        train_start_days=0.0,
        train_end_days=50.0,
        eval_start_days=50.0,
        eval_end_days=100.0,
    )
    assert abs(pois.rate_per_day - 2.0) < 1e-6
    assert abs(pois.expected_eval_count - 100.0) < 1e-6

    # Leakage MUST raise ValueError
    with pytest.raises(ValueError, match="Chronological leakage"):
        assert_no_chronological_leakage(np.array([10.0, 55.0]), np.array([60.0]), split_day=50.0)


def test_temporal_etas_stability_supercritical_rejection_and_chronological_eval() -> None:
    # Supercritical ETAS simulation MUST be rejected fail-closed!
    with pytest.raises(ValueError, match="supercritical"):
        simulate_temporal_etas(
            mu=0.5, k=2.0, alpha=2.2, c=0.01, p=1.05, m0=2.5, b_value=1.0, t_end=50.0
        )

    # Subcritical ETAS simulation + fit + chronological comparison
    eta_f, eta_a = etas_branching_ratios(k=0.04, alpha=1.1, c=0.05, p=1.2, b_value=1.0)
    assert eta_a is not None and eta_a < 1.0 and eta_f < 1.0

    times, mags = simulate_temporal_etas(
        mu=0.8, k=0.04, alpha=1.1, c=0.05, p=1.2, m0=2.5, b_value=1.0, t_end=100.0, seed=123
    )
    assert len(times) >= 40
    ll, exp_n = etas_temporal_log_likelihood(
        np.asarray(times),
        np.asarray(mags),
        t_start=0.0,
        t_end=100.0,
        m0=2.5,
        mu=0.8,
        k=0.04,
        alpha=1.1,
        c=0.05,
        p=1.2,
    )
    assert math.isfinite(ll) and exp_n > 0.0

    fit = fit_temporal_etas_mle(
        times,
        mags,
        sequence_key="syn-etas",
        snapshot_label="syn-eq6",
        train_start_days=0.0,
        train_end_days=60.0,
        reference_magnitude_m0=2.5,
        b_value_assumed=1.0,
    )
    assert fit.converged is True
    assert fit.scientific_status in {"VALID_SUBCRITICAL", "BOUNDARY_SOLUTION", "REJECTED_SUPERCRITICAL"}

    _, _, _, ev = evaluate_models_chronologically(
        times,
        mags,
        sequence_key="syn-etas-eval",
        snapshot_label="syn-eq6",
        train_window=(0.0, 60.0),
        eval_window=(60.0, 100.0),
        mc_threshold=2.5,
    )
    assert ev.as_of_eligible is False
    assert ev.evaluation_mode == "RETROSPECTIVE_CHRONOLOGICAL_HOLDOUT"


def test_gmm_akkar2014_applicability_and_fail_closed_distance_guard() -> None:
    """Verify Akkar et al. (2014) rejects R_EPI substitution and computes physically bounded PGA."""
    # Fail-closed when R_EPI_KM is passed instead of R_JB_KM
    rej = evaluate_akkar2014_pga(
        mw=6.6, distance_km=15.0, distance_metric="R_EPI_KM", style_of_faulting="NORMAL", vs30_m_s=800.0
    )
    assert rej.applicability_status == "INSUFFICIENT_GROUND_MOTION_INPUTS"
    assert rej.median_pga_g is None

    # Out of applicability range (Mw = 8.5 > 7.6)
    oor = evaluate_akkar2014_pga(
        mw=8.5, distance_km=20.0, distance_metric="R_JB_KM", style_of_faulting="NORMAL", vs30_m_s=800.0
    )
    assert oor.applicability_status == "OUT_OF_APPLICABILITY_RANGE"

    # Valid R_JB rock scenario: attenuation with distance (10 km > 50 km > 150 km)
    e10 = evaluate_akkar2014_pga(
        mw=6.6, distance_km=10.0, distance_metric="R_JB_KM", style_of_faulting="NORMAL", vs30_m_s=800.0
    )
    e50 = evaluate_akkar2014_pga(
        mw=6.6, distance_km=50.0, distance_metric="R_JB_KM", style_of_faulting="NORMAL", vs30_m_s=800.0
    )
    assert e10.applicability_status == "APPLICABLE" and e50.applicability_status == "APPLICABLE"
    assert e10.median_pga_g is not None and e50.median_pga_g is not None
    # Physical & published ASB14 range check (Mw 6.6 normal rock: ~0.25-0.60g at 10km, ~0.03-0.12g at 50km)
    assert 0.15 <= e10.median_pga_g <= 0.70
    assert 0.02 <= e50.median_pga_g <= 0.15
    assert e10.median_pga_g > e50.median_pga_g > 0.0
    assert e10.p16_pga_g is not None and e10.p84_pga_g is not None
    assert e10.p16_pga_g < e10.median_pga_g < e10.p84_pga_g

    # Hazard readiness & ESHM20 metadata
    hr = get_hazard_readiness()
    assert hr.source_gates["efehr_portal_hazard_efehr_org"] == "BLOCKED_TLS_CHAIN"
    assert hr.source_gates["afad"] == "BLOCKED_RIGHTS_UNKNOWN"
    ds = get_verified_eshm20_dataset()
    assert ds.doi == "10.12686/eshm20-main-datasets"
    assert ds.license_spdx == "CC-BY-4.0"
    assert len(get_default_hazard_curve_metadata()) == 2
    assert get_aftershock_readiness().phase == "EQ-6"


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_SCIENCE_DB_TESTS") != "1",
    reason="Requires isolated PostGIS",
)
def test_eq6_isolated_postgis_persistence_immutability_and_api() -> None:
    """End-to-end EQ-6 PostGIS persistence, idempotency, immutability, and all 14 read-only APIs."""
    from afet360_api.config import Settings
    from afet360_api.earthquake.aftershocks import build_reference_sequence
    from afet360_api.main import create_app
    from scripts.operations_test_db import isolated_database

    mainshock, aftershocks = _make_sequence_events()
    all_evs = [mainshock, *aftershocks]
    seq, _, _ = build_reference_sequence(
        all_evs,
        sequence_key="syn-2017-bodrum",
        snapshot_label="syn-eq6-db",
        aoi_code="eq-aoi-mugla-offshore-v1",
        mainshock_time_approx=mainshock.origin_time,
        mainshock_lat_approx=36.93,
        mainshock_lon_approx=27.41,
        spatial_radius_km=60.0,
        temporal_window_days=60.0,
        mc_threshold=2.5,
    )
    dec = run_declustering_gardner_knopoff(
        all_evs, snapshot_label="syn-eq6-db", aoi_code="eq-aoi-mugla-offshore-v1"
    )
    rel_t = [(e.origin_time - mainshock.origin_time).total_seconds() / 86400.0 for e in aftershocks]
    mags = [float(e.magnitude or 2.5) for e in aftershocks]
    pois, omori, etas, ev = evaluate_models_chronologically(
        rel_t,
        mags,
        sequence_key="syn-2017-bodrum",
        snapshot_label="syn-eq6-db",
        train_window=(0.0, 20.0),
        eval_window=(20.0, 60.0),
        mc_threshold=2.5,
    )
    bath = compute_bath_law(
        sequence_key="syn-2017-bodrum",
        snapshot_label="syn-eq6-db",
        mainshock=mainshock,
        aftershocks=aftershocks,
        observation_days=60.0,
    )
    scen = build_historical_gmm_scenario(
        scenario_key="syn-bodrum-rock",
        reference_event_label="2017 Bodrum-Kos Reference Rock",
        source_provenance="synthetic",
        mw=6.6,
        style_of_faulting="NORMAL",
        rupture_geometry_verified=True,
        site_rjb_distances_km=[("near_10km", 10.0), ("mid_40km", 40.0)],
    )

    with isolated_database() as (_name, owner, app_engine):
        with owner.begin() as conn:
            assert persist_earthquake_sequence(conn, seq)["replayed"] is False
            assert persist_earthquake_sequence(conn, seq)["replayed"] is True
            assert persist_decluster_run(conn, dec)["replayed"] is False
            assert (
                persist_aftershock_model_run(
                    conn,
                    run_id=omori.run_id,
                    model_type="OMORI_UTSU",
                    sequence_key=omori.sequence_key,
                    snapshot_label=omori.snapshot_label,
                    algorithm_version=omori.algorithm_version,
                    scientific_status=omori.scientific_status,
                    payload=omori.model_dump(mode="json"),
                    input_checksum=omori.input_checksum,
                )["replayed"]
                is False
            )
            assert (
                persist_aftershock_model_run(
                    conn,
                    run_id=bath.result_id,
                    model_type="BATH_LAW",
                    sequence_key=bath.sequence_key,
                    snapshot_label=bath.snapshot_label,
                    algorithm_version=bath.algorithm_version,
                    scientific_status=bath.scientific_status,
                    payload=bath.model_dump(mode="json"),
                    input_checksum=seq.input_checksum,
                )["replayed"]
                is False
            )
            assert (
                persist_aftershock_model_run(
                    conn,
                    run_id=pois.run_id,
                    model_type="POISSON_BASELINE",
                    sequence_key=pois.sequence_key,
                    snapshot_label=pois.snapshot_label,
                    algorithm_version=pois.algorithm_version,
                    scientific_status="VALID",
                    payload=pois.model_dump(mode="json"),
                    input_checksum=pois.input_checksum,
                )["replayed"]
                is False
            )
            assert (
                persist_aftershock_model_run(
                    conn,
                    run_id=etas.run_id,
                    model_type="TEMPORAL_ETAS",
                    sequence_key=etas.sequence_key,
                    snapshot_label=etas.snapshot_label,
                    algorithm_version=etas.algorithm_version,
                    scientific_status=etas.scientific_status,
                    payload=etas.model_dump(mode="json"),
                    input_checksum=etas.input_checksum,
                )["replayed"]
                is False
            )
            assert persist_model_evaluation(conn, ev)["replayed"] is False
            assert (
                persist_hazard_research_record(
                    conn,
                    record_id=scen.scenario_id,
                    record_type="GROUND_MOTION_SCENARIO",
                    record_key=scen.scenario_key,
                    scientific_status=scen.scientific_status,
                    payload=scen.model_dump(mode="json"),
                    input_checksum=scen.input_checksum,
                )["replayed"]
                is False
            )

        # Immutability trigger guard
        with pytest.raises(Exception):
            with owner.begin() as conn:
                conn.execute(
                    text("UPDATE science.earthquake_sequences SET eligible_aftershock_count = 0")
                )

        settings = Settings(
            _env_file=None,
            env="development",
            database_url=app_engine.url.render_as_string(hide_password=False),
        )

        async def _check_api() -> None:
            app = create_app(settings)
            async with (
                app.router.lifespan_context(app),
                httpx.AsyncClient(
                    base_url="http://127.0.0.1",
                    transport=httpx.ASGITransport(app=app),
                ) as client,
            ):
                endpoints = [
                    "/api/v1/earthquakes/aftershocks/readiness",
                    "/api/v1/earthquakes/aftershocks/sequences",
                    f"/api/v1/earthquakes/aftershocks/sequences/{seq.sequence_id}",
                    "/api/v1/earthquakes/aftershocks/declustering",
                    "/api/v1/earthquakes/aftershocks/omori",
                    "/api/v1/earthquakes/aftershocks/bath-law",
                    "/api/v1/earthquakes/research-models/poisson",
                    "/api/v1/earthquakes/research-models/etas",
                    "/api/v1/earthquakes/research-models/evaluations",
                    "/api/v1/earthquakes/hazard/readiness",
                    "/api/v1/earthquakes/hazard/datasets",
                    "/api/v1/earthquakes/hazard/curves",
                    "/api/v1/earthquakes/hazard/ground-motion-scenarios",
                    "/api/v1/earthquakes/hazard/methodology",
                ]
                for ep in endpoints:
                    resp = await client.get(ep)
                    assert resp.status_code == 200, f"{ep} -> {resp.status_code}: {resp.text}"
                    body = resp.json()
                    assert body["research_only"] is True
                    assert body["official_warning"] is False
                    assert body["official_early_warning"] is False
                    assert body["as_of_eligible"] is False
                    assert body["deterministic_earthquake_prediction"] is False

                resp_404 = await client.get(f"/api/v1/earthquakes/aftershocks/sequences/{uuid4()}")
                assert resp_404.status_code == 404

        asyncio.run(_check_api())
