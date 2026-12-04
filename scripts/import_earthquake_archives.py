"""EQ-7R Complete, Idempotent Real Scientific Archive Importer for Isolated PostGIS Runtime.

Imports ALL authorized real scientific archives from `.local/research/earthquake/` into an
isolated PostGIS database (NEVER the wildfire DB):
  - All 3 snapshots' provider records & deterministic provider revision histories
    (eq2-aegean-v1, eq4-mugla-offshore-lowmag-v1, eq4-mugla-offshore-lowmag-v2)
  - All 3 reconciliation runs, canonical event catalogs, match evidence, and ambiguous reviews
  - GEM GAF-DB 215 active fault segments + ALL 11,026 Aegean 2D WGS84 fault proximity results
  - EQ-4 completeness, Gutenberg-Richter, and spatial completeness runs across all 3 snapshots
  - EQ-5 DBSCAN, Exact Prim HDBSCAN, ST-DBSCAN, stability, KDE, Moran's I, fault association
  - EQ-6 all 5 reference sequences/cohorts (including INSUFFICIENT_SAMPLE), GK/ZBZ declustering,
    Omori-Utsu, Bath, Poisson, Temporal ETAS, chronological evaluations, all 3 GMM scenarios
    (including fail-closed INSUFFICIENT_GROUND_MOTION_INPUTS), ESHM20 dataset, and 4 hazard curves
  - Content-level SHA-256 verification digests across persisted tables for idempotency & restore
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from typing import Any, Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import Connection, create_engine, text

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
from afet360_api.earthquake.contracts import EarthquakeProviderRecord  # noqa: E402
from afet360_api.earthquake.faults import (  # noqa: E402
    FaultProximityIndex,
    load_gem_geojson_file,
)
from afet360_api.earthquake.hazard import (  # noqa: E402
    build_historical_gmm_scenario,
    get_default_hazard_curve_metadata,
    get_verified_eshm20_dataset,
)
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
    DATASET_BY_PROVIDER,
    PARSER_BY_PROVIDER,
    may_persist_record,
    persist_aftershock_model_run,
    persist_cluster_stability,
    persist_clustering_run,
    persist_completeness_run,
    persist_decluster_run,
    persist_density_run,
    persist_earthquake_sequence,
    persist_fault_bundle,
    persist_hazard_research_record,
    persist_model_evaluation,
    persist_reconciliation_result,
    persist_spatial_study,
)

ALL_EARTHQUAKE_TABLES: tuple[str, ...] = (
    "earthquake_acquisition_runs",
    "source_revisions",
    "provenance_records",
    "observations",
    "earthquake_provider_records",
    "earthquake_reconciliation_runs",
    "canonical_earthquake_events",
    "earthquake_match_evidence",
    "earthquake_ambiguous_reviews",
    "earthquake_fault_datasets",
    "earthquake_fault_segments",
    "earthquake_fault_geometry_revisions",
    "earthquake_fault_proximity_results",
    "earthquake_analysis_runs",
    "earthquake_completeness_estimates",
    "earthquake_gr_estimates",
    "earthquake_spatial_completeness_cells",
    "earthquake_clustering_runs",
    "earthquake_clusters",
    "earthquake_cluster_memberships",
    "earthquake_cluster_stability_results",
    "earthquake_density_runs",
    "earthquake_spatial_statistics_studies",
    "earthquake_sequences",
    "earthquake_declustering_runs",
    "earthquake_aftershock_model_runs",
    "earthquake_model_evaluations",
    "earthquake_hazard_research_records",
    "earthquake_temporal_completeness_windows",
    "earthquake_sequence_members",
    "earthquake_observed_aftershock_series",
    "earthquake_numerical_hazard_curves",
    "earthquake_numerical_hazard_rasters",
    "earthquake_aftershock_uncertainty_studies",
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


def _load_provider_ndjson(path: Path) -> tuple[list[EarthquakeProviderRecord], str]:
    raw_bytes = path.read_bytes()
    file_sha = sha256(raw_bytes).hexdigest()
    records = [
        EarthquakeProviderRecord.model_validate_json(line)
        for line in raw_bytes.decode("utf-8").splitlines()
        if line.strip()
    ]
    return records, file_sha


def _bulk_persist_provider_snapshot(
    conn: Connection,
    *,
    snapshot_label: str,
    aoi_code: str,
    window_start: datetime,
    window_end: datetime,
    cutoff_at: datetime,
    records: list[EarthquakeProviderRecord],
    file_sha256: str,
    existing_revisions: set[UUID],
    revision_counters: dict[tuple[UUID, str], int],
    chunk_size: int = 2000,
) -> dict[str, Any]:
    """Deterministically and idempotently bulk-persist authorized provider records & revisions."""
    by_provider: dict[str, list[EarthquakeProviderRecord]] = defaultdict(list)
    rights_excluded = 0
    for rec in records:
        if not may_persist_record(rec):
            rights_excluded += 1
            continue
        by_provider[rec.provider].append(rec)

    inserted = 0
    replayed = 0
    acq_runs: dict[str, str] = {}

    for provider, prov_recs in sorted(by_provider.items()):
        dataset_id = DATASET_BY_PROVIDER[provider]
        parser = PARSER_BY_PROVIDER[provider]
        acq_run_id = uuid5(
            NAMESPACE_URL,
            f"afet360:eq7r:acq:{snapshot_label}:{provider}:{file_sha256[:16]}",
        )
        acq_runs[provider] = str(acq_run_id)
        first_rec = prov_recs[0]
        prov_norm_sha = sha256(
            "\n".join(sorted(r.content_checksum for r in prov_recs)).encode("utf-8")
        ).hexdigest()

        conn.execute(
            text(
                """
                INSERT INTO science.earthquake_acquisition_runs (
                    id, provider, product_id, aoi_key, window_start, window_end,
                    cutoff_at, retrieved_at, http_status, downloaded_count,
                    valid_count, invalid_count, response_bytes, raw_sha256,
                    normalized_sha256, request_sha256, license_ref, attribution,
                    automatic_collection_enabled, details
                ) VALUES (
                    :id, :provider, :product_id, :aoi_key, :window_start, :window_end,
                    :cutoff_at, :retrieved_at, 200, :cnt, :cnt, 0, 0, :raw_sha,
                    :norm_sha, :req_sha, :license_ref, :attribution, false,
                    CAST(:details AS jsonb)
                ) ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "id": acq_run_id,
                "provider": provider,
                "product_id": first_rec.product_id,
                "aoi_key": aoi_code,
                "window_start": window_start,
                "window_end": window_end,
                "cutoff_at": cutoff_at,
                "retrieved_at": first_rec.retrieved_at,
                "cnt": len(prov_recs),
                "raw_sha": file_sha256,
                "norm_sha": prov_norm_sha,
                "req_sha": sha256(f"{snapshot_label}:{provider}".encode()).hexdigest(),
                "license_ref": first_rec.license_ref,
                "attribution": first_rec.attribution,
                "details": json.dumps(
                    {"snapshot_label": snapshot_label, "mode": "eq7r_archive_import"}
                ),
            },
        )

        # Deduplicate deterministically within snapshot and across snapshots
        rev_rows: list[dict[str, Any]] = []
        prov_rows: list[dict[str, Any]] = []
        obs_rows: list[dict[str, Any]] = []
        ep_rows: list[dict[str, Any]] = []

        sorted_recs = sorted(
            prov_recs,
            key=lambda r: (
                r.provider_event_id,
                r.retrieved_at.isoformat(),
                r.content_checksum,
            ),
        )
        for rec in sorted_recs:
            event_ns = uuid5(dataset_id, rec.provider_event_id)
            checksum = rec.content_checksum
            revision_id = uuid5(event_ns, f"{parser}:{checksum}")
            if revision_id in existing_revisions:
                replayed += 1
                continue
            existing_revisions.add(revision_id)
            rev_key = (dataset_id, rec.provider_event_id)
            rev_num = revision_counters.get(rev_key, 0) + 1
            revision_counters[rev_key] = rev_num

            provenance_id = uuid5(revision_id, "eq1-normalized")
            observation_id = uuid5(revision_id, "eq1-observation")
            qual_json = json.dumps(
                {
                    "version": parser,
                    "status": "VALID",
                    "limitations": ["AS_OF_UNKNOWN", "UNRECONCILED_PROVIDER_RECORD"],
                }
            )
            rev_rows.append(
                {
                    "id": revision_id,
                    "dataset_id": dataset_id,
                    "external_id": rec.provider_event_id,
                    "revision": rev_num,
                    "origin": "OBSERVED",
                    "checksum": checksum,
                    "ingested_at": rec.retrieved_at,
                    "availability": "UNKNOWN",
                    "evidence": "UNKNOWN",
                }
            )
            prov_rows.append(
                {
                    "id": provenance_id,
                    "source_revision_id": revision_id,
                    "processing_step": f"{provider.upper()}_EQ1_NORMALIZATION",
                    "software_version": parser,
                    "config_hash": sha256(
                        f"{snapshot_label}:{provider}".encode()
                    ).hexdigest(),
                    "input_checksum": file_sha256,
                    "created_at": rec.retrieved_at,
                    "parent_ids": "[]",
                }
            )
            obs_rows.append(
                {
                    "id": observation_id,
                    "source_revision_id": revision_id,
                    "origin": "OBSERVED",
                    "provenance_id": provenance_id,
                    "external_id": rec.provider_event_id,
                    "observed_at": rec.origin_time,
                    "kind": "GENERIC",
                    "lon": float(rec.longitude),
                    "lat": float(rec.latitude),
                    "quality": qual_json,
                }
            )
            ep_rows.append(
                {
                    "provider_revision_id": revision_id,
                    "source_revision_id": revision_id,
                    "provenance_id": provenance_id,
                    "observation_id": observation_id,
                    "acquisition_run_id": acq_run_id,
                    "provider": rec.provider,
                    "product_id": rec.product_id,
                    "provider_event_id": rec.provider_event_id,
                    "canonical_event_id": None,
                    "origin_time": rec.origin_time,
                    "latitude": rec.latitude,
                    "longitude": rec.longitude,
                    "depth_km": rec.depth_km,
                    "depth_fixed": rec.depth_fixed,
                    "magnitude": rec.magnitude,
                    "magnitude_type": rec.magnitude_type,
                    "magnitude_uncertainty": rec.magnitude_uncertainty,
                    "horizontal_uncertainty_km": rec.horizontal_uncertainty_km,
                    "vertical_uncertainty_km": rec.vertical_uncertainty_km,
                    "origin_time_uncertainty_s": rec.origin_time_uncertainty_s,
                    "event_type": rec.event_type,
                    "review_status": rec.review_status.value,
                    "station_count": rec.station_count,
                    "azimuthal_gap_deg": rec.azimuthal_gap_deg,
                    "rms_residual_s": rec.rms_residual_s,
                    "source_agency": rec.source_agency,
                    "place": rec.place,
                    "published_at": rec.published_at,
                    "updated_at": rec.updated_at,
                    "retrieved_at": rec.retrieved_at,
                    "license_ref": rec.license_ref,
                    "attribution": rec.attribution,
                    "rights_status": rec.rights_status.value,
                    "alternative_origins_count": rec.alternative_origins_count,
                    "alternative_magnitudes": json.dumps(
                        [m.model_dump(mode="json") for m in rec.alternative_magnitudes]
                    ),
                    "raw_payload": json.dumps(rec.raw_payload),
                    "content_sha256": checksum,
                }
            )
            inserted += 1

        for i in range(0, len(rev_rows), chunk_size):
            conn.execute(
                text(
                    """
                    INSERT INTO science.source_revisions (
                        id, dataset_id, external_id, revision, origin,
                        checksum, ingested_at, availability, evidence
                    ) VALUES (
                        :id, :dataset_id, :external_id, :revision, :origin,
                        :checksum, :ingested_at, :availability, :evidence
                    ) ON CONFLICT (id) DO NOTHING
                    """
                ),
                rev_rows[i : i + chunk_size],
            )
            conn.execute(
                text(
                    """
                    INSERT INTO science.provenance_records (
                        id, source_revision_id, processing_step, software_version,
                        config_hash, input_checksum, created_at, parent_ids
                    ) VALUES (
                        :id, :source_revision_id, :processing_step, :software_version,
                        :config_hash, :input_checksum, :created_at, ARRAY[]::uuid[]
                    ) ON CONFLICT (id) DO NOTHING
                    """
                ),
                prov_rows[i : i + chunk_size],
            )
            conn.execute(
                text(
                    """
                    INSERT INTO science.observations (
                        id, source_revision_id, origin, provenance_id, external_id,
                        observed_at, kind, location, quality
                    ) VALUES (
                        :id, :source_revision_id, :origin, :provenance_id, :external_id,
                        :observed_at, :kind,
                        ST_SetSRID(ST_MakePoint(:lon, :lat), 4326),
                        CAST(:quality AS jsonb)
                    ) ON CONFLICT (id) DO NOTHING
                    """
                ),
                obs_rows[i : i + chunk_size],
            )
            conn.execute(
                text(
                    """
                    INSERT INTO science.earthquake_provider_records (
                        provider_revision_id, source_revision_id, provenance_id,
                        observation_id, acquisition_run_id, provider, product_id,
                        provider_event_id, canonical_event_id, origin_time,
                        latitude, longitude, depth_km, depth_fixed, magnitude,
                        magnitude_type, magnitude_uncertainty,
                        horizontal_uncertainty_km, vertical_uncertainty_km,
                        origin_time_uncertainty_s, event_type, review_status,
                        station_count, azimuthal_gap_deg, rms_residual_s,
                        source_agency, place, published_at, updated_at, retrieved_at,
                        license_ref, attribution, rights_status, as_of_eligible,
                        alternative_origins_count, alternative_magnitudes,
                        raw_payload, content_sha256
                    ) VALUES (
                        :provider_revision_id, :source_revision_id, :provenance_id,
                        :observation_id, :acquisition_run_id, :provider, :product_id,
                        :provider_event_id, :canonical_event_id, :origin_time,
                        :latitude, :longitude, :depth_km, :depth_fixed, :magnitude,
                        :magnitude_type, :magnitude_uncertainty,
                        :horizontal_uncertainty_km, :vertical_uncertainty_km,
                        :origin_time_uncertainty_s, :event_type, :review_status,
                        :station_count, :azimuthal_gap_deg, :rms_residual_s,
                        :source_agency, :place, :published_at, :updated_at, :retrieved_at,
                        :license_ref, :attribution, :rights_status, false,
                        :alternative_origins_count, CAST(:alternative_magnitudes AS jsonb),
                        CAST(:raw_payload AS jsonb), :content_sha256
                    ) ON CONFLICT (provider_revision_id) DO NOTHING
                    """
                ),
                ep_rows[i : i + chunk_size],
            )

    return {
        "snapshot_label": snapshot_label,
        "archive_expected": len(records),
        "eligible": len(records) - rights_excluded,
        "rights_excluded": rights_excluded,
        "inserted_new_revisions": inserted,
        "replayed_or_shared_revisions": replayed,
        "input_file_sha256": file_sha256,
        "acquisition_run_ids": acq_runs,
    }


def _bulk_persist_proximity(
    conn: Connection, results: list[Any], chunk_size: int = 2000
) -> int:
    rows = [
        {
            "id": item.proximity_id,
            "event_id": item.event_id,
            "dataset_id": item.dataset_id,
            "event_latitude": item.event_latitude,
            "event_longitude": item.event_longitude,
            "event_depth_km": item.event_depth_km,
            "nearest_segment_id": item.nearest_segment_id,
            "nearest_catalog_id": item.nearest_catalog_id,
            "nearest_slip_type": item.nearest_slip_type,
            "nearest_point_latitude": item.nearest_point_latitude,
            "nearest_point_longitude": item.nearest_point_longitude,
            "distance_m": item.distance_m,
            "distance_km": item.distance_km,
            "distance_metric": item.distance_metric,
            "distance_to_coverage_boundary_km": item.distance_to_coverage_boundary_km,
            "coverage_status": item.coverage_status,
            "boundary_warning": item.boundary_warning,
            "method_version": item.method_version,
        }
        for item in results
    ]
    before = int(
        conn.execute(
            text("SELECT count(*) FROM science.earthquake_fault_proximity_results")
        ).scalar_one()
    )
    for i in range(0, len(rows), chunk_size):
        conn.execute(
            text(
                """
                INSERT INTO science.earthquake_fault_proximity_results (
                    id, event_id, dataset_id, event_latitude, event_longitude,
                    event_depth_km, nearest_segment_id, nearest_catalog_id,
                    nearest_slip_type, nearest_point_latitude, nearest_point_longitude,
                    distance_m, distance_km, distance_metric,
                    is_3d_fault_plane_distance, distance_to_coverage_boundary_km,
                    coverage_status, boundary_warning, fault_association_confirmed,
                    causal_attribution, official_warning, official_early_warning,
                    as_of_eligible, method_version
                ) VALUES (
                    :id, :event_id, :dataset_id, :event_latitude, :event_longitude,
                    :event_depth_km, :nearest_segment_id, :nearest_catalog_id,
                    :nearest_slip_type, :nearest_point_latitude, :nearest_point_longitude,
                    :distance_m, :distance_km, :distance_metric,
                    false, :distance_to_coverage_boundary_km,
                    :coverage_status, :boundary_warning, false,
                    'NOT_ESTABLISHED', false, false,
                    false, :method_version
                ) ON CONFLICT (id) DO NOTHING
                """
            ),
            rows[i : i + chunk_size],
        )
    after = int(
        conn.execute(
            text("SELECT count(*) FROM science.earthquake_fault_proximity_results")
        ).scalar_one()
    )
    return after - before


def compute_content_checksums(conn: Connection) -> dict[str, str]:
    """Compute deterministic SHA-256 content digests over persisted identities for verification."""
    queries = {
        "provider_revisions": "SELECT provider_revision_id::text FROM science.earthquake_provider_records ORDER BY provider_revision_id",
        "reconciliation_runs": "SELECT id::text || ':' || snapshot_label || ':' || output_checksum FROM science.earthquake_reconciliation_runs ORDER BY snapshot_label, id",
        "canonical_events": "SELECT id::text || ':' || canonical_revision_checksum FROM science.canonical_earthquake_events ORDER BY id",
        "fault_segments": "SELECT id::text || ':' || raw_geometry_sha256 FROM science.earthquake_fault_segments ORDER BY id",
        "fault_proximity": "SELECT id::text || ':' || COALESCE(distance_km::text, 'NULL') FROM science.earthquake_fault_proximity_results ORDER BY id",
        "analysis_runs": "SELECT id::text || ':' || output_checksum FROM science.earthquake_analysis_runs ORDER BY id",
        "clustering_runs": "SELECT id::text || ':' || output_checksum FROM science.earthquake_clustering_runs ORDER BY id",
        "sequences": "SELECT id::text || ':' || sequence_key || ':' || input_checksum FROM science.earthquake_sequences ORDER BY sequence_key, id",
        "aftershock_models": "SELECT id::text || ':' || model_type || ':' || scientific_status FROM science.earthquake_aftershock_model_runs ORDER BY id",
        "model_evaluations": "SELECT id::text || ':' || sequence_key || ':' || input_checksum FROM science.earthquake_model_evaluations ORDER BY sequence_key, id",
        "hazard_records": "SELECT id::text || ':' || record_type || ':' || record_key FROM science.earthquake_hazard_research_records ORDER BY id",
        "temporal_mc": "SELECT id::text || ':' || estimator || ':' || output_checksum FROM science.earthquake_temporal_completeness_windows ORDER BY id",
        "sequence_members": "SELECT sequence_id::text || ':' || canonical_event_id::text || ':' || eligibility_status FROM science.earthquake_sequence_members ORDER BY sequence_id, canonical_event_id",
        "observed_series": "SELECT id::text || ':' || bin_granularity || ':' || output_checksum FROM science.earthquake_observed_aftershock_series ORDER BY id",
        "numerical_hazard_curves": "SELECT id::text || ':' || intensity_measure_type || ':' || content_sha256 FROM science.earthquake_numerical_hazard_curves ORDER BY id",
        "numerical_hazard_rasters": "SELECT id::text || ':' || product_key || ':' || cog_sha256 FROM science.earthquake_numerical_hazard_rasters ORDER BY id",
        "aftershock_uncertainty_studies": "SELECT id::text || ':' || study_type || ':' || output_checksum FROM science.earthquake_aftershock_uncertainty_studies ORDER BY id",
    }
    digests: dict[str, str] = {}
    for key, sql in queries.items():
        h = sha256()
        for (val,) in conn.execute(text(sql)):
            h.update(val.encode("utf-8"))
            h.update(b"\n")
        digests[key] = h.hexdigest()
    return digests


def run_import(
    database_url: str,
    archive_dir: Path,
    *,
    max_aegean_proximity: int | None = None,
    export_bundle_path: Path | None = None,
    from_bundle_path: Path | None = None,
) -> dict[str, Any]:
    from afet360_api.earthquake.recovery import (
        RestorableArtifactEnvelope,
        build_archive_bundle,
        build_artifact_envelope,
        export_archive_bundle,
        import_archive_bundle,
        load_archive_bundle,
    )

    t0 = time.monotonic()
    engine = create_engine(database_url)
    cutoff = datetime(2026, 11, 27, 16, 0, 0, tzinfo=UTC)
    report: dict[str, Any] = {
        "started_at": datetime.now(UTC).isoformat(),
        "domains": {},
    }
    bundle_envelopes: list[RestorableArtifactEnvelope] = []

    # Pre-load existing revision IDs and max revision numbers for 100% idempotent replay
    with engine.connect() as conn:
        existing_revisions: set[UUID] = {
            row[0]
            for row in conn.execute(text("SELECT id FROM science.source_revisions"))
        }
        revision_counters: dict[tuple[UUID, str], int] = {
            (row[0], row[1]): int(row[2])
            for row in conn.execute(
                text(
                    "SELECT dataset_id, external_id, max(revision) "
                    "FROM science.source_revisions GROUP BY dataset_id, external_id"
                )
            )
        }

    # 1. Load & persist ALL 3 snapshots' provider records + reconciliation runs + canonical events
    snapshots_cfg = [
        (
            "eq2-aegean-v1",
            "eq-aoi-aegean-v1",
            datetime(2000, 1, 1, tzinfo=UTC),
            "eq2-aegean-v1/provider_records.ndjson",
        ),
        (
            "eq4-mugla-offshore-lowmag-v1",
            "eq-aoi-mugla-offshore-v1",
            datetime(2010, 1, 1, tzinfo=UTC),
            "eq4-mugla-offshore-lowmag-v1/provider_records.ndjson",
        ),
        (
            "eq4-mugla-offshore-lowmag-v2",
            "eq-aoi-mugla-offshore-v1",
            datetime(2010, 1, 1, tzinfo=UTC),
            "eq4-mugla-offshore-lowmag-v2/provider_records.ndjson",
        ),
    ]

    rec_results: dict[str, Any] = {}
    provider_reports: dict[str, Any] = {}
    reconciliation_reports: dict[str, Any] = {}

    for snap_label, aoi_code, win_start, rel_ndjson in snapshots_cfg:
        recs, fsha = _load_provider_ndjson(archive_dir / rel_ndjson)
        with engine.begin() as conn:
            p_prov = _bulk_persist_provider_snapshot(
                conn,
                snapshot_label=snap_label,
                aoi_code=aoi_code,
                window_start=win_start,
                window_end=cutoff,
                cutoff_at=cutoff,
                records=recs,
                file_sha256=fsha,
                existing_revisions=existing_revisions,
                revision_counters=revision_counters,
            )
        provider_reports[snap_label] = p_prov

        rec_res = reconcile_catalog(recs, snapshot_label=snap_label)
        rec_results[snap_label] = rec_res
        with engine.begin() as conn:
            p_rec = persist_reconciliation_result(
                conn, rec_res, provenance_ref=f"eq7r-archive-{snap_label}"
            )
        reconciliation_reports[snap_label] = {
            "expected_provider_records": len(recs),
            "expected_canonical_events": rec_res.summary.canonical_event_count,
            "ambiguous_queue": len(rec_res.ambiguous_queue),
            "match_evidence": len(rec_res.evidence),
            "input_checksum": rec_res.summary.input_checksum,
            "output_checksum": rec_res.summary.output_checksum,
            "persist_result": p_rec,
        }

    report["domains"]["provider_records_and_revisions"] = provider_reports
    report["domains"]["reconciliation_and_canonical_snapshots"] = reconciliation_reports

    rec_aeg = rec_results["eq2-aegean-v1"]
    rec_mug_v1 = rec_results["eq4-mugla-offshore-lowmag-v1"]
    rec_mug_v2 = rec_results["eq4-mugla-offshore-lowmag-v2"]

    aeg_evs = [_to_ae(ce) for ce in rec_aeg.canonical_events]
    mug_v1_evs = [_to_ae(ce) for ce in rec_mug_v1.canonical_events]
    mug_v2_evs = [_to_ae(ce) for ce in rec_mug_v2.canonical_events]

    # 2. GEM GAF-DB Active Faults (215 segments) + ALL 11,026 Aegean fault proximity results
    gem_path = (
        archive_dir / "faults" / "gem-gaf-v1" / "gem_active_faults_harmonized.geojson"
    )
    bundle = load_gem_geojson_file(gem_path)
    ds = bundle.dataset
    segments = list(bundle.segments)
    prox_index = FaultProximityIndex(ds, segments)
    prox_targets = (
        rec_aeg.canonical_events[:max_aegean_proximity]
        if max_aegean_proximity is not None
        else rec_aeg.canonical_events
    )
    prox_all = [
        prox_index.compute_proximity(
            event_id=str(ce.canonical_event_id),
            latitude=float(ce.latitude),
            longitude=float(ce.longitude),
            depth_km=ce.depth_km,
        )
        for ce in prox_targets
    ]
    with engine.begin() as conn:
        p_fault = persist_fault_bundle(conn, bundle)
        prox_inserted = _bulk_persist_proximity(conn, prox_all)
    report["domains"]["gem_gaf_db_harmonized_v1"] = {
        "raw_sha256": ds.raw_file_sha256,
        "dataset_id": str(ds.dataset_id),
        "expected_segments": len(segments),
        "expected_aegean_proximity": len(prox_targets),
        "proximity_inserted_new": prox_inserted,
        "mugla_v2_proximity_status": "NOT_PRECOMPUTED_ON_DEMAND_SUPPORTED",
        "persist_result": p_fault,
    }

    # 3. EQ-4 Analytics Runs across ALL 3 snapshots (eq2-aegean-v1, mugla v1, mugla v2 + spatial grid)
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
    eq4_mug_v1 = run_completeness_analysis(
        mug_v1_evs,
        snapshot_label="eq4-mugla-offshore-lowmag-v1",
        aoi_code="eq-aoi-mugla-offshore-v1",
        start_time=datetime(2010, 1, 1, tzinfo=UTC),
        end_time=cutoff,
        acquisition_magnitude_floor=2.0,
        magnitude_type_group="ML_FAMILY",
        bootstrap_replicates=100,
    )
    eq4_mug_v2 = run_completeness_analysis(
        mug_v2_evs,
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
            for e in mug_v2_evs
            if (e.magnitude_type or "").strip().lower().startswith("ml")
        ],
        aoi_code="eq-aoi-mugla-offshore-v1",
        acquisition_floor=2.0,
        magnitude_type_group="ML_FAMILY",
        observation_years=eq4_mug_v2.cohort.observation_years,
        cell_deg=0.75,
        provenance_ref="eq4-mugla-offshore-lowmag-v2",
    )
    with engine.begin() as conn:
        p_eq4_a = persist_completeness_run(conn, eq4_aeg, [])
        p_eq4_m1 = persist_completeness_run(conn, eq4_mug_v1, [])
        p_eq4_m2 = persist_completeness_run(conn, eq4_mug_v2, eq4_mug_cells)
    report["domains"]["eq4_seismicity_analytics"] = {
        "aegean_run": p_eq4_a,
        "mugla_v1_run": p_eq4_m1,
        "mugla_v2_run": p_eq4_m2,
        "spatial_cells": len(eq4_mug_cells),
    }

    # 4. EQ-5 Clustering Runs (ST-DBSCAN, DBSCAN, Exact Prim HDBSCAN), Stability, KDE, Moran's I, Fault Assoc
    obs_aeg_yr = (cutoff - datetime(2000, 1, 1, tzinfo=UTC)).total_seconds() / (
        86400.0 * 365.25
    )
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
    db_aeg = run_dbscan(
        aeg_evs[:2000],
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        provider_cohort="canonical_all",
        magnitude_threshold=3.5,
        mc_status="ACQUISITION_FLOOR_CENSORED",
        spatial_eps_km=20.0,
        min_samples=8,
    )
    hd_aeg = run_hdbscan(
        aeg_evs[:2000],
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        provider_cohort="canonical_all",
        magnitude_threshold=3.5,
        mc_status="ACQUISITION_FLOOR_CENSORED",
        min_cluster_size=10,
        min_samples=5,
    )
    st_aeg_pert = run_st_dbscan(
        aeg_evs,
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        provider_cohort="canonical_all",
        magnitude_threshold=3.5,
        mc_status="ACQUISITION_FLOOR_CENSORED",
        spatial_eps_km=27.5,
        temporal_eps_hours=336.0,
        min_samples=8,
    )
    stab_aeg = evaluate_cluster_stability(
        st_aeg,
        st_aeg_pert,
        perturbation_type="PARAMETER_PERTURBATION",
        perturbation_detail="spatial_eps_km:25.0->27.5",
    )
    kde_aeg = compute_geodesic_kde(
        aeg_evs,
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        magnitude_cohort="ALL_M>=3.5",
        magnitude_threshold=3.5,
        observation_years=obs_aeg_yr,
        bandwidth_km=25.0,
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
        for p in prox_all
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
        "hdbscan_approximation_status": hd_aeg.configuration.approximation_status,
        "stability": p_stab,
        "kde": p_kde,
        "morans_i": p_moran,
        "fault_association": p_fa,
    }

    # 5. EQ-6 ALL 5 Reference Sequences/Cohorts + Declustering + Models (incl. INSUFFICIENT_SAMPLE) + ALL 3 GMM + ESHM20
    gk_aeg = run_declustering_gardner_knopoff(
        aeg_evs, snapshot_label="eq2-aegean-v1", aoi_code="eq-aoi-aegean-v1"
    )
    zbz_aeg = run_declustering_zaliapin(
        aeg_evs,
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        b_value=1.0,
    )

    seq_specs = [
        (
            "2017_Bodrum_Kos_M2.0",
            mug_v2_evs,
            "eq4-mugla-offshore-lowmag-v2",
            "eq-aoi-mugla-offshore-v1",
            datetime(2017, 7, 20, 22, 31, tzinfo=UTC),
            36.93,
            27.41,
            60.0,
            90.0,
            2.0,
            "MAGNITUDE_SENSITIVITY_COHORT",
            1.077,
        ),
        (
            "2017_Bodrum_Kos_M3.0",
            mug_v2_evs,
            "eq4-mugla-offshore-lowmag-v2",
            "eq-aoi-mugla-offshore-v1",
            datetime(2017, 7, 20, 22, 31, tzinfo=UTC),
            36.93,
            27.41,
            60.0,
            90.0,
            3.0,
            "MAGNITUDE_THRESHOLD_FILTERED",
            1.077,
        ),
        (
            "2020_Samos_Izmir_M3.5_R70km_v2",
            aeg_evs,
            "eq2-aegean-v1",
            "eq-aoi-aegean-v1",
            datetime(2020, 10, 30, 11, 51, tzinfo=UTC),
            37.9051,
            26.7559,
            70.0,
            90.0,
            3.5,
            "ACQUISITION_FLOOR_CENSORED",
            1.0,
        ),
        (
            "2017_Lesvos_Midilli_M3.5",
            aeg_evs,
            "eq2-aegean-v1",
            "eq-aoi-aegean-v1",
            datetime(2017, 6, 12, 12, 28, tzinfo=UTC),
            38.93,
            26.37,
            60.0,
            90.0,
            3.5,
            "ACQUISITION_FLOOR_CENSORED",
            1.0,
        ),
        (
            "2019_Denizli_Bozkurt_M3.5",
            aeg_evs,
            "eq2-aegean-v1",
            "eq-aoi-aegean-v1",
            datetime(2019, 8, 8, 11, 25, tzinfo=UTC),
            37.88,
            29.59,
            50.0,
            90.0,
            3.5,
            "ACQUISITION_FLOOR_CENSORED",
            1.0,
        ),
    ]

    seq_reports: dict[str, Any] = {}
    sample_sequence_id: str | None = None

    with engine.begin() as conn:
        p_gk = persist_decluster_run(conn, gk_aeg)
        p_zbz = persist_decluster_run(conn, zbz_aeg)

        for (
            skey,
            pool,
            snap_lbl,
            aoi_c,
            ms_t,
            ms_lat,
            ms_lon,
            rad_km,
            win_d,
            mc_thr,
            mc_pol,
            b_val,
        ) in seq_specs:
            seq_obj, ms_obj, elig_obj = build_reference_sequence(
                pool,
                sequence_key=skey,
                snapshot_label=snap_lbl,
                aoi_code=aoi_c,
                mainshock_time_approx=ms_t,
                mainshock_lat_approx=ms_lat,
                mainshock_lon_approx=ms_lon,
                spatial_radius_km=rad_km,
                temporal_window_days=win_d,
                mc_threshold=mc_thr,
                mc_policy=mc_pol,
            )
            p_seq = persist_earthquake_sequence(conn, seq_obj)
            if "Bodrum_Kos_M3.0" in seq_obj.sequence_key:
                sample_sequence_id = str(seq_obj.sequence_id)

            if ms_obj is None:
                seq_reports[skey] = {"sequence": p_seq, "status": "MAINSHOCK_NOT_FOUND"}
                continue

            rel_t = [
                (e.origin_time - ms_obj.origin_time).total_seconds() / 86400.0
                for e in elig_obj
            ]
            mags = [float(e.magnitude or mc_thr) for e in elig_obj]
            pois, omori, etas, ev_run = evaluate_models_chronologically(
                [0.0, *rel_t],
                [float(ms_obj.magnitude or 6.0), *mags],
                sequence_key=skey,
                snapshot_label=snap_lbl,
                train_window=(0.1, 30.0),
                eval_window=(30.0, win_d),
                mc_threshold=mc_thr,
                b_value_assumed=b_val,
            )
            bath = compute_bath_law(
                sequence_key=skey,
                snapshot_label=snap_lbl,
                mainshock=ms_obj,
                aftershocks=elig_obj,
                observation_days=win_d,
            )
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
            )
            persist_aftershock_model_run(
                conn,
                run_id=bath.result_id,
                model_type="BATH_LAW",
                sequence_key=bath.sequence_key,
                snapshot_label=bath.snapshot_label,
                algorithm_version=bath.algorithm_version,
                scientific_status=bath.scientific_status,
                payload=bath.model_dump(mode="json"),
                input_checksum=seq_obj.input_checksum,
            )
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
            )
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
            )
            p_ev = persist_model_evaluation(conn, ev_run)
            seq_reports[skey] = {
                "sequence": p_seq,
                "eligible_aftershocks": len(elig_obj),
                "omori_status": omori.scientific_status,
                "etas_status": etas.scientific_status,
                "best_model_by_ll": ev_run.best_model_by_ll,
                "evaluation": p_ev,
            }

        # All 3 GMM scenarios (including fail-closed INSUFFICIENT_GROUND_MOTION_INPUTS)
        gmm_specs: list[
            tuple[
                str,
                str,
                str,
                float,
                Literal["NORMAL", "REVERSE", "STRIKE_SLIP"],
                bool,
                bool,
                list[tuple[str, float]],
            ]
        ] = [
            (
                "2017_bodrum_kos_asb14_illustrative_rock",
                "2017-07-20 Bodrum-Kos Mw 6.6 (Illustrative Parametric R_JB, Vs30=800 m/s)",
                "eq4-mugla-offshore-lowmag-v2",
                6.6,
                "NORMAL",
                True,
                True,
                [("R_JB_15km", 15.0), ("R_JB_30km", 30.0)],
            ),
            (
                "2020_samos_izmir_asb14_illustrative_rock",
                "2020-10-30 Samos-Izmir Mw 7.0 (Illustrative Parametric R_JB, Vs30=800 m/s)",
                "eq2-aegean-v1",
                7.0,
                "NORMAL",
                True,
                True,
                [("R_JB_20km", 20.0), ("R_JB_65km", 65.0)],
            ),
            (
                "unverified_rupture_fail_closed",
                "Fail-closed unverified rupture geometry test scenario",
                "eq2-aegean-v1",
                6.5,
                "NORMAL",
                False,
                True,
                [("R_JB_15km", 15.0)],
            ),
        ]
        gmm_reports: dict[str, Any] = {}
        for g_id, g_lbl, g_src, g_mw, g_sof, g_rup, g_ill, g_dists in gmm_specs:
            gmm_obj = build_historical_gmm_scenario(
                scenario_key=g_id,
                reference_event_label=g_lbl,
                source_provenance=g_src,
                mw=g_mw,
                style_of_faulting=g_sof,
                rupture_geometry_verified=g_rup,
                is_illustrative_parametric_distances=g_ill,
                site_rjb_distances_km=g_dists,
            )
            p_g = persist_hazard_research_record(
                conn,
                record_id=gmm_obj.scenario_id,
                record_type="GROUND_MOTION_SCENARIO",
                record_key=gmm_obj.scenario_key,
                scientific_status=gmm_obj.scientific_status,
                payload=gmm_obj.model_dump(mode="json"),
                input_checksum=gmm_obj.input_checksum,
            )
            gmm_reports[g_id] = {
                "scientific_status": gmm_obj.scientific_status,
                "persist": p_g,
            }

        eshm20 = get_verified_eshm20_dataset()
        curves = get_default_hazard_curve_metadata()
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

    # Optional: export full restorable scientific archive bundle (EQ-BE1 protocol)
    if export_bundle_path is not None:
        for run_obj, cells_obj in (
            (eq4_aeg, []),
            (eq4_mug_v1, []),
            (eq4_mug_v2, eq4_mug_cells),
        ):
            bundle_envelopes.append(
                build_artifact_envelope(
                    artifact_type="ANALYSIS_RUN",
                    run_id=run_obj.run_id,
                    method_version="eq4.seismicity.v1",
                    snapshot_label=run_obj.cohort.snapshot_label,
                    aoi_code=run_obj.cohort.aoi_code,
                    exact_input_identities=(run_obj.cohort.snapshot_label,),
                    parameters={
                        "magnitude_type_group": run_obj.cohort.magnitude_type_group
                    },
                    output_checksum=run_obj.output_checksum,
                    payload={
                        "run": run_obj.model_dump(mode="json"),
                        "spatial_cells": [c.model_dump(mode="json") for c in cells_obj],
                    },
                    provenance=f"eq_be1:reproducible_local_recomputation:{run_obj.cohort.snapshot_label}",
                )
            )
        for c_run in (st_aeg, db_aeg, hd_aeg):
            bundle_envelopes.append(
                build_artifact_envelope(
                    artifact_type="CLUSTERING_RUN",
                    run_id=c_run.run_id,
                    method_version=c_run.configuration.algorithm_version,
                    snapshot_label=c_run.snapshot_label,
                    aoi_code=c_run.aoi_code,
                    exact_input_identities=(c_run.snapshot_label,),
                    parameters=c_run.configuration.model_dump(mode="json"),
                    output_checksum=c_run.output_checksum,
                    payload=c_run.model_dump(mode="json"),
                    provenance=f"eq_be1:reproducible_local_recomputation:{c_run.snapshot_label}",
                )
            )
        bundle_envelopes.append(
            build_artifact_envelope(
                artifact_type="CLUSTER_STABILITY",
                run_id=stab_aeg.stability_id,
                method_version="eq5.stability.v1",
                snapshot_label="eq2-aegean-v1",
                aoi_code="eq-aoi-aegean-v1",
                exact_input_identities=(str(stab_aeg.base_run_id),),
                parameters={"perturbation_detail": stab_aeg.perturbation_detail},
                output_checksum=str(stab_aeg.base_run_id),
                payload=stab_aeg.model_dump(mode="json"),
                provenance="eq_be1:reproducible_local_recomputation:eq2-aegean-v1",
            )
        )
        bundle_envelopes.append(
            build_artifact_envelope(
                artifact_type="DENSITY_RUN",
                run_id=kde_aeg.run_id,
                method_version="eq5.kde.equal_area.v1",
                snapshot_label=kde_aeg.snapshot_label,
                aoi_code=kde_aeg.aoi_code,
                exact_input_identities=(kde_aeg.snapshot_label,),
                parameters={"bandwidth_km": kde_aeg.bandwidth_km},
                output_checksum=kde_aeg.output_checksum,
                payload=kde_aeg.model_dump(mode="json"),
                provenance="eq_be1:reproducible_local_recomputation:eq2-aegean-v1",
            )
        )
        bundle_envelopes.append(
            build_artifact_envelope(
                artifact_type="SPATIAL_STUDY",
                run_id=moran_aeg.run_id,
                method_version="eq5.morans_i.v1",
                snapshot_label=moran_aeg.snapshot_label,
                aoi_code=moran_aeg.aoi_code,
                exact_input_identities=(moran_aeg.snapshot_label,),
                parameters={"study_type": "MORANS_I"},
                output_checksum=moran_aeg.input_checksum,
                payload=moran_aeg.model_dump(mode="json"),
                provenance="eq_be1:reproducible_local_recomputation:eq2-aegean-v1",
            )
        )
        bundle_envelopes.append(
            build_artifact_envelope(
                artifact_type="SPATIAL_STUDY",
                run_id=fault_assoc.study_id,
                method_version="eq5.fault_association.v1",
                snapshot_label=fault_assoc.catalogue_snapshot_label,
                aoi_code=fault_assoc.aoi_code,
                exact_input_identities=(
                    fault_assoc.catalogue_snapshot_label,
                    fault_assoc.fault_snapshot_label,
                ),
                parameters={
                    "study_type": "FAULT_CLUSTER_ASSOCIATION",
                    "clustering_run_id": str(st_aeg.run_id),
                },
                output_checksum=fault_assoc.input_checksum,
                payload=fault_assoc.model_dump(mode="json"),
                provenance="eq_be1:reproducible_local_recomputation:eq2-aegean-v1",
            )
        )
        for dec_obj in (gk_aeg, zbz_aeg):
            bundle_envelopes.append(
                build_artifact_envelope(
                    artifact_type="DECLUSTERING_RUN",
                    run_id=dec_obj.run_id,
                    method_version=dec_obj.algorithm_version,
                    snapshot_label=dec_obj.snapshot_label,
                    aoi_code=dec_obj.aoi_code,
                    exact_input_identities=(dec_obj.snapshot_label,),
                    parameters=dec_obj.parameters,
                    output_checksum=dec_obj.output_checksum,
                    payload=dec_obj.model_dump(mode="json"),
                    provenance="eq_be1:reproducible_local_recomputation:eq2-aegean-v1",
                )
            )
        bundle_envelopes.append(
            build_artifact_envelope(
                artifact_type="HAZARD_RECORD",
                run_id=eshm20.dataset_id,
                method_version="eq6.hazard.eshm20_metadata.v1",
                snapshot_label=eshm20.dataset_key,
                aoi_code="eq-aoi-aegean-v1",
                exact_input_identities=(eshm20.doi,),
                parameters={
                    "record_type": "HAZARD_DATASET",
                    "record_key": eshm20.dataset_key,
                },
                output_checksum=sha256(eshm20.doi.encode()).hexdigest(),
                payload=eshm20.model_dump(mode="json"),
                provenance="eq_be1:exact_datacite_doi_metadata",
                recovery_mode="EXACT_ARTIFACT_RECOVERY",
                source_rights="METADATA_VERIFIED_CC_BY_4_0",
                public_serving_policy="OPEN_WITH_ATTRIBUTION",
                isc_derived=False,
            )
        )
        for c_meta in curves:
            bundle_envelopes.append(
                build_artifact_envelope(
                    artifact_type="HAZARD_RECORD",
                    run_id=c_meta.curve_id,
                    method_version="eq6.hazard.eshm20_metadata.v1",
                    snapshot_label=c_meta.dataset_key,
                    aoi_code=c_meta.aoi_code,
                    exact_input_identities=(c_meta.dataset_key,),
                    parameters={
                        "record_type": "HAZARD_CURVE_METADATA",
                        "record_key": f"{c_meta.dataset_key}:{c_meta.return_period_years}",
                    },
                    output_checksum=sha256(str(c_meta.curve_id).encode()).hexdigest(),
                    payload=c_meta.model_dump(mode="json"),
                    provenance="eq_be1:exact_datacite_doi_metadata",
                    recovery_mode="EXACT_ARTIFACT_RECOVERY",
                    source_rights="METADATA_VERIFIED_CC_BY_4_0",
                    public_serving_policy="OPEN_WITH_ATTRIBUTION",
                    isc_derived=False,
                )
            )
        # Re-read persisted sequences, aftershock models, evaluations, and GMM scenarios for exact bundle parity
        with engine.connect() as conn:
            for row in conn.execute(
                text(
                    "SELECT id, sequence_key, snapshot_label, aoi_code, spatial_radius_km, "
                    "temporal_window_days, mc_threshold, input_checksum, sequence_payload "
                    "FROM science.earthquake_sequences ORDER BY sequence_key"
                )
            ).mappings():
                pl = dict(row["sequence_payload"])
                bundle_envelopes.append(
                    build_artifact_envelope(
                        artifact_type="SEQUENCE",
                        run_id=row["id"],
                        method_version="eq6.sequence.v1",
                        snapshot_label=row["snapshot_label"],
                        aoi_code=row["aoi_code"],
                        exact_input_identities=(
                            row["snapshot_label"],
                            row["sequence_key"],
                        ),
                        parameters={
                            "spatial_radius_km": row["spatial_radius_km"],
                            "temporal_window_days": row["temporal_window_days"],
                            "mc_threshold": row["mc_threshold"],
                        },
                        output_checksum=row["input_checksum"],
                        payload=pl,
                        provenance=f"eq_be1:reproducible_local_recomputation:{row['sequence_key']}",
                    )
                )
            for row in conn.execute(
                text(
                    "SELECT id, model_type, sequence_key, snapshot_label, algorithm_version, "
                    "input_checksum, model_payload FROM science.earthquake_aftershock_model_runs ORDER BY id"
                )
            ).mappings():
                pl = dict(row["model_payload"])
                bundle_envelopes.append(
                    build_artifact_envelope(
                        artifact_type="AFTERSHOCK_MODEL",
                        run_id=row["id"],
                        method_version=row["algorithm_version"],
                        snapshot_label=row["snapshot_label"],
                        aoi_code="eq-aoi-aegean-v1",
                        exact_input_identities=(
                            row["snapshot_label"],
                            row["sequence_key"],
                        ),
                        parameters={"model_type": row["model_type"]},
                        output_checksum=row["input_checksum"],
                        payload=pl,
                        provenance=f"eq_be1:reproducible_local_recomputation:{row['sequence_key']}",
                    )
                )
            for row in conn.execute(
                text(
                    "SELECT id, sequence_key, snapshot_label, algorithm_version, input_checksum, "
                    "evaluation_payload FROM science.earthquake_model_evaluations ORDER BY id"
                )
            ).mappings():
                pl = dict(row["evaluation_payload"])
                bundle_envelopes.append(
                    build_artifact_envelope(
                        artifact_type="MODEL_EVALUATION",
                        run_id=row["id"],
                        method_version=row["algorithm_version"],
                        snapshot_label=row["snapshot_label"],
                        aoi_code="eq-aoi-aegean-v1",
                        exact_input_identities=(
                            row["snapshot_label"],
                            row["sequence_key"],
                        ),
                        parameters={
                            "train_window_days": pl.get("train_window_days"),
                            "eval_window_days": pl.get("eval_window_days"),
                        },
                        output_checksum=row["input_checksum"],
                        payload=pl,
                        provenance=f"eq_be1:reproducible_local_recomputation:{row['sequence_key']}",
                    )
                )
            for row in conn.execute(
                text(
                    "SELECT id, record_type, record_key, input_checksum, record_payload "
                    "FROM science.earthquake_hazard_research_records "
                    "WHERE record_type = 'GROUND_MOTION_SCENARIO' ORDER BY id"
                )
            ).mappings():
                pl = dict(row["record_payload"])
                bundle_envelopes.append(
                    build_artifact_envelope(
                        artifact_type="HAZARD_RECORD",
                        run_id=row["id"],
                        method_version=str(
                            pl.get(
                                "gmm_version",
                                "eq6.gmm.akkar_sandikkaya_bommer_2014_rjb.v1",
                            )
                        ),
                        snapshot_label=str(
                            pl.get("source_provenance", "eq2-aegean-v1")
                        ),
                        aoi_code="eq-aoi-aegean-v1",
                        exact_input_identities=(
                            str(pl.get("source_provenance", "eq2-aegean-v1")),
                        ),
                        parameters={
                            "record_type": row["record_type"],
                            "record_key": row["record_key"],
                        },
                        output_checksum=row["input_checksum"],
                        payload=pl,
                        provenance=f"eq_be1:reproducible_local_recomputation:{row['record_key']}",
                    )
                )
        archive_bundle = build_archive_bundle(bundle_envelopes, git_head="eq_be1")
        bundle_file_sha = export_archive_bundle(archive_bundle, export_bundle_path)
        report["bundle_export"] = {
            "path": str(export_bundle_path),
            "bundle_id": str(archive_bundle.bundle_id),
            "bundle_sha256": archive_bundle.bundle_sha256,
            "file_sha256": bundle_file_sha,
            "artifact_count": len(archive_bundle.artifacts),
        }

    if from_bundle_path is not None:
        loaded_bundle = load_archive_bundle(from_bundle_path)
        with engine.begin() as conn:
            report["bundle_import"] = import_archive_bundle(conn, loaded_bundle)

    # Full DB row counts + content-level SHA-256 verification digests + DB size
    with engine.connect() as conn:
        counts = {
            tbl: int(
                conn.execute(text(f"SELECT count(*) FROM science.{tbl}")).scalar_one()
            )
            for tbl in ALL_EARTHQUAKE_TABLES
        }
        snapshot_canonical_counts = {
            row[0]: int(row[1])
            for row in conn.execute(
                text(
                    """
                    SELECT rr.snapshot_label, count(c.id)
                    FROM science.earthquake_reconciliation_runs rr
                    LEFT JOIN science.canonical_earthquake_events c
                      ON c.reconciliation_run_id = rr.id
                    GROUP BY rr.snapshot_label
                    ORDER BY rr.snapshot_label
                    """
                )
            )
        }
        content_checksums = compute_content_checksums(conn)
        db_size_bytes = int(
            conn.execute(
                text("SELECT pg_database_size(current_database())")
            ).scalar_one()
        )
        sample_prov = conn.execute(
            text(
                "SELECT provider, provider_event_id FROM science.earthquake_provider_records "
                "ORDER BY origin_time DESC LIMIT 1"
            )
        ).first()

    report["domains"]["eq6_aftershocks_and_hazard"] = {
        "gk": p_gk,
        "zbz": p_zbz,
        "sequences": seq_reports,
        "gmm_scenarios": gmm_reports,
        "eshm20": p_eshm,
        "hazard_curves": len(curves),
    }
    report["db_table_counts"] = counts
    report["snapshot_canonical_counts"] = snapshot_canonical_counts
    report["content_checksums"] = content_checksums
    report["db_size_mib"] = round(db_size_bytes / (1024 * 1024), 2)
    report["sample_ids"] = {
        "aegean_canonical_event_id": str(
            rec_aeg.canonical_events[0].canonical_event_id
        ),
        "mugla_v2_canonical_event_id": str(
            rec_mug_v2.canonical_events[0].canonical_event_id
        ),
        "provider_sample_provider": str(sample_prov[0]) if sample_prov else "emsc",
        "provider_sample_event_id": str(sample_prov[1]) if sample_prov else "",
        "fault_segment_id": str(segments[0].segment_id),
        "analysis_run_id": str(eq4_mug_v2.run_id),
        "clustering_run_id": str(st_aeg.run_id),
        "cluster_id": str(st_aeg.clusters[0].cluster_id) if st_aeg.clusters else None,
        "sequence_id": sample_sequence_id,
    }
    report["elapsed_seconds"] = round(time.monotonic() - t0, 2)
    engine.dispose()
    return report


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Import ALL real earthquake scientific archives into isolated PostGIS DB"
    )
    parser.add_argument("--database-url", required=True)
    parser.add_argument(
        "--archive-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "research" / "earthquake",
    )
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--export-bundle", type=Path, default=None)
    parser.add_argument("--from-bundle", type=Path, default=None)
    args = parser.parse_args()
    res = run_import(
        args.database_url,
        args.archive_dir,
        export_bundle_path=args.export_bundle,
        from_bundle_path=args.from_bundle,
    )
    out = json.dumps(res, indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(out, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
