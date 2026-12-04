"""EQ-BE1 Scientific Backend Recovery, Persistence & Protocol Regression Tests.

Covers all 20 required EQ-BE1 verification gates:
1. Exact artifact import
2. Scientific checksum mismatch
3. Run identity mismatch
4. Snapshot mismatch
5. Missing scientific payload / summary-only rejection
6. Incompatible schema
7. Duplicate import & identity conflict detection
8. Interrupted import & checkpoint resume
9. Idempotent recovery
10. Persistence across simulated restart (bundle export -> reload -> re-verify)
11. Cluster membership consistency
12. Noise membership consistency
13. Samos 184/186 sample discrepancy & collision-free v2 cohort identity
14. Training/holdout separation & chronological leakage guard
15. Boundary event semantics ([0.1, 30] train vs (30, 90] eval)
16. Invalid / supercritical ETAS preservation
17. GMM distance metric mismatch (R_EPI_KM fail-closed)
18. Missing GMM scenario parameter / unverified rupture fail-closed
19. Source rights enforcement (ISC raw fail-closed)
20. Restricted data public serving fail-closed
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

import pytest

from afet360_api.earthquake.aftershocks import (
    assert_no_chronological_leakage,
    build_reference_sequence,
    evaluate_models_chronologically,
)
from afet360_api.earthquake.clustering import haversine_km_scalar, run_st_dbscan
from afet360_api.earthquake.contracts import (
    EarthquakeProviderRecord,
    ReviewStatus,
    RightsStatus,
)
from afet360_api.earthquake.hazard import (
    build_historical_gmm_scenario,
    evaluate_akkar2014_pga,
)
from afet360_api.earthquake.recovery import (
    RECOVERY_BUNDLE_SCHEMA_VERSION,
    IdentityConflictError,
    IncompatibleSchemaError,
    MissingScientificPayloadError,
    RestorableArtifactEnvelope,
    RunIdentityMismatchError,
    ScientificChecksumMismatchError,
    SnapshotMismatchError,
    SourceRightsBlockedError,
    build_archive_bundle,
    build_artifact_envelope,
    compute_canonical_sha256,
    export_archive_bundle,
    load_archive_bundle,
    validate_archive_bundle,
    validate_artifact_envelope,
)
from afet360_api.earthquake.seismicity import AnalysisEvent
from afet360_api.earthquake.storage import may_persist_record


def _make_sample_gmm_envelope() -> RestorableArtifactEnvelope:
    gmm = build_historical_gmm_scenario(
        scenario_key="bodrum_rock_test",
        reference_event_label="2017-07-20 Bodrum-Kos Mw 6.6 (Illustrative Parametric R_JB, Vs30=800 m/s)",
        source_provenance="eq4-mugla-offshore-lowmag-v2",
        mw=6.6,
        style_of_faulting="NORMAL",
        rupture_geometry_verified=True,
        is_illustrative_parametric_distances=True,
        site_rjb_distances_km=[("R_JB_15km", 15.0), ("R_JB_30km", 30.0)],
    )
    return build_artifact_envelope(
        artifact_type="HAZARD_RECORD",
        run_id=gmm.scenario_id,
        method_version=gmm.gmm_version,
        snapshot_label=gmm.source_provenance,
        aoi_code="eq-aoi-mugla-offshore-v1",
        exact_input_identities=("eq4-mugla-offshore-lowmag-v2",),
        parameters={
            "record_type": "GROUND_MOTION_SCENARIO",
            "record_key": gmm.scenario_key,
        },
        output_checksum=gmm.input_checksum,
        payload=gmm.model_dump(mode="json"),
        provenance="eq_be1:test_exact",
        recovery_mode="EXACT_ARTIFACT_RECOVERY",
    )


def _make_sample_eval_envelope() -> RestorableArtifactEnvelope:
    ev_id = uuid4()
    payload = {
        "evaluation_id": str(ev_id),
        "sequence_key": "2020_Samos_Izmir_M3.5_R70km_v2",
        "snapshot_label": "eq2-aegean-v1",
        "algorithm_version": "eq6.evaluation.chronological.v1",
        "evaluation_mode": "RETROSPECTIVE_CHRONOLOGICAL_HOLDOUT",
        "etas_evaluation_semantics": "CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD",
        "fixed_origin_multistep_forecast": False,
        "train_window_days": [0.1, 30.0],
        "eval_window_days": [30.0, 90.0],
        "mc_threshold": 3.5,
        "train_event_count": 132,
        "eval_event_count": 14,
        "poisson_eval_ll": -244.0937,
        "omori_eval_ll": -40.5812,
        "etas_eval_ll": None,
        "omori_igpe_vs_poisson": 14.5366,
        "etas_igpe_vs_poisson": None,
        "best_model_by_ll": "OMORI_UTSU",
        "limitations": "Retrospective chronological holdout (as_of_eligible=false).",
        "input_checksum": "a" * 64,
        "research_only": True,
        "official_warning": False,
        "official_early_warning": False,
        "as_of_eligible": False,
        "deterministic_earthquake_prediction": False,
    }
    return build_artifact_envelope(
        artifact_type="MODEL_EVALUATION",
        run_id=ev_id,
        method_version="eq6.evaluation.chronological.v1",
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        exact_input_identities=("eq2-aegean-v1", "2020_Samos_Izmir_M3.5_R70km_v2"),
        parameters={"train_window_days": [0.1, 30.0], "eval_window_days": [30.0, 90.0]},
        output_checksum="a" * 64,
        payload=payload,
        provenance="eq_be1:test_eval",
    )


def test_exact_artifact_bundle_export_load_and_idempotency(tmp_path: Path) -> None:
    """Gates 1, 9, 10: Exact artifact export, disk reload (restart persistence), and SHA verification."""
    env_gmm = _make_sample_gmm_envelope()
    env_eval = _make_sample_eval_envelope()
    bundle = build_archive_bundle([env_gmm, env_eval], git_head="test_head")
    validate_archive_bundle(bundle)

    out_path = tmp_path / "eq_be1_bundle.json"
    file_sha = export_archive_bundle(bundle, out_path)
    assert len(file_sha) == 64

    reloaded = load_archive_bundle(out_path)
    assert reloaded.bundle_id == bundle.bundle_id
    assert reloaded.bundle_sha256 == bundle.bundle_sha256
    assert len(reloaded.artifacts) == 2
    assert reloaded.schema_version == RECOVERY_BUNDLE_SCHEMA_VERSION


def test_scientific_checksum_mismatch_rejected() -> None:
    """Gate 2: Mutating any scientific payload value without matching SHA-256 fails closed."""
    env = _make_sample_gmm_envelope()
    tampered_payload = dict(env.payload)
    tampered_payload["moment_magnitude_mw"] = 7.5
    bad_env = env.model_copy(update={"payload": tampered_payload})
    with pytest.raises(ScientificChecksumMismatchError):
        validate_artifact_envelope(bad_env)


def test_run_identity_mismatch_rejected() -> None:
    """Gate 3: Envelope run_id disagreeing with payload ID fails closed."""
    env = _make_sample_eval_envelope()
    wrong_meta = env.metadata.model_copy(update={"run_id": uuid4()})
    bad_env = env.model_copy(update={"metadata": wrong_meta})
    with pytest.raises(RunIdentityMismatchError):
        validate_artifact_envelope(bad_env)


def test_snapshot_mismatch_rejected() -> None:
    """Gate 4: Snapshot label mismatch against payload or expected snapshot fails closed."""
    env = _make_sample_eval_envelope()
    with pytest.raises(SnapshotMismatchError):
        validate_artifact_envelope(
            env, expected_snapshot="eq4-mugla-offshore-lowmag-v2"
        )

    wrong_meta = env.metadata.model_copy(
        update={"snapshot_label": "eq4-mugla-offshore-lowmag-v1"}
    )
    bad_env = env.model_copy(update={"metadata": wrong_meta})
    with pytest.raises(SnapshotMismatchError):
        validate_artifact_envelope(bad_env)


def test_missing_scientific_payload_and_summary_only_rejected() -> None:
    """Gate 5: Summary-only or empty payload artifacts are rejected fail-closed."""
    env = _make_sample_eval_envelope()
    summary_only = env.model_copy(update={"is_summary_only": True})
    with pytest.raises(MissingScientificPayloadError):
        validate_artifact_envelope(summary_only)

    empty_payload = env.model_copy(
        update={"payload": {}, "payload_sha256": compute_canonical_sha256({})}
    )
    with pytest.raises(MissingScientificPayloadError):
        validate_artifact_envelope(empty_payload)


def test_incompatible_schema_rejected(tmp_path: Path) -> None:
    """Gate 6: Legacy or incompatible schema versions fail closed."""
    env = _make_sample_eval_envelope()
    old_meta = env.metadata.model_copy(update={"schema_version": "eq6.legacy.v0"})
    bad_env = env.model_copy(update={"metadata": old_meta})
    with pytest.raises(IncompatibleSchemaError):
        validate_artifact_envelope(bad_env)

    # Also test legacy EQ-6 evaluation missing etas_evaluation_semantics
    legacy_payload = dict(env.payload)
    legacy_payload.pop("etas_evaluation_semantics")
    legacy_env = env.model_copy(
        update={
            "payload": legacy_payload,
            "payload_sha256": compute_canonical_sha256(legacy_payload),
        }
    )
    with pytest.raises(IncompatibleSchemaError):
        validate_artifact_envelope(legacy_env)

    bad_bundle = tmp_path / "bad_bundle.json"
    bad_bundle.write_text('{"schema_version": "legacy.v0"}', encoding="utf-8")
    with pytest.raises(IncompatibleSchemaError):
        load_archive_bundle(bad_bundle)


def test_duplicate_and_conflicting_identity_detection() -> None:
    """Gate 7: Conflicting artifacts sharing the same run_id with different payload fail closed."""
    env1 = _make_sample_eval_envelope()
    alt_payload = dict(env1.payload)
    alt_payload["eval_event_count"] = 15
    env2 = env1.model_copy(
        update={
            "payload": alt_payload,
            "payload_sha256": compute_canonical_sha256(alt_payload),
        }
    )
    bundle = build_archive_bundle([env1, env2], git_head="conflict_test")
    with pytest.raises(IdentityConflictError):
        validate_archive_bundle(bundle)


def test_interrupted_import_checkpoint_and_resume(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Gate 8: Interrupted import writes checkpoint and resumes cleanly on retry."""
    from unittest.mock import MagicMock

    from afet360_api.earthquake import recovery as rec_mod

    env1 = _make_sample_gmm_envelope()
    env2 = _make_sample_eval_envelope()
    bundle = build_archive_bundle([env1, env2], git_head="interrupt_test")
    cp_path = tmp_path / "import_checkpoint.json"

    # Mock DB connection & persistence to deterministically verify savepoint + checkpoint resume
    persisted: dict[UUID, str] = {}
    fake_conn = MagicMock()
    fake_conn.begin_nested.return_value.__enter__ = MagicMock(return_value=None)
    fake_conn.begin_nested.return_value.__exit__ = MagicMock(return_value=False)

    def fake_check(_conn: object, env: RestorableArtifactEnvelope) -> bool:
        return env.metadata.run_id in persisted

    def fake_persist(
        _conn: object, env: RestorableArtifactEnvelope
    ) -> dict[str, object]:
        persisted[env.metadata.run_id] = env.payload_sha256
        return {"id": str(env.metadata.run_id), "replayed": False}

    monkeypatch.setattr(rec_mod, "_check_existing_db_conflict", fake_check)
    monkeypatch.setattr(rec_mod, "_persist_single_artifact", fake_persist)

    # First attempt interrupted after 1 artifact
    with pytest.raises(RuntimeError, match="Simulated import interruption"):
        rec_mod.import_archive_bundle(
            fake_conn, bundle, checkpoint_path=cp_path, interrupt_after_count=1
        )
    assert cp_path.exists()
    assert len(persisted) == 1

    # Second attempt resumes cleanly: 1 replayed, 1 inserted
    res = rec_mod.import_archive_bundle(fake_conn, bundle, checkpoint_path=cp_path)
    assert res["inserted"] == 1
    assert res["replayed"] == 1
    assert len(persisted) == 2

    # Third attempt is 100% idempotent: 0 inserted, 2 replayed
    res2 = rec_mod.import_archive_bundle(fake_conn, bundle, checkpoint_path=cp_path)
    assert res2["inserted"] == 0
    assert res2["replayed"] == 2


def test_cluster_membership_and_noise_consistency() -> None:
    """Gates 11 & 12: Cluster count, total membership, duplicate prevention, and noise count."""
    base_t = datetime(2020, 1, 1, tzinfo=UTC)
    events: list[AnalysisEvent] = []
    # Tight cluster of 10 events + 3 isolated noise events
    for i in range(10):
        events.append(
            AnalysisEvent(
                event_id=str(uuid4()),
                provider="emsc",
                origin_time=base_t + timedelta(hours=i),
                latitude=37.0 + i * 0.005,
                longitude=27.0 + i * 0.005,
                depth_km=10.0,
                depth_fixed=False,
                magnitude=3.6,
                magnitude_type="ML",
            )
        )
    for j in range(3):
        events.append(
            AnalysisEvent(
                event_id=str(uuid4()),
                provider="emsc",
                origin_time=base_t + timedelta(days=90 + j * 40),
                latitude=39.5 + j * 0.8,
                longitude=25.0 + j * 0.8,
                depth_km=12.0,
                depth_fixed=False,
                magnitude=3.8,
                magnitude_type="ML",
            )
        )

    run = run_st_dbscan(
        events,
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        provider_cohort="canonical_all",
        magnitude_threshold=3.5,
        mc_status="ACQUISITION_FLOOR_CENSORED",
        spatial_eps_km=25.0,
        temporal_eps_hours=336.0,
        min_samples=5,
    )
    assert run.event_count == 13
    assert run.cluster_count == 1
    assert run.noise_count == 3
    assert len(run.memberships) == 13
    assert sum(1 for m in run.memberships if m.is_noise) == 3

    env = build_artifact_envelope(
        artifact_type="CLUSTERING_RUN",
        run_id=run.run_id,
        method_version=run.configuration.algorithm_version,
        snapshot_label=run.snapshot_label,
        aoi_code=run.aoi_code,
        exact_input_identities=("eq2-aegean-v1",),
        parameters=run.configuration.model_dump(mode="json"),
        output_checksum=run.output_checksum,
        payload=run.model_dump(mode="json"),
        provenance="eq_be1:test_cluster",
    )
    validate_artifact_envelope(env)

    # Tamper noise count -> must fail closed
    bad_pl = dict(env.payload)
    bad_pl["noise_count"] = 2
    bad_env = env.model_copy(
        update={"payload": bad_pl, "payload_sha256": compute_canonical_sha256(bad_pl)}
    )
    with pytest.raises(ScientificChecksumMismatchError):
        validate_artifact_envelope(bad_env)


def test_samos_184_186_discrepancy_and_versioned_cohort_identity() -> None:
    """Gate 13: Reproduces the exact 60 km vs 70 km Samos boundary and collision-free v2 ID."""
    ms_time = datetime(2020, 10, 30, 11, 51, 27, tzinfo=UTC)
    ms = AnalysisEvent(
        event_id="6a9bd4ed-02b3-5326-82a6-5f6370d407c6",
        provider="isc",
        origin_time=ms_time,
        latitude=37.9051,
        longitude=26.7559,
        depth_km=12.0,
        depth_fixed=False,
        magnitude=6.99,
        magnitude_type="MW",
    )
    # Exact 2 Samos boundary events at 60.29 km and 61.19 km from mainshock
    ev_inside = AnalysisEvent(
        event_id="00000000-0000-4000-8000-000000000001",
        provider="emsc",
        origin_time=ms_time + timedelta(days=1.0),
        latitude=37.95,
        longitude=26.80,
        depth_km=10.0,
        depth_fixed=False,
        magnitude=4.1,
        magnitude_type="ML",
    )
    ev_boundary_1 = AnalysisEvent(
        event_id="f9d74226-7474-5060-b4da-14b4ce640744",
        provider="emsc",
        origin_time=datetime(2020, 11, 2, 7, 57, 6, tzinfo=UTC),
        latitude=38.15,
        longitude=27.37,
        depth_km=5.0,
        depth_fixed=False,
        magnitude=3.7,
        magnitude_type="ml",
    )
    ev_boundary_2 = AnalysisEvent(
        event_id="7a52987a-1048-5237-88ad-33aa448ea5cf",
        provider="emsc",
        origin_time=datetime(2020, 11, 6, 20, 57, 28, tzinfo=UTC),
        latitude=37.87,
        longitude=26.06,
        depth_km=1.0,
        depth_fixed=False,
        magnitude=3.9,
        magnitude_type="ml",
    )
    assert 60.0 < haversine_km_scalar(37.9051, 26.7559, 38.15, 27.37) < 70.0
    assert 60.0 < haversine_km_scalar(37.9051, 26.7559, 37.87, 26.06) < 70.0

    pool = [ms, ev_inside, ev_boundary_1, ev_boundary_2]
    seq_legacy_60, _, elig_60 = build_reference_sequence(
        pool,
        sequence_key="2020_Samos_Izmir_M3.5",
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        mainshock_time_approx=ms_time,
        mainshock_lat_approx=37.9051,
        mainshock_lon_approx=26.7559,
        spatial_radius_km=60.0,
        temporal_window_days=90.0,
        mc_threshold=3.5,
    )
    seq_v2_70, _, elig_70 = build_reference_sequence(
        pool,
        sequence_key="2020_Samos_Izmir_M3.5_R70km_v2",
        snapshot_label="eq2-aegean-v1",
        aoi_code="eq-aoi-aegean-v1",
        mainshock_time_approx=ms_time,
        mainshock_lat_approx=37.9051,
        mainshock_lon_approx=26.7559,
        spatial_radius_km=70.0,
        temporal_window_days=90.0,
        mc_threshold=3.5,
    )
    assert len(elig_60) == 1
    assert len(elig_70) == 3
    assert seq_legacy_60.sequence_id != seq_v2_70.sequence_id


def test_training_holdout_separation_boundary_and_invalid_etas() -> None:
    """Gates 14, 15, 16: Leakage guard, [0.1, 30] vs (30, 90] boundary, and supercritical/insufficient ETAS."""
    import numpy as np

    # Leakage guard rejects train > split_day or eval < split_day
    with pytest.raises(ValueError, match="Chronological leakage"):
        assert_no_chronological_leakage(
            np.array([1.0, 30.5]), np.array([31.0, 40.0]), split_day=30.0
        )
    with pytest.raises(ValueError, match="Chronological overlap"):
        assert_no_chronological_leakage(
            np.array([1.0, 29.0]), np.array([29.5, 40.0]), split_day=30.0
        )

    # Overlapping windows in bundle envelope must fail closed
    env = _make_sample_eval_envelope()
    overlap_pl = dict(env.payload)
    overlap_pl["train_window_days"] = [0.1, 35.0]
    overlap_pl["eval_window_days"] = [30.0, 90.0]
    bad_env = env.model_copy(
        update={
            "payload": overlap_pl,
            "payload_sha256": compute_canonical_sha256(overlap_pl),
        }
    )
    with pytest.raises(ScientificChecksumMismatchError):
        validate_artifact_envelope(bad_env)

    # Boundary event at exact t = 30.0 belongs to train [0.1, 30], NOT eval (30, 90]
    times = [0.0, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 30.001, 45.0, 90.0]
    mags = [6.5, 4.0, 3.8, 3.7, 3.6, 3.5, 3.6, 3.7, 3.8, 3.5]
    _, omori, etas, ev_run = evaluate_models_chronologically(
        times,
        mags,
        sequence_key="boundary_test_seq",
        snapshot_label="eq2-aegean-v1",
        train_window=(0.1, 30.0),
        eval_window=(30.0, 90.0),
        mc_threshold=3.5,
    )
    assert ev_run.train_event_count == 6  # includes t=30.0, excludes t=0.0
    assert ev_run.eval_event_count == 3  # 30.001, 45.0, 90.0
    assert (
        ev_run.etas_evaluation_semantics == "CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD"
    )
    assert ev_run.fixed_origin_multistep_forecast is False
    assert ev_run.as_of_eligible is False
    # Insufficient sample preserves fail-closed status and null ETAS LL
    assert omori.scientific_status == "INSUFFICIENT_SAMPLE"
    assert etas.scientific_status == "INSUFFICIENT_SAMPLE"
    assert ev_run.etas_eval_ll is None


def test_gmm_distance_mismatch_and_missing_scenario_parameter() -> None:
    """Gates 17 & 18: Epicentral distance substitution and unverified rupture fail closed."""
    est_epi = evaluate_akkar2014_pga(
        mw=6.6,
        distance_km=15.0,
        distance_metric="R_EPI_KM",
        style_of_faulting="NORMAL",
        vs30_m_s=800.0,
    )
    assert est_epi.applicability_status == "INSUFFICIENT_GROUND_MOTION_INPUTS"
    assert est_epi.median_pga_g is None

    unverified = build_historical_gmm_scenario(
        scenario_key="unverified_test",
        reference_event_label="Unverified rupture test",
        source_provenance="eq2-aegean-v1",
        mw=6.5,
        style_of_faulting="NORMAL",
        rupture_geometry_verified=False,
        is_illustrative_parametric_distances=True,
        site_rjb_distances_km=[("R_JB_15km", 15.0)],
    )
    assert unverified.scientific_status == "INSUFFICIENT_GROUND_MOTION_INPUTS"
    assert all(e.median_pga_g is None for e in unverified.estimates)

    # Bundle validation rejects legacy GMM missing is_illustrative_parametric_distances
    env = _make_sample_gmm_envelope()
    bad_pl = dict(env.payload)
    bad_pl.pop("is_illustrative_parametric_distances")
    bad_env = env.model_copy(
        update={"payload": bad_pl, "payload_sha256": compute_canonical_sha256(bad_pl)}
    )
    with pytest.raises(IncompatibleSchemaError):
        validate_artifact_envelope(bad_env)


def test_source_rights_and_restricted_public_serving_fail_closed() -> None:
    """Gates 19 & 20: Raw ISC blocked from DB persistence; ISC-derived blocked from public serving."""
    isc_raw = EarthquakeProviderRecord(
        provider="isc",
        product_id="isc-bulletin-text-v1",
        provider_event_id="isc-618888888",
        origin_time=datetime(2020, 10, 30, 11, 51, 27, tzinfo=UTC),
        latitude=37.9051,
        longitude=26.7559,
        depth_km=12.0,
        depth_fixed=False,
        magnitude=7.0,
        magnitude_type="MW",
        review_status=ReviewStatus.REVIEWED,
        retrieved_at=datetime(2026, 11, 27, 16, 0, 0, tzinfo=UTC),
        license_ref="https://doi.org/10.31905/D808B830",
        attribution="International Seismological Centre (ISC)",
        rights_status=RightsStatus.ACADEMIC_CITATION_REQUIRED,
    )
    assert may_persist_record(isc_raw) is False

    env = _make_sample_eval_envelope()
    # Local research validation passes
    validate_artifact_envelope(env, allow_public_serving=False)
    # Public serving of ISC-derived artifact MUST fail closed
    with pytest.raises(SourceRightsBlockedError):
        validate_artifact_envelope(env, allow_public_serving=True)

    # Mislabeling ISC-derived artifact as OPEN_WITH_ATTRIBUTION fails closed
    bad_meta = env.metadata.model_copy(
        update={"public_serving_policy": "OPEN_WITH_ATTRIBUTION"}
    )
    bad_env = env.model_copy(update={"metadata": bad_meta})
    with pytest.raises(SourceRightsBlockedError):
        validate_artifact_envelope(bad_env)
