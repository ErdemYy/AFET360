"""Comprehensive deterministic test suite for AFET360 MET-0 Meteorology Foundation."""

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.meteorology.contracts import (
    CalibrationStatus,
    CanonicalExtremeEventContract,
    EnsembleSummaryContract,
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

    # Institutional and gated sources must fail closed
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

    # Attempting to mark an UNKNOWN or LICENSE_REVIEW_REQUIRED source as eligible must fail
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


def test_unit_conversions_and_physical_bounds() -> None:
    assert kelvin_to_celsius(273.15) == 0.0
    assert kelvin_to_celsius(300.15) == 27.0
    assert celsius_to_kelvin(0.0) == 273.15
    assert kmh_to_ms(36.0) == 10.0
    assert ms_to_kmh(10.0) == 36.0
    assert mm_per_s_to_mm_per_h(0.001) == 3.6
    assert mm_per_h_to_mm_per_s(3.6) == 0.001
    assert meters_to_millimeters(0.0125) == 12.5

    with pytest.raises(ValueError):
        kelvin_to_celsius(-1.0)
    with pytest.raises(ValueError):
        celsius_to_kelvin(-300.0)
    with pytest.raises(ValueError):
        kmh_to_ms(-5.0)
    with pytest.raises(ValueError):
        mm_per_s_to_mm_per_h(-0.1)


def test_precipitation_accumulation_semantics_era5_land() -> None:
    # 01:00 UTC starts new daily reset; 02:00 and 03:00 are cumulative from 00:00 UTC
    cumulative_m = [0.002, 0.005, 0.005, 0.001]
    hours_utc = [1, 2, 3, 1]
    hourly_mm = deaccumulate_era5_land_hourly(cumulative_m, hours_utc)
    assert hourly_mm == [2.0, 3.0, 0.0, 1.0]

    # Non-monotonic drop within same UTC day must raise
    with pytest.raises(ValueError):
        deaccumulate_era5_land_hourly([0.005, 0.002], [1, 2])


def test_forecast_temporal_integrity_and_strict_as_of() -> None:
    init_t = datetime(2025, 6, 15, 0, 0, tzinfo=UTC)
    issue_t = datetime(2025, 6, 15, 3, 30, tzinfo=UTC)
    pub_t = datetime(2025, 6, 15, 3, 50, tzinfo=UTC)
    valid_t = datetime(2025, 6, 16, 0, 0, tzinfo=UTC)
    retr_t = datetime(2025, 6, 16, 1, 0, tzinfo=UTC)

    # Valid strict as-of forecast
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

    # Reanalysis CANNOT be strict as-of eligible for forecast replay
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

    # valid_time before model_initialization_time must fail
    with pytest.raises(ValidationError):
        ForecastTemporalEnvelope(
            model_name="noaa_gfs_025",
            revision_version="v16.3",
            data_origin=DataOrigin.FORECAST,
            concept_type=MeteorologicalConceptType.NUMERICAL_FORECAST,
            model_initialization_time=valid_t,
            valid_time=init_t,
            lead_time_hours=0.0,
            retrieved_at=retr_t,
        )

    # Synthetic mismatch must fail
    with pytest.raises(ValidationError):
        ForecastTemporalEnvelope(
            model_name="synthetic_test",
            revision_version="v1",
            data_origin=DataOrigin.SYNTHETIC,
            concept_type=MeteorologicalConceptType.NUMERICAL_FORECAST,
            model_initialization_time=init_t,
            valid_time=valid_t,
            lead_time_hours=24.0,
            retrieved_at=retr_t,
            is_synthetic=False,
        )


def test_ensemble_contract_separates_exceedance_from_calibrated_probability() -> None:
    uncalibrated = EnsembleSummaryContract(
        model_name="noaa_gefs_v12",
        variable_name="precipitation",
        unit="mm",
        forecast_lead_hours=24.0,
        member_count=31,
        control_member_id="gec00",
        perturbed_member_count=30,
        ensemble_mean=18.5,
        ensemble_spread=6.2,
        quantiles={"p10": 9.0, "p50": 17.5, "p90": 28.0},
        threshold_value=25.0,
        threshold_exceedance_fraction=0.22,
        calibration_status=CalibrationStatus.UNCALIBRATED,
        calibrated_probability=None,
    )
    assert uncalibrated.calibrated_probability is None

    # Populating calibrated_probability while UNCALIBRATED must fail
    with pytest.raises(ValidationError):
        EnsembleSummaryContract(
            model_name="noaa_gefs_v12",
            variable_name="precipitation",
            unit="mm",
            forecast_lead_hours=24.0,
            member_count=31,
            control_member_id="gec00",
            perturbed_member_count=30,
            ensemble_mean=18.5,
            ensemble_spread=6.2,
            quantiles={"p50": 17.5},
            threshold_value=25.0,
            threshold_exceedance_fraction=0.22,
            calibration_status=CalibrationStatus.UNCALIBRATED,
            calibrated_probability=0.22,
        )


def test_historical_event_unknown_date_and_canonical_separation() -> None:
    # Unknown event date must keep timestamps None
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

    # Aggregate summary with fabricated coordinates must fail
    with pytest.raises(ValidationError):
        EventSourceRecordContract(
            source_record_id="src-bad-agg",
            source_dataset_id="mgm_annual_disaster_reports",
            source_revision="2025-report",
            hazard_type=MeteorologicalHazardType.HAIL,
            concept_type=MeteorologicalConceptType.REPORTED_DISASTER_IMPACT,
            data_origin=DataOrigin.OBSERVED,
            is_aggregate_summary=True,
            occurrence_date_precision=EventDatePrecision.YEAR,
            latitude=39.93,
            longitude=32.85,
            verification_evidence="Fabricated point from annual total",
        )

    # Canonical event must reject overlap between primary and duplicate IDs
    with pytest.raises(ValidationError):
        CanonicalExtremeEventContract(
            canonical_event_id="ev-001",
            hazard_type=MeteorologicalHazardType.SEVERE_WIND,
            source_record_ids=("src-001",),
            duplicate_record_ids=("src-001",),
            occurrence_date_precision=EventDatePrecision.DAY,
            reporting_bias_note="Multi-district wind reports consolidated.",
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


def test_variable_registry_coverage() -> None:
    assert len(METEOROLOGY_VARIABLES) == 27
    ids = {v.variable_id for v in METEOROLOGY_VARIABLES}
    for required in (
        "temperature_2m",
        "daily_tmax",
        "daily_tmin",
        "relative_humidity_2m",
        "dew_point_2m",
        "surface_pressure",
        "mean_sea_level_pressure",
        "precipitation",
        "snowfall",
        "snow_depth",
        "snow_water_equivalent",
        "wind_u_10m",
        "wind_v_10m",
        "wind_speed_10m",
        "wind_direction_10m",
        "wind_gust_10m",
        "soil_moisture",
        "cape",
        "cin",
        "lifted_index",
        "vertical_wind_shear_0_6km",
        "freezing_level_height",
        "convective_precipitation",
        "visibility",
        "cloud_cover",
        "aerosol_optical_depth",
        "dust_concentration",
    ):
        assert required in ids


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

    # Verify all 9 MET-0 read-only endpoints
    cap = client.get("/api/v1/meteorology/capabilities")
    assert cap.status_code == 200
    cap_data = cap.json()
    assert cap_data["phase"] == "MET-0"
    assert cap_data["model_training_status"] == "MODEL_NOT_TRAINED"
    assert cap_data["operational_research_forecast_active"] is False
    assert cap_data["official_warning_integration_active"] is False
    assert cap_data["existing_weather_pilot_preserved"] is True

    tax = client.get("/api/v1/meteorology/taxonomy")
    assert tax.status_code == 200
    assert tax.json()["hazard_count"] == 19
    assert tax.json()["concept_count"] == 13

    src = client.get("/api/v1/meteorology/sources")
    assert src.status_code == 200
    assert src.json()["fail_closed_policy"] is True
    assert src.json()["blocked_count"] > 0

    src_elig = client.get("/api/v1/meteorology/sources?eligible_only=true")
    assert src_elig.status_code == 200
    assert src_elig.json()["blocked_count"] == 0

    var = client.get("/api/v1/meteorology/variables")
    assert var.status_code == 200
    assert var.json()["total_count"] == 27

    rd = client.get("/api/v1/meteorology/scientific-readiness")
    assert rd.status_code == 200
    assert rd.json()["model_status"] == "MODEL_NOT_TRAINED"
    assert rd.json()["model_ready"] is False

    geo = client.get("/api/v1/meteorology/geography/overview")
    assert geo.status_code == 200
    assert geo.json()["province_count"] == 81
    assert geo.json()["mugla_pilot_dependency"] is False
    assert geo.json()["geographic_scope_equals_validated_model_scope"] is False

    clim = client.get("/api/v1/meteorology/climatology/definitions")
    assert clim.status_code == 200
    assert clim.json()["candidate_normal_period"] == "1991-2020"
    assert clim.json()["baseline_frozen"] is False
    assert len(clim.json()["indices"]) == 16

    fc = client.get("/api/v1/meteorology/forecast-status")
    assert fc.status_code == 200
    assert fc.json()["operational_research_forecast_status"] == "INACTIVE"
    assert fc.json()["official_warning_integration_status"] == "INACTIVE"
    assert fc.json()["reanalysis_as_historical_forecast_allowed"] is False

    ms = client.get("/api/v1/meteorology/model-status")
    assert ms.status_code == 200
    assert ms.json()["model_status"] == "MODEL_NOT_TRAINED"
    assert ms.json()["model_ready"] is False

    # Existing Phase 2B Weather endpoints must remain intact (no namespace collision)
    w_loc = client.get("/api/v1/weather/locations")
    assert w_loc.status_code == 200
    assert len(w_loc.json()) == 3
    w_var = client.get("/api/v1/weather/variables")
    assert w_var.status_code == 200
    assert len(w_var.json()) > 0
