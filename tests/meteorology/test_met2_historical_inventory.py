"""Comprehensive deterministic test suite for AFET360 MET-2 Historical Severe Weather Inventory."""

from unittest.mock import AsyncMock

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.meteorology.contracts import EventDatePrecision
from afet360_api.meteorology.events import (
    MET2_QUALITY_DIMENSIONS,
    VERIFIED_MGM_AGGREGATE_REFERENCES,
    DataQualityGateStatus,
    DuplicateRelationStatus,
    EventDuplicateRelationContract,
    EventGeometryContract,
    GeographicPrecisionClass,
    HailEventContract,
    ImpactReportContract,
    ObservationCoverageAndBiasContract,
    StationEventCollocationContract,
    TornadoEventContract,
    TornadoIntensityScale,
    evaluate_met2_quality_gates,
    sum_economic_losses_strict,
)
from afet360_api.operational.routes import operational_connection


def test_geographic_precision_centroid_and_buffer_guards() -> None:
    # District centroid MUST NOT be labeled EXACT_REPORTED_POINT
    with pytest.raises(ValidationError):
        EventGeometryContract(
            geometry_id="g1",
            event_id="ev1",
            precision_class=GeographicPrecisionClass.EXACT_REPORTED_POINT,
            geometry_role="REPORTED_LOCATION",
            is_district_centroid_fallback=True,
        )

    # Buffer estimate cannot claim actual damage footprint role
    with pytest.raises(ValidationError):
        EventGeometryContract(
            geometry_id="g2",
            event_id="ev1",
            precision_class=GeographicPrecisionClass.APPROXIMATE_POINT,
            geometry_role="REPORTED_LOCATION",
            is_buffer_footprint=True,
        )

    valid_geom = EventGeometryContract(
        geometry_id="g3",
        event_id="ev1",
        precision_class=GeographicPrecisionClass.ADMINISTRATIVE_AREA,
        geometry_role="ADMIN_BOUNDARY",
        is_district_centroid_fallback=True,
    )
    assert valid_geom.is_within_turkiye_boundary is True


def test_tornado_and_hail_scientific_contracts() -> None:
    t = TornadoEventContract(
        source_event_id="tor-001",
        classification="WATERSPOUT",
        occurrence_precision=EventDatePrecision.UNKNOWN,
        occurrence_date=None,
        intensity_scale=TornadoIntensityScale.ENHANCED_FUJITA,
        intensity_rating="EF1",
    )
    assert t.fujita_equated_to_ef is False
    assert t.wind_derived_from_damage_rating is False

    # Rating without explicit F/EF/IF scale must fail
    with pytest.raises(ValidationError):
        TornadoEventContract(
            source_event_id="tor-bad",
            classification="TORNADO",
            occurrence_precision=EventDatePrecision.DAY,
            intensity_scale=TornadoIntensityScale.UNKNOWN,
            intensity_rating="F2",
        )

    # Hail unknown diameter (None) cannot assert exceeds_severe_threshold=True; 0 cm rejected
    with pytest.raises(ValidationError):
        HailEventContract(
            source_event_id="hail-bad-zero",
            occurrence_precision=EventDatePrecision.DAY,
            max_hail_diameter_cm=0.0,
        )
    with pytest.raises(ValidationError):
        HailEventContract(
            source_event_id="hail-bad-sev",
            occurrence_precision=EventDatePrecision.DAY,
            max_hail_diameter_cm=None,
            exceeds_severe_threshold=True,
        )


def test_duplicate_impact_aggregate_coverage_and_collocation_contracts() -> None:
    dup = EventDuplicateRelationContract(
        relation_id="dup-1",
        primary_record_id="src-1",
        secondary_record_id="src-2",
        status=DuplicateRelationStatus.POSSIBLE_DUPLICATE,
        reconciliation_factors=("time_interval_overlap", "spatial_proximity"),
        notes="Same synoptic front reported in adjacent districts",
    )
    assert dup.auto_merged is False

    # Unnormalized economic loss summation across currencies/years must fail
    imp1 = ImpactReportContract(
        impact_id="imp-1",
        event_id="ev-1",
        source_dataset_id="afad_disaster_inventories",
        source_revision="v1",
        fatalities=None,  # unknown stays None, never 0
        economic_loss_amount=1_000_000.0,
        economic_loss_currency="TRY",
        economic_loss_price_year=2023,
    )
    imp2 = ImpactReportContract(
        impact_id="imp-2",
        event_id="ev-2",
        source_dataset_id="afad_disaster_inventories",
        source_revision="v1",
        economic_loss_amount=500_000.0,
        economic_loss_currency="USD",
        economic_loss_price_year=2024,
    )
    with pytest.raises(ValueError, match="unnormalized economic losses"):
        sum_economic_losses_strict([imp1, imp2])

    # Verified MGM aggregate references strictly isolated
    assert len(VERIFIED_MGM_AGGREGATE_REFERENCES) == 2
    assert all(
        a.is_aggregate_summary is True for a in VERIFIED_MGM_AGGREGATE_REFERENCES
    )
    assert all(
        a.can_generate_event_level_records is False
        for a in VERIFIED_MGM_AGGREGATE_REFERENCES
    )

    cov = ObservationCoverageAndBiasContract(
        scope_id="turkiye_national_met2",
        population_reporting_bias="Higher reporting density in metropolitan & coastal provinces",
        media_reporting_bias="Post-2010 social media surge inflates raw report counts",
        urban_rural_bias="Rural convective events underreported",
        radar_and_station_coverage_note="No public Doppler radar/lightning archive ingested",
        reporting_practice_change_note="MAbis/FEVK institutional methodology evolved over decades",
    )
    assert cov.negative_labels_generated is False
    assert cov.absence_of_record_means_zero_events is False

    col = StationEventCollocationContract(
        collocation_id="col-1",
        event_id="ev-1",
        station_uid="isd:17050099999",
        spatial_distance_km=12.4,
        temporal_overlap_hours=6.0,
        event_precision=EventDatePrecision.DAY,
        station_temporal_coverage="2023-2024 hourly",
        available_variables=("wind_speed_10m", "precipitation"),
        observation_qc_summary="VALID",
        spatial_support="Point station vs administrative event window",
        association_status="CANDIDATE_COLLOCATED",
    )
    assert col.proves_tornado_or_event is False
    assert col.usable_as_historical_forecast_feature is False


def test_15_dimension_quality_gates_and_met2_api_routes() -> None:
    gates = evaluate_met2_quality_gates()
    assert len(gates) == len(MET2_QUALITY_DIMENSIONS) == 15
    assert all(isinstance(g.status, DataQualityGateStatus) for g in gates)

    app = create_app(
        Settings.model_validate(
            {
                "database_url": "postgresql+psycopg://test:test@127.0.0.1:5432/test",
                "env": "development",
            }
        )
    )

    # Confirm static vs dynamic route registration and 503 on DB unavailable
    async def _broken_db():
        mock_conn = AsyncMock()
        mock_conn.execute.side_effect = OperationalError(
            "SELECT 1", {}, Exception("down")
        )
        yield mock_conn

    app.dependency_overrides[operational_connection] = _broken_db
    client = TestClient(app, base_url="http://127.0.0.1")

    for path in (
        "/api/v1/meteorology/events",
        "/api/v1/meteorology/events/statistics",
        "/api/v1/meteorology/events/geojson",
        "/api/v1/meteorology/events/coverage",
        "/api/v1/meteorology/events/quality",
        "/api/v1/meteorology/events/ev-1",
        "/api/v1/meteorology/events/ev-1/sources",
        "/api/v1/meteorology/events/ev-1/geometry",
        "/api/v1/meteorology/events/ev-1/impacts",
        "/api/v1/meteorology/events/ev-1/verification",
        "/api/v1/meteorology/inventory",
        "/api/v1/meteorology/inventory/statistics",
        "/api/v1/meteorology/aggregate-statistics",
    ):
        assert client.get(path).status_code == 503, f"Expected 503 on {path}"

    # Invalid bbox on /events/geojson -> 422
    assert (
        client.get("/api/v1/meteorology/events/geojson?bbox=invalid").status_code == 422
    )
    app.dependency_overrides.clear()
