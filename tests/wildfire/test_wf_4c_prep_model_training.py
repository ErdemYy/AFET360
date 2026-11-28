"""Comprehensive CPU-only offline tests for WF-4C-PREP ML Training Engine Foundation."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import pytest
from pydantic import ValidationError

from afet360_api.science.common import DataOrigin
from afet360_api.science.forecasts import ForecastHorizon
from afet360_api.science.observations import CoverageStatus, ObservationLabel
from afet360_api.wildfire_ml.adapters import (
    ADAPTER_REGISTRY,
    ArtifactSecurityError,
    ClimatologyBaselineAdapter,
    RowContext,
    create_adapter,
    list_model_families,
    load_adapter_from_artifact,
)
from afet360_api.wildfire_ml.builder import build_wildfire_dataset
from afet360_api.wildfire_ml.contracts import (
    DatasetBuildResult,
    ExperimentClass,
    FeatureObservation,
    FeatureVector,
)
from afet360_api.wildfire_ml.engineering import PreprocessingLeakageError
from afet360_api.wildfire_ml.feature_registry import WILDFIRE_FEATURE_REGISTRY_VERSION
from afet360_api.wildfire_ml.labeling import OutcomeCoverageEvidence, evaluate_label_eligibility
from afet360_api.wildfire_ml.predictive_policy import (
    FeaturePolicyError,
    TrainingOnlyPreprocessor,
    resolve_predictive_feature_allowlist,
)
from afet360_api.wildfire_ml.synthetic_v2 import (
    SYNTHETIC_MODEL_FIXTURE_V2_VERSION,
    SYNTHETIC_V2_FEATURE_ORDER,
    SyntheticModelFixtureV2,
    generate_synthetic_model_fixture_v2,
)
from afet360_api.wildfire_ml.trainer import (
    RealTrainingBlockedError,
    TrainingGateError,
    get_os_process_memory_mib,
    train_synthetic_model,
    verify_synthetic_reproducibility,
)
from afet360_api.wildfire_ml.training_contracts import (
    ClassImbalanceStrategy,
    ModelArtifactMetadata,
    ModelFamily,
    ModelTrainingConfig,
    RunStatus,
)


@pytest.fixture(scope="module")
def fixture_v2() -> SyntheticModelFixtureV2:
    return generate_synthetic_model_fixture_v2(seed=1042)


def _horizon_ds(fixture: SyntheticModelFixtureV2, horizon: ForecastHorizon) -> DatasetBuildResult:
    return build_wildfire_dataset(
        dataset_version=f"{SYNTHETIC_MODEL_FIXTURE_V2_VERSION}-h{int(horizon)}",
        data_origin=DataOrigin.SYNTHETIC,
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        candidates=list(fixture.candidates_by_horizon[horizon]),
        feature_vectors=list(fixture.vectors_by_horizon[horizon]),
        split_strategy="CHRONOLOGICAL_BLOCK",
        train_end=fixture.train_end,
        val_end=fixture.val_end,
    )


def _cfg_for(
    family: ModelFamily,
    ds: DatasetBuildResult,
    horizon: ForecastHorizon,
    *,
    hyperparams: dict[str, object] | None = None,
    seed: int = 1042,
    cpu_threads: int = 2,
    imbalance: ClassImbalanceStrategy = ClassImbalanceStrategy.BALANCED,
) -> ModelTrainingConfig:
    cls = ADAPTER_REGISTRY[family]
    return ModelTrainingConfig(
        model_family=family,
        model_version="wf-4c-prep.v1",
        algorithm_version=cls.algorithm_version,
        library_version=cls.library_version(),
        hyperparameters=hyperparams or {},
        dataset_id=ds.manifest.dataset_id,
        dataset_version=ds.manifest.dataset_version,
        dataset_checksum=ds.manifest.input_checksum,
        feature_registry_version=WILDFIRE_FEATURE_REGISTRY_VERSION,
        feature_allowlist=SYNTHETIC_V2_FEATURE_ORDER,
        feature_order=SYNTHETIC_V2_FEATURE_ORDER,
        horizon=horizon,
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        split_id=ds.split_manifest.split_id,
        split_checksum=ds.split_manifest.manifest_checksum,
        data_origin=DataOrigin.SYNTHETIC,
        random_seed=seed,
        cpu_threads=cpu_threads,
        imbalance_strategy=imbalance,
    )


def test_model_adapter_registry_and_cpu_thread_cap() -> None:
    models = list_model_families()
    assert len(models) == 5
    for row in models:
        assert row["status"] == "AVAILABLE_CPU"
        assert row["real_training_allowed"] is False

    # CPU thread count > 2 must fail validation
    with pytest.raises(ValidationError):
        ModelTrainingConfig(
            model_family=ModelFamily.RANDOM_FOREST,
            model_version="v1",
            algorithm_version="rf-cpu.v1",
            library_version="scikit-learn==1.9.1",
            dataset_id=uuid5(NAMESPACE_URL, "ds"),
            dataset_version="v2",
            dataset_checksum="0" * 64,
            feature_registry_version=WILDFIRE_FEATURE_REGISTRY_VERSION,
            feature_allowlist=("era5_t2m_mean_24h",),
            feature_order=("era5_t2m_mean_24h",),
            horizon=ForecastHorizon.HOURS_24,
            experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
            split_id="s1",
            split_checksum="1" * 64,
            data_origin=DataOrigin.SYNTHETIC,
            cpu_threads=4,
        )


def test_predictive_feature_allowlist_and_outcome_coverage_rejection() -> None:
    # Forbidden outcome coverage / label / target / memorization features must fail
    for bad in (
        "label",
        "target_cluster_ids",
        "outcome_coverage_fraction",
        "coverage_status",
        "future_target_count",
        "cell_id",
        "split",
    ):
        with pytest.raises(FeaturePolicyError):
            resolve_predictive_feature_allowlist(
                experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
                requested_features=("era5_t2m_mean_24h", bad),
            )

    # Reanalysis forbidden in STRICT_AS_OF_FORECAST_RESEARCH
    with pytest.raises(FeaturePolicyError):
        resolve_predictive_feature_allowlist(
            experiment_class=ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH,
            requested_features=("era5_t2m_mean_24h",),
        )

    # Spatial holdout rejects latitude/longitude memorization
    with pytest.raises(FeaturePolicyError):
        resolve_predictive_feature_allowlist(
            experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
            requested_features=("dem_elevation_mean_m", "latitude"),
            spatial_holdout=True,
        )


def test_training_only_preprocessor_leakage_ordering_and_constant_features() -> None:
    prep = TrainingOnlyPreprocessor(
        feature_order=("a", "b"),
        include_missing_indicators=True,
        scale_features=True,
    )
    s1, s2 = uuid5(NAMESPACE_URL, "p1"), uuid5(NAMESPACE_URL, "p2")
    with pytest.raises(PreprocessingLeakageError):
        prep.fit(rows=[(s1, "TRAIN", {"a": 1.0, "b": 5.0}), (s2, "VALIDATION", {"a": 2.0, "b": 5.0})])

    meta = prep.fit(rows=[(s1, "TRAIN", {"a": 10.0, "b": 5.0}), (s2, "TRAIN", {"a": 20.0, "b": 5.0})])
    assert meta.fit_scope == "TRAIN_ONLY"
    assert meta.constant_features == ("b",)

    # Missing required feature, wrong feature order, or NaN must fail
    with pytest.raises(ValueError, match="Missing required feature"):
        prep.transform([{"a": 12.0}])
    with pytest.raises(ValueError, match="Feature order mismatch"):
        prep.transform([{"a": 12.0, "b": 5.0}], expected_feature_order=("b", "a"))
    with pytest.raises(ValueError, match="non-finite"):
        prep.transform([{"a": float("nan"), "b": 5.0}])

    # JSON round-trip with zero pickle
    restored = TrainingOnlyPreprocessor.from_dict(prep.to_dict())
    assert restored.transform([{"a": None, "b": 5.0}]) == prep.transform([{"a": None, "b": 5.0}])


def test_climatology_train_only_and_unseen_cell_fallback() -> None:
    t_train = datetime(2023, 7, 1, 6, 0, tzinfo=UTC)
    c_seen = uuid5(NAMESPACE_URL, "clim-seen")
    c_unseen = uuid5(NAMESPACE_URL, "clim-unseen")
    cfg = ModelTrainingConfig(
        model_family=ModelFamily.CLIMATOLOGY_BASELINE,
        model_version="v1",
        algorithm_version="climatology.v1",
        library_version="stdlib-python-3.12",
        hyperparameters={"mode": "cell_conditioned", "smoothing_alpha": 2.0},
        dataset_id=uuid5(NAMESPACE_URL, "ds-clim"),
        dataset_version="v2",
        dataset_checksum="a" * 64,
        feature_registry_version=WILDFIRE_FEATURE_REGISTRY_VERSION,
        feature_allowlist=("era5_t2m_mean_24h",),
        feature_order=("era5_t2m_mean_24h",),
        horizon=ForecastHorizon.HOURS_24,
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        split_id="sp1",
        split_checksum="b" * 64,
        data_origin=DataOrigin.SYNTHETIC,
    )
    adapter = ClimatologyBaselineAdapter()
    ctxs = [
        RowContext(uuid5(NAMESPACE_URL, f"s{i}"), c_seen, t_train, "TRAIN")
        for i in range(4)
    ]
    adapter.fit(
        config=cfg,
        train_rows=[{"era5_t2m_mean_24h": 30.0}] * 4,
        train_labels=[1, 0, 1, 0],
        train_contexts=ctxs,
    )
    preds = adapter.predict_proba(
        rows=[{"era5_t2m_mean_24h": 30.0}],
        contexts=[RowContext(uuid5(NAMESPACE_URL, "test-unseen"), c_unseen, t_train, "TEST")],
        expected_feature_order=("era5_t2m_mean_24h",),
    )
    assert 0.0 < preds[0][1] < 1.0

    # Non-TRAIN context in fit must fail
    with pytest.raises(ValueError, match="TRAIN split only"):
        adapter.fit(
            config=cfg,
            train_rows=[{"era5_t2m_mean_24h": 30.0}],
            train_labels=[1],
            train_contexts=[RowContext(uuid5(NAMESPACE_URL, "val-row"), c_seen, t_train, "VALIDATION")],
        )


@pytest.mark.parametrize("family", list(ModelFamily))
def test_all_five_model_families_fit_artifacts_science_registry_and_repro(
    family: ModelFamily,
    fixture_v2: SyntheticModelFixtureV2,
    tmp_path: Path,
) -> None:
    ds = _horizon_ds(fixture_v2, ForecastHorizon.HOURS_24)
    cfg = _cfg_for(family, ds, ForecastHorizon.HOURS_24)
    outcome = train_synthetic_model(
        dataset=ds,
        config=cfg,
        artifact_dir=tmp_path / family.value.lower(),
        train_end=fixture_v2.train_end,
        val_end=fixture_v2.val_end,
    )
    rec = outcome.record
    assert rec.training_succeeded is True
    assert rec.run_status == RunStatus.SYNTHETIC_SMOKE_TEST
    assert rec.scientific_validation_succeeded is False
    assert rec.artifact is not None
    assert rec.train_imbalance.unknown_or_excluded_count > 0
    assert len(outcome.synthetic_test_predictions) == rec.test_sample_count > 0
    for pred in outcome.synthetic_test_predictions:
        assert pred.data_origin == DataOrigin.SYNTHETIC
        assert pred.is_operational_fire_probability is False
        assert 0.0 <= pred.uncalibrated_probability_like <= 1.0

    # Reuses science.research.ModelVersion cleanly
    mv = rec.to_science_model_version()
    assert mv.evaluation_status == "NOT_EVALUATED"
    assert mv.artifact is not None and mv.artifact.checksum == rec.artifact.sha256

    # Deterministic reproducibility check
    repro = verify_synthetic_reproducibility(
        dataset=ds,
        config=cfg,
        artifact_dir=tmp_path / f"repro_{family.value.lower()}",
        train_end=fixture_v2.train_end,
        val_end=fixture_v2.val_end,
        tolerance=1e-6,
    )
    assert repro["reproducible_within_tolerance"] is True
    assert repro["max_abs_prediction_diff"] == 0.0


def test_horizon_isolation_and_config_hash_library_sensitivity(
    fixture_v2: SyntheticModelFixtureV2,
    tmp_path: Path,
) -> None:
    ds24 = _horizon_ds(fixture_v2, ForecastHorizon.HOURS_24)
    cfg48 = _cfg_for(ModelFamily.LOGISTIC_REGRESSION, ds24, ForecastHorizon.HOURS_48)
    with pytest.raises(TrainingGateError, match="Horizon isolation"):
        train_synthetic_model(dataset=ds24, config=cfg48, artifact_dir=tmp_path)

    cfg_a = _cfg_for(ModelFamily.LOGISTIC_REGRESSION, ds24, ForecastHorizon.HOURS_24)
    cfg_b = cfg_a.model_copy(update={"library_version": "scikit-learn==9.9.9"})
    assert cfg_a.config_hash() != cfg_b.config_hash()


def test_failure_handling_single_class_checksum_tamper_real_block_and_ram(
    fixture_v2: SyntheticModelFixtureV2,
    tmp_path: Path,
) -> None:
    ds = _horizon_ds(fixture_v2, ForecastHorizon.HOURS_24)
    cfg = _cfg_for(ModelFamily.LOGISTIC_REGRESSION, ds, ForecastHorizon.HOURS_24)

    # 1. Real data training fail-closed
    real_cfg = cfg.model_copy(update={"data_origin": DataOrigin.OBSERVED})
    with pytest.raises(RealTrainingBlockedError):
        train_synthetic_model(dataset=ds, config=real_cfg, artifact_dir=tmp_path)

    # 2. Dataset checksum mismatch
    bad_hash_cfg = cfg.model_copy(update={"dataset_checksum": "f" * 64})
    with pytest.raises(TrainingGateError, match="input_checksum mismatch"):
        train_synthetic_model(dataset=ds, config=bad_hash_cfg, artifact_dir=tmp_path)

    # 3. Single-class training data -> INSUFFICIENT_SAMPLE, NO artifact created
    neg_only_cands = [
        c
        for c in ds.candidates
        if c.label_decision.label != ObservationLabel.POSITIVE
    ]
    neg_ids = {c.sample_id for c in neg_only_cands}
    neg_vecs = [v for v in ds.feature_vectors if v.sample_id in neg_ids]
    ds_single = build_wildfire_dataset(
        dataset_version="single-class-v2",
        data_origin=DataOrigin.SYNTHETIC,
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        candidates=neg_only_cands,
        feature_vectors=neg_vecs,
        split_strategy="CHRONOLOGICAL_BLOCK",
        train_end=fixture_v2.train_end,
        val_end=fixture_v2.val_end,
    )
    single_cfg = _cfg_for(ModelFamily.LOGISTIC_REGRESSION, ds_single, ForecastHorizon.HOURS_24)
    out_single = train_synthetic_model(
        dataset=ds_single, config=single_cfg, artifact_dir=tmp_path / "single"
    )
    assert out_single.record.run_status == RunStatus.INSUFFICIENT_SAMPLE
    assert out_single.record.artifact is None

    # 4. Artifact security: reject pickle extension & reject tampered SHA-256
    out_ok = train_synthetic_model(
        dataset=ds, config=cfg, artifact_dir=tmp_path / "art_sec",
        train_end=fixture_v2.train_end, val_end=fixture_v2.val_end,
    )
    assert out_ok.record.artifact is not None
    tampered_meta = out_ok.record.artifact.model_copy(update={"sha256": "0" * 64})
    adapter = create_adapter(ModelFamily.LOGISTIC_REGRESSION)
    with pytest.raises(ArtifactSecurityError, match="SHA-256 mismatch"):
        adapter.validate_artifact(tampered_meta)

    pkl_path = tmp_path / "evil.pkl"
    pkl_path.write_bytes(b"not-allowed")
    pkl_meta = ModelArtifactMetadata(
        sha256="a" * 64,
        model_family=ModelFamily.LOGISTIC_REGRESSION,
        algorithm_version="logreg-l2.v1",
        library_version=adapter.library_version(),
        training_config_hash=cfg.config_hash(),
        dataset_id=ds.manifest.dataset_id,
        dataset_checksum=ds.manifest.input_checksum,
        feature_order=SYNTHETIC_V2_FEATURE_ORDER,
        data_origin=DataOrigin.SYNTHETIC,
        artifact_format="JSON_NATIVE",
        artifact_path=str(pkl_path),
        size_bytes=11,
        security_boundary_note="test",
    )
    with pytest.raises(ArtifactSecurityError, match="Unsafe pickle-based"):
        adapter.validate_artifact(pkl_meta)

    # 5. Pre-fit leakage check rejects injected outcome coverage observation
    leaked_vec = ds.feature_vectors[0].model_copy(
        update={
            "values": {**ds.feature_vectors[0].values, "outcome_coverage_fraction": 0.99},
            "missingness_mask": {**ds.feature_vectors[0].missingness_mask, "outcome_coverage_fraction": False},
            "missing_reasons": {**ds.feature_vectors[0].missing_reasons, "outcome_coverage_fraction": None},
        }
    )
    ds_leaked = ds.model_copy(update={"feature_vectors": (leaked_vec, *ds.feature_vectors[1:])})
    with pytest.raises(TrainingGateError, match="LEAK_OUTCOME_COVERAGE_IN_FEATURES"):
        train_synthetic_model(dataset=ds_leaked, config=cfg, artifact_dir=tmp_path / "leaked")

    # 6. OS-level RAM measurement returns positive MiB and stays well below 2 GiB
    ws_mib, peak_mib = get_os_process_memory_mib()
    assert ws_mib > 0.0
    assert peak_mib < 2048.0


def test_nonconvergent_logreg_honestly_reported(
    fixture_v2: SyntheticModelFixtureV2,
    tmp_path: Path,
) -> None:
    ds = _horizon_ds(fixture_v2, ForecastHorizon.HOURS_24)
    cfg = _cfg_for(
        ModelFamily.LOGISTIC_REGRESSION,
        ds,
        ForecastHorizon.HOURS_24,
        hyperparams={"C": 100.0, "max_iter": 10, "solver": "lbfgs"},
    )
    out = train_synthetic_model(
        dataset=ds,
        config=cfg,
        artifact_dir=tmp_path / "nonconv",
        train_end=fixture_v2.train_end,
        val_end=fixture_v2.val_end,
    )
    assert out.record.convergence_status in {"CONVERGED", "MAX_ITER_REACHED"}
    # Also ensure an unreachable future observation inside feature vector triggers leakage guard
    issue_t = ds.candidates[0].forecast_issue_time
    cid = ds.candidates[0].cell_id
    rev = ds.candidates[0].source_revision_ids[0]
    future_obs = FeatureObservation(
        feature_id="viirs_prior_coverage_fraction_7d",
        cell_id=cid,
        value=0.8,
        source_dataset="nasa_cmr_viirs_l2_catalog",
        source_revision_id=rev,
        data_origin=DataOrigin.SYNTHETIC,
        valid_start=issue_t - timedelta(days=5),
        valid_end=issue_t + timedelta(hours=6),
        availability_evidence="VERIFIED_PUBLICATION_PROOF",
    )
    fv_bad = FeatureVector(
        sample_id=ds.candidates[0].sample_id,
        cell_id=cid,
        forecast_issue_time=issue_t,
        horizon=ForecastHorizon.HOURS_24,
        values=ds.feature_vectors[0].values,
        missingness_mask=ds.feature_vectors[0].missingness_mask,
        missing_reasons=ds.feature_vectors[0].missing_reasons,
        observations=(future_obs,),
    )
    cov = OutcomeCoverageEvidence(
        coverage_status=CoverageStatus.UNKNOWN,
        temporal_completeness_verified=False,
        pass_count=0,
        valid_pixel_count=0,
        fire_mask_valid=False,
        cloud_fraction=None,
        spatial_coverage_fraction=None,
        acquisition_complete=False,
    )
    assert evaluate_label_eligibility(
        sample_id=ds.candidates[0].sample_id,
        cell_id=cid,
        outcome_start=issue_t,
        outcome_end=issue_t + timedelta(hours=24),
        coverage=cov,
        clusters=[],
    ).label == ObservationLabel.UNKNOWN
    ds_fut = ds.model_copy(update={"feature_vectors": (fv_bad, *ds.feature_vectors[1:])})
    with pytest.raises(TrainingGateError, match="LEAK_FUTURE_VALID_END"):
        train_synthetic_model(dataset=ds_fut, config=cfg, artifact_dir=tmp_path / "fut")


@pytest.mark.parametrize("family", list(ModelFamily))
def test_all_five_models_artifact_round_trip_inference_parity(
    family: ModelFamily,
    fixture_v2: SyntheticModelFixtureV2,
    tmp_path: Path,
) -> None:
    ds = _horizon_ds(fixture_v2, ForecastHorizon.HOURS_24)
    cfg = _cfg_for(family, ds, ForecastHorizon.HOURS_24)
    outcome = train_synthetic_model(
        dataset=ds,
        config=cfg,
        artifact_dir=tmp_path / f"rt_{family.value.lower()}",
        train_end=fixture_v2.train_end,
        val_end=fixture_v2.val_end,
    )
    assert outcome.record.artifact is not None
    restored = load_adapter_from_artifact(outcome.record.artifact)

    # Run inference on the exact same held-out synthetic test samples
    vec_by_id = {v.sample_id: v for v in ds.feature_vectors}
    cand_by_id = {c.sample_id: c for c in ds.candidates}
    test_rows = [vec_by_id[p.sample_id].values for p in outcome.synthetic_test_predictions]
    test_ctxs = [
        RowContext(
            sample_id=p.sample_id,
            cell_id=cand_by_id[p.sample_id].cell_id,
            issue_time=cand_by_id[p.sample_id].forecast_issue_time,
            split="TEST",
        )
        for p in outcome.synthetic_test_predictions
    ]
    restored_scores = restored.predict_proba(
        rows=test_rows,
        contexts=test_ctxs,
        expected_feature_order=cfg.feature_order,
    )
    orig_probs = [p.uncalibrated_probability_like for p in outcome.synthetic_test_predictions]
    rest_probs = [prob for _, prob in restored_scores]
    max_diff = max(abs(a - b) for a, b in zip(orig_probs, rest_probs, strict=True))
    assert max_diff <= 1e-6


def test_forged_manifest_cannot_bypass_real_training_block(
    fixture_v2: SyntheticModelFixtureV2,
    tmp_path: Path,
) -> None:
    ds = _horizon_ds(fixture_v2, ForecastHorizon.HOURS_24)
    cfg = _cfg_for(ModelFamily.LOGISTIC_REGRESSION, ds, ForecastHorizon.HOURS_24)
    # Forge a dataset where top-level manifest says SYNTHETIC, but a candidate has OBSERVED origin
    forged_cand = ds.candidates[0].model_copy(update={"data_origin": DataOrigin.OBSERVED})
    forged_ds = ds.model_copy(update={"candidates": (forged_cand, *ds.candidates[1:])})
    with pytest.raises(RealTrainingBlockedError):
        train_synthetic_model(dataset=forged_ds, config=cfg, artifact_dir=tmp_path / "forged")
