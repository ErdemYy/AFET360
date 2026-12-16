"""Comprehensive deterministic test suite for AFET360 MET-0 + MET-0R Hardened Contracts."""

from datetime import UTC, datetime
import math

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.meteorology.contracts import (
    CalibrationStatus,
    CanonicalExtremeEventContract,
    EnsembleSummaryContract,
    Era5LandDeaccumulationStatus,
    EventDatePrecision,
    EventSourceRecordContract,
    ForecastTemporalEnvelope,
    ResearchAdvisoryContract,
    StrictAsOfEvidenceClass,
    celsius_to_kelvin,
    deaccumulate_era5_land_hourly,
    kelvin_to_celsius,
    kmh_to_ms,
    meters_to_millimeters,
    mm_per_h_to_mm_per_s,
    mm_per_s_to_mm_per_h,
    ms_to_kmh,
)
from afet360_api.meteorology.source_registry import (
    METEOROLOGY_SOURCES,
    AcquisitionStatus,
    LicenseStatus,
    MeteorologySourceEntry,
    evaluate_source_ingestion_gate,
)
from afet360_api.meteorology.taxonomy import (
    CROSS_HAZARD_RELATIONS,
    METEOROLOGICAL_CONCEPTS,
    METEOROLOGICAL_TAXONOMY,
    MeteorologicalConceptType,
    MeteorologicalHazardType,
)
from afet360_api.meteorology.variable_registry import METEOROLOGY_VARIABLES
from afet360_api.science.common import DataOrigin, EvidenceClassification


def test_taxonomy_completeness_and_concept_separation() -> None:
    expected_hazards = {
        "EXTREME_HEAT",
        "HEATWAVE",
        "EXTREME_COLD",
        "COLD_WAVE",
        "EXTREME_PRECIPITATION",
        "SEVERE_WIND",
        "STORM",
        "SEVERE_CONVECTIVE_STORM",
        "TORNADO",
        "WATERSPOUT",
        "HAIL",
        "LIGHTNING",
        "HEAVY_SNOW",
        "BLIZZARD",
        "FREEZING_RAIN",
        "FROST",
        "DUST_STORM",
        "DENSE_FOG",
        "UNKNOWN",
    }
    registered_hazards = {entry.hazard_type.value for entry in METEOROLOGICAL_TAXONOMY}
    assert registered_hazards == expected_hazards
    assert len(METEOROLOGICAL_CONCEPTS) == 13

    concept_map = {c.concept: c for c in METEOROLOGICAL_CONCEPTS}
    assert (
        concept_map[
            MeteorologicalConceptType.REANALYSIS
        ].can_substitute_station_observation
        is False
    )
    assert (
        concept_map[MeteorologicalConceptType.NUMERICAL_FORECAST].is_direct_measurement
        is False
    )
    assert (
        concept_map[
            MeteorologicalConceptType.OFFICIAL_WARNING
        ].is_official_authority_output
        is True
    )
    assert (
        concept_map[
            MeteorologicalConceptType.RESEARCH_ADVISORY
        ].is_official_authority_output
        is False
    )

    assert len(CROSS_HAZARD_RELATIONS) == 8
    assert all(
        rel.is_deterministic_causality is False for rel in CROSS_HAZARD_RELATIONS
    )


def test_source_registry_fail_closed_policy() -> None:
    assert len(METEOROLOGY_SOURCES) >= 15
    source_map = {s.dataset_id: s for s in METEOROLOGY_SOURCES}

    for gated_id in (
        "mgm_annual_disaster_reports",
        "mgm_mevbis_stations",
        "mgm_radar_and_lightning",
        "mgm_meteouyari",
        "afad_disaster_inventories",
        "essl_eswd",
        "ecmwf_efi",
        "ecmwf_open_data_ifs_ens",
    ):
        assert source_map[gated_id].production_ingestion_eligible is False
        gate = evaluate_source_ingestion_gate(source_map[gated_id])
        assert gate["eligible"] is False
        assert gate["fail_closed_status"] == "BLOCKED"

    # Separate license vs API terms fields present
    om = source_map["open_meteo_historical_weather"]
    assert "NON-COMMERCIAL" in om.commercial_restrictions
    assert om.data_license
    assert om.api_terms
    assert om.upstream_third_party_attribution_note

    with pytest.raises(ValidationError):
        MeteorologySourceEntry(
            dataset_id="invalid_unknown_source",
            provider="Test",
            product_name="Unverified Product",
            version="v1",
            official_url="https://example.org",
            doi=None,
            geographic_coverage="Turkiye",
            temporal_coverage="2020-2025",
            native_spatial_resolution="10 km",
            temporal_resolution="Hourly",
            data_origin=DataOrigin.OBSERVED,
            concept_type=MeteorologicalConceptType.STATION_OBSERVATION,
            variables=("temperature_2m",),
            unit_conventions="SI",
            forecast_cycle=None,
            forecast_horizon=None,
            publication_latency="Daily",
            access_method="HTTPS",
            authentication="None",
            license="Unknown",
            license_status=LicenseStatus.UNKNOWN,
            attribution="Test",
            commercial_restrictions="Unknown",
            redistribution_rights="Unknown",
            derived_product_rights="Unknown",
            acquisition_status=AcquisitionStatus.DOC_VERIFIED_NOT_INGESTED,
            production_ingestion_eligible=True,
            expected_volume="Low",
            scientific_limitations="Test",
        )


def test_unit_conversions_finite_and_physical_bounds() -> None:
    assert kelvin_to_celsius(273.15) == 0.0
    assert kelvin_to_celsius(300.15) == 27.0
    assert celsius_to_kelvin(0.0) == 273.15
    assert kmh_to_ms(36.0) == 10.0
    assert ms_to_kmh(10.0) == 36.0
    assert mm_per_s_to_mm_per_h(0.001) == 3.6
    assert mm_per_h_to_mm_per_s(3.6) == 0.001
    assert meters_to_millimeters(0.0125) == 12.5

    # Reject NaN / Inf in all unit conversions (MET-0R)
    for bad in (math.nan, math.inf, -math.inf):
        with pytest.raises(ValueError):
            kelvin_to_celsius(bad)
        with pytest.raises(ValueError):
            celsius_to_kelvin(bad)
        with pytest.raises(ValueError):
            kmh_to_ms(bad)
        with pytest.raises(ValueError):
            ms_to_kmh(bad)
        with pytest.raises(ValueError):
            mm_per_s_to_mm_per_h(bad)
        with pytest.raises(ValueError):
            mm_per_h_to_mm_per_s(bad)
        with pytest.raises(ValueError):
            meters_to_millimeters(bad)

    with pytest.raises(ValueError):
        kelvin_to_celsius(-1.0)
    with pytest.raises(ValueError):
        celsius_to_kelvin(-300.0)
    with pytest.raises(ValueError):
        kmh_to_ms(-5.0)
    with pytest.raises(ValueError):
        mm_per_s_to_mm_per_h(-0.1)


def test_era5_land_deaccumulation_all_met0r_edge_cases() -> None:
    # 1. First timestamp 01 UTC -> valid daily reset
    s1 = deaccumulate_era5_land_hourly(
        [
            datetime(2024, 2, 28, 1, 0, tzinfo=UTC),
            datetime(2024, 2, 28, 2, 0, tzinfo=UTC),
        ],
        [0.002, 0.005],
    )
    assert s1[0].value_mm == 2.0
    assert s1[0].quality_status == Era5LandDeaccumulationStatus.VALID_DAILY_RESET_01UTC
    assert s1[1].value_mm == 3.0
    assert s1[1].quality_status == Era5LandDeaccumulationStatus.VALID

    # 2. First timestamp 12 UTC with no predecessor -> None + MISSING_PREDECESSOR
    s2 = deaccumulate_era5_land_hourly(
        [
            datetime(2024, 7, 15, 12, 0, tzinfo=UTC),
            datetime(2024, 7, 15, 13, 0, tzinfo=UTC),
        ],
        [0.010, 0.014],
    )
    assert s2[0].value_mm is None
    assert s2[0].quality_status == Era5LandDeaccumulationStatus.MISSING_PREDECESSOR
    assert s2[1].value_mm == 4.0
    assert s2[1].quality_status == Era5LandDeaccumulationStatus.VALID

    # 3 & 4 & 5 & 6. 23 -> 00 -> 01 UTC across leap-year Feb 28 -> Feb 29 -> Mar 1 & year boundary
    s_leap = deaccumulate_era5_land_hourly(
        [
            datetime(2024, 2, 28, 23, 0, tzinfo=UTC),
            datetime(2024, 2, 29, 0, 0, tzinfo=UTC),
            datetime(2024, 2, 29, 1, 0, tzinfo=UTC),
        ],
        [0.010, 0.012, 0.003],
    )
    assert s_leap[0].value_mm is None  # 23 UTC initial has no predecessor
    assert s_leap[1].value_mm == 2.0  # 00 UTC = previous day total minus 23 UTC
    assert s_leap[2].value_mm == 3.0  # 01 UTC = new leap-day reset

    s_year = deaccumulate_era5_land_hourly(
        [
            datetime(2024, 12, 31, 23, 0, tzinfo=UTC),
            datetime(2025, 1, 1, 0, 0, tzinfo=UTC),
            datetime(2025, 1, 1, 1, 0, tzinfo=UTC),
        ],
        [0.020, 0.025, 0.001],
    )
    assert s_year[1].value_mm == 5.0
    assert s_year[2].value_mm == 1.0

    # 7. Missing predecessor hour (gap > 1h) -> None + MISSING_PREDECESSOR
    s_gap = deaccumulate_era5_land_hourly(
        [
            datetime(2024, 7, 15, 1, 0, tzinfo=UTC),
            datetime(2024, 7, 15, 3, 0, tzinfo=UTC),
        ],
        [0.001, 0.004],
    )
    assert s_gap[0].value_mm == 1.0
    assert s_gap[1].value_mm is None
    assert s_gap[1].quality_status == Era5LandDeaccumulationStatus.MISSING_PREDECESSOR
    assert s_gap[1].source_interval_hours == 2.0

    # 8. Duplicate timestamp -> ValueError
    with pytest.raises(ValueError, match="Duplicate"):
        deaccumulate_era5_land_hourly(
            [
                datetime(2024, 7, 15, 1, 0, tzinfo=UTC),
                datetime(2024, 7, 15, 1, 0, tzinfo=UTC),
            ],
            [0.001, 0.001],
        )

    # 9. Out-of-order timestamp -> ValueError
    with pytest.raises(ValueError, match="Out-of-order"):
        deaccumulate_era5_land_hourly(
            [
                datetime(2024, 7, 15, 2, 0, tzinfo=UTC),
                datetime(2024, 7, 15, 1, 0, tzinfo=UTC),
            ],
            [0.002, 0.001],
        )

    # 10. NaN / Inf -> ValueError
    with pytest.raises(ValueError, match="finite"):
        deaccumulate_era5_land_hourly(
            [datetime(2024, 7, 15, 1, 0, tzinfo=UTC)], [math.nan]
        )

    # 11. Negative accumulation beyond tolerance -> ValueError
    with pytest.raises(ValueError, match="Non-monotonic"):
        deaccumulate_era5_land_hourly(
            [
                datetime(2024, 7, 15, 1, 0, tzinfo=UTC),
                datetime(2024, 7, 15, 2, 0, tzinfo=UTC),
            ],
            [0.005, 0.002],
        )

    # 12. Small negative numerical artefact within tolerance -> clamped 0.0
    s_neg = deaccumulate_era5_land_hourly(
        [
            datetime(2024, 7, 15, 1, 0, tzinfo=UTC),
            datetime(2024, 7, 15, 2, 0, tzinfo=UTC),
        ],
        [0.005, 0.005 - 5e-8],
    )
    assert s_neg[1].value_mm == 0.0
    assert (
        s_neg[1].quality_status
        == Era5LandDeaccumulationStatus.VALID_SMALL_NEGATIVE_CLAMPED
    )

    # 13. Missing source value propagates MISSING_PREDECESSOR to next hour
    s_null = deaccumulate_era5_land_hourly(
        [
            datetime(2024, 7, 15, 1, 0, tzinfo=UTC),
            datetime(2024, 7, 15, 2, 0, tzinfo=UTC),
            datetime(2024, 7, 15, 3, 0, tzinfo=UTC),
        ],
        [0.001, None, 0.004],
    )
    assert s_null[1].value_mm is None
    assert s_null[1].quality_status == Era5LandDeaccumulationStatus.MISSING_SOURCE_VALUE
    assert s_null[2].value_mm is None
    assert s_null[2].quality_status == Era5LandDeaccumulationStatus.MISSING_PREDECESSOR

    # 14. Multi-hour accumulation (3-hourly interval)
    s_3h = deaccumulate_era5_land_hourly(
        [
            datetime(2024, 7, 15, 3, 0, tzinfo=UTC),
            datetime(2024, 7, 15, 6, 0, tzinfo=UTC),
        ],
        [0.003, 0.009],
        expected_interval_hours=3,
    )
    assert s_3h[0].value_mm == 3.0
    assert s_3h[1].value_mm == 6.0


def test_forecast_temporal_integrity_and_strict_as_of_cutoff() -> None:
    init_t = datetime(2025, 6, 15, 0, 0, tzinfo=UTC)
    issue_t = datetime(2025, 6, 15, 3, 30, tzinfo=UTC)
    pub_t = datetime(2025, 6, 15, 3, 50, tzinfo=UTC)
    valid_t = datetime(2025, 6, 16, 0, 0, tzinfo=UTC)
    retr_t = datetime(2025, 6, 16, 1, 0, tzinfo=UTC)

    valid_env = ForecastTemporalEnvelope(
        model_name="noaa_gfs_025",
        revision_version="v16.3",
        data_origin=DataOrigin.FORECAST,
        concept_type=MeteorologicalConceptType.NUMERICAL_FORECAST,
        model_initialization_time=init_t,
        forecast_issue_time=issue_t,
        publication_time=pub_t,
        valid_time=valid_t,
        lead_time_hours=24.0,
        retrieved_at=retr_t,
        availability_evidence=StrictAsOfEvidenceClass.VERIFIED_ARCHIVE_METADATA,
        as_of_eligible=True,
        is_synthetic=False,
    )
    assert valid_env.as_of_eligible is True
    # Available at cutoff >= publication_time, NOT available when publication_time > cutoff
    assert (
        valid_env.is_available_at_cutoff(datetime(2025, 6, 15, 4, 0, tzinfo=UTC))
        is True
    )
    assert (
        valid_env.is_available_at_cutoff(datetime(2025, 6, 15, 3, 0, tzinfo=UTC))
        is False
    )

    # Reanalysis CANNOT be strict as-of eligible
    with pytest.raises(ValidationError):
        ForecastTemporalEnvelope(
            model_name="ecmwf_era5",
            revision_version="era5",
            data_origin=DataOrigin.REANALYSIS,
            concept_type=MeteorologicalConceptType.REANALYSIS,
            model_initialization_time=init_t,
            forecast_issue_time=issue_t,
            publication_time=pub_t,
            valid_time=valid_t,
            lead_time_hours=24.0,
            retrieved_at=retr_t,
            availability_evidence=StrictAsOfEvidenceClass.VERIFIED_ARCHIVE_METADATA,
            as_of_eligible=True,
            is_synthetic=False,
        )

    # Missing publication_time CANNOT be strict as-of eligible
    with pytest.raises(ValidationError):
        ForecastTemporalEnvelope(
            model_name="open_meteo_icon",
            revision_version="v1",
            data_origin=DataOrigin.FORECAST,
            concept_type=MeteorologicalConceptType.NUMERICAL_FORECAST,
            model_initialization_time=init_t,
            forecast_issue_time=None,
            publication_time=None,
            valid_time=valid_t,
            lead_time_hours=24.0,
            retrieved_at=retr_t,
            availability_evidence=StrictAsOfEvidenceClass.VERIFIED_SOURCE_METADATA,
            as_of_eligible=True,
            is_synthetic=False,
        )


def test_ensemble_contract_accounting_quantiles_and_calibration_provenance() -> None:
    uncalibrated = EnsembleSummaryContract(
        model_name="noaa_gefs_v12",
        variable_name="precipitation",
        unit="mm",
        forecast_lead_hours=24.0,
        expected_member_count=31,
        available_member_count=30,
        control_member_id="gec00",
        expected_perturbed_member_count=30,
        ensemble_mean=18.5,
        ensemble_spread=6.2,
        quantiles={"p10": 9.0, "p50": 17.5, "p90": 28.0},
        threshold_value=25.0,
        threshold_exceedance_fraction=6 / 30,
        calibration_status=CalibrationStatus.UNCALIBRATED,
        calibrated_probability=None,
    )
    assert uncalibrated.completeness_fraction == round(30 / 31, 6)

    # expected_member_count != 1 + expected_perturbed_member_count must fail
    with pytest.raises(ValidationError):
        EnsembleSummaryContract(
            model_name="noaa_gefs_v12",
            variable_name="precipitation",
            unit="mm",
            forecast_lead_hours=24.0,
            expected_member_count=32,
            available_member_count=30,
            control_member_id="gec00",
            expected_perturbed_member_count=30,
            ensemble_mean=18.5,
            ensemble_spread=6.2,
            quantiles={"p10": 9.0, "p50": 17.5, "p90": 28.0},
            threshold_value=25.0,
            threshold_exceedance_fraction=0.2,
        )

    # Non-monotonic quantiles must fail
    with pytest.raises(ValidationError):
        EnsembleSummaryContract(
            model_name="noaa_gefs_v12",
            variable_name="precipitation",
            unit="mm",
            forecast_lead_hours=24.0,
            expected_member_count=31,
            available_member_count=31,
            control_member_id="gec00",
            expected_perturbed_member_count=30,
            ensemble_mean=18.5,
            ensemble_spread=6.2,
            quantiles={"p10": 20.0, "p50": 17.5, "p90": 28.0},
            threshold_value=25.0,
            threshold_exceedance_fraction=0.0,
        )

    # CALIBRATED without artifact/version/validation provenance must fail
    with pytest.raises(ValidationError):
        EnsembleSummaryContract(
            model_name="noaa_gefs_v12",
            variable_name="precipitation",
            unit="mm",
            forecast_lead_hours=24.0,
            expected_member_count=31,
            available_member_count=31,
            control_member_id="gec00",
            expected_perturbed_member_count=30,
            ensemble_mean=18.5,
            ensemble_spread=6.2,
            quantiles={"p10": 9.0, "p50": 17.5, "p90": 28.0},
            threshold_value=25.0,
            threshold_exceedance_fraction=0.0,
            calibration_status=CalibrationStatus.CALIBRATED,
            calibrated_probability=0.15,
        )


def test_historical_event_precision_aggregate_and_canonical_separation() -> None:
    rec = EventSourceRecordContract(
        source_record_id="src-001",
        source_dataset_id="mgm_annual_disaster_reports",
        source_revision="2025-report",
        hazard_type=MeteorologicalHazardType.STORM,
        concept_type=MeteorologicalConceptType.REPORTED_DISASTER_IMPACT,
        data_origin=DataOrigin.OBSERVED,
        is_aggregate_summary=True,
        occurrence_date_precision=EventDatePrecision.UNKNOWN,
        occurrence_start_utc=None,
        occurrence_end_utc=None,
        verification_evidence="MGM 2025 annual aggregate table",
    )
    assert rec.occurrence_start_utc is None

    # YEAR precision cannot masquerade as exact timestamp
    with pytest.raises(ValidationError):
        EventSourceRecordContract(
            source_record_id="src-yr",
            source_dataset_id="afad_disaster_inventories",
            source_revision="v1",
            hazard_type=MeteorologicalHazardType.HAIL,
            concept_type=MeteorologicalConceptType.REPORTED_DISASTER_IMPACT,
            data_origin=DataOrigin.OBSERVED,
            occurrence_date_precision=EventDatePrecision.YEAR,
            is_exact_timestamp=True,
            occurrence_date_text="2024",
            verification_evidence="Year-only archive entry",
        )

    # Canonical event with independent_event_count without reconciliation_evidence must fail
    with pytest.raises(ValidationError):
        CanonicalExtremeEventContract(
            canonical_event_id="ev-001",
            hazard_type=MeteorologicalHazardType.SEVERE_WIND,
            source_record_ids=("src-001",),
            occurrence_date_precision=EventDatePrecision.DAY,
            occurrence_date_text="2024-05-12",
            reporting_bias_note="Wind report",
            independent_event_count=1,
            reconciliation_evidence=None,
        )


def test_no_fabricated_official_warnings() -> None:
    advisory = ResearchAdvisoryContract(
        advisory_id="adv-met0-test",
        hazard_type=MeteorologicalHazardType.HEATWAVE,
    )
    assert advisory.is_official_warning is False
    assert advisory.evidence_classification == EvidenceClassification.RESEARCH_ADVISORY

    with pytest.raises(ValidationError):
        ResearchAdvisoryContract(
            advisory_id="adv-bad",
            hazard_type=MeteorologicalHazardType.STORM,
            evidence_classification=EvidenceClassification.OFFICIAL_ALERT,
        )


def test_variable_registry_shear_proxy_separation() -> None:
    ids = {v.variable_id for v in METEOROLOGY_VARIABLES}
    assert "bulk_shear_10m_500hpa_proxy" in ids
    assert "vertical_wind_shear_0_6km_agl" in ids
    assert "vertical_wind_shear_0_6km" not in ids
    assert len(METEOROLOGY_VARIABLES) == 28


def test_meteorology_read_only_api_and_weather_regression() -> None:
    app = create_app(
        Settings.model_validate(
            {
                "database_url": "postgresql+psycopg://test:test@127.0.0.1:5432/test",
                "env": "development",
            }
        )
    )
    client = TestClient(app, base_url="http://127.0.0.1")

    for path in (
        "/api/v1/meteorology/capabilities",
        "/api/v1/meteorology/taxonomy",
        "/api/v1/meteorology/sources",
        "/api/v1/meteorology/variables",
        "/api/v1/meteorology/scientific-readiness",
        "/api/v1/meteorology/geography/overview",
        "/api/v1/meteorology/climatology/definitions",
        "/api/v1/meteorology/forecast-status",
        "/api/v1/meteorology/model-status",
    ):
        resp = client.get(path)
        assert resp.status_code == 200, f"Failed {path}: {resp.text}"

    assert client.get("/api/v1/meteorology/variables").json()["total_count"] == 28
    assert client.get("/api/v1/weather/locations").status_code == 200
    assert client.get("/api/v1/weather/variables").status_code == 200
