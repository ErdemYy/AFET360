from datetime import UTC, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from afet360_api.science.common import DataAvailability, DataOrigin, DataQualityAssessment, TimeWindow
from afet360_api.science.observations import CoverageStatus, ObservationCoverage, ObservationLabel
from afet360_api.science.research import ModelVersion, ResearchPrediction, Uncertainty
from afet360_api.science.sources import AvailabilityEvidence, ForecastAvailability, forecast_time_eligible
from afet360_api.science.spatial import GeoPoint, GeoPolygon, GridDefinition, grid_cell_id

ISSUE = datetime(2026, 6, 1, 0, tzinfo=UTC)
DAY = timedelta(days=1)
BEFORE = ISSUE - DAY
AFTER = ISSUE + DAY


def prediction_fields(**changes):
    return {
        "id": uuid4(), "prediction_run_id": uuid4(), "spatial_cell_id": uuid4(),
        "prediction_issued_at": ISSUE, "valid_from": ISSUE, "valid_to": AFTER,
        "horizon": 24, "target": "NEW_OBSERVED_HOTSPOT_CLUSTER",
        "status": "PRODUCED", "score_kind": "EVENT_PROBABILITY", "predicted_value": 0.2,
        "uncertainty": Uncertainty(method="fixture", lower=0.1, upper=0.5, calibration_ref="fixture:cal"),
        "calibration_status": "CALIBRATED", "quality": DataQualityAssessment(version="1", status="VALID"),
        "input_revision_ids": (uuid4(),),
        **changes,
    }


def coverage_fields(**changes):
    return {
        "id": uuid4(), "source_revision_id": uuid4(), "provenance_id": uuid4(),
        "spatial_cell_id": uuid4(), "labeling_protocol_version": "fixture-1",
        "valid_from": ISSUE, "valid_to": AFTER, "status": CoverageStatus.UNKNOWN,
        **changes,
    }


@pytest.mark.parametrize("invalid", [datetime(2026, 6, 1), 0, "2026-06-01T00:00:00"])
def test_requires_aware_datetime(invalid):
    with pytest.raises(ValidationError):
        TimeWindow(valid_from=invalid, valid_to=AFTER)


def test_utc_and_half_open_window():
    offset = timezone(timedelta(hours=3))
    window = TimeWindow(valid_from=ISSUE.astimezone(offset), valid_to=AFTER)
    assert window.valid_from == ISSUE and window.valid_from.tzinfo is UTC
    with pytest.raises(ValidationError):
        TimeWindow(valid_from=window.valid_from, valid_to=ISSUE)
    with pytest.raises(ValidationError):
        forecast_time_eligible(ForecastAvailability(), DataOrigin.OBSERVED, ISSUE.replace(tzinfo=None))


@pytest.mark.parametrize(("origin", "available", "published", "evidence", "expected"), [
    (DataOrigin.OBSERVED, BEFORE, BEFORE, "VERIFIED_SOURCE_METADATA", True),
    (DataOrigin.FORECAST, ISSUE, ISSUE, "VERIFIED_ARCHIVE_METADATA", True),
    (DataOrigin.OBSERVED, ISSUE, None, "VERIFIED_SOURCE_METADATA", True),
    (DataOrigin.FORECAST, BEFORE, AFTER, "VERIFIED_ARCHIVE_METADATA", False),
    (DataOrigin.OBSERVED, AFTER, BEFORE, "VERIFIED_SOURCE_METADATA", False),
    (DataOrigin.OBSERVED, ISSUE, BEFORE, "ESTIMATED", False),
    (DataOrigin.OBSERVED, ISSUE, BEFORE, "DOCUMENTED_PROVIDER_POLICY", False),
    (DataOrigin.OBSERVED, None, BEFORE, "UNKNOWN", False),
    (DataOrigin.REANALYSIS, BEFORE, BEFORE, "VERIFIED_ARCHIVE_METADATA", False),
    (DataOrigin.SYNTHETIC, BEFORE, BEFORE, "VERIFIED_SOURCE_METADATA", False),
])
def test_eligibility_uses_both_clocks_and_verified_evidence(origin, available, published, evidence, expected):
    proof = ForecastAvailability(
        available_at=available, published_at=published, availability=DataAvailability.AVAILABLE,
        evidence=AvailabilityEvidence(evidence), evidence_ref="fixture:proof",
    )
    assert forecast_time_eligible(proof, origin, ISSUE) is expected


def test_no_proof_and_unknown_have_no_numeric_fallback():
    with pytest.raises(ValidationError):
        ForecastAvailability(available_at=ISSUE, evidence="VERIFIED_ARCHIVE_METADATA")
    assert not forecast_time_eligible(ForecastAvailability(), DataOrigin.OBSERVED, ISSUE)
    with pytest.raises(ValidationError):
        ForecastAvailability(availability="UNRECOGNIZED")


@pytest.mark.parametrize("coordinates", [(181, 36), (False, 37), ("28", 37), (28, 91), (float("nan"), 36), (28, 36, 0)])
def test_invalid_point_coordinates(coordinates):
    with pytest.raises(ValidationError):
        GeoPoint(type="Point", coordinates=coordinates)


def test_lon_lat_and_polygon_topology():
    point = GeoPoint(type="Point", coordinates=(28.36, 37.22))
    assert point.model_dump(mode="json")["coordinates"] == [28.36, 37.22]
    GeoPolygon(type="Polygon", coordinates=(((28, 37), (29, 37), (29, 38), (28, 37)),))
    with pytest.raises(ValidationError):
        GeoPolygon(type="Polygon", coordinates=(((28, 37), (29, 38), (29, 37), (28, 38), (28, 37)),))
    with pytest.raises(ValidationError):
        GeoPolygon(type="Polygon", coordinates=(((179, 37), (-179, 37), (-179, 38), (179, 37)),))


def test_grid_resolution_and_identity():
    default = dict(region_id=uuid4(), version="fixture", projected_srid=32635, origin_x_m=0, origin_y_m=0)
    primary = GridDefinition(id=uuid4(), cell_size_m=10000, **default)
    sensitivity = GridDefinition(id=uuid4(), cell_size_m=5000, **default)
    assert grid_cell_id(primary.id, 0, 1) == grid_cell_id(primary.id, 0, 1)
    assert grid_cell_id(primary.id, 0, 1) != grid_cell_id(sensitivity.id, 0, 1)
    with pytest.raises(ValidationError):
        GridDefinition(id=uuid4(), cell_size_m=6000, **default)


def test_negative_needs_observation_support():
    assert ObservationCoverage(**coverage_fields()).label == ObservationLabel.UNKNOWN
    for state in (CoverageStatus.UNKNOWN, CoverageStatus.NO_OPPORTUNITY, CoverageStatus.INSUFFICIENT):
        with pytest.raises(ValidationError):
            ObservationCoverage(**coverage_fields(
                status=state, label=ObservationLabel.OBSERVED_NEGATIVE,
                evidence_ref="fixture:mask", valid_fraction=0.8, detection_count=0,
            ))
    data = coverage_fields(
        status=CoverageStatus.SUFFICIENT, evidence_ref="fixture:mask",
        valid_fraction=0.8, detection_count=0,
    )
    assert ObservationCoverage(**data).label == ObservationLabel.UNKNOWN
    assert ObservationCoverage(**data, label=ObservationLabel.OBSERVED_NEGATIVE).detection_count == 0


@pytest.mark.parametrize("changes", [
    {"predicted_value": 2}, {"predicted_value": False}, {"calibration_status": "UNCALIBRATED"},
    {"uncertainty": Uncertainty(method="fixture", lower=0, upper=2, calibration_ref="fixture:cal")},
    {"status": "ABSTAINED", "reason": "coverage"}, {"horizon": 48},
    {"status": "FAILED", "predicted_value": None, "uncertainty": None},
    {"input_revision_ids": ()}, {"evidence": "OFFICIAL_ALERT"},
])
def test_invalid_predictions_are_rejected(changes):
    with pytest.raises(ValidationError):
        ResearchPrediction(**prediction_fields(**changes))


def test_abstention_and_risk_score_are_distinct():
    abstained = ResearchPrediction(**prediction_fields(
        status="INSUFFICIENT_DATA", predicted_value=None, uncertainty=None, reason="coverage",
    ))
    assert abstained.predicted_value is None
    assert ResearchPrediction(**prediction_fields(
        score_kind="RISK_INDEX", predicted_value=75, calibration_status="UNCALIBRATED", uncertainty=None,
    )).predicted_value == 75
    with pytest.raises(ValidationError):
        Uncertainty(method="fixture", confidence_level=0.95)


def test_model_metadata_cannot_imply_evaluation_without_artifact():
    metadata = dict(
        id=uuid4(), model_key="fixture", version="1", dataset_version_id=uuid4(), algorithm="XGBoost",
        training_config_hash="a" * 64, feature_schema_version="f1", target="fixture",
        calibration_status="UNKNOWN",
    )
    assert ModelVersion(**metadata, evaluation_status="NOT_EVALUATED").artifact is None
    with pytest.raises(ValidationError):
        ModelVersion(**metadata, evaluation_status="EVALUATED")
    with pytest.raises(ValidationError):
        ModelVersion(**metadata, evaluation_status="NOT_EVALUATED",
                     artifact={"checksum": "a" * 64, "format": "PICKLE", "reference": "fixture"})
