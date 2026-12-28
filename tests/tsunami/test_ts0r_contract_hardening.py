"""TSUNAMI-0R: Scientific Contract Hardening QA Tests.

Verifies:
1. Vertical datum transformation requires 12-field verified evidence (boolean shortcut rejected).
2. Same generic datum name with different local reference surfaces/realizations/epochs rejected.
3. Unknown/unverified datums produce UNKNOWN/UNVERIFIED; default MSL removed.
4. Unsigned water depth vs signed bathymetric elevation vs datum-relative water level.
5. Historical event contract: unique source_record_ids, exact vs coarse temporal rules,
   ancient calendar/year numbering, paired magnitude/type, structured verification_evidence,
   separate source vs coastal locations, same-context wave checks, negative anomaly/drawdown preservation.
6. 10-state source access status accounting and fail-closed gates.
7. Provisional 28-province coastal classification marker.
8. Additive ts_0002_ts0r_hardening migration integrity.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from pydantic import ValidationError
import pytest

from afet360_api.tsunami.contracts import (
    CANONICAL_HISTORICAL_EVENT_FIELD_COUNT,
    CANONICAL_HISTORICAL_EVENT_FIELD_NAMES,
    TSUNAMI_CONTRACT_VERSION,
    CanonicalHistoricalTsunamiEvent,
    TsunamiEventLocation,
    TsunamiEventProvenance,
    TsunamiUncertaintyMetadata,
    TsunamiVerificationEvidence,
    VerticalDatumTransformationEvidence,
    resolve_vertical_datum_status,
    validate_vertical_datum_compatibility,
    validate_vertical_quantity_sign_convention,
    validate_wave_metric_physical_consistency,
)
from afet360_api.tsunami.readiness import (
    build_tsunami_events_readiness,
    build_tsunami_geography_overview,
)
from afet360_api.tsunami.source_registry import (
    ALL_SOURCE_ACCESS_STATUSES,
    TSUNAMI_SOURCE_MAP,
    TSUNAMI_SOURCE_REGISTRY,
    is_tsunami_source_eligible_for_acquisition,
    summarize_source_access_statuses,
)


def _sample_evidence(
    *,
    source_datum: str = "MEAN_SEA_LEVEL_MSL",
    target_datum: str = "EGM2008_ORTHOMETRIC",
    status: str = "VERIFIED",
) -> VerticalDatumTransformationEvidence:
    return VerticalDatumTransformationEvidence.model_validate(
        {
            "source_vertical_datum": source_datum,
            "target_vertical_datum": target_datum,
            "datum_realization": "Regional-MSL-2020 -> EGM2008",
            "reference_epoch": "2020.0",
            "geographical_applicability": "Eastern Mediterranean & Aegean Sea",
            "transformation_method": "Mean Dynamic Topography + EGM2008 Geoid Grid",
            "transformation_authority": "CNES/AVISO & NGA",
            "transformation_grid_or_model_version": "MDT-CNES-CLS22-v1",
            "transformation_artifact_sha256": "f" * 64,
            "estimated_transformation_uncertainty_m": 0.15,
            "verification_status": status,
            "provenance": "Audited geodetic transformation manifest fixture",
        }
    )


def test_ts0r_vertical_datum_boolean_shortcut_rejected_and_12_field_proof_enforced() -> (
    None
):
    assert TSUNAMI_CONTRACT_VERSION == "ts0r.contracts.v2"

    # Boolean explicit_datum_transformation_applied=True ALONE MUST FAIL
    with pytest.raises(ValueError, match="VERTICAL_DATUM_RECONCILIATION_REQUIRED"):
        validate_vertical_datum_compatibility(
            "MEAN_SEA_LEVEL_MSL",
            "EGM2008_ORTHOMETRIC",
            explicit_datum_transformation_applied=True,
        )

    # Unverified transformation evidence MUST FAIL
    with pytest.raises(ValueError, match="VERTICAL_DATUM_RECONCILIATION_REQUIRED"):
        validate_vertical_datum_compatibility(
            "MEAN_SEA_LEVEL_MSL",
            "EGM2008_ORTHOMETRIC",
            transformation_evidence=_sample_evidence(status="UNVERIFIED"),
        )

    # Mismatched source/target pair MUST FAIL
    with pytest.raises(ValueError, match="VERTICAL_DATUM_RECONCILIATION_REQUIRED"):
        validate_vertical_datum_compatibility(
            "CHART_DATUM_LAT",
            "EGM2008_ORTHOMETRIC",
            transformation_evidence=_sample_evidence(
                source_datum="MEAN_SEA_LEVEL_MSL", target_datum="EGM2008_ORTHOMETRIC"
            ),
        )

    # Verified 12-field evidence passes
    ok, msg = validate_vertical_datum_compatibility(
        "MEAN_SEA_LEVEL_MSL",
        "EGM2008_ORTHOMETRIC",
        transformation_evidence=_sample_evidence(),
    )
    assert ok is True
    assert "COMPATIBLE_VERIFIED_TRANSFORM" in msg


def test_ts0r_same_generic_datum_different_local_surface_and_unknown_datum_rules() -> (
    None
):
    # Two LOCAL_TIDE_GAUGE_ZERO without identical station realization MUST FAIL
    with pytest.raises(ValueError, match="VERTICAL_DATUM_RECONCILIATION_REQUIRED"):
        validate_vertical_datum_compatibility(
            "LOCAL_TIDE_GAUGE_ZERO", "LOCAL_TIDE_GAUGE_ZERO"
        )
    with pytest.raises(ValueError, match="VERTICAL_DATUM_RECONCILIATION_REQUIRED"):
        validate_vertical_datum_compatibility(
            "LOCAL_TIDE_GAUGE_ZERO",
            "LOCAL_TIDE_GAUGE_ZERO",
            realization_a="TUDES_ANTALYA_BM01",
            realization_b="TUDES_BODRUM_BM02",
        )
    ok_same_gauge, msg_gauge = validate_vertical_datum_compatibility(
        "LOCAL_TIDE_GAUGE_ZERO",
        "LOCAL_TIDE_GAUGE_ZERO",
        realization_a="TUDES_BODRUM_BM02",
        realization_b="TUDES_BODRUM_BM02",
        epoch_a="2020.0",
        epoch_b="2020.0",
    )
    assert ok_same_gauge is True
    assert "TUDES_BODRUM_BM02" in msg_gauge

    # Same generic MSL with different realizations/epochs MUST FAIL
    with pytest.raises(ValueError, match="VERTICAL_DATUM_RECONCILIATION_REQUIRED"):
        validate_vertical_datum_compatibility(
            "MEAN_SEA_LEVEL_MSL",
            "MEAN_SEA_LEVEL_MSL",
            realization_a="BLACK_SEA_MSL",
            realization_b="AEGEAN_MSL",
        )

    # UNKNOWN / UNVERIFIED NEVER pass compatibility (even UNKNOWN vs UNKNOWN)
    for pair in (
        ("UNKNOWN", "UNKNOWN"),
        ("UNVERIFIED", "MEAN_SEA_LEVEL_MSL"),
        ("EGM2008_ORTHOMETRIC", "UNKNOWN"),
    ):
        with pytest.raises(ValueError, match="VERTICAL_DATUM_RECONCILIATION_REQUIRED"):
            validate_vertical_datum_compatibility(pair[0], pair[1])

    # Default MSL removed from TsunamiUncertaintyMetadata
    meta_default = TsunamiUncertaintyMetadata(
        temporal_uncertainty_note="Unknown datum check",
        reliability_note="Unit test",
    )
    assert meta_default.vertical_datum == "UNKNOWN"
    assert meta_default.vertical_datum_status == "UNKNOWN"
    assert resolve_vertical_datum_status("UNVERIFIED") == "UNVERIFIED"


def test_ts0r_vertical_quantity_sign_conventions_and_wave_context() -> None:
    # Unsigned water depth >= 0
    assert (
        validate_vertical_quantity_sign_convention(
            "UNSIGNED_WATER_DEPTH", 125.0, "MEAN_SEA_LEVEL_MSL"
        )
        == 125.0
    )
    with pytest.raises(ValueError, match="UNSIGNED_WATER_DEPTH"):
        validate_vertical_quantity_sign_convention(
            "UNSIGNED_WATER_DEPTH", -5.0, "MEAN_SEA_LEVEL_MSL"
        )

    # Signed bathymetric elevation <= 0 underwater
    assert (
        validate_vertical_quantity_sign_convention(
            "SIGNED_BATHYMETRIC_ELEVATION", -125.0, "MEAN_SEA_LEVEL_MSL"
        )
        == -125.0
    )
    with pytest.raises(ValueError, match="SIGNED_BATHYMETRIC_ELEVATION"):
        validate_vertical_quantity_sign_convention(
            "SIGNED_BATHYMETRIC_ELEVATION", 10.0, "MEAN_SEA_LEVEL_MSL"
        )

    # Datum-relative water level preserves negative drawdown / sea-level anomaly
    assert (
        validate_vertical_quantity_sign_convention(
            "DATUM_RELATIVE_WATER_LEVEL", -1.4, "LOCAL_TIDE_GAUGE_ZERO"
        )
        == -1.4
    )

    # Wave consistency: negative sea-level anomaly & drawdown preserved; cross-context relaxed
    validate_wave_metric_physical_consistency(
        wave_amplitude_m=2.5,
        wave_height_m=1.2,
        sea_level_anomaly_m=-0.85,
        drawdown_m=-1.30,
        same_observation_context=False,
    )
    with pytest.raises(ValueError, match="same observation context"):
        validate_wave_metric_physical_consistency(
            wave_amplitude_m=2.5,
            wave_height_m=1.2,
            same_observation_context=True,
        )


def test_ts0r_historical_event_hardening_invariants() -> None:
    base_uncertainty = TsunamiUncertaintyMetadata(
        temporal_uncertainty_note="TS0R QA fixture",
        vertical_datum="MEAN_SEA_LEVEL_MSL",
        reliability_note="Unit test",
    )
    base_prov = TsunamiEventProvenance(is_synthetic=True)

    # 1. Empty or duplicate source_record_ids rejected
    with pytest.raises(ValidationError, match="empty or blank"):
        CanonicalHistoricalTsunamiEvent(
            event_id="syn_empty_src",
            source_record_ids=("   ",),
            temporal_precision="YEAR_ONLY",
            event_year=1999,
            location=TsunamiEventLocation(sea_basin="MARMARA_SEA"),
            spatial_precision="BASIN_OR_PROVINCE_COARSE",
            source_mechanism="SUBMARINE_EARTHQUAKE",
            verification_status="PROBABLE_HISTORICAL",
            evidence_reference="Fixture",
            source_dataset_id="noaa_ncei_global_historical_tsunami_db",
            dataset_revision="syn-v2",
            uncertainty_metadata=base_uncertainty,
            provenance=base_prov,
        )
    with pytest.raises(ValidationError, match="Duplicate source_record_id"):
        CanonicalHistoricalTsunamiEvent(
            event_id="syn_dup_src",
            source_record_ids=("NOAA-100", "NOAA-100"),
            temporal_precision="YEAR_ONLY",
            event_year=1999,
            location=TsunamiEventLocation(sea_basin="MARMARA_SEA"),
            spatial_precision="BASIN_OR_PROVINCE_COARSE",
            source_mechanism="SUBMARINE_EARTHQUAKE",
            verification_status="PROBABLE_HISTORICAL",
            evidence_reference="Fixture",
            source_dataset_id="noaa_ncei_global_historical_tsunami_db",
            dataset_revision="syn-v2",
            uncertainty_metadata=base_uncertainty,
            provenance=base_prov,
        )

    # 2. Exact temporal precision requires event_time_utc & rejects date mismatch
    with pytest.raises(ValidationError, match="event_time_utc is required"):
        CanonicalHistoricalTsunamiEvent(
            event_id="syn_exact_no_time",
            source_record_ids=("SYN-EXACT-1",),
            temporal_precision="EXACT_MINUTE",
            event_year=2020,
            location=TsunamiEventLocation(sea_basin="AEGEAN_SEA"),
            spatial_precision="SETTLEMENT_1_TO_10KM",
            source_mechanism="SUBMARINE_EARTHQUAKE",
            verification_status="PROBABLE_HISTORICAL",
            evidence_reference="Fixture",
            source_dataset_id="noaa_ncei_global_historical_tsunami_db",
            dataset_revision="syn-v2",
            uncertainty_metadata=base_uncertainty,
            provenance=base_prov,
        )
    with pytest.raises(ValidationError, match="conflicts with event_time_utc.year"):
        CanonicalHistoricalTsunamiEvent(
            event_id="syn_date_conflict",
            source_record_ids=("SYN-EXACT-2",),
            event_time_utc=datetime(2020, 10, 30, 11, 51, tzinfo=timezone.utc),
            temporal_precision="EXACT_MINUTE",
            event_year=2019,
            location=TsunamiEventLocation(sea_basin="AEGEAN_SEA"),
            spatial_precision="SETTLEMENT_1_TO_10KM",
            source_mechanism="SUBMARINE_EARTHQUAKE",
            verification_status="PROBABLE_HISTORICAL",
            evidence_reference="Fixture",
            source_dataset_id="noaa_ncei_global_historical_tsunami_db",
            dataset_revision="syn-v2",
            uncertainty_metadata=base_uncertainty,
            provenance=base_prov,
        )

    # 3. MONTH_ONLY preserves year & month without fabricating day/hour UTC
    ev_month = CanonicalHistoricalTsunamiEvent(
        event_id="syn_month_only",
        source_record_ids=("SYN-M1",),
        temporal_precision="MONTH_ONLY",
        event_year=1894,
        event_month=7,
        location=TsunamiEventLocation(sea_basin="MARMARA_SEA"),
        spatial_precision="BASIN_OR_PROVINCE_COARSE",
        source_mechanism="SUBMARINE_EARTHQUAKE",
        verification_status="PROBABLE_HISTORICAL",
        evidence_reference="Fixture",
        source_dataset_id="noaa_ncei_global_historical_tsunami_db",
        dataset_revision="syn-v2",
        uncertainty_metadata=base_uncertainty,
        provenance=base_prov,
    )
    assert ev_month.event_year == 1894
    assert ev_month.event_month == 7
    assert ev_month.event_time_utc is None

    # 4. Ancient record requires explicit calendar_system & rejects year 0 in BCE/CE
    with pytest.raises(ValidationError, match="explicitly specify calendar_system"):
        CanonicalHistoricalTsunamiEvent(
            event_id="syn_ancient_no_cal",
            source_record_ids=("SYN-ANC-1",),
            temporal_precision="YEAR_ONLY",
            event_year=365,
            location=TsunamiEventLocation(sea_basin="EASTERN_MEDITERRANEAN"),
            spatial_precision="BASIN_OR_PROVINCE_COARSE",
            source_mechanism="SUBMARINE_EARTHQUAKE",
            verification_status="PROBABLE_HISTORICAL",
            evidence_reference="Fixture",
            source_dataset_id="noaa_ncei_global_historical_tsunami_db",
            dataset_revision="syn-v2",
            uncertainty_metadata=base_uncertainty,
            provenance=base_prov,
        )
    with pytest.raises(ValidationError, match="Year 0 does not exist"):
        CanonicalHistoricalTsunamiEvent(
            event_id="syn_year_zero",
            source_record_ids=("SYN-ANC-0",),
            temporal_precision="YEAR_ONLY",
            event_year=0,
            calendar_system="JULIAN",
            year_numbering_system="HISTORICAL_BCE_CE_NO_ZERO",
            location=TsunamiEventLocation(sea_basin="AEGEAN_SEA"),
            spatial_precision="BASIN_OR_PROVINCE_COARSE",
            source_mechanism="SUBMARINE_EARTHQUAKE",
            verification_status="PROBABLE_HISTORICAL",
            evidence_reference="Fixture",
            source_dataset_id="noaa_ncei_global_historical_tsunami_db",
            dataset_revision="syn-v2",
            uncertainty_metadata=base_uncertainty,
            provenance=base_prov,
        )

    # 5. Paired earthquake_magnitude & magnitude_type integrity
    with pytest.raises(ValidationError, match="magnitude_type is mandatory"):
        CanonicalHistoricalTsunamiEvent(
            event_id="syn_mag_no_type",
            source_record_ids=("SYN-MAG-1",),
            temporal_precision="YEAR_ONLY",
            event_year=1999,
            location=TsunamiEventLocation(sea_basin="MARMARA_SEA"),
            spatial_precision="BASIN_OR_PROVINCE_COARSE",
            source_mechanism="SUBMARINE_EARTHQUAKE",
            earthquake_magnitude=7.4,
            magnitude_type=None,
            verification_status="PROBABLE_HISTORICAL",
            evidence_reference="Fixture",
            source_dataset_id="noaa_ncei_global_historical_tsunami_db",
            dataset_revision="syn-v2",
            uncertainty_metadata=base_uncertainty,
            provenance=base_prov,
        )

    # 6. Station ID alone or boolean has_non_earthquake_wave_evidence=True alone REJECTED
    with pytest.raises(
        ValidationError, match="requires structured verification_evidence"
    ):
        CanonicalHistoricalTsunamiEvent(
            event_id="syn_station_only",
            source_record_ids=("SYN-ST-1",),
            event_time_utc=datetime(2020, 10, 30, 11, 51, tzinfo=timezone.utc),
            temporal_precision="EXACT_MINUTE",
            location=TsunamiEventLocation(
                latitude_deg=37.9, longitude_deg=26.8, sea_basin="AEGEAN_SEA"
            ),
            spatial_precision="EXACT_STATION",
            source_mechanism="SUBMARINE_EARTHQUAKE",
            verification_status="VERIFIED_INSTRUMENTAL_TIDE_GAUGE",
            observation_station_id="TUDES_BODRUM",
            has_non_earthquake_wave_evidence=True,
            evidence_reference="Boolean shortcut attempt",
            source_dataset_id="noaa_ncei_global_historical_tsunami_db",
            dataset_revision="syn-v2",
            uncertainty_metadata=base_uncertainty,
            provenance=base_prov,
        )

    # 7. Structured verification_evidence + separate source/coastal locations + negative drawdown ACCEPTED
    ev_verified = CanonicalHistoricalTsunamiEvent(
        event_id="syn_verified_full",
        source_record_ids=("SYN-VER-1",),
        event_time_utc=datetime(2020, 10, 30, 11, 51, 27, tzinfo=timezone.utc),
        temporal_precision="EXACT_SECOND",
        event_year=2020,
        event_month=10,
        event_day=30,
        calendar_system="GREGORIAN",
        location=TsunamiEventLocation(
            latitude_deg=38.19,
            longitude_deg=26.84,
            sea_basin="AEGEAN_SEA",
            coastal_province_code="TR-35",
            location_name="Sigacik / Seferihisar (Synthetic Test)",
        ),
        source_location=TsunamiEventLocation(
            latitude_deg=37.90,
            longitude_deg=26.79,
            sea_basin="AEGEAN_SEA",
            location_name="Offshore Samos Fault (Synthetic Test)",
        ),
        coastal_observation_location=TsunamiEventLocation(
            latitude_deg=38.194,
            longitude_deg=26.784,
            sea_basin="AEGEAN_SEA",
            coastal_province_code="TR-35",
            location_name="Sigacik Harbor Survey Point (Synthetic Test)",
        ),
        spatial_precision="COASTAL_SEGMENT_SUB_1KM",
        source_mechanism="SUBMARINE_EARTHQUAKE",
        earthquake_magnitude=7.0,
        magnitude_type="Mw",
        verification_status="VERIFIED_FIELD_RUNUP_SURVEY",
        verification_evidence=(
            TsunamiVerificationEvidence(
                source_record_id="SYN-VER-1",
                evidence_type="FIELD_RUNUP_SURVEY",
                observation_or_document_reference="Synthetic field survey fixture ref",
                verification_provenance="Unit test QA provenance",
            ),
        ),
        observed_runup_m=1.9,
        sea_level_anomaly_m=-0.75,
        drawdown_m=-1.2,
        evidence_reference="Synthetic verified fixture",
        source_dataset_id="noaa_ncei_global_historical_tsunami_db",
        dataset_revision="syn-v2",
        uncertainty_metadata=base_uncertainty,
        provenance=base_prov,
    )
    assert ev_verified.sea_level_anomaly_m == -0.75
    assert ev_verified.drawdown_m == -1.2
    assert ev_verified.source_location is not None
    assert ev_verified.coastal_observation_location is not None

    # 8. Reconciled canonical field count parity
    readiness = build_tsunami_events_readiness()
    assert readiness["canonical_field_count"] == CANONICAL_HISTORICAL_EVENT_FIELD_COUNT
    assert readiness["canonical_fields"] == list(CANONICAL_HISTORICAL_EVENT_FIELD_NAMES)


def test_ts0r_source_access_10_states_and_provisional_coastal_classification() -> None:
    counts = summarize_source_access_statuses()
    assert set(counts.keys()) == set(ALL_SOURCE_ACCESS_STATUSES)
    assert len(ALL_SOURCE_ACCESS_STATUSES) == 10

    # Portal HTTP 200 alone does NOT grant DOWNLOAD_ENDPOINT_VERIFIED
    gebco = TSUNAMI_SOURCE_MAP["gebco_gridded_bathymetry"]
    assert "PORTAL_REACHABLE" in gebco.access_statuses
    assert "DOWNLOAD_ENDPOINT_VERIFIED" not in gebco.access_statuses

    # NOAA DART HTTP 404 wording clarifies single URL 404 != provider-wide absence
    dart = TSUNAMI_SOURCE_MAP["noaa_dart_tsunameter_network"]
    assert "TLS_OR_ACCESS_BLOCKED" in dart.access_statuses
    assert "single URL 404" in dart.api_or_service_status
    ok_dart, _ = is_tsunami_source_eligible_for_acquisition(dart)
    assert ok_dart is False

    # Every source carries at least one explicit access status
    for src in TSUNAMI_SOURCE_REGISTRY:
        assert len(src.access_statuses) >= 1

    # Provisional 28-province classification marker
    geo = build_tsunami_geography_overview()
    assert (
        geo["coastal_province_classification_status"]
        == "PROVISIONAL_COASTAL_PROVINCE_CLASSIFICATION"
    )


def test_ts0r_additive_migration_sql_integrity() -> None:
    root = Path(__file__).resolve().parents[2]
    py_path = (
        root / "infrastructure" / "alembic" / "versions" / "ts_0002_ts0r_hardening.py"
    )
    sql_path = (
        root / "infrastructure" / "alembic" / "versions" / "ts_0002_ts0r_hardening.sql"
    )
    py_text = py_path.read_text(encoding="utf-8")
    sql_text = sql_path.read_text(encoding="utf-8")

    assert 'revision = "ts_0002_ts0r_hardening"' in py_text
    assert 'down_revision = "ts_0001_foundation"' in py_text
    assert "afet360_test_" in py_text
    sql_non_comment = "\n".join(
        line for line in sql_text.splitlines() if not line.lstrip().startswith("--")
    )
    assert "BYTEA" not in sql_non_comment.upper()
    assert "tsunami_vertical_datum_transformations" in sql_text
    assert (
        "GRANT SELECT ON tsunami.tsunami_vertical_datum_transformations TO afet360_app;"
        in sql_text
    )
    assert "GRANT INSERT" not in sql_text.upper()
    assert "GRANT UPDATE" not in sql_text.upper()
    assert "GRANT DELETE" not in sql_text.upper()
