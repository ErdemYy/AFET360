"""AVALANCHE-0R: Scientific Contract Hardening, Fail-Closed License Gate & Parity Tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from pydantic import ValidationError
import pytest

from afet360_api.avalanche.contracts import (
    CanonicalAvalancheEventContract,
    DocumentedAvalancheImpactContract,
    LocationUncertaintyContract,
    evaluate_event_training_eligibility,
    evaluate_event_training_eligibility_detailed,
)
from afet360_api.avalanche.source_registry import (
    AVALANCHE_SOURCE_MAP,
    AVALANCHE_SOURCE_REGISTRY,
    AvalancheDataSourceRecord,
    is_avalanche_source_eligible_for_acquisition,
)


def _base_event_kwargs(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "event_id": "av0r_ev_001",
        "source_record_id": "src_rec_001",
        "source_revision": "rev_2026_v1",
        "source_license_cleared_for_training": True,
        "event_time_utc": datetime(2020, 2, 5, 9, 0, tzinfo=timezone.utc),
        "event_time_precision": "EXACT_HOUR",
        "geometry_type": "POINT_RELEASE",
        "latitude_deg": 38.12,
        "longitude_deg": 42.80,
        "location_uncertainty": LocationUncertaintyContract(
            uncertainty_radius_m=120.0,
            uncertainty_band="M_50_TO_500",
            coordinate_basis="field_gps_release_crown",
        ),
        "documented_impacts": DocumentedAvalancheImpactContract(impact_verified=True),
        "evidence_status": "VERIFIED_PEER_REVIEWED",
        "training_target_problem": "DYNAMIC_HAZARD_TIMING",
        "training_label_eligible": False,
        "is_synthetic": False,
    }
    data.update(overrides)
    return data


def test_av0r_temporal_integrity_and_utc_normalization() -> None:
    # 1. Non-UTC aware offset (+03:00 Turkey time) is explicitly normalized to UTC
    trt = timezone(timedelta(hours=3))
    ev_trt = CanonicalAvalancheEventContract(
        **_base_event_kwargs(event_time_utc=datetime(2020, 2, 5, 12, 0, tzinfo=trt))
    )
    assert ev_trt.event_time_utc == datetime(2020, 2, 5, 9, 0, tzinfo=timezone.utc)
    assert ev_trt.event_time_utc.tzinfo == timezone.utc

    # 2. EXACT_MINUTE / EXACT_HOUR / EXACT_DAY require real event_time_utc
    for exact_prec in ("EXACT_MINUTE", "EXACT_HOUR", "EXACT_DAY"):
        with pytest.raises(ValidationError, match="event_time_utc is required"):
            CanonicalAvalancheEventContract(
                **_base_event_kwargs(
                    event_time_precision=exact_prec, event_time_utc=None
                )
            )

    # 3. MONTH_ONLY / YEAR_ONLY / SEASON_ONLY forbid fabricated event_time_utc
    with pytest.raises(ValidationError, match="prohibited for MONTH_ONLY"):
        CanonicalAvalancheEventContract(
            **_base_event_kwargs(
                event_time_precision="MONTH_ONLY",
                event_year=2020,
                event_month=2,
            )
        )
    ev_month = CanonicalAvalancheEventContract(
        **_base_event_kwargs(
            event_time_precision="MONTH_ONLY",
            event_time_utc=None,
            event_year=2020,
            event_month=2,
        )
    )
    assert ev_month.event_time_utc is None
    assert ev_month.event_year == 2020 and ev_month.event_month == 2

    with pytest.raises(ValidationError, match="prohibited for YEAR_ONLY"):
        CanonicalAvalancheEventContract(
            **_base_event_kwargs(
                event_time_precision="YEAR_ONLY",
                event_year=2020,
            )
        )

    with pytest.raises(ValidationError, match="prohibited for SEASON_ONLY"):
        CanonicalAvalancheEventContract(
            **_base_event_kwargs(
                event_time_precision="SEASON_ONLY",
                event_season_label="2019-2020_WINTER",
            )
        )
    ev_season = CanonicalAvalancheEventContract(
        **_base_event_kwargs(
            event_time_precision="SEASON_ONLY",
            event_time_utc=None,
            event_season_label="2019-2020_WINTER",
        )
    )
    assert ev_season.event_season_label == "2019-2020_WINTER"

    # 4. UNKNOWN forbids any fabricated timestamp or coarse year/month/season
    with pytest.raises(ValidationError, match="UNKNOWN"):
        CanonicalAvalancheEventContract(
            **_base_event_kwargs(
                event_time_precision="UNKNOWN",
                event_time_utc=None,
                event_year=2020,
            )
        )


def test_av0r_spatial_integrity_and_polygon_anti_fabrication() -> None:
    # 1. Partial coordinate pair rejected
    with pytest.raises(ValidationError, match="both be present"):
        CanonicalAvalancheEventContract(**_base_event_kwargs(longitude_deg=None))

    # 2. Polygon geometry without verified polygon support rejected (point-only cannot masquerade)
    for poly_type in ("RELEASE_POLYGON", "PATH_POLYGON", "DEPOSIT_POLYGON"):
        with pytest.raises(ValidationError, match="has_verified_polygon_geometry"):
            CanonicalAvalancheEventContract(
                **_base_event_kwargs(geometry_type=poly_type)
            )

    # 3. POINT_IMPACT, ROAD_CORRIDOR_SEGMENT, SETTLEMENT_CENTROID are NOT release zones
    for non_release in (
        "POINT_IMPACT",
        "ROAD_CORRIDOR_SEGMENT",
        "SETTLEMENT_CENTROID",
    ):
        ev = CanonicalAvalancheEventContract(
            **_base_event_kwargs(geometry_type=non_release)
        )
        ok_rel, reason_rel = evaluate_event_training_eligibility(
            ev, target_problem="RELEASE_ZONE_SUSCEPTIBILITY"
        )
        assert ok_rel is False
        assert "BLOCKED_INSUFFICIENT_SPATIAL_SUPPORT" in reason_rel

    # 4. ADMIN_PROVINCE_ONLY forbids point coordinates and fine uncertainty
    with pytest.raises(ValidationError, match="Point coordinates"):
        CanonicalAvalancheEventContract(
            **_base_event_kwargs(
                geometry_type="ADMIN_PROVINCE_ONLY",
                province_code="TR-65",
            )
        )
    ev_prov = CanonicalAvalancheEventContract(
        **_base_event_kwargs(
            geometry_type="ADMIN_PROVINCE_ONLY",
            province_code="TR-65",
            latitude_deg=None,
            longitude_deg=None,
            location_uncertainty=LocationUncertaintyContract(
                uncertainty_band="PROVINCE_ONLY",
                coordinate_basis="province_admin_table",
            ),
        )
    )
    for target in (
        "RELEASE_ZONE_SUSCEPTIBILITY",
        "DYNAMIC_HAZARD_TIMING",
        "IMPACT_EXPOSURE_RUNOUT",
    ):
        ok, _ = evaluate_event_training_eligibility(ev_prov, target_problem=target)
        assert ok is False


def test_av0r_model_validator_and_eligibility_parity() -> None:
    # Verified evidence alone WITHOUT license clearance MUST NOT be training_label_eligible
    with pytest.raises(ValidationError, match="BLOCKED_SOURCE_LICENSE_NOT_CLEARED"):
        CanonicalAvalancheEventContract(
            **_base_event_kwargs(
                source_license_cleared_for_training=False,
                training_label_eligible=True,
            )
        )

    # Verified evidence with MONTH_ONLY CANNOT be eligible for DYNAMIC_HAZARD_TIMING
    with pytest.raises(ValidationError, match="BLOCKED_INSUFFICIENT_TEMPORAL_SUPPORT"):
        CanonicalAvalancheEventContract(
            **_base_event_kwargs(
                event_time_precision="MONTH_ONLY",
                event_time_utc=None,
                event_year=2020,
                event_month=2,
                training_target_problem="DYNAMIC_HAZARD_TIMING",
                training_label_eligible=True,
            )
        )

    # Same MONTH_ONLY event with verified POINT_RELEASE IS eligible for static RELEASE_ZONE_SUSCEPTIBILITY
    ev_static = CanonicalAvalancheEventContract(
        **_base_event_kwargs(
            event_time_precision="MONTH_ONLY",
            event_time_utc=None,
            event_year=2020,
            event_month=2,
            geometry_type="POINT_RELEASE",
            training_target_problem="RELEASE_ZONE_SUSCEPTIBILITY",
            training_label_eligible=True,
        )
    )
    breakdown = evaluate_event_training_eligibility_detailed(
        ev_static, target_problem="RELEASE_ZONE_SUSCEPTIBILITY"
    )
    assert breakdown.eligible is True
    assert breakdown.license_ok and breakdown.evidence_ok and breakdown.spatial_ok

    # POINT_IMPACT CANNOT be training_label_eligible for RELEASE_ZONE_SUSCEPTIBILITY
    with pytest.raises(ValidationError, match="BLOCKED_INSUFFICIENT_SPATIAL_SUPPORT"):
        CanonicalAvalancheEventContract(
            **_base_event_kwargs(
                geometry_type="POINT_IMPACT",
                training_target_problem="RELEASE_ZONE_SUSCEPTIBILITY",
                training_label_eligible=True,
            )
        )

    # Synthetic record NEVER eligible
    with pytest.raises(ValidationError, match="BLOCKED_SYNTHETIC_RECORD"):
        CanonicalAvalancheEventContract(
            **_base_event_kwargs(is_synthetic=True, training_label_eligible=True)
        )


def test_av0r_fail_closed_source_license_allowlist() -> None:
    # 1. AUTH_AND_TERMS_REQUIRED without local verified auth/terms (MODIS) MUST fail closed
    modis = AVALANCHE_SOURCE_MAP["modis_snow_cover_mod10a1"]
    ok_modis, reason_modis = is_avalanche_source_eligible_for_acquisition(modis)
    assert ok_modis is False
    assert "BLOCKED_AUTH_NOT_VERIFIED" in reason_modis

    # 2. Contradictory source (INSTITUTIONAL_RESTRICTED + production_ingestion_eligible=True) MUST NOT fall through
    contradictory = AvalancheDataSourceRecord(
        source_id="test_contradictory",
        category="HISTORICAL_INVENTORY",
        official_provider="Test",
        product_name="Test",
        reference_url_or_doi="https://example.invalid",
        data_license="Restricted",
        license_status="INSTITUTIONAL_RESTRICTED",
        access_terms="Restricted",
        acquisition_permission="PERMITTED_WITH_ATTRIBUTION",
        redistribution_permission="REDISTRIBUTION_PROHIBITED_WITHOUT_WRITTEN_PERMISSION",
        authentication_status="NOT_REQUIRED",
        terms_acceptance_status="NOT_REQUIRED",
        temporal_coverage="2020",
        spatial_resolution="1 km",
        observation_latency="static",
        acquisition_status="NOT_ACQUIRED_AV0",
        production_ingestion_eligible=True,
        scientific_limitations="Test",
    )
    ok_c, reason_c = is_avalanche_source_eligible_for_acquisition(contradictory)
    assert ok_c is False
    assert "BLOCKED_UNALLOWLISTED_LICENSE_STATUS" in reason_c

    # 3. Contradictory OPEN_VERIFIED with SHAREALIKE permission fails closed
    contradictory_open = contradictory.model_copy(
        update={
            "license_status": "OPEN_VERIFIED",
            "acquisition_permission": "PERMITTED_WITH_SHAREALIKE_COMPLIANCE",
        }
    )
    ok_o, reason_o = is_avalanche_source_eligible_for_acquisition(contradictory_open)
    assert ok_o is False
    assert "BLOCKED_CONTRADICTORY_OPEN_VERIFIED_PERMISSION" in reason_o

    # 4. AUTH_AND_TERMS_REQUIRED with verified auth but unverified terms fails closed
    unverified_terms = AVALANCHE_SOURCE_MAP["era5_land_reanalysis"].model_copy(
        update={"terms_acceptance_status": "NOT_ACCEPTED_OR_UNVERIFIED"}
    )
    ok_t, reason_t = is_avalanche_source_eligible_for_acquisition(unverified_terms)
    assert ok_t is False
    assert "BLOCKED_TERMS_NOT_ACCEPTED" in reason_t

    # 5. All 14 registered sources evaluate deterministically
    assert len(AVALANCHE_SOURCE_REGISTRY) == 14
    eligible_ids = {
        s.source_id
        for s in AVALANCHE_SOURCE_REGISTRY
        if is_avalanche_source_eligible_for_acquisition(s)[0]
    }
    blocked_ids = {s.source_id for s in AVALANCHE_SOURCE_REGISTRY} - eligible_ids
    assert blocked_ids == {
        "afad_tabb_avalanche_inventory",
        "mgm_snow_temp_wind_stations",
        "academic_turkiye_avalanche_inventories",
        "modis_snow_cover_mod10a1",
    }
