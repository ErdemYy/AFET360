"""AVALANCHE-8: Model Verification, Data Adequacy, Leakage-Free Splitting, Metrics,
Uncertainty, Calibration Readiness, Migration av_0009 & 138-Route Read-Only API Tests.

All synthetic inputs in this file are analytical software unit-test fixtures verifying metric
and split algorithm correctness; passing these tests NEVER constitutes scientific validation
of an avalanche forecast model for Turkiye.
"""

from __future__ import annotations

from datetime import datetime, timezone
import math
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from pydantic import SecretStr
from shapely.geometry import box as shp_box  # type: ignore[import-untyped]
from sqlalchemy.exc import OperationalError

from afet360_api.avalanche import (
    AVALANCHE_DOWN_REVISION,
    AVALANCHE_PHASE,
    AVALANCHE_SCHEMA_REVISION,
    IMMUTABLE_AVALANCHE_STATUS,
)
from afet360_api.avalanche.verification_engine import (
    AV8_BASELINE_REGISTRY,
    AV8_CALIBRATION_READINESS_REGISTRY,
    AV8_LITERATURE_REGISTRY,
    AV8_METHOD_VERSION,
    AV8_PROSPECTIVE_CAPTURE_PLAN,
    IMMUTABLE_AV8_STATUS,
    AvalancheStrictAsOfEnvelope,
    audit_historical_avalanche_labels,
    build_model_readiness_matrix_12_dimensions,
    build_spatial_group_splits,
    build_winter_season_chronological_splits,
    check_rolling_window_temporal_overlap,
    compute_categorical_metrics,
    compute_cluster_bootstrap_ci,
    compute_deterministic_metrics,
    compute_probabilistic_metrics,
    compute_release_area_verification_metrics,
    compute_runout_verification_metrics,
    evaluate_negative_label_adequacy,
    evaluate_strict_as_of_envelope,
)
from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.routes import operational_connection


class _EmptyResult:
    def scalar_one(self) -> int:
        return 0


class _EmptyDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> _EmptyResult:
        return _EmptyResult()


class _BrokenDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> Any:
        raise OperationalError("SELECT 1", {}, Exception("simulated DB down"))


def test_av8_immutable_statuses_literature_baselines_calibration_and_readiness_matrix() -> None:
    """A02/A08/A15/A16/A17: Immutable statuses, literature registry, baselines, calibration, 12D matrix, prospective plan."""
    assert AVALANCHE_PHASE == "AVALANCHE-8"
    assert AVALANCHE_SCHEMA_REVISION == "av_0009_model_verification"
    assert AVALANCHE_DOWN_REVISION == "av_0008_exposure_research"
    assert AV8_METHOD_VERSION == "av8r.model_verification.v2"

    for key in (
        "forecast_active",
        "official_avalanche_warning",
        "operational_avalanche_forecast",
        "official_avalanche_hazard_zone",
        "validated_runout_prediction",
        "official_evacuation_zone",
        "casualty_prediction_active",
        "building_damage_prediction_active",
        "economic_loss_prediction_active",
        "attribution_claim",
    ):
        assert IMMUTABLE_AV8_STATUS[key] is False
        assert IMMUTABLE_AVALANCHE_STATUS[key] is False

    assert len(AV8_LITERATURE_REGISTRY) >= 10
    assert len(AV8_BASELINE_REGISTRY) == 7
    assert all(b["fit_permitted"] is False for b in AV8_BASELINE_REGISTRY)
    assert len(AV8_CALIBRATION_READINESS_REGISTRY) == 7
    assert all(c["status"] == "NOT_CALIBRATED" for c in AV8_CALIBRATION_READINESS_REGISTRY)
    assert len(AV8_PROSPECTIVE_CAPTURE_PLAN) == 9

    matrix = build_model_readiness_matrix_12_dimensions()
    assert len(matrix) == 6
    for row in matrix:
        assert row["composite_percentage_prohibited"] is True
        assert len(row["dimensions"]) == 12
        assert row["root_cause_of_inadequacy"]
        assert len(row["required_future_data"]) >= 1


def test_av8_historical_labels_negative_guard_and_strict_as_of() -> None:
    """A03/A04/A05: Independent events vs source records, verified negative guard, strict-as-of enforcement."""
    audit = audit_historical_avalanche_labels(
        [
            {"canonical_event_id": "e1", "event_year": 1993, "geometry_type": "SETTLEMENT_CENTROID", "event_time_precision": "EXACT_DAY", "latitude_deg": 40.49, "longitude_deg": 40.38, "evidence_status": "SINGLE_SOURCE_DOCUMENTED", "fatalities": 59},
            {"canonical_event_id": "e2", "event_year": 2009, "geometry_type": "ADMIN_PROVINCE_ONLY", "event_time_precision": "EXACT_DAY", "latitude_deg": None, "longitude_deg": None, "evidence_status": "SINGLE_SOURCE_DOCUMENTED"},
        ],
        source_record_count=4,
    )
    assert audit["independent_canonical_event_count"] == 2
    assert audit["raw_source_record_count"] == 4
    assert audit["duplicate_reports_counted_as_independent_samples"] is False
    assert audit["task_eligibility_counts"]["spatial_validation_eligible"] == 0
    assert audit["task_eligibility_counts"]["runout_validation_eligible"] == 0

    neg = evaluate_negative_label_adequacy([])
    assert neg["status"] == "INSUFFICIENT_VERIFIED_NEGATIVE_LABELS"
    assert neg["no_report_equals_no_event"] is False
    assert neg["missing_label_equals_negative_label"] is False
    assert neg["unassessed_terrain_equals_safe_terrain"] is False
    assert neg["synthetic_balanced_training_set_permitted"] is False

    # Retrospective ERA5-Land MUST be RETROSPECTIVE_RESEARCH_ONLY
    era5_res = evaluate_strict_as_of_envelope(
        AvalancheStrictAsOfEnvelope(
            record_id="r1",
            source_id="era5_land",
            is_retrospective_reanalysis=True,
            publication_time_utc=datetime(2020, 2, 1, tzinfo=timezone.utc),
            information_cutoff_time_utc=datetime(2020, 2, 4, tzinfo=timezone.utc),
            data_vintage_id="v1",
        )
    )
    assert era5_res["strict_as_of_eligible"] is False
    assert era5_res["classification"] == "RETROSPECTIVE_RESEARCH_ONLY"

    # Valid pre-cutoff NWP forecast MUST be STRICT_AS_OF_ELIGIBLE
    nwp_res = evaluate_strict_as_of_envelope(
        AvalancheStrictAsOfEnvelope(
            record_id="r2",
            source_id="ecmwf_ifs",
            source_type="NWP_FORECAST",
            is_retrospective_reanalysis=False,
            forecast_initialization_time_utc=datetime(2025, 1, 10, 0, tzinfo=timezone.utc),
            valid_time_utc=datetime(2025, 1, 11, 0, tzinfo=timezone.utc),
            publication_time_utc=datetime(2025, 1, 10, 5, tzinfo=timezone.utc),
            revision_available_time_utc=datetime(2025, 1, 10, 5, 30, tzinfo=timezone.utc),
            information_cutoff_time_utc=datetime(2025, 1, 10, 6, tzinfo=timezone.utc),
            data_vintage_id="ifs_20250110_00z",
            is_synthetic_example=True,
        )
    )
    assert nwp_res["strict_as_of_eligible"] is True
    assert nwp_res["classification"] == "STRICT_AS_OF_ELIGIBLE"


def test_av8_spatiotemporal_leakage_splits_and_rolling_window_overlap() -> None:
    """A06/A07: Chronological winter-season split, event-group leakage check, rolling-window overlap, spatial CV."""
    recs = [
        {"record_id": "1", "winter_season": "2020-2021", "event_group_id": "g1", "mountain_massif_id": "kackar", "timestamp_utc": datetime(2021, 1, 15, tzinfo=timezone.utc)},
        {"record_id": "2", "winter_season": "2021-2022", "event_group_id": "g2", "mountain_massif_id": "palandoken", "timestamp_utc": datetime(2022, 1, 15, tzinfo=timezone.utc)},
        {"record_id": "3", "winter_season": "2022-2023", "event_group_id": "g3", "mountain_massif_id": "cilo", "timestamp_utc": datetime(2023, 1, 15, tzinfo=timezone.utc)},
        {"record_id": "4", "winter_season": "2023-2024", "event_group_id": "g4", "mountain_massif_id": "aladaglar", "timestamp_utc": datetime(2024, 1, 15, tzinfo=timezone.utc)},
    ]
    tsplit = build_winter_season_chronological_splits(recs, embargo_days=14)
    assert tsplit["status"] == "VALID_CHRONOLOGICAL_SPLIT"
    assert tsplit["leakage_checks"]["temporal_order_preserved"] is True
    assert tsplit["leakage_checks"]["event_group_split_across_folds"] is False

    # Event group straddling train and test MUST be flagged
    leaked_recs = list(recs) + [{"record_id": "5", "winter_season": "2023-2024", "event_group_id": "g1", "mountain_massif_id": "kackar", "timestamp_utc": datetime(2024, 2, 1, tzinfo=timezone.utc)}]
    tsplit_bad = build_winter_season_chronological_splits(leaked_recs)
    assert tsplit_bad["status"] == "LEAKAGE_DETECTED_EVENT_GROUP_STRADDLES_FOLDS"

    # Rolling-window overlap check
    ov_bad = check_rolling_window_temporal_overlap(
        datetime(2024, 1, 10, 0, tzinfo=timezone.utc),
        datetime(2024, 1, 11, 0, tzinfo=timezone.utc),
        rolling_window_hours=72,
    )
    assert ov_bad["temporal_overlap_leakage_detected"] is True
    ov_ok = check_rolling_window_temporal_overlap(
        datetime(2024, 1, 10, 0, tzinfo=timezone.utc),
        datetime(2024, 1, 15, 0, tzinfo=timezone.utc),
        rolling_window_hours=72,
    )
    assert ov_ok["temporal_overlap_leakage_detected"] is False

    # Spatial leave-mountain-massif-out CV
    ssplit = build_spatial_group_splits(recs, group_key="mountain_massif_id")
    assert ssplit["status"] == "VALID_SPATIAL_GROUP_CV"
    assert ssplit["group_count"] == 4
    assert ssplit["spatial_leakage_detected"] is False


def test_av8_pra_runout_deterministic_categorical_probabilistic_and_bootstrap_metrics() -> None:
    """A09/A10/A12/A13/A14: Verify analytical accuracy on synthetic fixtures + NULL fail-closed on empty/missing."""
    # PRA metrics: NULL when no observed polygon; exact IoU/Dice on synthetic overlap
    pra_none = compute_release_area_verification_metrics(predicted_pra_geom=shp_box(40, 40, 40.01, 40.01), observed_release_polygon=None)
    assert pra_none["status"] == "NOT_VALIDATED_NO_OBSERVED_RELEASE_POLYGONS"
    assert pra_none["iou"] is None and pra_none["dice"] is None

    p_geom = shp_box(40.000, 40.000, 40.002, 40.002)
    o_geom = shp_box(40.001, 40.000, 40.003, 40.002)
    pra_syn = compute_release_area_verification_metrics(predicted_pra_geom=p_geom, observed_release_polygon=o_geom)
    assert math.isclose(pra_syn["iou"], 1.0 / 3.0, rel_tol=0.01)
    assert math.isclose(pra_syn["dice"], 0.5, rel_tol=0.01)

    # Runout metrics: fail-closed when no observed footprint; exact over/underprediction on synthetic
    ro_none = compute_runout_verification_metrics(scenario_id="ANGLE_24_RESEARCH", predicted_envelope_geom=p_geom, observed_footprint_geom=None)
    assert ro_none["status"] == "NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS"
    assert ro_none["dynamic_solver_status"] == "DYNAMIC_SOLVER_NOT_RUN"
    assert ro_none["iou"] is None

    ro_syn = compute_runout_verification_metrics(
        scenario_id="ANGLE_24_RESEARCH",
        predicted_envelope_geom=p_geom,
        observed_footprint_geom=o_geom,
        predicted_endpoint_lonlat=(40.002, 40.001),
        observed_endpoint_lonlat=(40.003, 40.001),
        predicted_along_track_m=500.0,
        observed_along_track_m=450.0,
    )
    assert ro_syn["overprediction_area_m2"] > 0.0
    assert ro_syn["underprediction_area_m2"] > 0.0
    assert ro_syn["along_track_distance_error_m"] == 50.0

    # Deterministic & Categorical metrics (+ NULL on empty / zero denominator)
    assert compute_deterministic_metrics([], [])["mae"] is None
    det = compute_deterministic_metrics([10.0, 20.0], [12.0, 18.0])
    assert det["mae"] == 2.0 and det["rmse"] == 2.0 and det["bias"] == 0.0

    assert compute_categorical_metrics([], [])["pod"] is None
    cat = compute_categorical_metrics([1, 1, 0, 0], [1, 0, 1, 0])
    assert cat["tp"] == 1 and cat["fp"] == 1 and cat["fn"] == 1 and cat["tn"] == 1
    assert cat["pod"] == 0.5 and cat["far"] == 0.5 and cat["f1"] == 0.5

    # Probabilistic metrics: NOT_AVAILABLE without negatives; exact on synthetic
    prob_na = compute_probabilistic_metrics([1, 1], [0.8, 0.9])
    assert prob_na["status"] == "PROBABILISTIC_VERIFICATION_NOT_AVAILABLE"
    assert prob_na["brier_score"] is None

    prob_syn = compute_probabilistic_metrics(
        [1, 1, 0, 0],
        [0.9, 0.8, 0.2, 0.1],
        reference_prob=0.5,
        reference_artifact_id="syn_train_ref_v1",
        reference_baseline_version="baseline.v1",
        reference_from_training_period=True,
    )
    assert prob_syn["status"] == "COMPUTED"
    assert prob_syn["roc_auc"] == 1.0
    assert prob_syn["pr_auc"] == 1.0
    assert prob_syn["brier_score"] < 0.05
    assert prob_syn["brier_skill_score"] > 0.8

    # Cluster bootstrap: INSUFFICIENT_INDEPENDENT_SAMPLES when < 10 groups; valid CI with >= 10 groups
    ci_small = compute_cluster_bootstrap_ci({"g1": [1.0], "g2": [2.0]}, bootstrap_scheme="EVENT_GROUP_BOOTSTRAP")
    assert ci_small["status"] == "INSUFFICIENT_INDEPENDENT_SAMPLES"
    assert ci_small["ci_95_lower"] is None

    groups_12 = {f"g{i}": [float(i)] for i in range(1, 13)}
    ci_ok = compute_cluster_bootstrap_ci(groups_12, bootstrap_scheme="SEASON_BLOCK_BOOTSTRAP", n_bootstrap=200)
    assert ci_ok["status"] == "COMPUTED"
    assert ci_ok["ci_95_lower"] < ci_ok["point_estimate"] < ci_ok["ci_95_upper"]


def test_av8_138_read_only_api_endpoints_and_migration_av0009_security() -> None:
    """A18/A19: Verify 138 read-only avalanche GET endpoints (122 preserved + 16 verification),
    empty DB 200, DB outage 503, 0 BYTEA, and afet360_app SELECT-only grants in av_0009.
    """
    settings = Settings(  # type: ignore[call-arg]
        _env_file=None,
        env="test",
        database_url=SecretStr("postgresql+psycopg://u:p@127.0.0.1:5432/db"),
    )
    app = create_app(settings)
    schema = app.openapi()
    av_get_paths = sorted(
        p for p, ops in schema["paths"].items() if p.startswith("/api/v1/avalanche") and "get" in ops
    )
    assert len(av_get_paths) == 138
    for p in av_get_paths:
        assert set(schema["paths"][p].keys()) == {"get"}

    async def _empty_dep() -> Any:
        yield _EmptyDbConn()

    app.dependency_overrides[operational_connection] = _empty_dep
    client = TestClient(app, base_url="http://localhost")
    verif_eps = (
        "/api/v1/avalanche/verification/overview",
        "/api/v1/avalanche/verification/protocols",
        "/api/v1/avalanche/verification/datasets",
        "/api/v1/avalanche/verification/label-readiness",
        "/api/v1/avalanche/verification/spatial-validation",
        "/api/v1/avalanche/verification/temporal-validation",
        "/api/v1/avalanche/verification/baselines",
        "/api/v1/avalanche/verification/deterministic-metrics",
        "/api/v1/avalanche/verification/categorical-metrics",
        "/api/v1/avalanche/verification/probabilistic-metrics",
        "/api/v1/avalanche/verification/runout-verification",
        "/api/v1/avalanche/verification/uncertainty",
        "/api/v1/avalanche/verification/calibration-readiness",
        "/api/v1/avalanche/verification/prospective-capture-readiness",
        "/api/v1/avalanche/verification/data-quality",
        "/api/v1/avalanche/verification/limitations",
    )
    for ep in verif_eps:
        r = client.get(ep)
        assert r.status_code == 200, f"{ep} failed: {r.text}"

    # DB outage -> HTTP 503
    async def _broken_dep() -> Any:
        yield _BrokenDbConn()

    app.dependency_overrides[operational_connection] = _broken_dep
    assert client.get("/api/v1/avalanche/verification/overview").status_code == 503

    # Verify av_0009 SQL: 0 BYTEA, 12 tables, afet360_app SELECT-only
    sql_path = Path(__file__).resolve().parents[2] / "infrastructure" / "alembic" / "versions" / "av_0009_model_verification.sql"
    sql_text = sql_path.read_text(encoding="utf-8")
    assert not any("BYTEA" in line.upper() for line in sql_text.splitlines() if not line.strip().startswith("--"))
    assert sql_text.count("CREATE TABLE IF NOT EXISTS avalanche.") == 12
    assert "GRANT SELECT ON" in sql_text
    assert "TO afet360_app;" in sql_text
    assert "GRANT INSERT" not in sql_text.upper()
    assert "GRANT UPDATE" not in sql_text.upper()
    assert "GRANT DELETE" not in sql_text.upper()
