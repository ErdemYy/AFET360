"""MET-2 & MET-2R Türkiye Historical Severe Weather Inventory Tests.

Strictly separates contract/synthetic fixture validation from real-event assessment.
"""

from datetime import UTC, date, datetime
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.operational.routes import operational_connection
from afet360_api.main import create_app
from afet360_api.meteorology.contracts import EventDatePrecision
from afet360_api.meteorology.events import (
    MET2_QUALITY_DIMENSIONS,
    VERIFIED_MGM_AGGREGATE_REFERENCES,
    DataQualityGateStatus,
    DuplicateRelationStatus,
    EventConceptClass,
    EventDuplicateRelationContract,
    EventGeometryContract,
    EventInventoryAccounting,
    GeographicPrecisionClass,
    HailEventContract,
    ImpactReportContract,
    ObservationCoverageAndBiasContract,
    QualityAssessmentScope,
    StationEventCollocationContract,
    TornadoEventContract,
    TornadoIntensityScale,
    evaluate_met2_quality_gates,
    sum_economic_losses_strict,
)


def test_geographic_precision_unknown_default_centroid_and_buffer_guards() -> None:
    assert len(GeographicPrecisionClass) == 8
    assert len(EventConceptClass) == 11

    # MET-2R: Unknown geometry MUST default to within_turkiye_boundary='UNKNOWN' and NOT_ASSESSED
    g_unknown = EventGeometryContract(
        geometry_id="g_unk",
        event_id="ev_unk",
        precision_class=GeographicPrecisionClass.UNKNOWN,
        geometry_role="UNKNOWN",
    )
    assert g_unknown.within_turkiye_boundary == "UNKNOWN"
    assert g_unknown.spatial_verification_status == "NOT_ASSESSED"

    # Reject asserting within_turkiye_boundary='YES' for UNKNOWN or empty geometry
    with pytest.raises(ValueError, match="UNKNOWN"):
        EventGeometryContract(
            geometry_id="g_bad_unk",
            event_id="ev_1",
            precision_class=GeographicPrecisionClass.UNKNOWN,
            geometry_role="UNKNOWN",
            within_turkiye_boundary="YES",
            spatial_verification_status="VERIFIED",
            boundary_source_revision="gb-6.0.0",
        )

    # Reject asserting YES without boundary_source_revision
    with pytest.raises(ValueError, match="boundary_source_revision"):
        EventGeometryContract(
            geometry_id="g_no_rev",
            event_id="ev_1",
            precision_class=GeographicPrecisionClass.APPROXIMATE_POINT,
            geometry_role="REPORTED_LOCATION",
            geometry_type="Point",
            srid=4326,
            within_turkiye_boundary="YES",
            spatial_verification_status="VERIFIED",
        )

    # District centroid fallback cannot be EXACT_REPORTED_POINT
    with pytest.raises(ValueError, match="EXACT_REPORTED_POINT"):
        EventGeometryContract(
            geometry_id="g_bad_1",
            event_id="ev_1",
            precision_class=GeographicPrecisionClass.EXACT_REPORTED_POINT,
            geometry_role="REPORTED_LOCATION",
            geometry_type="Point",
            srid=4326,
            is_district_centroid_fallback=True,
        )

    # Buffer cannot be passed off as actual damage footprint
    with pytest.raises(ValueError, match="BUFFER_ESTIMATE"):
        EventGeometryContract(
            geometry_id="g_bad_2",
            event_id="ev_1",
            precision_class=GeographicPrecisionClass.AFFECTED_REGION,
            geometry_role="REPORTED_LOCATION",
            geometry_type="Polygon",
            srid=4326,
            is_buffer_footprint=True,
        )

    valid_geom = EventGeometryContract(
        geometry_id="g_ok",
        event_id="ev_1",
        precision_class=GeographicPrecisionClass.ADMINISTRATIVE_AREA,
        geometry_role="ADMIN_BOUNDARY",
        geometry_type="Polygon",
        srid=4326,
        is_district_centroid_fallback=True,
        within_turkiye_boundary="YES",
        spatial_verification_status="VERIFIED",
        boundary_source_revision="geoboundaries-6.0.0-tur-adm1",
    )
    assert valid_geom.within_turkiye_boundary == "YES"


def test_tornado_and_hail_met2r_temporal_scale_and_threshold_contracts() -> None:
    # UNKNOWN precision forbids exact date
    with pytest.raises(ValueError, match="UNKNOWN"):
        TornadoEventContract(
            source_event_id="t_1",
            classification="TORNADO",
            occurrence_precision=EventDatePrecision.UNKNOWN,
            occurrence_date=date(2024, 5, 1),
        )

    # EXACT_UTC forbids date-only without timezone-aware timestamp
    with pytest.raises(ValueError, match="EXACT_UTC"):
        TornadoEventContract(
            source_event_id="t_exact_bad",
            classification="TORNADO",
            occurrence_precision=EventDatePrecision.EXACT_UTC,
            occurrence_date=date(2024, 5, 1),
        )

    # YEAR/MONTH precision forbids exact occurrence_date
    with pytest.raises(ValueError, match="MONTH precision"):
        HailEventContract(
            source_event_id="h_month_bad",
            occurrence_precision=EventDatePrecision.MONTH,
            occurrence_date=date(2024, 5, 1),
            occurrence_date_text="2024-05",
        )

    # Reversed occurrence window forbidden
    with pytest.raises(ValueError, match="cannot precede"):
        TornadoEventContract(
            source_event_id="t_rev",
            classification="TORNADO",
            occurrence_precision=EventDatePrecision.EXACT_UTC,
            occurrence_window_start_utc=datetime(2024, 5, 2, 12, 0, tzinfo=UTC),
            occurrence_window_end_utc=datetime(2024, 5, 2, 11, 0, tzinfo=UTC),
        )

    # Tornado F / EF / IF scale format validation
    with pytest.raises(ValueError, match="FUJITA"):
        TornadoEventContract(
            source_event_id="t_bad_f",
            classification="TORNADO",
            occurrence_precision=EventDatePrecision.DAY,
            occurrence_date=date(2024, 5, 1),
            intensity_scale=TornadoIntensityScale.FUJITA,
            intensity_rating="EF2",
        )
    with pytest.raises(ValueError, match="IF_SCALE"):
        TornadoEventContract(
            source_event_id="t_bad_if",
            classification="TORNADO",
            occurrence_precision=EventDatePrecision.DAY,
            occurrence_date=date(2024, 5, 1),
            intensity_scale=TornadoIntensityScale.IF_SCALE,
            intensity_rating="IF6",
        )

    t_valid = TornadoEventContract(
        source_event_id="t_ok",
        classification="WATERSPOUT",
        occurrence_precision=EventDatePrecision.EXACT_UTC,
        occurrence_window_start_utc=datetime(2024, 5, 1, 14, 30, tzinfo=UTC),
        intensity_scale=TornadoIntensityScale.IF_SCALE,
        intensity_rating="IF1.5",
        track_evidence_type="OBSERVED_TRACK",
    )
    assert t_valid.fujita_equated_to_ef is False
    assert t_valid.wind_derived_from_damage_rating is False

    # Hail diameter vs threshold operator consistency
    with pytest.raises(ValueError, match="contradicts"):
        HailEventContract(
            source_event_id="h_contradict",
            occurrence_precision=EventDatePrecision.DAY,
            occurrence_date=date(2024, 6, 10),
            max_hail_diameter_cm=2.0,
            severe_threshold_cm_definition=2.0,
            threshold_operator=">",
            exceeds_severe_threshold=True,
        )

    # Unknown diameter cannot assert exceeds_severe_threshold=True without verified_size_class_evidence
    with pytest.raises(ValueError, match="verified_size_class_evidence"):
        HailEventContract(
            source_event_id="h_unverified_class",
            occurrence_precision=EventDatePrecision.DAY,
            occurrence_date=date(2024, 6, 10),
            max_hail_diameter_cm=None,
            reported_size_class="walnut",
            verified_size_class_evidence=False,
            exceeds_severe_threshold=True,
        )

    h_ok = HailEventContract(
        source_event_id="h_ok",
        occurrence_precision=EventDatePrecision.DAY,
        occurrence_date=date(2024, 6, 10),
        max_hail_diameter_cm=None,
        reported_size_class="golf_ball_verified",
        verified_size_class_evidence=True,
        exceeds_severe_threshold=True,
    )
    assert h_ok.max_hail_diameter_cm is None


def test_duplicate_impact_aggregate_coverage_and_collocation_contracts() -> None:
    # Duplicate relation cannot link identical record to itself
    with pytest.raises(ValueError, match="two distinct"):
        EventDuplicateRelationContract(
            relation_id="d1",
            primary_record_id="r1",
            secondary_record_id="r1",
            status=DuplicateRelationStatus.POSSIBLE_DUPLICATE,
            reconciliation_factors=("time_overlap",),
            notes="invalid self link",
        )

    # Impact: duplicate (event_id, impact_scope) MUST NOT be summed even with same currency/year
    imp_a = ImpactReportContract(
        impact_id="i1",
        event_id="e1",
        impact_scope="EVENT_TOTAL",
        source_dataset_id="s1",
        source_revision="v1",
        economic_loss_amount=100.0,
        economic_loss_currency="TRY",
        economic_loss_price_year=2024,
    )
    imp_dup_same_event = ImpactReportContract(
        impact_id="i2",
        event_id="e1",
        impact_scope="EVENT_TOTAL",
        source_dataset_id="s2",
        source_revision="v1",
        economic_loss_amount=120.0,
        economic_loss_currency="TRY",
        economic_loss_price_year=2024,
    )
    with pytest.raises(ValueError, match="Duplicate impact report"):
        sum_economic_losses_strict([imp_a, imp_dup_same_event])

    # Synthetic impact blocked from real summary by default
    imp_syn = ImpactReportContract(
        impact_id="i_syn",
        event_id="e2",
        source_dataset_id="s1",
        source_revision="v1",
        economic_loss_amount=50.0,
        economic_loss_currency="TRY",
        economic_loss_price_year=2024,
        is_synthetic=True,
    )
    with pytest.raises(ValueError, match="Synthetic"):
        sum_economic_losses_strict([imp_a, imp_syn])

    # License-restricted impact blocked
    imp_lic = ImpactReportContract(
        impact_id="i_lic",
        event_id="e3",
        source_dataset_id="s_restricted",
        source_revision="v1",
        license_eligible=False,
        economic_loss_amount=50.0,
        economic_loss_currency="TRY",
        economic_loss_price_year=2024,
    )
    with pytest.raises(ValueError, match="License-restricted"):
        sum_economic_losses_strict([imp_a, imp_lic])

    # Distinct events with same currency/year sum cleanly
    imp_b = ImpactReportContract(
        impact_id="i3",
        event_id="e2",
        impact_scope="EVENT_TOTAL",
        source_dataset_id="s1",
        source_revision="v1",
        economic_loss_amount=250.0,
        economic_loss_currency="TRY",
        economic_loss_price_year=2024,
    )
    assert sum_economic_losses_strict([imp_a, imp_b]) == 350.0

    # Verified MGM aggregate references carry explicit report document provenance
    assert len(VERIFIED_MGM_AGGREGATE_REFERENCES) == 2
    for agg in VERIFIED_MGM_AGGREGATE_REFERENCES:
        assert agg.is_aggregate_summary is True
        assert agg.can_generate_event_level_records is False
        assert agg.report_document_title
        assert agg.report_table_or_page_ref
        assert agg.access_evidence

    cov = ObservationCoverageAndBiasContract(
        scope_id="tur_national_v1",
        population_reporting_bias="Higher reporting density in urban corridors.",
        media_reporting_bias="Media-sourced events under-report rural storms.",
        urban_rural_bias="Rural agricultural hail under-reported.",
        radar_and_station_coverage_note="MGM radar/lightning not ingested.",
        reporting_practice_change_note="MAbis/FEVK reporting evolved across 1940-2025.",
    )
    assert cov.negative_labels_generated is False
    assert cov.absence_of_record_means_zero_events is False

    colloc = StationEventCollocationContract(
        collocation_id="c1",
        event_id="e1",
        station_uid="ghcn:TUM00017060",
        spatial_distance_km=12.4,
        temporal_overlap_hours=24.0,
        event_precision=EventDatePrecision.DAY,
        station_temporal_coverage="1991-2025",
        available_variables=("TMAX", "PRCP"),
        observation_qc_summary="VALID",
        spatial_support="POINT_STATION_VS_EVENT",
        association_status="CANDIDATE_COLLOCATED",
    )
    assert colloc.proves_tornado_or_event is False
    assert colloc.usable_as_historical_forecast_feature is False


def test_15_dimension_quality_scopes_accounting_and_met2_api_routes() -> None:
    assert len(MET2_QUALITY_DIMENSIONS) == 15
    gates = evaluate_met2_quality_gates(real_event_records_acquired=0)
    assert len(gates) == 15
    by_dim = {g.dimension: g for g in gates}
    # MET-2R: 0-byte HEAD probe is NOT asset_checksum PASS; unacquired real events are NOT_ASSESSED
    assert by_dim["asset_checksum"].status == DataQualityGateStatus.NOT_APPLICABLE
    assert (
        by_dim["temporal_evidence"].scope
        == QualityAssessmentScope.REAL_EVENT_INVENTORY_ASSESSMENT
    )
    assert by_dim["temporal_evidence"].status == DataQualityGateStatus.NOT_ASSESSED
    assert by_dim["geographic_precision"].status == DataQualityGateStatus.NOT_ASSESSED
    assert by_dim["duplicate_assessment"].status == DataQualityGateStatus.NOT_ASSESSED
    assert by_dim["impact_provenance"].status == DataQualityGateStatus.NOT_ASSESSED

    # Accounting monotonicity guard
    with pytest.raises(ValueError, match="parsed_count"):
        EventInventoryAccounting(
            acquired_count=0,
            parsed_count=1,
            normalized_count=0,
            quarantined_count=0,
            excluded_count=0,
            unresolved_count=0,
            aggregate_summary_count=2,
        )

    acct = EventInventoryAccounting(
        acquired_count=0,
        parsed_count=0,
        normalized_count=0,
        quarantined_count=0,
        excluded_count=0,
        unresolved_count=0,
        aggregate_summary_count=2,
        confirmed_independent_physical_events=None,
    )
    assert acct.dimensions_are_independent_non_summable is True
    assert acct.confirmed_independent_physical_events is None

    # All 13 MET-2 routes exist and return 503 when DB is unavailable
    app = create_app(
        Settings.model_validate(
            {
                "database_url": "postgresql+psycopg://test:test@127.0.0.1:5432/test",
                "env": "development",
            }
        )
    )

    async def _broken_db():
        mock_conn = AsyncMock()
        mock_conn.execute.side_effect = OperationalError(
            "SELECT 1", {}, Exception("down")
        )
        yield mock_conn

    app.dependency_overrides[operational_connection] = _broken_db
    client = TestClient(app, base_url="http://127.0.0.1")
    met2_paths = (
        "/api/v1/meteorology/events",
        "/api/v1/meteorology/events/statistics",
        "/api/v1/meteorology/events/geojson",
        "/api/v1/meteorology/events/coverage",
        "/api/v1/meteorology/events/quality",
        "/api/v1/meteorology/events/ev-sample-1",
        "/api/v1/meteorology/events/ev-sample-1/sources",
        "/api/v1/meteorology/events/ev-sample-1/geometry",
        "/api/v1/meteorology/events/ev-sample-1/impacts",
        "/api/v1/meteorology/events/ev-sample-1/verification",
        "/api/v1/meteorology/inventory",
        "/api/v1/meteorology/inventory/statistics",
        "/api/v1/meteorology/aggregate-statistics",
    )
    for path in met2_paths:
        resp = client.get(path)
        assert resp.status_code == 503, (
            f"Expected 503 for {path}, got {resp.status_code}"
        )
    app.dependency_overrides.clear()
