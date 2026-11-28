"""Comprehensive offline tests for WF-4B-PREP Scientific Feature Engineering & Dataset Foundation."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import time
import tracemalloc
from uuid import NAMESPACE_URL, uuid5

import pytest
from pydantic import ValidationError

from afet360_api.science.common import DataOrigin
from afet360_api.science.forecasts import ForecastHorizon
from afet360_api.science.observations import CoverageStatus, ObservationLabel
from afet360_api.wildfire_ml.builder import (
    LeakageGateError,
    RealDatasetBlockedError,
    build_wildfire_dataset,
)
from afet360_api.wildfire_ml.contracts import (
    AggregationMethod,
    ExperimentClass,
    FeatureGroup,
    FeatureObservation,
    FeatureVector,
    MissingReason,
    ReadinessVerdict,
    SpatialAlignmentRecord,
    TrainingSampleCandidate,
)
from afet360_api.wildfire_ml.engineering import (
    WORLDCOVER_2021_PUBLISHED_AT,
    PreprocessingLeakageError,
    SeriesMixingError,
    TrainingOnlyImputer,
    Vnp13a1PixelSample,
    assert_distinct_meteorology_series,
    build_spatial_alignment_record,
    compute_circular_aspect_stats,
    compute_vnp13a1_vegetation_features,
    compute_worldcover_fractions,
    deaccumulate_era5_land_series,
    validate_gfs_lead_alignment,
)
from afet360_api.wildfire_ml.feature_registry import (
    WILDFIRE_FEATURE_REGISTRY,
    get_feature_definition,
    validate_feature_registry,
)
from afet360_api.wildfire_ml.labeling import (
    OutcomeCoverageEvidence,
    evaluate_label_eligibility,
)
from afet360_api.wildfire_ml.leakage import detect_feature_leakage, detect_split_leakage
from afet360_api.wildfire_ml.readiness import ArchiveReadinessInputs, evaluate_dataset_readiness
from afet360_api.wildfire_ml.splitting import build_chronological_split, build_spatial_holdout_split
from afet360_api.wildfire_ml.synthetic import (
    SYNTHETIC_DATASET_VERSION,
    generate_synthetic_wildfire_fixture,
)


def test_feature_registry_completeness_and_science_adapter() -> None:
    counts = validate_feature_registry()
    assert len(WILDFIRE_FEATURE_REGISTRY) >= 35
    for group in FeatureGroup:
        assert counts[group.value] >= 1
    feat = get_feature_definition("era5_t2m_mean_24h")
    sci_def = feat.to_science_feature_definition(uuid5(NAMESPACE_URL, "era5-ds"))
    assert sci_def.name == "era5_t2m_mean_24h"
    assert sci_def.unit == "degC"


def test_era5_and_era5_land_strict_separation_and_deaccumulation() -> None:
    with pytest.raises(SeriesMixingError):
        assert_distinct_meteorology_series(
            {"open_meteo_era5_reanalysis", "cds_era5_land_reanalysis"}
        )
    with pytest.raises(SeriesMixingError):
        assert_distinct_meteorology_series(
            {"open_meteo_era5_reanalysis"}, allow_unverified_lapse_rate=True
        )

    # 00:00 -> 01:00 UTC reset + negative non-reset delta must NOT be silently clipped to 0
    t0 = datetime(2020, 2, 1, 23, 0, tzinfo=UTC)
    steps = deaccumulate_era5_land_series(
        [
            (t0, 0.004),  # 23:00 UTC -> 4 mm
            (t0 + timedelta(hours=1), 0.006),  # 00:00 UTC -> +2 mm
            (t0 + timedelta(hours=2), 0.001),  # 01:00 UTC reset -> 1 mm
            (t0 + timedelta(hours=3), 0.003),  # 02:00 UTC -> +2 mm
            (t0 + timedelta(hours=4), 0.002),  # 03:00 UTC negative non-reset delta -> INVALID!
        ],
        variable="tp",
    )
    assert steps[0].value == 4.0
    assert steps[1].value == 2.0
    assert steps[2].value == 1.0
    assert steps[3].value == 2.0
    assert steps[4].value is None
    assert steps[4].missing_reason == MissingReason.INVALID_MEASUREMENT


def test_gfs_lead_alignment_and_strict_as_of_boundary() -> None:
    run_t = datetime(2021, 7, 1, 0, 0, tzinfo=UTC)
    issue_t = datetime(2021, 7, 1, 6, 0, tzinfo=UTC)
    with pytest.raises(ValueError, match="outcome average"):
        validate_gfs_lead_alignment(
            run_time_utc=run_t,
            lead_hours=30,
            issue_time_utc=issue_t,
            horizon_hours=24,
            treat_lead_as_outcome_average=True,
        )
    res = validate_gfs_lead_alignment(
        run_time_utc=run_t,
        lead_hours=30,
        issue_time_utc=issue_t,
        horizon_hours=24,
        apcp_intervals_present=(6, 12, 18),
        expected_apcp_intervals=(6, 12, 18, 24),
        publication_evidence="S3_LAST_MODIFIED_ONLY",
    )
    assert res["strict_as_of_eligible"] is False
    assert res["apcp_complete"] is False
    assert res["missing_apcp_intervals"] == [24]


def test_vnp13a1_dual_fill_values_and_cloud_never_zero_filled() -> None:
    issue_t = datetime(2022, 6, 1, 6, 0, tzinfo=UTC)
    comp_end = datetime(2022, 5, 25, 0, 0, tzinfo=UTC)

    cloudy_and_fill = compute_vnp13a1_vegetation_features(
        pixels=[
            Vnp13a1PixelSample(ndvi_raw=-15000, evi_raw=-15000, qa_rank=0),
            Vnp13a1PixelSample(ndvi_raw=-13000, evi_raw=-13000, qa_rank=0),
            Vnp13a1PixelSample(ndvi_raw=4200, evi_raw=3000, qa_rank=9),  # cloud
            Vnp13a1PixelSample(ndvi_raw=4200, evi_raw=3000, qa_rank=8),  # snow_ice
        ],
        composite_end_utc=comp_end,
        issue_time_utc=issue_t,
    )
    assert cloudy_and_fill["vnp13a1_ndvi_latest"] == (None, MissingReason.CLOUD_CONTAMINATION)
    assert cloudy_and_fill["vnp13a1_veg_quality_fraction"][0] == 0.0

    valid_res = compute_vnp13a1_vegetation_features(
        pixels=[
            Vnp13a1PixelSample(ndvi_raw=6000, evi_raw=4000, qa_rank=0),
            Vnp13a1PixelSample(ndvi_raw=5000, evi_raw=3000, qa_rank=2),  # Acceptable in VNP13A1 v002
            Vnp13a1PixelSample(ndvi_raw=-15000, evi_raw=-15000, qa_rank=-4),  # water ignored
        ],
        composite_end_utc=comp_end,
        issue_time_utc=issue_t,
        previous_valid_ndvi=0.50,
        seasonal_reference_ndvi=0.52,
    )
    assert valid_res["vnp13a1_ndvi_latest"] == (0.55, None)
    assert valid_res["vnp13a1_evi_latest"] == (0.35, None)
    assert valid_res["vnp13a1_ndvi_delta_prev"] == (0.05, None)
    assert valid_res["vnp13a1_ndvi_seasonal_anomaly"] == (0.03, None)


def test_circular_aspect_statistics_across_0_360_boundary() -> None:
    northness, eastness, mean_deg = compute_circular_aspect_stats([355.0, 5.0])
    assert northness > 0.99
    assert abs(eastness) < 1e-5
    assert mean_deg < 1.0 or mean_deg > 359.0


def test_worldcover_codes_and_spatial_alignment_guards() -> None:
    with pytest.raises(ValueError, match="Unknown ESA WorldCover"):
        compute_worldcover_fractions({999: 10})

    with pytest.raises(ValidationError, match="continuous interpolation"):
        SpatialAlignmentRecord(
            source_crs="EPSG:4326",
            source_resolution="10 m",
            target_resolution_m=10000,
            variable_kind="CATEGORICAL",
            aggregation_method=AggregationMethod.BILINEAR_CONTINUOUS,
            weighting_method="bilinear",
            valid_area_m2=1e8,
            coverage_fraction=1.0,
            quality_status="VALID",
        )

    coarse_on_5km = build_spatial_alignment_record(
        source_crs="EPSG:4326",
        source_resolution="0.25 deg (~28 km)",
        target_resolution_m=5000,
        variable_kind="CONTINUOUS",
        aggregation_method=AggregationMethod.BILINEAR_CONTINUOUS,
        weighting_method="bilinear",
        valid_area_m2=25_000_000.0,
        coverage_fraction=1.0,
    )
    assert coarse_on_5km.downscaling_warning is not None


def test_synthetic_15_scenarios_and_label_eligibility_fail_closed() -> None:
    fixture = generate_synthetic_wildfire_fixture(seed=42)
    assert fixture.duplicate_detections_removed == 1
    by_id = {c.sample_id: c for c in fixture.candidates}

    s = fixture.scenario_sample_ids
    assert by_id[s["01_valid_positive"]].label_decision.label == ObservationLabel.POSITIVE
    assert by_id[s["02_valid_observed_no_target"]].label_decision.label == ObservationLabel.OBSERVED_NEGATIVE
    assert by_id[s["03_unknown_coverage"]].label_decision.label == ObservationLabel.UNKNOWN
    assert by_id[s["03_unknown_coverage"]].label_decision.negative_label_generation_blocked is True
    assert by_id[s["04_no_overpass"]].label_decision.label == ObservationLabel.UNKNOWN
    assert by_id[s["05_cloudy_observation"]].label_decision.label == ObservationLabel.INSUFFICIENT_OBSERVATION
    assert by_id[s["06_low_pixel_coastal"]].label_decision.label == ObservationLabel.INSUFFICIENT_OBSERVATION
    assert by_id[s["07_partial_outcome_window"]].label_decision.label == ObservationLabel.INSUFFICIENT_OBSERVATION
    assert by_id[s["07_partial_outcome_window"]].label_decision.negative_label_generation_blocked is True
    assert by_id[s["15_unknown_ineligible_negative"]].label_decision.label != ObservationLabel.OBSERVED_NEGATIVE


def test_leakage_detector_catches_all_six_regression_cases() -> None:
    issue_t = datetime(2022, 7, 1, 6, 0, tzinfo=UTC)  # Before WorldCover Oct 2022 publication
    cid = uuid5(NAMESPACE_URL, "leak-cell")
    sid = uuid5(NAMESPACE_URL, "leak-sample")
    rev = uuid5(NAMESPACE_URL, "leak-rev")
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
    cand = TrainingSampleCandidate(
        sample_id=sid,
        grid_id="mugla-synthetic-10km-v1",
        cell_id=cid,
        grid_resolution_m=10000,
        parent_10km_cell_id=cid,
        aoi_version="1",
        forecast_issue_time=issue_t,
        horizon=ForecastHorizon.HOURS_24,
        feature_history_start=issue_t - timedelta(days=7),
        feature_history_end=issue_t,
        outcome_start=issue_t,
        outcome_end=issue_t + timedelta(hours=24),
        source_revision_ids=(rev,),
        experiment_class=ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH,
        data_origin=DataOrigin.SYNTHETIC,
        feature_eligible=True,
        label_decision=evaluate_label_eligibility(
            sample_id=sid,
            cell_id=cid,
            outcome_start=issue_t,
            outcome_end=issue_t + timedelta(hours=24),
            coverage=cov,
            clusters=[],
        ),
        dataset_version=SYNTHETIC_DATASET_VERSION,
    )
    vec = FeatureVector(
        sample_id=sid,
        cell_id=cid,
        forecast_issue_time=issue_t,
        horizon=ForecastHorizon.HOURS_24,
        values={"x": 1.0},
        missingness_mask={"x": False},
        missing_reasons={"x": None},
        observations=(
            # 1. Outcome-window hotspot leaked as feature
            FeatureObservation(
                feature_id="viirs_prev_hotspot_count_7d",
                cell_id=cid,
                value=3.0,
                source_dataset="firms_viirs_snpp_sp",
                source_revision_id=rev,
                data_origin=DataOrigin.SYNTHETIC,
                valid_start=issue_t - timedelta(days=7),
                valid_end=issue_t,
                observed_at=issue_t + timedelta(hours=2),
                availability_evidence="VERIFIED_PUBLICATION_PROOF",
            ),
            # 2. Future NDVI composite
            FeatureObservation(
                feature_id="vnp13a1_ndvi_latest",
                cell_id=cid,
                value=0.5,
                source_dataset="nasa_vnp13a1_v002",
                source_revision_id=rev,
                data_origin=DataOrigin.SYNTHETIC,
                valid_start=issue_t - timedelta(days=5),
                valid_end=issue_t + timedelta(days=11),
                availability_evidence="VERIFIED_PUBLICATION_PROOF",
            ),
            # 3. Reanalysis in strict-as-of
            FeatureObservation(
                feature_id="era5_t2m_mean_24h",
                cell_id=cid,
                value=30.0,
                source_dataset="open_meteo_era5_reanalysis",
                source_revision_id=rev,
                data_origin=DataOrigin.REANALYSIS,
                valid_start=issue_t - timedelta(hours=24),
                valid_end=issue_t,
                availability_evidence="REANALYSIS_RETROSPECTIVE",
            ),
            # 4. GFS missing publication proof (S3 Last-Modified only)
            FeatureObservation(
                feature_id="gfs_t2m_lead_point",
                cell_id=cid,
                value=31.0,
                source_dataset="noaa_gfs_0p25_archive",
                source_revision_id=rev,
                data_origin=DataOrigin.FORECAST,
                valid_start=issue_t + timedelta(hours=6),
                valid_end=issue_t + timedelta(hours=6),
                forecast_run_time=issue_t - timedelta(hours=6),
                availability_evidence="S3_LAST_MODIFIED_ONLY",
            ),
            # 5. WorldCover 2021 published Oct 2022 used in July 2022 strict-as-of
            FeatureObservation(
                feature_id="wc2021_tree_cover_frac",
                cell_id=cid,
                value=0.6,
                source_dataset="esa_worldcover_2021_v200",
                source_revision_id=rev,
                data_origin=DataOrigin.SYNTHETIC,
                valid_start=datetime(2021, 1, 1, tzinfo=UTC),
                valid_end=datetime(2021, 12, 31, tzinfo=UTC),
                published_at=WORLDCOVER_2021_PUBLISHED_AT,
                availability_evidence="STATIC_PRODUCT_PUBLICATION",
                temporal_window_mode="STATIC",
            ),
            # 6. Centered rolling window
            FeatureObservation(
                feature_id="era5_rh2m_min_24h",
                cell_id=cid,
                value=22.0,
                source_dataset="open_meteo_era5_reanalysis",
                source_revision_id=rev,
                data_origin=DataOrigin.SYNTHETIC,
                valid_start=issue_t - timedelta(hours=12),
                valid_end=issue_t,
                availability_evidence="VERIFIED_PUBLICATION_PROOF",
                temporal_window_mode="CENTERED",
            ),
        ),
    )
    findings = detect_feature_leakage(candidates=[cand], feature_vectors=[vec])
    rule_ids = {f.rule_id for f in findings}
    assert "LEAK_FUTURE_OBSERVATION_TIME" in rule_ids
    assert "LEAK_FUTURE_VALID_END" in rule_ids
    assert "LEAK_REANALYSIS_IN_STRICT_AS_OF" in rule_ids
    assert "LEAK_MISSING_PUBLICATION_EVIDENCE" in rule_ids
    assert "LEAK_POST_ISSUE_PUBLICATION" in rule_ids
    assert "LEAK_CENTERED_ROLLING_WINDOW" in rule_ids


def test_chronological_and_spatial_splits_purge_boundaries_and_clusters() -> None:
    fixture = generate_synthetic_wildfire_fixture(seed=42)
    chrono = build_chronological_split(
        list(fixture.candidates),
        train_end=fixture.train_end,
        val_end=fixture.val_end,
        is_synthetic=True,
    )
    assign_by_id = {a.sample_id: a for a in chrono.assignments}
    # Boundary overflow sample (day 34 + 72h > day 35 train_end) MUST be purged
    boundary_sid = fixture.scenario_sample_ids["11_boundary_outcome_overflow"]
    assert assign_by_id[boundary_sid].split == "PURGED_BUFFER"
    assert detect_split_leakage(
        candidates=list(fixture.candidates),
        split_manifest=chrono,
        train_end=fixture.train_end,
        val_end=fixture.val_end,
    ) == []

    spatial = build_spatial_holdout_split(
        list(fixture.candidates),
        parent_cell_to_block=fixture.parent_cell_to_block,
        train_blocks={"BLK_TRAIN_W", "BLK_TRAIN_C"},
        val_blocks={"BLK_VAL_E"},
        test_blocks={"BLK_TEST_S"},
        buffer_blocks={"BLK_BUFFER"},
        is_synthetic=True,
    )
    assert spatial.buffer_blocks_excluded == 1
    assert spatial.counts["PURGED_BUFFER"] > 0
    assert detect_split_leakage(
        candidates=list(fixture.candidates),
        split_manifest=spatial,
    ) == []


def test_training_only_imputer_blocks_preprocessing_leakage() -> None:
    imputer = TrainingOnlyImputer()
    s1 = uuid5(NAMESPACE_URL, "imp-1")
    s2 = uuid5(NAMESPACE_URL, "imp-2")
    with pytest.raises(PreprocessingLeakageError):
        imputer.fit(rows=[(s1, "TRAIN", {"a": 1.0}), (s2, "VALIDATION", {"a": 2.0})])
    medians = imputer.fit(rows=[(s1, "TRAIN", {"a": 10.0}), (s2, "TRAIN", {"a": 20.0})])
    assert medians["a"] == 15.0
    filled, mask = imputer.transform_row({"a": None})
    assert filled["a"] == 15.0
    assert mask["a"] is True


def test_dataset_builder_determinism_real_fail_closed_and_resource_bounds() -> None:
    tracemalloc.start()
    t0 = time.perf_counter()
    f1 = generate_synthetic_wildfire_fixture(seed=99)
    f2 = generate_synthetic_wildfire_fixture(seed=99)
    r1 = build_wildfire_dataset(
        dataset_version=SYNTHETIC_DATASET_VERSION,
        data_origin=DataOrigin.SYNTHETIC,
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        candidates=list(f1.candidates),
        feature_vectors=list(f1.feature_vectors),
        split_strategy="CHRONOLOGICAL_BLOCK",
        train_end=f1.train_end,
        val_end=f1.val_end,
    )
    r2 = build_wildfire_dataset(
        dataset_version=SYNTHETIC_DATASET_VERSION,
        data_origin=DataOrigin.SYNTHETIC,
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        candidates=list(f2.candidates),
        feature_vectors=list(f2.feature_vectors),
        split_strategy="CHRONOLOGICAL_BLOCK",
        train_end=f2.train_end,
        val_end=f2.val_end,
    )
    elapsed = time.perf_counter() - t0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    assert r1.manifest.dataset_id == r2.manifest.dataset_id
    assert r1.manifest.input_checksum == r2.manifest.input_checksum
    assert r1.manifest.output_checksum == r2.manifest.output_checksum
    assert r1.manifest.real_negative_labels_generated == 0
    assert r1.manifest.real_research_predictions_generated == 0
    assert elapsed < 5.0
    assert peak_bytes < 100 * 1024 * 1024  # << 1 GiB preferred ceiling

    # Real scientific dataset build MUST fail closed
    with pytest.raises(RealDatasetBlockedError):
        build_wildfire_dataset(
            dataset_version="wf-4b.real.v1",
            data_origin=DataOrigin.OBSERVED,
            experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
            candidates=list(f1.candidates),
            feature_vectors=list(f1.feature_vectors),
            split_strategy="CHRONOLOGICAL_BLOCK",
            train_end=f1.train_end,
            val_end=f1.val_end,
        )

    # Leakage-injected synthetic build MUST trigger LeakageGateError
    f_leak = generate_synthetic_wildfire_fixture(
        seed=42,
        experiment_class=ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH,
        include_leakage_scenarios=True,
    )
    with pytest.raises(LeakageGateError):
        build_wildfire_dataset(
            dataset_version=SYNTHETIC_DATASET_VERSION,
            data_origin=DataOrigin.SYNTHETIC,
            experiment_class=ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH,
            candidates=list(f_leak.candidates),
            feature_vectors=list(f_leak.feature_vectors),
            split_strategy="CHRONOLOGICAL_BLOCK",
            train_end=f_leak.train_end,
            val_end=f_leak.val_end,
        )

    # Readiness gate: strict-as-of returns INSUFFICIENT_PUBLICATION_EVIDENCE
    strict_ready = evaluate_dataset_readiness(
        data_origin=DataOrigin.OBSERVED,
        experiment_class=ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH,
    )
    assert strict_ready.verdict == ReadinessVerdict.INSUFFICIENT_PUBLICATION_EVIDENCE
    assert strict_ready.real_dataset_generation_allowed is False

    # Even if 31 packages complete, missing coverage ledger & user approval still blocks
    pkg_only = evaluate_dataset_readiness(
        data_origin=DataOrigin.OBSERVED,
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        inputs=ArchiveReadinessInputs(acquisition_packages_complete=True),
    )
    assert pkg_only.real_dataset_generation_allowed is False
    assert pkg_only.verdict == ReadinessVerdict.BLOCKED


def test_outcome_coverage_and_future_prior_coverage_rejected() -> None:
    issue_t = datetime(2023, 7, 1, 6, 0, tzinfo=UTC)
    cid = uuid5(NAMESPACE_URL, "cov-leak-cell")
    sid = uuid5(NAMESPACE_URL, "cov-leak-sample")
    rev = uuid5(NAMESPACE_URL, "cov-leak-rev")
    cov = OutcomeCoverageEvidence(
        coverage_status=CoverageStatus.SUFFICIENT,
        temporal_completeness_verified=True,
        pass_count=4,
        valid_pixel_count=200,
        fire_mask_valid=True,
        cloud_fraction=0.05,
        spatial_coverage_fraction=0.95,
        acquisition_complete=True,
    )
    cand = TrainingSampleCandidate(
        sample_id=sid,
        grid_id="mugla-synthetic-10km-v1",
        cell_id=cid,
        grid_resolution_m=10000,
        parent_10km_cell_id=cid,
        aoi_version="1",
        forecast_issue_time=issue_t,
        horizon=ForecastHorizon.HOURS_24,
        feature_history_start=issue_t - timedelta(days=7),
        feature_history_end=issue_t,
        outcome_start=issue_t,
        outcome_end=issue_t + timedelta(hours=24),
        source_revision_ids=(rev,),
        experiment_class=ExperimentClass.RETROSPECTIVE_EXPLANATORY,
        data_origin=DataOrigin.SYNTHETIC,
        feature_eligible=True,
        label_decision=evaluate_label_eligibility(
            sample_id=sid,
            cell_id=cid,
            outcome_start=issue_t,
            outcome_end=issue_t + timedelta(hours=24),
            coverage=cov,
            clusters=[],
        ),
        dataset_version=SYNTHETIC_DATASET_VERSION,
    )
    vec = FeatureVector(
        sample_id=sid,
        cell_id=cid,
        forecast_issue_time=issue_t,
        horizon=ForecastHorizon.HOURS_24,
        values={"outcome_coverage_fraction": 0.95, "coverage_status": 1.0},
        missingness_mask={"outcome_coverage_fraction": False, "coverage_status": False},
        missing_reasons={"outcome_coverage_fraction": None, "coverage_status": None},
        observations=(
            FeatureObservation(
                feature_id="viirs_prior_coverage_fraction_7d",
                cell_id=cid,
                value=0.90,
                source_dataset="nasa_cmr_viirs_l2_catalog",
                source_revision_id=rev,
                data_origin=DataOrigin.SYNTHETIC,
                valid_start=issue_t - timedelta(days=6),
                valid_end=issue_t + timedelta(hours=12),  # future outcome overlap!
                availability_evidence="VERIFIED_PUBLICATION_PROOF",
            ),
        ),
    )
    findings = detect_feature_leakage(candidates=[cand], feature_vectors=[vec])
    rules = {f.rule_id for f in findings}
    assert "LEAK_OUTCOME_COVERAGE_IN_FEATURES" in rules
    assert "LEAK_FUTURE_VALID_END" in rules
