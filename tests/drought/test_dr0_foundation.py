"""DROUGHT-0: Comprehensive Contract, Registry, Adequacy, License, API & Migration Tests."""

from __future__ import annotations

from datetime import date, datetime, timezone
import math
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
import pytest
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.drought.contracts import (
    FLASH_DROUGHT_DEFINITION_FAMILY,
    SPEI_CANDIDATE_WINDOWS_MONTHS,
    SPI_CANDIDATE_WINDOWS_MONTHS,
    CompoundHeatDroughtContract,
    DroughtBaselineReference,
    DroughtDataQuality,
    DroughtEpisode,
    DroughtIndexResult,
    DroughtObservation,
    compute_warmup_start_date,
    evaluate_spei_adequacy,
    evaluate_spi_adequacy,
    validate_fitting_vs_evaluation_separation,
    validate_sequence_finite,
)
from afet360_api.drought.indicator_registry import (
    DROUGHT_INDICATOR_MAP,
    DROUGHT_INDICATOR_REGISTRY,
    DROUGHT_SEVERITY_SCHEMES,
)
from afet360_api.drought.readiness import build_drought_readiness
from afet360_api.drought.source_registry import (
    DROUGHT_SOURCE_MAP,
    DROUGHT_SOURCE_REGISTRY,
    AcquisitionGovernanceContext,
    evaluate_source_acquisition_eligibility,
    evaluate_source_production_eligibility,
    is_source_eligible_for_acquisition,
)
from afet360_api.drought.taxonomy import (
    DROUGHT_CROSS_HAZARD_HANDOFFS,
    DROUGHT_TAXONOMY_REGISTRY,
)
from afet360_api.drought.variable_registry import (
    DROUGHT_VARIABLE_MAP,
    DROUGHT_VARIABLE_REGISTRY,
)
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


def test_dr0_taxonomy_variables_indicators_and_handoffs_completeness() -> None:
    # 12 distinct drought concepts
    assert len(DROUGHT_TAXONOMY_REGISTRY) == 12
    expected_types = {
        "meteorological_drought",
        "agricultural_drought",
        "hydrological_drought",
        "ecological_drought",
        "socioeconomic_drought",
        "flash_drought",
        "snow_storage_deficit",
        "compound_heat_drought",
        "atmospheric_water_demand",
        "soil_moisture_drought",
        "surface_water_drought",
        "groundwater_drought",
    }
    assert {c.hazard_type for c in DROUGHT_TAXONOMY_REGISTRY} == expected_types
    for concept in DROUGHT_TAXONOMY_REGISTRY:
        assert len(concept.cannot_directly_prove) >= 1

    # 37 required physical variables with non-equivalence guards
    assert len(DROUGHT_VARIABLE_REGISTRY) == 37
    for req_var in (
        "precipitation",
        "daily_tmax",
        "daily_tmin",
        "mean_air_temperature",
        "dew_point",
        "relative_humidity",
        "surface_pressure",
        "wind_speed_2m",
        "wind_speed_10m",
        "shortwave_radiation",
        "net_radiation",
        "soil_heat_flux",
        "actual_evapotranspiration",
        "reference_evapotranspiration",
        "potential_evapotranspiration",
        "climatic_water_balance",
        "vapor_pressure_deficit",
        "soil_moisture_l1",
        "soil_moisture_l2",
        "soil_moisture_l3",
        "soil_moisture_l4",
        "root_zone_soil_moisture",
        "surface_runoff",
        "subsurface_runoff",
        "river_discharge",
        "reservoir_storage",
        "reservoir_surface_area",
        "terrestrial_water_storage_anomaly",
        "snow_water_equivalent",
        "snow_depth",
        "groundwater_level",
        "ndvi",
        "evi",
        "land_surface_temperature",
        "vegetation_condition_index",
        "temperature_condition_index",
        "vegetation_health_index",
    ):
        assert req_var in DROUGHT_VARIABLE_MAP

    assert (
        "NOT"
        in DROUGHT_VARIABLE_MAP[
            "terrestrial_water_storage_anomaly"
        ].non_equivalence_guard
    )
    assert "NOT" in DROUGHT_VARIABLE_MAP["reservoir_surface_area"].non_equivalence_guard
    assert "NOT" in DROUGHT_VARIABLE_MAP["snow_depth"].non_equivalence_guard

    # 16 indicator families & 6 cross-hazard handoffs
    assert len(DROUGHT_INDICATOR_REGISTRY) == 16
    assert "spi" in DROUGHT_INDICATOR_MAP and "spei" in DROUGHT_INDICATOR_MAP
    assert SPI_CANDIDATE_WINDOWS_MONTHS == (1, 3, 6, 9, 12, 24)
    assert SPEI_CANDIDATE_WINDOWS_MONTHS == (1, 3, 6, 9, 12, 24)
    assert all(
        not ind.official_declaration_allowed for ind in DROUGHT_INDICATOR_REGISTRY
    )
    assert all(not s.is_official_national_declaration for s in DROUGHT_SEVERITY_SCHEMES)
    assert len(DROUGHT_CROSS_HAZARD_HANDOFFS) == 6
    assert len(FLASH_DROUGHT_DEFINITION_FAMILY) >= 3
    assert all(
        not f.single_universal_definition_exists
        for f in FLASH_DROUGHT_DEFINITION_FAMILY
    )
    assert all(
        not f.hot_dry_day_alone_sufficient for f in FLASH_DROUGHT_DEFINITION_FAMILY
    )


def test_dr0_fail_closed_source_registry_and_license_gates() -> None:
    assert len(DROUGHT_SOURCE_REGISTRY) == 30
    categories = {s.category for s in DROUGHT_SOURCE_REGISTRY}
    assert categories == {
        "METEOROLOGICAL",
        "SOIL_MOISTURE",
        "VEGETATION_AGRICULTURAL",
        "HYDROLOGICAL",
        "MONITORING_FORECASTING",
    }

    # Restricted institutional / non-redistributable sources MUST fail closed
    for blocked_id in (
        "mgm_official_turkiye",
        "wmo_grdc",
        "dsi_streamflow_gauges",
        "dsi_municipal_reservoirs",
    ):
        ok, reason = is_source_eligible_for_acquisition(DROUGHT_SOURCE_MAP[blocked_id])
        assert ok is False, f"{blocked_id} must be fail-closed"
        assert "BLOCKED" in reason

    # Non-commercial / conditional sources not blindly marked production eligible
    for guarded_id in ("eca_d_e_obs", "fao_asis"):
        ok, _ = is_source_eligible_for_acquisition(DROUGHT_SOURCE_MAP[guarded_id])
        assert ok is False

    # CDI upstream methodology & license explicitly documented
    cdi = DROUGHT_SOURCE_MAP["edo_combined_drought_indicator"]
    assert cdi.upstream_methodology_and_license_note is not None
    assert "Cammalleri" in cdi.upstream_methodology_and_license_note


def test_dr0_finite_value_and_missingness_guards() -> None:
    # None is permitted as explicit missingness; NaN and Inf are strictly rejected
    validate_sequence_finite([1.0, None, -2.5, 0.0], "valid_series")
    with pytest.raises(ValueError, match="Non-finite"):
        validate_sequence_finite([1.0, math.nan], "nan_series")
    with pytest.raises(ValueError, match="Non-finite"):
        validate_sequence_finite([math.inf], "inf_series")

    now_utc = datetime(2025, 7, 15, 0, 0, tzinfo=timezone.utc)
    obs_missing = DroughtObservation(
        observation_id="obs_1",
        source_dataset_id="noaa_ghcn_daily",
        source_revision="v1",
        variable_id="precipitation",
        unit="mm",
        value=None,
        observation_time_utc=now_utc,
        temporal_resolution="DAILY",
        spatial_support="POINT_STATION",
        station_id="TU000017240",
        qc_status="MISSING",
        is_synthetic=True,
    )
    assert obs_missing.value is None

    with pytest.raises(ValidationError):
        DroughtObservation(
            observation_id="obs_nan",
            source_dataset_id="noaa_ghcn_daily",
            source_revision="v1",
            variable_id="precipitation",
            unit="mm",
            value=math.nan,
            observation_time_utc=now_utc,
            temporal_resolution="DAILY",
            spatial_support="POINT_STATION",
        )

    with pytest.raises(ValidationError):
        DroughtObservation(
            observation_id="obs_naive",
            source_dataset_id="noaa_ghcn_daily",
            source_revision="v1",
            variable_id="precipitation",
            unit="mm",
            value=5.0,
            observation_time_utc=datetime(2025, 7, 15, 0, 0),  # naive!
            temporal_resolution="DAILY",
            spatial_support="POINT_STATION",
        )

    # Contracts smoke instantiation
    idx_res = DroughtIndexResult(
        result_id="syn_spi_1",
        indicator_id="spi",
        hazard_type="meteorological_drought",
        source_dataset_id="era5_single_levels_daily",
        source_revision="synthetic_test",
        reference_period="1991-2020",
        fitting_period="1991-2020",
        evaluation_period="2021-2025",
        spatial_support="NATIVE_METEOROLOGICAL_GRID",
        spatial_aggregation_method="NATIVE_CELL",
        temporal_resolution="MULTI_MONTH_ROLLING",
        temporal_accumulation_window_months=3,
        valid_time_utc=now_utc,
        value=None,
        severity_category="UNCLASSIFIED_INSUFFICIENT_BASELINE",
        qc_status="WITHHELD_INSUFFICIENT_BASELINE",
        baseline_frozen=False,
        is_synthetic=True,
        uncertainty_note="Baseline not frozen.",
        provenance_note="Synthetic unit contract test.",
    )
    assert idx_res.official_drought_declaration is False

    ep = DroughtEpisode(
        episode_id="ep_syn_1",
        hazard_type="meteorological_drought",
        indicator_id="spi",
        spatial_support="HYDROGRAPHIC_BASIN",
        entity_id="konya_closed_basin",
        onset_time_utc=now_utc,
        boundary_censored=True,
        is_synthetic=True,
        provenance_note="Synthetic contract test.",
    )
    assert ep.official_drought_declaration is False

    comp = CompoundHeatDroughtContract(
        compound_event_id="cmp_1",
        heatwave_episode_id="hw_tx90p_3d_001",
        drought_indicator_id="spei",
        temporal_overlap_start_utc=now_utc,
        temporal_overlap_end_utc=now_utc,
        spatial_overlap_entity_id="TR-42",
        spatial_support="PROVINCE_ADMIN_81",
        baseline_period_aligned=False,
        heatwave_baseline_id="met3_1991_2020",
        drought_baseline_id="dr0_unfrozen",
        uncertainty_note="Unfrozen baseline.",
        is_synthetic=True,
    )
    assert comp.verified_flash_drought_claim_allowed is False


def test_dr0_spi_spei_baseline_adequacy_and_fitting_separation() -> None:
    # Unfrozen baseline closes SPI even if 30 years exist
    spi_unfrozen = evaluate_spi_adequacy(
        window_months=3,
        baseline_frozen=False,
        distinct_baseline_years=30,
        min_calendar_month_samples=30,
        missing_month_fraction=0.0,
        zero_precip_fraction=0.1,
    )
    assert spi_unfrozen.computation_allowed is False

    # Calendar year count alone (30) is NOT sufficient if calendar-month samples < 30
    spi_sparse_month = evaluate_spi_adequacy(
        window_months=3,
        baseline_frozen=True,
        distinct_baseline_years=30,
        min_calendar_month_samples=22,
        missing_month_fraction=0.04,
        zero_precip_fraction=0.1,
    )
    assert spi_sparse_month.computation_allowed is False
    assert any("Calendar-month" in r for r in spi_sparse_month.blocking_reasons)

    # High zero-precipitation fraction (>0.50) blocks SPI
    spi_zero_heavy = evaluate_spi_adequacy(
        window_months=1,
        baseline_frozen=True,
        distinct_baseline_years=30,
        min_calendar_month_samples=30,
        missing_month_fraction=0.0,
        zero_precip_fraction=0.65,
    )
    assert spi_zero_heavy.computation_allowed is False

    # SPEI requires PET provenance and negative water balance support
    spei_no_pet = evaluate_spei_adequacy(
        window_months=6,
        baseline_frozen=True,
        distinct_baseline_years=30,
        min_calendar_month_samples=30,
        missing_month_fraction=0.0,
        pet_method_provenance=None,
    )
    assert spei_no_pet.computation_allowed is False

    spei_ok = evaluate_spei_adequacy(
        window_months=12,
        baseline_frozen=True,
        distinct_baseline_years=30,
        min_calendar_month_samples=30,
        missing_month_fraction=0.01,
        pet_method_provenance="fao56_penman_monteith_v1",
    )
    assert spei_ok.computation_allowed is True

    # Fitting vs evaluation overlap leakage guard
    ok_ov, msg_ov = validate_fitting_vs_evaluation_separation(
        date(1991, 1, 1),
        date(2025, 12, 31),
        date(2021, 1, 1),
        date(2025, 12, 31),
    )
    assert ok_ov is False and "OVERLAP" in msg_ov

    ok_sep, _ = validate_fitting_vs_evaluation_separation(
        date(1991, 1, 1),
        date(2020, 12, 31),
        date(2021, 1, 1),
        date(2025, 12, 31),
    )
    assert ok_sep is True

    # Readiness preserves GHCN 0/59 & baseline_frozen=false
    rd = build_drought_readiness()
    assert rd.model_status == "MODEL_NOT_TRAINED"
    assert rd.readiness_status == "NOT_MODEL_READY"
    assert rd.baseline_frozen is False
    assert rd.ghcn_strict_wmo_prcp_baseline_eligible == "0/59"
    assert rd.snwd_is_not_swe is True

    # Baseline & DataQuality models validate bounds
    dq = DroughtDataQuality(
        assessment_id="dq_1",
        source_dataset_id="noaa_ghcn_daily",
        source_revision="v1",
        completeness_fraction=0.75,
        quality_status="PARTIAL_WITH_LIMITATIONS",
        limitations=("0/59 strict WMO PRCP",),
    )
    assert dq.baseline_eligible is False
    bl = DroughtBaselineReference(
        baseline_id="bl_1",
        source_dataset_id="era5_single_levels_daily",
        source_revision="pending",
        variable_id="precipitation",
        reference_period_start=date(1991, 1, 1),
        reference_period_end=date(2020, 12, 31),
        fitting_period_start=date(1991, 1, 1),
        fitting_period_end=date(2020, 12, 31),
        distinct_complete_years=0,
        baseline_frozen=False,
        provenance_note="Not frozen.",
    )
    assert bl.baseline_frozen is False


def test_dr0_13_readonly_api_endpoints_empty_db_503_and_migration_structure() -> None:
    app = create_app(
        Settings(
            database_url=SecretStr(
                "postgresql+psycopg://afet360_app:test_only@127.0.0.1:5432/afet360"
            )
        )
    )

    async def _empty_dep() -> Any:
        yield _EmptyDbConn()

    app.dependency_overrides[operational_connection] = _empty_dep
    client = TestClient(app, base_url="http://127.0.0.1")

    endpoints = [
        "/api/v1/drought/capabilities",
        "/api/v1/drought/taxonomy",
        "/api/v1/drought/sources",
        "/api/v1/drought/variables",
        "/api/v1/drought/indicators",
        "/api/v1/drought/indicators/spi",
        "/api/v1/drought/baseline-definitions",
        "/api/v1/drought/geography/overview",
        "/api/v1/drought/methodologies",
        "/api/v1/drought/scientific-readiness",
        "/api/v1/drought/data-quality",
        "/api/v1/drought/cross-hazard-handoffs",
        "/api/v1/drought/model-status",
    ]
    for path in endpoints:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} failed: {resp.text}"
        body = resp.json()
        assert body["database_status"] == "CONNECTED_EMPTY"

    # 404 on unknown indicator
    assert client.get("/api/v1/drought/indicators/nonexistent_idx").status_code == 404

    # Scientific honesty flags on /model-status
    ms = client.get("/api/v1/drought/model-status").json()
    assert ms["model_status"] == "MODEL_NOT_TRAINED"
    assert ms["readiness_status"] == "NOT_MODEL_READY"
    assert ms["baseline_frozen"] is False
    assert ms["operational_drought_declaration"] is False
    assert ms["official_drought_declaration"] is False
    assert ms["forecast_active"] is False

    # Bounded pagination check
    paged = client.get("/api/v1/drought/variables?limit=5&offset=0").json()
    assert (
        len(paged["items"]) == 5
        and paged["total_count"] == 37
        and paged["next_offset"] == 5
    )

    # Broken DB -> 503 honesty
    async def _broken_dep() -> Any:
        yield _BrokenDbConn()

    app.dependency_overrides[operational_connection] = _broken_dep
    assert client.get("/api/v1/drought/capabilities").status_code == 503
    assert client.get("/api/v1/drought/model-status").status_code == 503

    # Verify additive migration SQL has zero BYTEA and grants SELECT-only to afet360_app
    mig_sql = (
        Path(__file__).resolve().parents[2]
        / "infrastructure"
        / "alembic"
        / "versions"
        / "dr_0001_foundation.sql"
    ).read_text(encoding="utf-8")
    mig_sql_non_comment = "\n".join(
        line for line in mig_sql.splitlines() if not line.lstrip().startswith("--")
    )
    assert "BYTEA" not in mig_sql_non_comment.upper()
    assert "CREATE SCHEMA IF NOT EXISTS drought" in mig_sql
    assert "GRANT SELECT ON" in mig_sql
    assert "TO afet360_app" in mig_sql


def test_dr0r_governance_license_and_acquisition_separation() -> None:
    # 1. REUSE_LOCAL_READONLY_ONLY NEVER passes new external download even with full approval
    full_ctx = AcquisitionGovernanceContext(
        user_approved=True,
        auth_valid=True,
        dataset_terms_accepted=True,
        budget_available=True,
    )
    ghcn = DROUGHT_SOURCE_MAP["noaa_ghcn_daily"]
    dec_ghcn = evaluate_source_acquisition_eligibility(ghcn, full_ctx)
    assert dec_ghcn.local_readonly_reuse_allowed is True
    assert dec_ghcn.new_research_download_allowed is False
    assert "LOCAL_READONLY_REUSE_ONLY" in dec_ghcn.decision_reason

    # 2. AUTH_AND_TERMS_REQUIRED fails closed without all 4 proofs (user_approved, auth, terms, budget)
    era5_land = DROUGHT_SOURCE_MAP["era5_land"]
    ok_default, reason_default = is_source_eligible_for_acquisition(era5_land)
    assert ok_default is False
    assert "USER_APPROVAL_REQUIRED" in reason_default
    assert "AUTH_REQUIRED" in reason_default

    ok_full, _ = is_source_eligible_for_acquisition(era5_land, full_ctx)
    assert ok_full is True

    # 3. NON_COMMERCIAL_FREE_VERIFIED NEVER grants commercial or commercial-production permission
    fao = DROUGHT_SOURCE_MAP["fao_asis"]
    dec_fao = evaluate_source_acquisition_eligibility(fao, full_ctx)
    assert dec_fao.commercial_use_allowed is False
    assert dec_fao.production_data_use_allowed is False
    prod_ok, _ = evaluate_source_production_eligibility(fao, full_ctx)
    assert prod_ok is False

    # Commercial request on non-commercial source rejected
    comm_ctx = AcquisitionGovernanceContext(
        user_approved=True,
        budget_available=True,
        commercial_use_requested=True,
    )
    ok_comm, reason_comm = is_source_eligible_for_acquisition(fao, comm_ctx)
    assert ok_comm is False and "COMMERCIAL_USE_PROHIBITED" in reason_comm


def test_dr0r_observation_index_baseline_episode_compound_and_adequacy_qa() -> None:
    now_utc = datetime(2025, 7, 15, 0, 0, tzinfo=timezone.utc)

    # DroughtObservation: missingness out of [0,1], unit mismatch, missing station_id, value=None with VALID
    with pytest.raises(ValidationError):
        DroughtObservation(
            observation_id="o1",
            source_dataset_id="noaa_ghcn_daily",
            source_revision="v1",
            variable_id="precipitation",
            unit="mm",
            value=10.0,
            observation_time_utc=now_utc,
            temporal_resolution="DAILY",
            spatial_support="POINT_STATION",
            station_id="ST1",
            missingness_fraction=1.5,
        )
    with pytest.raises(ValidationError):
        DroughtObservation(
            observation_id="o2",
            source_dataset_id="noaa_ghcn_daily",
            source_revision="v1",
            variable_id="precipitation",
            unit="inches",  # mismatch with canonical mm
            value=1.0,
            observation_time_utc=now_utc,
            temporal_resolution="DAILY",
            spatial_support="POINT_STATION",
            station_id="ST1",
        )
    with pytest.raises(ValidationError):
        DroughtObservation(
            observation_id="o3",
            source_dataset_id="noaa_ghcn_daily",
            source_revision="v1",
            variable_id="precipitation",
            unit="mm",
            value=None,
            observation_time_utc=now_utc,
            temporal_resolution="DAILY",
            spatial_support="POINT_STATION",
            station_id="ST1",
            qc_status="VALID",  # cannot be VALID when value is None
        )

    # DroughtIndexResult: real standardized index with baseline_frozen=False cannot be VALID
    with pytest.raises(ValidationError):
        DroughtIndexResult(
            result_id="idx_bad",
            indicator_id="spi",
            hazard_type="meteorological_drought",
            source_dataset_id="era5_land",
            source_revision="v1",
            reference_period="1991-2020",
            fitting_period="1991-2020",
            evaluation_period="2021-2025",
            spatial_support="NATIVE_METEOROLOGICAL_GRID",
            spatial_aggregation_method="NATIVE",
            temporal_resolution="MULTI_MONTH_ROLLING",
            valid_time_utc=now_utc,
            value=-1.8,
            severity_category="SEVERE_RESEARCH_CANDIDATE",
            qc_status="VALID",
            parameter_artifact_id="p1",
            baseline_frozen=False,
            is_synthetic=False,
            uncertainty_note="test",
            provenance_note="test",
        )

    # DroughtBaselineReference: frozen without completeness proof rejected; half evaluation period rejected
    with pytest.raises(ValidationError):
        DroughtBaselineReference(
            baseline_id="bl_bad",
            source_dataset_id="era5_land",
            source_revision="v1",
            variable_id="precipitation",
            reference_period_start=date(1991, 1, 1),
            reference_period_end=date(2020, 12, 31),
            fitting_period_start=date(1991, 1, 1),
            fitting_period_end=date(2020, 12, 31),
            distinct_complete_years=30,
            calendar_month_completeness_verified=False,
            baseline_frozen=True,
            provenance_note="unverified",
        )

    # DroughtEpisode: negative duration rejected; onset > termination rejected
    with pytest.raises(ValidationError):
        DroughtEpisode(
            episode_id="ep_bad",
            hazard_type="meteorological_drought",
            indicator_id="spi",
            spatial_support="HYDROGRAPHIC_BASIN",
            entity_id="b1",
            onset_time_utc=now_utc,
            termination_time_utc=now_utc,
            duration_days=-5,
            provenance_note="bad",
        )

    # CompoundHeatDroughtContract: zero-duration overlap rejected for real events
    with pytest.raises(ValidationError):
        CompoundHeatDroughtContract(
            compound_event_id="c_bad",
            heatwave_episode_id="hw1",
            drought_indicator_id="spi",
            temporal_overlap_start_utc=now_utc,
            temporal_overlap_end_utc=now_utc,
            spatial_overlap_entity_id="TR-42",
            spatial_support="PROVINCE_ADMIN_81",
            baseline_period_aligned=True,
            heatwave_baseline_id="b1",
            drought_baseline_id="b2",
            uncertainty_note="test",
            is_synthetic=False,
        )

    # Warm-up calculation for 1991-01-01 reference
    assert compute_warmup_start_date(date(1991, 1, 1), 24) == date(1989, 2, 1)
    assert compute_warmup_start_date(date(1991, 1, 1), 12) == date(1990, 2, 1)
    assert compute_warmup_start_date(date(1991, 1, 1), 1) == date(1991, 1, 1)

    # SPI/SPEI adequacy: unsupported distribution, inconsistent counts, all-zero degeneracy
    with pytest.raises(ValueError, match="Unsupported SPI distribution_family"):
        evaluate_spi_adequacy(
            window_months=3,
            baseline_frozen=True,
            distinct_baseline_years=30,
            min_calendar_month_samples=30,
            missing_month_fraction=0.0,
            zero_precip_fraction=0.1,
            distribution_family="INVALID_DIST",
        )
    with pytest.raises(ValueError, match="Inconsistent sample counts"):
        evaluate_spi_adequacy(
            window_months=3,
            baseline_frozen=True,
            distinct_baseline_years=20,
            min_calendar_month_samples=30,
            missing_month_fraction=0.0,
            zero_precip_fraction=0.1,
        )
    all_zero = evaluate_spi_adequacy(
        window_months=3,
        baseline_frozen=True,
        distinct_baseline_years=30,
        min_calendar_month_samples=30,
        missing_month_fraction=0.0,
        zero_precip_fraction=0.0,
        all_zero_series=True,
    )
    assert all_zero.computation_allowed is False
    assert (
        all_zero.zero_fraction_policy_basis
        == "AFET360_PROJECT_QC_POLICY_NOT_UNIVERSAL_LAW"
    )

    # Flash drought source QA: Pendergrass 2020 marked PROTOCOL_UNVERIFIED_METADATA_ONLY, monthly ineligible
    pendergrass = next(
        f
        for f in FLASH_DROUGHT_DEFINITION_FAMILY
        if f.definition_id == "pendergrass_et_al_2020_eddi"
    )
    assert (
        pendergrass.protocol_verification_status == "PROTOCOL_UNVERIFIED_METADATA_ONLY"
    )
    assert all(not f.monthly_data_eligible for f in FLASH_DROUGHT_DEFINITION_FAMILY)
