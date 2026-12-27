"""AVALANCHE-2R: Temporal Precision QA, Source Independence, Canonical Event Integrity
& Security Allowlist Regression Tests."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import ValidationError
import pytest

from afet360_api.avalanche.contracts import (
    CanonicalAvalancheEventContract,
    DocumentedAvalancheImpactContract,
    LocationUncertaintyContract,
    resolve_turkiye_local_day_interval_utc,
)
from afet360_api.avalanche.historical_inventory import (
    SourceIndependenceSummaryContract,
    build_canonical_event_from_fields,
    validate_corroborated_multi_source,
)


def _ev_kwargs(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "event_id": "av2r_ev_001",
        "source_record_id": "av2sr_001",
        "source_revision": "nhess_14_1145_2014_cc_by_3_0",
        "source_license_cleared_for_training": True,
        "event_time_utc": None,
        "event_date_local": "1993-01-18",
        "event_time_precision": "EXACT_HOUR",
        "time_interval_start": datetime(1993, 1, 18, 5, 0, tzinfo=timezone.utc),
        "time_interval_end": datetime(1993, 1, 18, 5, 30, tzinfo=timezone.utc),
        "timezone_evidence": "IANA Europe/Istanbul EET UTC+02:00",
        "relative_event_order": 1,
        "source_reported_time_text": "a few minutes before 07:30 LT",
        "event_year": 1993,
        "event_month": 1,
        "event_season_label": None,
        "geometry_type": "SETTLEMENT_CENTROID",
        "latitude_deg": 40.491667,
        "longitude_deg": 40.383333,
        "location_uncertainty": LocationUncertaintyContract(
            uncertainty_radius_m=500.0,
            uncertainty_band="M_50_TO_500",
            coordinate_basis="Village centroid (NOT release zone)",
        ),
        "documented_impacts": DocumentedAvalancheImpactContract(impact_verified=False),
        "evidence_status": "VERIFIED_PEER_REVIEWED",
        "province_code": "TR-69",
    }
    data.update(overrides)
    return data


def test_av2r_exact_hour_forbids_fabricated_minutes_and_supports_interval() -> None:
    # Fabricated 05:25 UTC under EXACT_HOUR MUST be rejected
    with pytest.raises(ValidationError, match="forbids fabricated non-zero minute"):
        CanonicalAvalancheEventContract(
            **_ev_kwargs(
                event_time_utc=datetime(1993, 1, 18, 5, 25, tzinfo=timezone.utc),
                event_time_precision="EXACT_HOUR",
            )
        )

    # Valid interval-based EXACT_HOUR without fabricated minute succeeds
    ev = CanonicalAvalancheEventContract(**_ev_kwargs())
    assert ev.event_time_utc is None
    assert ev.time_precision == "EXACT_HOUR"
    assert ev.relative_event_order == 1
    assert ev.time_interval_start == datetime(1993, 1, 18, 5, 0, tzinfo=timezone.utc)
    assert ev.time_interval_end == datetime(1993, 1, 18, 5, 30, tzinfo=timezone.utc)


def test_av2r_exact_day_uses_turkiye_iana_day_interval_without_midnight_fabrication() -> None:
    start_utc, end_utc, evidence = resolve_turkiye_local_day_interval_utc("2009-01-25")
    assert start_utc == datetime(2009, 1, 24, 22, 0, 0, tzinfo=timezone.utc)
    assert end_utc == datetime(2009, 1, 25, 21, 59, 59, tzinfo=timezone.utc)
    assert "Europe/Istanbul" in evidence and "+02:00" in evidence

    # Post-2016 permanent UTC+3 check
    s2020, e2020, ev2020 = resolve_turkiye_local_day_interval_utc("2020-02-05")
    assert s2020 == datetime(2020, 2, 4, 21, 0, 0, tzinfo=timezone.utc)
    assert e2020 == datetime(2020, 2, 5, 20, 59, 59, tzinfo=timezone.utc)
    assert "+03:00" in ev2020

    # EXACT_DAY with day interval MUST keep event_time_utc=None (no 00:00 fabrication)
    with pytest.raises(ValidationError, match="must keep event_time_utc=None"):
        CanonicalAvalancheEventContract(
            **_ev_kwargs(
                event_time_precision="EXACT_DAY",
                event_time_utc=datetime(2009, 1, 25, 0, 0, tzinfo=timezone.utc),
                event_date_local="2009-01-25",
                time_interval_start=start_utc,
                time_interval_end=end_utc,
                timezone_evidence=evidence,
            )
        )

    ev_day = build_canonical_event_from_fields(
        event_id="av2r_zigana",
        source_record_id="av2sr_zigana",
        source_revision="nhess_14_1145_2014_cc_by_3_0",
        source_license_cleared_for_training=True,
        event_time_utc=None,
        event_date_local="2009-01-25",
        event_time_precision="EXACT_DAY",
        time_interval_start=start_utc,
        time_interval_end=end_utc,
        timezone_evidence=evidence,
        source_reported_time_text="25 January 2009",
        event_year=2009,
        event_month=1,
        event_season_label=None,
        geometry_type="ADMIN_PROVINCE_ONLY",
        latitude_deg=None,
        longitude_deg=None,
        uncertainty_radius_m=None,
        uncertainty_band="PROVINCE_ONLY",
        coordinate_basis="Province only",
        avalanche_type="UNKNOWN",
        trigger_type="HUMAN_RECREATIONAL",
        impacts=DocumentedAvalancheImpactContract(fatalities_count=10, impact_verified=True),
        evidence_status="VERIFIED_PEER_REVIEWED",
        province_code="TR-61",
    )
    assert ev_day.event_time_utc is None
    assert ev_day.event_date_local == "2009-01-25"


def test_av2r_corroborated_multi_source_requires_two_independent_documents() -> None:
    same_pdf_sha = "a" * 64
    other_pdf_sha = "b" * 64

    # Two citations from the SAME PDF MUST fail CORROBORATED_MULTI_SOURCE
    with pytest.raises(ValidationError if False else ValueError, match=">=2 independently acquired"):
        validate_corroborated_multi_source(
            "CORROBORATED_MULTI_SOURCE", [same_pdf_sha, same_pdf_sha]
        )

    # Single PDF under VERIFIED_PEER_REVIEWED passes
    validate_corroborated_multi_source("VERIFIED_PEER_REVIEWED", [same_pdf_sha, same_pdf_sha])

    # Two distinct acquired document SHA-256 hashes pass CORROBORATED_MULTI_SOURCE
    validate_corroborated_multi_source(
        "CORROBORATED_MULTI_SOURCE", [same_pdf_sha, other_pdf_sha]
    )

    summary = SourceIndependenceSummaryContract(
        independently_acquired_document_count=1,
        cited_upstream_source_count=4,
        source_record_count=13,
        evidence_link_count=12,
        canonical_event_count=11,
        verified_independent_event_count=0,
        verified_single_document_event_count=10,
        unverified_event_count=1,
        unresolved_candidate_count=1,
    )
    assert summary.independently_acquired_document_count == 1
    assert summary.verified_independent_event_count == 0


def test_av2r_security_allowlist_has_no_broad_source_key_regex() -> None:
    sec_path = Path(__file__).resolve().parents[2] / "scripts" / "quality_security.py"
    text = sec_path.read_text(encoding="utf-8")
    assert 'r\'"source_key":\\s*"[a-z0-9_]+",?\'' not in text
    assert '76ac15d2d505559d0ad743110a8a7406ee4c2ff206a502a6b998e98fba4ba9c2' in text
