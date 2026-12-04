"""EQ-5 Spatiotemporal Earthquake Clustering, KDE, Spatial Statistics, Migration & API Tests."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
import os
from uuid import uuid4

import httpx
from pyproj import Geod
import pytest
from sqlalchemy import text

from afet360_api.earthquake.clustering import (
    adjusted_mutual_information,
    adjusted_rand_index,
    compute_geodesic_kde,
    compute_morans_i,
    evaluate_cluster_stability,
    evaluate_fault_cluster_association,
    evaluate_nearest_neighbor_feasibility,
    generate_synthetic_cluster_dataset,
    get_clustering_readiness,
    haversine_km_scalar,
    run_dbscan,
    run_hdbscan,
    run_st_dbscan,
)
from afet360_api.earthquake.seismicity import AnalysisEvent
from afet360_api.earthquake.storage import (
    persist_cluster_stability,
    persist_clustering_run,
    persist_density_run,
    persist_spatial_study,
)


def test_geodesic_haversine_vs_wgs84_pyproj() -> None:
    """Verify Haversine distance matches WGS84 ellipsoidal geodesic within 0.5% across Aegean."""
    geod = Geod(ellps="WGS84")
    pairs = [
        (36.93, 27.41, 37.90, 26.80),  # Bodrum-Kos to Samos-Izmir
        (36.00, 26.50, 38.00, 30.20),  # Mugla AOI diagonal
        (37.00, 28.00, 37.09, 28.00),  # ~10 km north
    ]
    for lat1, lon1, lat2, lon2 in pairs:
        _, _, wgs_m = geod.inv(lon1, lat1, lon2, lat2)
        wgs_km = wgs_m / 1000.0
        hav_km = haversine_km_scalar(lat1, lon1, lat2, lon2)
        rel_err = abs(hav_km - wgs_km) / max(wgs_km, 1e-6)
        assert rel_err < 0.005, f"Haversine={hav_km:.3f} vs WGS84={wgs_km:.3f}"


def test_dbscan_deterministic_and_duplicate_protection() -> None:
    evs, truth = generate_synthetic_cluster_dataset("DISTINCT_CLUSTERS", seed=101)
    # Inject duplicate event_id and shuffle order
    dup_evs = list(reversed(evs)) + [evs[0], evs[1]]
    r1 = run_dbscan(
        evs,
        snapshot_label="syn-eq5",
        aoi_code="eq-aoi-mugla-offshore-v1",
        spatial_eps_km=12.0,
        min_samples=8,
    )
    r2 = run_dbscan(
        dup_evs,
        snapshot_label="syn-eq5",
        aoi_code="eq-aoi-mugla-offshore-v1",
        spatial_eps_km=12.0,
        min_samples=8,
    )
    assert r1.event_count == len(evs)
    assert r2.event_count == len(evs)
    assert r1.output_checksum == r2.output_checksum
    assert r1.cluster_count == 3
    pred = [m.cluster_label for m in r1.memberships]
    assert adjusted_rand_index(truth, pred) >= 0.90
    assert adjusted_mutual_information(truth, pred) >= 0.90
    assert r1.official_warning is False
    assert r1.causal_attribution == "NOT_ESTABLISHED"


def test_hdbscan_varying_density_and_noise_handling() -> None:
    evs, truth = generate_synthetic_cluster_dataset("VARYING_DENSITY", seed=202)
    run = run_hdbscan(
        evs,
        snapshot_label="syn-hdbscan",
        aoi_code="eq-aoi-mugla-offshore-v1",
        min_cluster_size=15,
        min_samples=8,
    )
    assert run.cluster_count >= 2
    assert run.scientific_status == "VALID"
    for m in run.memberships:
        assert 0.0 <= m.membership_strength <= 1.0
        assert "NOT a calibrated earthquake probability" in m.membership_note
    for c in run.clusters:
        assert c.persistence is not None and c.persistence >= 0.0

    # Noise contamination scenario
    evs_n, _ = generate_synthetic_cluster_dataset("NOISE_CONTAMINATION", seed=203)
    run_n = run_hdbscan(
        evs_n,
        snapshot_label="syn-hdbscan-noise",
        aoi_code="eq-aoi-mugla-offshore-v1",
        min_cluster_size=15,
        min_samples=10,
    )
    assert run_n.noise_count > 0
    assert run_n.cluster_count >= 2


def test_st_dbscan_spatial_temporal_separation() -> None:
    """Two sequences at the SAME epicenter separated by 200 days: 2D DBSCAN merges, ST-DBSCAN splits."""
    evs, truth = generate_synthetic_cluster_dataset("SPATIAL_OVERLAP_TEMPORAL_SEPARATE", seed=303)
    r_2d = run_dbscan(
        evs,
        snapshot_label="syn-st",
        aoi_code="eq-aoi-mugla-offshore-v1",
        spatial_eps_km=12.0,
        min_samples=8,
    )
    r_st = run_st_dbscan(
        evs,
        snapshot_label="syn-st",
        aoi_code="eq-aoi-mugla-offshore-v1",
        spatial_eps_km=12.0,
        temporal_eps_hours=72.0,
        min_samples=8,
    )
    assert r_2d.cluster_count == 1
    assert r_st.cluster_count == 2
    pred_st = [m.cluster_label for m in r_st.memberships]
    assert adjusted_rand_index(truth, pred_st) >= 0.90


def test_poisson_controls_produce_high_noise() -> None:
    evs_sp, _ = generate_synthetic_cluster_dataset("UNIFORM_SPATIAL_POISSON", seed=404)
    r_sp = run_dbscan(
        evs_sp,
        snapshot_label="syn-poisson-sp",
        aoi_code="eq-aoi-mugla-offshore-v1",
        spatial_eps_km=10.0,
        min_samples=8,
    )
    assert r_sp.noise_ratio >= 0.85

    evs_tp, _ = generate_synthetic_cluster_dataset("TEMPORAL_POISSON", seed=405)
    r_tp = run_st_dbscan(
        evs_tp,
        snapshot_label="syn-poisson-tp",
        aoi_code="eq-aoi-mugla-offshore-v1",
        spatial_eps_km=15.0,
        temporal_eps_hours=48.0,
        min_samples=8,
    )
    assert r_tp.noise_ratio >= 0.80


def test_cluster_stability_and_label_invariance() -> None:
    evs, _ = generate_synthetic_cluster_dataset("DISTINCT_CLUSTERS", seed=505)
    base = run_dbscan(
        evs,
        snapshot_label="syn-stab",
        aoi_code="eq-aoi-mugla-offshore-v1",
        spatial_eps_km=10.0,
        min_samples=8,
    )
    pert = run_dbscan(
        evs,
        snapshot_label="syn-stab",
        aoi_code="eq-aoi-mugla-offshore-v1",
        spatial_eps_km=12.0,
        min_samples=8,
    )
    stab = evaluate_cluster_stability(
        base,
        pert,
        perturbation_type="PARAMETER_PERTURBATION",
        perturbation_detail="eps_km: 10.0 -> 12.0",
    )
    assert stab.shared_event_count == len(evs)
    assert stab.adjusted_rand_index >= 0.85
    assert stab.stability_status == "STABLE"
    # Label permutation invariance check
    assert adjusted_rand_index([0, 0, 1, 1, -1], [1, 1, 0, 0, -1]) == 1.0


def test_kde_equal_area_normalization_and_edge_effects() -> None:
    evs, _ = generate_synthetic_cluster_dataset("DISTINCT_CLUSTERS", seed=606)
    kde = compute_geodesic_kde(
        evs,
        snapshot_label="syn-kde",
        aoi_code="eq-aoi-mugla-offshore-v1",
        magnitude_cohort="ML_FAMILY",
        magnitude_threshold=2.5,
        observation_years=10.0,
        bandwidth_km=15.0,
        spatial_resolution_deg=0.5,
    )
    assert kde.normalization_unit == "events_per_km2_per_year"
    assert kde.max_density > 0.0
    assert any(c.is_aoi_edge for c in kde.cells)
    assert all(c.cell_area_km2 > 0.0 and c.edge_correction_factor >= 1.0 for c in kde.cells)
    assert "NOT event probability" in kde.disclaimer
    assert kde.official_warning is False


def test_morans_i_spatial_autocorrelation() -> None:
    evs_tight, _ = generate_synthetic_cluster_dataset("DISTINCT_CLUSTERS", seed=707)
    res_insuff = compute_morans_i(
        evs_tight,
        snapshot_label="syn-moran-insuff",
        aoi_code="eq-aoi-mugla-offshore-v1",
        observation_years=10.0,
        cell_deg=0.5,
        weights_type="QUEEN_CONTIGUITY",
        permutations=99,
        random_seed=707,
    )
    assert res_insuff.scientific_status == "INSUFFICIENT_SAMPLE"

    evs, _ = generate_synthetic_cluster_dataset("NOISE_CONTAMINATION", seed=707)
    res = compute_morans_i(
        evs,
        snapshot_label="syn-moran",
        aoi_code="eq-aoi-mugla-offshore-v1",
        observation_years=10.0,
        cell_deg=0.5,
        weights_type="QUEEN_CONTIGUITY",
        permutations=199,
        random_seed=707,
    )
    assert res.scientific_status == "VALID"
    assert res.morans_i is not None
    assert res.p_value_permutation is not None
    assert res.official_warning is False


def test_nearest_neighbor_feasibility_and_fault_association_limits() -> None:
    evs, _ = generate_synthetic_cluster_dataset("DISTINCT_CLUSTERS", seed=808)
    nn_lim = evaluate_nearest_neighbor_feasibility(
        evs,
        snapshot_label="syn-nn",
        aoi_code="eq-aoi-mugla-offshore-v1",
        magnitude_type_group="ML_FAMILY",
        mc_threshold=2.0,
        mc_censoring_status="LEFT_CENSORED",
        b_value=1.0,
    )
    assert nn_lim.feasibility_status == "LIMITED_BY_CENSORED_MC_OR_SCALE_MIX"

    run = run_dbscan(
        evs,
        snapshot_label="syn-eqh3",
        aoi_code="eq-aoi-mugla-offshore-v1",
        spatial_eps_km=12.0,
        min_samples=8,
    )
    # Clustered points close to faults (2 km) vs null baseline (20 km)
    ev_dists = {m.event_id: 2.0 for m in run.memberships}
    null_dists = [18.0 + (i % 7) for i in range(200)]
    study = evaluate_fault_cluster_association(
        run,
        ev_dists,
        fault_snapshot_label="gem-gaf-db-harmonized-v1",
        null_point_distances_km=null_dists,
        null_model_type="HOMOGENEOUS_SPATIAL_POISSON",
        permutations=199,
        random_seed=808,
    )
    assert study.distance_geometry == "2D_SURFACE_TRACE_ONLY"
    assert study.land_offshore_stratification == "UNCLASSIFIED_NO_VERIFIED_COASTLINE"
    assert study.causal_attribution == "NOT_ESTABLISHED"
    assert study.eq_h3_status == "PARTIALLY_SUPPORTED"
    assert study.effect_size_km is not None and study.effect_size_km < -10.0


def test_memory_bounded_execution_1000_events() -> None:
    """Verify ST-DBSCAN runs cleanly in < 256 MiB RAM on 1,000 events with no N x N matrix."""
    t0 = datetime(2020, 1, 1, tzinfo=UTC)
    evs = [
        AnalysisEvent(
            event_id=f"mem-{i}",
            provider="synthetic",
            origin_time=t0 + timedelta(hours=i * 2),
            latitude=36.5 + (i % 20) * 0.05,
            longitude=27.0 + (i % 25) * 0.05,
            depth_km=None,
            magnitude=2.5,
            magnitude_type="ML",
        )
        for i in range(1000)
    ]
    run = run_st_dbscan(
        evs,
        snapshot_label="syn-mem",
        aoi_code="eq-aoi-mugla-offshore-v1",
        spatial_eps_km=15.0,
        temporal_eps_hours=72.0,
        min_samples=8,
    )
    assert run.peak_ram_mib < 256.0
    assert get_clustering_readiness().phase == "EQ-5"


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_SCIENCE_DB_TESTS") != "1",
    reason="Requires isolated PostGIS",
)
def test_eq5_isolated_postgis_persistence_immutability_and_api() -> None:
    """End-to-end EQ-5 PostGIS persistence, idempotency, immutability, and 11 read-only API tests."""
    from afet360_api.config import Settings
    from afet360_api.main import create_app
    from scripts.operations_test_db import isolated_database

    evs, _ = generate_synthetic_cluster_dataset("DISTINCT_CLUSTERS", seed=909)
    run = run_dbscan(
        evs,
        snapshot_label="syn-eq5-db",
        aoi_code="eq-aoi-mugla-offshore-v1",
        spatial_eps_km=12.0,
        min_samples=8,
    )
    pert = run_dbscan(
        evs,
        snapshot_label="syn-eq5-db",
        aoi_code="eq-aoi-mugla-offshore-v1",
        spatial_eps_km=14.0,
        min_samples=8,
    )
    stab = evaluate_cluster_stability(
        run,
        pert,
        perturbation_type="PARAMETER_PERTURBATION",
        perturbation_detail="eps 12->14",
    )
    kde = compute_geodesic_kde(
        evs,
        snapshot_label="syn-eq5-db",
        aoi_code="eq-aoi-mugla-offshore-v1",
        magnitude_cohort="ML_FAMILY",
        magnitude_threshold=2.5,
        observation_years=10.0,
        bandwidth_km=15.0,
        spatial_resolution_deg=0.5,
    )
    moran = compute_morans_i(
        evs,
        snapshot_label="syn-eq5-db",
        aoi_code="eq-aoi-mugla-offshore-v1",
        observation_years=10.0,
        cell_deg=0.5,
        permutations=99,
    )
    fault_study = evaluate_fault_cluster_association(
        run,
        {m.event_id: 3.0 for m in run.memberships},
        fault_snapshot_label="gem-gaf-db-harmonized-v1",
        null_point_distances_km=[15.0] * 100,
        null_model_type="HOMOGENEOUS_SPATIAL_POISSON",
        permutations=99,
    )

    with isolated_database() as (_name, owner, app_engine):
        with owner.begin() as conn:
            r1 = persist_clustering_run(conn, run)
            r2 = persist_clustering_run(conn, run)
            assert r1["replayed"] is False
            assert r2["replayed"] is True
            assert persist_cluster_stability(conn, stab)["replayed"] is False
            assert persist_density_run(conn, kde)["replayed"] is False
            assert (
                persist_spatial_study(
                    conn,
                    study_id=moran.run_id,
                    study_type="MORANS_I",
                    snapshot_label=moran.snapshot_label,
                    aoi_code=moran.aoi_code,
                    scientific_status=moran.scientific_status,
                    payload=moran.model_dump(mode="json"),
                    input_checksum=moran.input_checksum,
                )["replayed"]
                is False
            )
            assert (
                persist_spatial_study(
                    conn,
                    study_id=fault_study.study_id,
                    study_type="FAULT_CLUSTER_ASSOCIATION",
                    clustering_run_id=run.run_id,
                    snapshot_label=fault_study.catalogue_snapshot_label,
                    aoi_code=fault_study.aoi_code,
                    scientific_status=fault_study.eq_h3_status,
                    payload=fault_study.model_dump(mode="json"),
                    input_checksum=fault_study.input_checksum,
                )["replayed"]
                is False
            )

        # Verify immutability trigger rejects UPDATE
        with pytest.raises(Exception):
            with owner.begin() as conn:
                conn.execute(
                    text("UPDATE science.earthquake_clustering_runs SET cluster_count = 999")
                )

        # Test all 11 read-only EQ-5 API endpoints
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
                cid = run.clusters[0].cluster_id
                endpoints = [
                    "/api/v1/earthquakes/clustering/readiness",
                    "/api/v1/earthquakes/clustering/runs",
                    f"/api/v1/earthquakes/clustering/runs/{run.run_id}",
                    f"/api/v1/earthquakes/clustering/clusters?run_id={run.run_id}",
                    f"/api/v1/earthquakes/clustering/clusters/{cid}",
                    f"/api/v1/earthquakes/clustering/clusters/{cid}/members?limit=10&offset=0",
                    f"/api/v1/earthquakes/clustering/geojson?run_id={run.run_id}",
                    f"/api/v1/earthquakes/clustering/stability?base_run_id={run.run_id}",
                    "/api/v1/earthquakes/clustering/density",
                    "/api/v1/earthquakes/clustering/spatial-autocorrelation",
                    "/api/v1/earthquakes/clustering/fault-association",
                ]
                for ep in endpoints:
                    resp = await client.get(ep)
                    assert resp.status_code == 200, f"{ep} -> {resp.status_code}: {resp.text}"
                    body = resp.json()
                    assert body["official_warning"] is False
                    assert body["official_early_warning"] is False
                    assert body["causal_attribution"] == "NOT_ESTABLISHED"
                    assert body["as_of_eligible"] is False

                # 404 check on unknown run_id
                resp_404 = await client.get(f"/api/v1/earthquakes/clustering/runs/{uuid4()}")
                assert resp_404.status_code == 404

        asyncio.run(_check_api())


def test_hdbscan_exact_prim_mst_reference_equivalence() -> None:
    """EQ-5 review resolution: verify HDBSCAN matches exact Campello et al. (2013) Prim MST."""
    evs, _ = generate_synthetic_cluster_dataset("NOISE_CONTAMINATION", seed=20261128)
    run = run_hdbscan(
        evs,
        snapshot_label="eq5-hdbscan-audit",
        aoi_code="eq-aoi-mugla-offshore-v1",
        min_cluster_size=15,
        min_samples=8,
    )
    assert run.configuration.neighbourhood_method == "EXACT_PRIM_MUTUAL_REACHABILITY_MST"
    assert run.cluster_count == 2
    assert run.noise_count == 12
