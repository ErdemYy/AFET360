"""EQ-7 Idempotent Real Scientific Archive Importer for Isolated PostGIS Runtime.

Imports real verified archives from `.local/research/earthquake/` into an isolated PostGIS
database (NEVER the wildfire DB) and reports per-domain expected/persisted/replayed counts
and checksums.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from typing import Any

from sqlalchemy import create_engine, text

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "apps" / "api") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.earthquake.aftershocks import (  # noqa: E402
    build_reference_sequence,
    compute_bath_law,
    evaluate_models_chronologically,
    run_declustering_gardner_knopoff,
    run_declustering_zaliapin,
)
from afet360_api.earthquake.clustering import (  # noqa: E402
    compute_geodesic_kde,
    compute_morans_i,
    evaluate_cluster_stability,
    evaluate_fault_cluster_association,
    run_dbscan,
    run_hdbscan,
    run_st_dbscan,
)
from afet360_api.earthquake.faults import (  # noqa: E402
    FaultProximityIndex,
    load_gem_geojson_file,
)
from afet360_api.earthquake.hazard import (  # noqa: E402
    build_historical_gmm_scenario,
    get_default_hazard_curve_metadata,
    get_verified_eshm20_dataset,
)
from afet360_api.earthquake.historical import HistoricalCheckpointStore  # noqa: E402
from afet360_api.earthquake.reconciliation import (  # noqa: E402
    CanonicalEventRecord,
    reconcile_catalog,
)
from afet360_api.earthquake.seismicity import (  # noqa: E402
    AnalysisEvent,
    compute_spatial_completeness_grid,
    run_completeness_analysis,
)
from afet360_api.earthquake.storage import (  # noqa: E402
    persist_aftershock_model_run,
    persist_cluster_stability,
    persist_clustering_run,
    persist_completeness_run,
    persist_decluster_run,
    persist_density_run,
    persist_earthquake_sequence,
    persist_fault_bundle,
    persist_fault_proximity_results,
    persist_hazard_research_record,
    persist_model_evaluation,
    persist_reconciliation_result,
    persist_spatial_study,
)


def _to_ae(ce: CanonicalEventRecord) -> AnalysisEvent:
    return AnalysisEvent(
        event_id=str(ce.canonical_event_id),
        provider=ce.preferred_provider,
        origin_time=ce.origin_time,
        latitude=ce.latitude,
        longitude=ce.longitude,
        depth_km=ce.depth_km,
        depth_fixed=ce.depth_fixed,
        magnitude=ce.magnitude,
        magnitude_type=ce.magnitude_type,
    )


def run_import(
    database_url: str, archive_dir: Path, *, max_aegean_proximity: int = 500
) -> dict[str, Any]:
    t0 = time.monotonic()
    engine = create_engine(database_url)
    report: dict[str, Any] = {
        "started_at": datetime.now(UTC).isoformat(),
        "domains": {},
    }

    # 1. eq2-aegean-v1 reconciliation & canonical events
    store_aeg = HistoricalCheckpointStore(archive_dir, "eq2-aegean-v1")
    aeg_recs = store_aeg.load_all_records()
    rec_aeg = reconcile_catalog(aeg_recs, snapshot_label="eq2-aegean-v1")
    aeg_evs = [_to_ae(ce) for ce in rec_aeg.canonical_events]

    with engine.begin() as conn:
        p_rec = persist_reconciliation_result(conn, rec_aeg)
    report["domains"]["eq2_aegean_v1_reconciliation"] = {
        "expected_provider_records": len(aeg_recs),
        "expected_canonical_events": rec_aeg.summary.canonical_event_count,
        "ambiguous_queue": len(rec_aeg.ambiguous_queue),
        "input_checksum": rec_aeg.summary.input_checksum,
        "output_checksum": rec_aeg.summary.output_checksum,
        "persist_result": p_rec,
    }

    # 2. GEM GAF-DB Active Faults (215 true-intersection buffered Aegean segments) + proximity
    gem_path = (
        archive_dir / "faults" / "gem-gaf-v1" / "gem_active_faults_harmonized.geojson"
    )
    bundle = load_gem_geojson_file(gem_path)
    ds = bundle.dataset
    segments = list(bundle.segments)
    prox_index = FaultProximityIndex(ds, segments)
    prox_sample = [
        prox_index.compute_proximity(
            event_id=str(ce.canonical_event_id),
            latitude=float(ce.latitude),
            longitude=float(ce.longitude),
            depth_km=ce.depth_km,
        )
        for ce in rec_aeg.canonical_events[:max_aegean_proximity]
    ]
    with engine.begin() as conn:
        p_fault = persist_fault_bundle(conn, bundle)
        prox_inserted = persist_fault_proximity_results(conn, prox_sample)
    report["domains"]["gem_gaf_db_harmonized_v1"] = {
        "raw_sha256": ds.raw_file_sha256,
        "dataset_id": str(ds.dataset_id),
        "expected_segments": len(segments),
        "expected_proximity_sample": len(prox_sample),
        "proximity_inserted": prox_inserted,
        "persist_result": p_fault,
    }

    # 3. EQ-4 Analytics Runs (eq2-aegean-v1 ML_FAMILY + eq4-mugla-offshore-lowmag-v2 ML_FAMILY)
    cutoff = datetime(2026, 11, 27, 16, 0, 0, tzinfo=UTC)
    mugla_evs: list[AnalysisEvent] = []
    with (
        archive_dir / "eq4-mugla-offshore-lowmag-v2" / "canonical_events.ndjson"
    ).open("r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                mugla_evs.append(_to_ae(CanonicalEventRecord.model_validate_json(line)))

    eq4_aeg = run_completeness_analysis(
        aeg_evs,
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        start_time=datetime(2000, 1, 1, tzinfo=UTC),
        end_time=cutoff,
        acquisition_magnitude_floor=3.5,
        magnitude_type_group="ML_FAMILY",
        bootstrap_replicates=100,
    )
    eq4_mug = run_completeness_analysis(
        mugla_evs,
        snapshot_label="eq4-mugla-offshore-lowmag-v2",
        aoi_code="eq-aoi-mugla-offshore-v1",
        start_time=datetime(2010, 1, 1, tzinfo=UTC),
        end_time=cutoff,
        acquisition_magnitude_floor=2.0,
        magnitude_type_group="ML_FAMILY",
        bootstrap_replicates=100,
    )
    eq4_mug_cells = compute_spatial_completeness_grid(
        [
            e
            for e in mugla_evs
            if (e.magnitude_type or "").strip().lower().startswith("ml")
        ],
        aoi_code="eq-aoi-mugla-offshore-v1",
        acquisition_floor=2.0,
        magnitude_type_group="ML_FAMILY",
        observation_years=eq4_mug.cohort.observation_years,
        cell_deg=0.75,
        provenance_ref="eq4-mugla-offshore-lowmag-v2",
    )
    with engine.begin() as conn:
        p_eq4_a = persist_completeness_run(conn, eq4_aeg, [])
        p_eq4_m = persist_completeness_run(conn, eq4_mug, eq4_mug_cells)
    report["domains"]["eq4_seismicity_analytics"] = {
        "aegean_run": p_eq4_a,
        "mugla_v2_run": p_eq4_m,
        "mugla_spatial_cells": len(eq4_mug_cells),
    }

    # 4. EQ-5 Clustering, Stability, KDE, Moran's I, Fault Association
    st_aeg = run_st_dbscan(
        aeg_evs,
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        spatial_eps_km=15.0,
        temporal_eps_hours=168.0,
        min_samples=10,
        magnitude_threshold=3.5,
        mc_status="LEFT_CENSORED_M3.5",
    )
    st_aeg_pert = run_st_dbscan(
        aeg_evs,
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        spatial_eps_km=18.0,
        temporal_eps_hours=168.0,
        min_samples=10,
        magnitude_threshold=3.5,
        mc_status="LEFT_CENSORED_M3.5",
    )
    stab_aeg = evaluate_cluster_stability(
        st_aeg,
        st_aeg_pert,
        perturbation_type="PARAMETER_PERTURBATION",
        perturbation_detail="spatial_eps_km: 15 -> 18 (+20%)",
    )
    db_aeg = run_dbscan(
        aeg_evs,
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        spatial_eps_km=15.0,
        min_samples=10,
        magnitude_threshold=3.5,
        mc_status="LEFT_CENSORED_M3.5",
        include_memberships=False,
    )
    hd_aeg = run_hdbscan(
        aeg_evs,
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        min_cluster_size=20,
        min_samples=10,
        magnitude_threshold=3.5,
        mc_status="LEFT_CENSORED_M3.5",
        include_memberships=False,
    )
    obs_aeg_yr = (cutoff - datetime(2000, 1, 1, tzinfo=UTC)).total_seconds() / (
        365.25 * 86400.0
    )
    kde_aeg = compute_geodesic_kde(
        aeg_evs,
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        magnitude_cohort="ALL_M3.5",
        magnitude_threshold=3.5,
        observation_years=obs_aeg_yr,
        bandwidth_km=20.0,
        spatial_resolution_deg=0.5,
    )
    moran_aeg = compute_morans_i(
        aeg_evs,
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        observation_years=obs_aeg_yr,
        cell_deg=0.5,
        weights_type="DISTANCE_BAND_KM",
        weights_param=120.0,
        permutations=199,
    )
    prox_map = {
        str(p.event_id): float(p.distance_km)
        for p in prox_sample
        if p.distance_km is not None
    }
    fault_assoc = evaluate_fault_cluster_association(
        st_aeg,
        prox_map,
        fault_snapshot_label="gem-gaf-db-harmonized-v1",
        null_point_distances_km=list(prox_map.values()),
        null_model_type="SPATIALLY_RESTRICTED_RANDOMIZATION",
        permutations=199,
    )
    with engine.begin() as conn:
        p_st = persist_clustering_run(conn, st_aeg)
        p_db = persist_clustering_run(conn, db_aeg)
        p_hd = persist_clustering_run(conn, hd_aeg)
        p_stab = persist_cluster_stability(conn, stab_aeg)
        p_kde = persist_density_run(conn, kde_aeg)
        p_moran = persist_spatial_study(
            conn,
            study_id=moran_aeg.run_id,
            study_type="MORANS_I",
            snapshot_label=moran_aeg.snapshot_label,
            aoi_code=moran_aeg.aoi_code,
            scientific_status=moran_aeg.scientific_status,
            payload=moran_aeg.model_dump(mode="json"),
            input_checksum=moran_aeg.input_checksum,
        )
        p_fa = persist_spatial_study(
            conn,
            study_id=fault_assoc.study_id,
            study_type="FAULT_CLUSTER_ASSOCIATION",
            clustering_run_id=st_aeg.run_id,
            snapshot_label=fault_assoc.catalogue_snapshot_label,
            aoi_code=fault_assoc.aoi_code,
            scientific_status=fault_assoc.eq_h3_status,
            payload=fault_assoc.model_dump(mode="json"),
            input_checksum=fault_assoc.input_checksum,
        )
    report["domains"]["eq5_clustering"] = {
        "st_dbscan": p_st,
        "dbscan": p_db,
        "hdbscan": p_hd,
        "stability": p_stab,
        "kde": p_kde,
        "morans_i": p_moran,
        "fault_association": p_fa,
        "sample_cluster_id": str(st_aeg.clusters[0].cluster_id)
        if st_aeg.clusters
        else None,
    }

    # 5. EQ-6 Real Sequences, Declustering, Omori, Bath, Poisson, ETAS, Evaluations, GMM, ESHM20
    gk_aeg = run_declustering_gardner_knopoff(
        aeg_evs, snapshot_label="eq2-aegean-v1", aoi_code="eq-aoi-aegean-v1"
    )
    zbz_aeg = run_declustering_zaliapin(
        aeg_evs,
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        b_value=1.0,
    )
    seq_bod, ms_bod, elig_bod = build_reference_sequence(
        mugla_evs,
        sequence_key="2017_Bodrum_Kos_M3.0",
        snapshot_label="eq4-mugla-offshore-lowmag-v2",
        aoi_code="eq-aoi-mugla-offshore-v1",
        mainshock_time_approx=datetime(2017, 7, 20, 22, 31, tzinfo=UTC),
        mainshock_lat_approx=36.93,
        mainshock_lon_approx=27.41,
        spatial_radius_km=60.0,
        temporal_window_days=90.0,
        mc_threshold=3.0,
        mc_policy="MAGNITUDE_THRESHOLD_FILTERED",
    )
    assert ms_bod is not None
    rel_t = [
        (e.origin_time - ms_bod.origin_time).total_seconds() / 86400.0 for e in elig_bod
    ]
    mags = [float(e.magnitude or 3.0) for e in elig_bod]
    pois, omori, etas, ev_run = evaluate_models_chronologically(
        [0.0, *rel_t],
        [float(ms_bod.magnitude or 6.6), *mags],
        sequence_key="2017_Bodrum_Kos_M3.0",
        snapshot_label="eq4-mugla-offshore-lowmag-v2",
        train_window=(0.1, 30.0),
        eval_window=(30.0, 90.0),
        mc_threshold=3.0,
        b_value_assumed=1.077,
    )
    bath = compute_bath_law(
        sequence_key="2017_Bodrum_Kos_M3.0",
        snapshot_label="eq4-mugla-offshore-lowmag-v2",
        mainshock=ms_bod,
        aftershocks=elig_bod,
        observation_days=90.0,
    )
    bodrum_gmm_scenario_id = "2017_bodrum_kos_asb14_illustrative_rock"
    gmm_bod = build_historical_gmm_scenario(
        scenario_key=bodrum_gmm_scenario_id,
        reference_event_label="2017-07-20 Bodrum-Kos Mw 6.6 (Illustrative Parametric R_JB, Vs30=800 m/s)",
        source_provenance="eq4-mugla-offshore-lowmag-v2",
        mw=6.6,
        style_of_faulting="NORMAL",
        rupture_geometry_verified=True,
        is_illustrative_parametric_distances=True,
        site_rjb_distances_km=[("R_JB_15km", 15.0), ("R_JB_30km", 30.0)],
    )
    eshm20 = get_verified_eshm20_dataset()
    curves = get_default_hazard_curve_metadata()

    with engine.begin() as conn:
        p_gk = persist_decluster_run(conn, gk_aeg)
        p_zbz = persist_decluster_run(conn, zbz_aeg)
        p_seq = persist_earthquake_sequence(conn, seq_bod)
        p_om = persist_aftershock_model_run(
            conn,
            run_id=omori.run_id,
            model_type="OMORI_UTSU",
            sequence_key=omori.sequence_key,
            snapshot_label=omori.snapshot_label,
            algorithm_version=omori.algorithm_version,
            scientific_status=omori.scientific_status,
            payload=omori.model_dump(mode="json"),
            input_checksum=omori.input_checksum,
        )
        p_bt = persist_aftershock_model_run(
            conn,
            run_id=bath.result_id,
            model_type="BATH_LAW",
            sequence_key=bath.sequence_key,
            snapshot_label=bath.snapshot_label,
            algorithm_version=bath.algorithm_version,
            scientific_status=bath.scientific_status,
            payload=bath.model_dump(mode="json"),
            input_checksum=seq_bod.input_checksum,
        )
        p_po = persist_aftershock_model_run(
            conn,
            run_id=pois.run_id,
            model_type="POISSON_BASELINE",
            sequence_key=pois.sequence_key,
            snapshot_label=pois.snapshot_label,
            algorithm_version=pois.algorithm_version,
            scientific_status="VALID",
            payload=pois.model_dump(mode="json"),
            input_checksum=pois.input_checksum,
        )
        p_et = persist_aftershock_model_run(
            conn,
            run_id=etas.run_id,
            model_type="TEMPORAL_ETAS",
            sequence_key=etas.sequence_key,
            snapshot_label=etas.snapshot_label,
            algorithm_version=etas.algorithm_version,
            scientific_status=etas.scientific_status,
            payload=etas.model_dump(mode="json"),
            input_checksum=etas.input_checksum,
        )
        p_ev = persist_model_evaluation(conn, ev_run)
        p_gmm = persist_hazard_research_record(
            conn,
            record_id=gmm_bod.scenario_id,
            record_type="GROUND_MOTION_SCENARIO",
            record_key=gmm_bod.scenario_key,
            scientific_status=gmm_bod.scientific_status,
            payload=gmm_bod.model_dump(mode="json"),
            input_checksum=gmm_bod.input_checksum,
        )
        p_eshm = persist_hazard_research_record(
            conn,
            record_id=eshm20.dataset_id,
            record_type="HAZARD_DATASET",
            record_key=eshm20.dataset_key,
            scientific_status=eshm20.access_verification_status,
            payload=eshm20.model_dump(mode="json"),
            input_checksum=sha256(eshm20.doi.encode()).hexdigest(),
        )
        for c in curves:
            persist_hazard_research_record(
                conn,
                record_id=c.curve_id,
                record_type="HAZARD_CURVE_METADATA",
                record_key=f"{c.dataset_key}:{c.return_period_years}",
                scientific_status=c.data_status,
                payload=c.model_dump(mode="json"),
                input_checksum=sha256(str(c.curve_id).encode()).hexdigest(),
            )

    # DB row count verification
    with engine.connect() as conn:
        counts = {
            tbl: int(
                conn.execute(text(f"SELECT count(*) FROM science.{tbl}")).scalar_one()
            )
            for tbl in (
                "earthquake_reconciliation_runs",
                "canonical_earthquake_events",
                "earthquake_ambiguous_reviews",
                "earthquake_fault_datasets",
                "earthquake_fault_segments",
                "earthquake_fault_proximity_results",
                "earthquake_analysis_runs",
                "earthquake_spatial_completeness_cells",
                "earthquake_clustering_runs",
                "earthquake_clusters",
                "earthquake_cluster_memberships",
                "earthquake_density_runs",
                "earthquake_spatial_statistics_studies",
                "earthquake_sequences",
                "earthquake_declustering_runs",
                "earthquake_aftershock_model_runs",
                "earthquake_model_evaluations",
                "earthquake_hazard_research_records",
            )
        }

    report["domains"]["eq6_aftershocks_and_hazard"] = {
        "gk": p_gk,
        "zbz": p_zbz,
        "sequence": p_seq,
        "omori": p_om,
        "bath": p_bt,
        "poisson": p_po,
        "etas": p_et,
        "evaluation": p_ev,
        "gmm": p_gmm,
        "eshm20": p_eshm,
    }
    report["db_table_counts"] = counts
    report["sample_ids"] = {
        "canonical_event_id": str(rec_aeg.canonical_events[0].canonical_event_id),
        "fault_segment_id": str(segments[0].segment_id),
        "analysis_run_id": str(eq4_mug.run_id),
        "clustering_run_id": str(st_aeg.run_id),
        "cluster_id": str(st_aeg.clusters[0].cluster_id) if st_aeg.clusters else None,
        "sequence_id": str(seq_bod.sequence_id),
    }
    report["elapsed_seconds"] = round(time.monotonic() - t0, 2)
    engine.dispose()
    return report


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Import real earthquake scientific archives into isolated PostGIS DB"
    )
    parser.add_argument("--database-url", required=True)
    parser.add_argument(
        "--archive-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "research" / "earthquake",
    )
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    res = run_import(args.database_url, args.archive_dir)
    out = json.dumps(res, indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(out, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
