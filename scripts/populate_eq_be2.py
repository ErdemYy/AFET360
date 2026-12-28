"""Idempotent EQ-BE2 Scientific Extension Population & Benchmark Runner.

Computes and persists real EQ-BE2 scientific outputs from verified local database
snapshots and GEM GAF-DB faults into the isolated persistent PostGIS runtime:
  1. Tinti-Mulargia discrete MLE GR estimates (3 snapshots, matched cohorts, zero overwrite)
  2. Multi-window temporal completeness Mc(t) (30 windows across Aegean & Mugla v2)
  3. Exact vs Approximate HDBSCAN benchmark (N=2000) + persisted Approximate HDBSCAN (N=11,026 Aegean)
  4. Second fault association null model (HOMOGENEOUS_SPATIAL_POISSON, seed=20261203)
  5. Sequence member persistence & observed aftershock histograms (5 cohorts x 3 granularities)
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import sys
import time
from typing import Any
from uuid import UUID

from sqlalchemy import create_engine, text

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "apps" / "api") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.earthquake.aftershocks import EarthquakeSequence  # noqa: E402
from afet360_api.earthquake.clustering import (  # noqa: E402
    EarthquakeClusteringRun,
    run_hdbscan,
    run_st_dbscan,
)
from afet360_api.earthquake.extensions import (  # noqa: E402
    build_sequence_members_and_observed_series,
    compute_homogeneous_poisson_fault_null,
    compute_temporal_completeness_windows,
    compute_tinti_mulargia_estimate,
    persist_observed_aftershock_series,
    persist_sequence_members,
    persist_temporal_completeness_windows,
    persist_tinti_mulargia_estimate,
    run_hdbscan_exact_vs_approx_benchmark,
)
from afet360_api.earthquake.faults import (  # noqa: E402
    FaultProximityIndex,
    load_gem_geojson_file,
)
from afet360_api.earthquake.seismicity import AnalysisEvent  # noqa: E402
from afet360_api.earthquake.storage import (  # noqa: E402
    persist_clustering_run,
    persist_spatial_study,
)


def _load_snapshot_events(conn: Any, snapshot_label: str) -> list[AnalysisEvent]:
    rows = conn.execute(
        text(
            """
            SELECT c.canonical_event_id, c.preferred_provider, c.origin_time,
                   c.latitude, c.longitude, c.depth_km, c.depth_fixed,
                   c.magnitude, c.magnitude_type
            FROM science.canonical_earthquake_events c
            JOIN science.earthquake_reconciliation_runs rr
              ON rr.id = c.reconciliation_run_id
            WHERE rr.snapshot_label = :snap
            ORDER BY c.origin_time ASC, c.canonical_event_id ASC
            """
        ),
        {"snap": snapshot_label},
    ).mappings()
    return [
        AnalysisEvent(
            event_id=str(r["canonical_event_id"]),
            provider=str(r["preferred_provider"]),
            origin_time=r["origin_time"],
            latitude=float(r["latitude"]),
            longitude=float(r["longitude"]),
            depth_km=float(r["depth_km"]) if r["depth_km"] is not None else None,
            depth_fixed=r["depth_fixed"],
            magnitude=float(r["magnitude"]) if r["magnitude"] is not None else None,
            magnitude_type=r["magnitude_type"],
        )
        for r in rows
    ]


def populate_eq_be2(database_url: str, archive_dir: Path) -> dict[str, Any]:
    t0 = time.monotonic()
    eng = create_engine(database_url)
    summary: dict[str, Any] = {"started_at": datetime.now(UTC).isoformat()}

    with eng.connect() as conn:
        aeg_evs = _load_snapshot_events(conn, "eq2-aegean-v1")
        mug_v1_evs = _load_snapshot_events(conn, "eq4-mugla-offshore-lowmag-v1")
        mug_v2_evs = _load_snapshot_events(conn, "eq4-mugla-offshore-lowmag-v2")

        analysis_rows = list(
            conn.execute(
                text(
                    """
                    SELECT ar.id, ar.snapshot_label, ar.aoi_code, ar.magnitude_type_group,
                           g.acquisition_magnitude_floor, g.mc_used, g.observation_years,
                           g.b_value AS aki_utsu_b
                    FROM science.earthquake_analysis_runs ar
                    JOIN science.earthquake_gr_estimates g
                      ON g.analysis_run_id = ar.id
                     AND g.algorithm_version = 'eq4.gutenberg_richter.aki_utsu.v1'
                    ORDER BY ar.snapshot_label
                    """
                )
            ).mappings()
        )
        prox_map = {
            str(r[0]): float(r[1])
            for r in conn.execute(
                text(
                    "SELECT event_id, distance_km FROM science.earthquake_fault_proximity_results "
                    "WHERE distance_km IS NOT NULL"
                )
            )
        }
        seq_rows = list(
            conn.execute(
                text(
                    "SELECT id, sequence_key, snapshot_label, sequence_payload "
                    "FROM science.earthquake_sequences ORDER BY sequence_key"
                )
            ).mappings()
        )

    pool_by_snap = {
        "eq2-aegean-v1": aeg_evs,
        "eq4-mugla-offshore-lowmag-v1": mug_v1_evs,
        "eq4-mugla-offshore-lowmag-v2": mug_v2_evs,
    }

    # 1. Tinti-Mulargia Discrete MLE across all 3 matched snapshot cohorts
    tm_results: list[dict[str, Any]] = []
    with eng.begin() as conn:
        for ar in analysis_rows:
            snap = str(ar["snapshot_label"])
            evs = [
                e
                for e in pool_by_snap[snap]
                if (e.magnitude_type or "").strip().lower().startswith("ml")
            ]
            tm = compute_tinti_mulargia_estimate(
                evs,
                analysis_run_id=UUID(str(ar["id"])),
                snapshot_label=snap,
                magnitude_type_group=str(ar["magnitude_type_group"]),
                acquisition_floor=float(ar["acquisition_magnitude_floor"]),
                mc_threshold=float(ar["mc_used"]),
                observation_years=float(ar["observation_years"]),
                aki_utsu_b_reference=(
                    float(ar["aki_utsu_b"]) if ar["aki_utsu_b"] is not None else None
                ),
            )
            p_res = persist_tinti_mulargia_estimate(conn, tm)
            tm_results.append(
                {
                    "snapshot_label": snap,
                    "sample_count": tm.sample_count,
                    "mc_used": tm.mc_used,
                    "b_value_tm": tm.b_value,
                    "b_value_aki_utsu": tm.aki_utsu_b_value_reference,
                    "ci95": [tm.b_value_ci95_lower, tm.b_value_ci95_upper],
                    "status": tm.scientific_status,
                    "persist": p_res,
                }
            )
    summary["tinti_mulargia"] = tm_results

    # 2. Multi-Window Temporal Completeness (Mc(t)) — 30 windows
    run_id_by_snap = {
        str(ar["snapshot_label"]): UUID(str(ar["id"])) for ar in analysis_rows
    }
    aeg_windows = [
        (datetime(2000, 1, 1, tzinfo=UTC), datetime(2005, 1, 1, tzinfo=UTC)),
        (datetime(2005, 1, 1, tzinfo=UTC), datetime(2010, 1, 1, tzinfo=UTC)),
        (datetime(2010, 1, 1, tzinfo=UTC), datetime(2015, 1, 1, tzinfo=UTC)),
        (datetime(2015, 1, 1, tzinfo=UTC), datetime(2020, 1, 1, tzinfo=UTC)),
        (datetime(2020, 1, 1, tzinfo=UTC), datetime(2027, 1, 1, tzinfo=UTC)),
    ]
    mug_windows = [
        (datetime(2010, 1, 1, tzinfo=UTC), datetime(2014, 1, 1, tzinfo=UTC)),
        (datetime(2014, 1, 1, tzinfo=UTC), datetime(2017, 1, 1, tzinfo=UTC)),
        (datetime(2017, 1, 1, tzinfo=UTC), datetime(2020, 1, 1, tzinfo=UTC)),
        (datetime(2020, 1, 1, tzinfo=UTC), datetime(2023, 1, 1, tzinfo=UTC)),
        (datetime(2023, 1, 1, tzinfo=UTC), datetime(2027, 1, 1, tzinfo=UTC)),
    ]
    tmc_aeg = compute_temporal_completeness_windows(
        [
            e
            for e in aeg_evs
            if (e.magnitude_type or "").strip().lower().startswith("ml")
        ],
        analysis_run_id=run_id_by_snap["eq2-aegean-v1"],
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        magnitude_type_group="ML_FAMILY",
        acquisition_floor=3.5,
        windows=aeg_windows,
    )
    tmc_mug = compute_temporal_completeness_windows(
        [
            e
            for e in mug_v2_evs
            if (e.magnitude_type or "").strip().lower().startswith("ml")
        ],
        analysis_run_id=run_id_by_snap["eq4-mugla-offshore-lowmag-v2"],
        snapshot_label="eq4-mugla-offshore-lowmag-v2",
        aoi_code="eq-aoi-mugla-offshore-v1",
        magnitude_type_group="ML_FAMILY",
        acquisition_floor=2.0,
        windows=mug_windows,
    )
    with eng.begin() as conn:
        p_tmc = persist_temporal_completeness_windows(conn, tmc_aeg + tmc_mug)
    summary["temporal_completeness"] = {
        "total_windows": len(tmc_aeg) + len(tmc_mug),
        "aegean_windows": len(tmc_aeg),
        "mugla_v2_windows": len(tmc_mug),
        "persist": p_tmc,
    }

    # 3. Exact vs Approximate HDBSCAN Benchmark (N=2000) + Large-Cohort Approximate HDBSCAN (N=11,026 Aegean)
    bench = run_hdbscan_exact_vs_approx_benchmark(
        aeg_evs[:2000],
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        min_cluster_size=10,
        min_samples=5,
    )
    approx_full: EarthquakeClusteringRun = run_hdbscan(
        aeg_evs,
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        provider_cohort="canonical_all",
        magnitude_threshold=3.5,
        mc_status="ACQUISITION_FLOOR_CENSORED",
        min_cluster_size=15,
        min_samples=5,
        force_approximate=False,  # N=11026 > 2500 automatically activates APPROXIMATE_SPARSE_KNN_MST
    )
    with eng.begin() as conn:
        p_approx = persist_clustering_run(conn, approx_full)
    summary["approximate_hdbscan"] = {
        "benchmark_n2000": bench,
        "large_cohort_aegean": {
            "run_id": str(approx_full.run_id),
            "event_count": approx_full.event_count,
            "cluster_count": approx_full.cluster_count,
            "noise_count": approx_full.noise_count,
            "noise_ratio": approx_full.noise_ratio,
            "approximation_status": approx_full.configuration.approximation_status,
            "runtime_seconds": approx_full.runtime_seconds,
            "peak_ram_mib": approx_full.peak_ram_mib,
            "persist": p_approx,
        },
    }

    # 4. Second Fault Association Null Model (HOMOGENEOUS_SPATIAL_POISSON)
    st_aeg = run_st_dbscan(
        aeg_evs,
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        provider_cohort="canonical_all",
        magnitude_threshold=3.5,
        mc_status="ACQUISITION_FLOOR_CENSORED",
        spatial_eps_km=25.0,
        temporal_eps_hours=336.0,
        min_samples=8,
    )
    gem_path = (
        archive_dir / "faults" / "gem-gaf-v1" / "gem_active_faults_harmonized.geojson"
    )
    fault_bundle = load_gem_geojson_file(gem_path)
    fault_index = FaultProximityIndex(fault_bundle.dataset, list(fault_bundle.segments))
    null2 = compute_homogeneous_poisson_fault_null(
        st_aeg,
        prox_map,
        fault_index,
        aoi_code="eq-aoi-aegean-v1",
        fault_snapshot_label="gem-gaf-db-harmonized-v1",
        n_null_points=2000,
        permutations=199,
        random_seed=20261203,
    )
    with eng.begin() as conn:
        p_null2 = persist_spatial_study(
            conn,
            study_id=null2.study_id,
            study_type="FAULT_CLUSTER_ASSOCIATION",
            clustering_run_id=st_aeg.run_id,
            snapshot_label=null2.catalogue_snapshot_label,
            aoi_code=null2.aoi_code,
            scientific_status=null2.eq_h3_status,
            payload=null2.model_dump(mode="json"),
            input_checksum=null2.input_checksum,
        )
    summary["second_fault_null_model"] = {
        "study_id": str(null2.study_id),
        "null_model_type": null2.null_model_type,
        "observed_median_km": null2.observed_clustered_median_km,
        "null_median_km": null2.null_median_km,
        "effect_km": null2.effect_size_km,
        "p_value": null2.p_value_two_sided,
        "eq_h3_status": null2.eq_h3_status,
        "persist": p_null2,
    }

    # 5. Sequence Members & Observed Aftershock Series (5 cohorts x 3 granularities)
    seq_member_summary: list[dict[str, Any]] = []
    with eng.begin() as conn:
        for sr in seq_rows:
            seq_obj = EarthquakeSequence.model_validate(sr["sequence_payload"])
            pool = pool_by_snap[seq_obj.snapshot_label]
            members_all, daily_series = build_sequence_members_and_observed_series(
                seq_obj, pool, bin_granularity="DAILY_1D"
            )
            _, three_day_series = build_sequence_members_and_observed_series(
                seq_obj, pool, bin_granularity="THREE_DAY_3D"
            )
            _, six_hour_series = build_sequence_members_and_observed_series(
                seq_obj, pool, bin_granularity="SIX_HOUR_6H"
            )
            p_mem = persist_sequence_members(conn, members_all)
            p_s1 = persist_observed_aftershock_series(conn, daily_series)
            p_s2 = persist_observed_aftershock_series(conn, three_day_series)
            p_s3 = persist_observed_aftershock_series(conn, six_hour_series)
            elig_cnt = sum(1 for m in members_all if m.eligibility_status == "ELIGIBLE")
            seq_member_summary.append(
                {
                    "sequence_key": seq_obj.sequence_key,
                    "sequence_id": str(seq_obj.sequence_id),
                    "total_candidates": len(members_all),
                    "eligible_members": elig_cnt,
                    "daily_series_total": daily_series.total_eligible_events,
                    "reconciled": elig_cnt
                    == daily_series.total_eligible_events
                    == seq_obj.eligible_aftershock_count,
                    "members_persist": p_mem,
                    "series_persist": [p_s1, p_s2, p_s3],
                }
            )
    summary["aftershock_members_and_series"] = seq_member_summary
    summary["elapsed_seconds"] = round(time.monotonic() - t0, 2)
    eng.dispose()
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Populate EQ-BE2 scientific extensions"
    )
    parser.add_argument(
        "--database-url",
        default=os.environ.get(
            "AFET360_EQ_OWNER_URL",
            "postgresql+psycopg://afet360_owner:localdev@127.0.0.1:55439/afet360_eq_runtime",
        ),
    )
    parser.add_argument(
        "--archive-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "research" / "earthquake",
    )
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    res = populate_eq_be2(args.database_url, args.archive_dir)
    out = json.dumps(res, indent=2, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(out, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
