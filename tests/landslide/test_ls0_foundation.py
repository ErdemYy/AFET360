"""Deterministic unit & API contract tests for AFET360 Landslide Intelligence (LS-0)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError

from afet360_api.config import Settings
from afet360_api.landslide.capabilities import (
    CROSS_HAZARD_RELATIONS,
    get_landslide_capabilities,
    get_landslide_model_status,
    get_scientific_readiness,
)
from afet360_api.landslide.contracts import (
    AcquisitionStatus,
    CanonicalLandslideEvent,
    CapabilityState,
    DatePrecision,
    GeometryPrecision,
    LandslideConceptClass,
    LandslideSourceRecord,
    LicenseStatus,
)
from afet360_api.landslide.geography import (
    compute_pilot_weighted_score,
    get_national_geography_overview,
)
from afet360_api.landslide.source_registry import (
    LANDSLIDE_DATA_SOURCES,
    LandslideDataSourceSpec,
    is_source_eligible_for_ingestion,
)
from afet360_api.landslide.taxonomy import (
    ActivityState,
    MaterialClass,
    MovementType,
    TriggerType,
    get_landslide_taxonomy,
)
from afet360_api.main import create_app
from afet360_api.science.common import DataOrigin, HazardType


@pytest.fixture()
def client() -> TestClient:
    app = create_app(
        Settings(
            env="test",
            database_url=SecretStr(
                "postgresql+psycopg://testuser:testpass@127.0.0.1:5432/afet360_test"
            ),
        )
    )
    return TestClient(app, base_url="http://localhost")


def test_taxonomy_has_four_independent_dimensions_and_submodule_hooks() -> None:
    taxonomy = get_landslide_taxonomy()
    assert taxonomy.taxonomy_version == "landslide-taxonomy.v1"

    movement_codes = {item.code for item in taxonomy.movement_types}
    material_codes = {item.code for item in taxonomy.material_classes}
    activity_codes = {item.code for item in taxonomy.activity_states}
    trigger_codes = {item.code for item in taxonomy.trigger_types}

    assert movement_codes == {m.value for m in MovementType}
    assert material_codes == {m.value for m in MaterialClass}
    assert activity_codes == {a.value for a in ActivityState}
    assert trigger_codes == {t.value for t in TriggerType}

    # Verify rockfall and debris flow future submodule hooks
    by_code = {item.code: item for item in taxonomy.movement_types}
    assert by_code[MovementType.FALL].future_submodule_candidate == "rockfall_submodule"
    assert (
        by_code[MovementType.DEBRIS_FLOW].future_submodule_candidate
        == "debris_flow_submodule"
    )


def test_unknown_date_preservation_rejects_fabricated_timestamp() -> None:
    valid_digest = "a" * 64
    # Valid undated MTA-like polygon record
    undated = LandslideSourceRecord(
        record_id="rec-mta-001",
        source_dataset_id="mta-national-landslide-inventory",
        source_revision_id="rev-1",
        data_origin=DataOrigin.SYNTHETIC,
        license_status=LicenseStatus.PURCHASE_REQUIRED,
        raw_movement_label="Heyelan",
        occurrence_date_utc=None,
        occurrence_date_precision=DatePrecision.UNKNOWN,
        geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
        has_footprint_polygon=True,
        geometry_sha256=valid_digest,
    )
    assert undated.occurrence_date_utc is None
    assert undated.movement_type == MovementType.UNKNOWN
    assert undated.activity_state == ActivityState.UNKNOWN
    assert undated.trigger_type == TriggerType.UNKNOWN

    # Reject fabricated date when precision is UNKNOWN
    with pytest.raises(ValidationError):
        LandslideSourceRecord(
            record_id="rec-invalid-date",
            source_dataset_id="mta-national-landslide-inventory",
            source_revision_id="rev-1",
            data_origin=DataOrigin.SYNTHETIC,
            license_status=LicenseStatus.PURCHASE_REQUIRED,
            occurrence_date_utc=datetime(2020, 1, 1, tzinfo=UTC),
            occurrence_date_precision=DatePrecision.UNKNOWN,
        )

    # Reject missing date when precision claims EXACT_DATE
    with pytest.raises(ValidationError):
        LandslideSourceRecord(
            record_id="rec-missing-date",
            source_dataset_id="nasa-coolr",
            source_revision_id="rev-1",
            data_origin=DataOrigin.SYNTHETIC,
            license_status=LicenseStatus.OPEN_WITH_ATTRIBUTION,
            occurrence_date_utc=None,
            occurrence_date_precision=DatePrecision.EXACT_DATE,
        )

    # Reject coarse precision claiming exact timestamp
    with pytest.raises(ValidationError):
        LandslideSourceRecord(
            record_id="rec-coarse-ts",
            source_dataset_id="nasa-coolr",
            source_revision_id="rev-1",
            data_origin=DataOrigin.SYNTHETIC,
            license_status=LicenseStatus.OPEN_WITH_ATTRIBUTION,
            occurrence_date_utc=datetime(2021, 7, 1, tzinfo=UTC),
            occurrence_date_precision=DatePrecision.MONTH,
            is_exact_timestamp=True,
        )


def test_missing_geometry_handling_enforces_precision_invariants() -> None:
    with pytest.raises(ValidationError):
        LandslideSourceRecord(
            record_id="rec-bad-geom-1",
            source_dataset_id="nasa-coolr",
            source_revision_id="rev-1",
            data_origin=DataOrigin.SYNTHETIC,
            license_status=LicenseStatus.OPEN_WITH_ATTRIBUTION,
            geometry_precision=GeometryPrecision.UNKNOWN,
            has_footprint_polygon=True,
        )

    # Boolean alone without geometry_sha256 must be rejected for EXACT_FOOTPRINT
    with pytest.raises(ValidationError):
        LandslideSourceRecord(
            record_id="rec-bad-geom-2",
            source_dataset_id="nasa-coolr",
            source_revision_id="rev-1",
            data_origin=DataOrigin.SYNTHETIC,
            license_status=LicenseStatus.OPEN_WITH_ATTRIBUTION,
            geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
            has_footprint_polygon=True,
            geometry_sha256=None,
        )


def test_source_record_vs_canonical_event_and_no_negative_observation() -> None:
    valid_digest = "b" * 64
    # Undated inventory polygon must use LANDSLIDE_INVENTORY_GEOMETRY
    with pytest.raises(ValidationError):
        CanonicalLandslideEvent(
            event_id="evt-001",
            source_record_ids=("rec-1", "rec-2"),
            data_origin=DataOrigin.SYNTHETIC,
            concept_class=LandslideConceptClass.HISTORICAL_LANDSLIDE_OBSERVATION,
            occurrence_date_precision=DatePrecision.UNKNOWN,
        )

    # LS-0R invariant: precision != UNKNOWN MUST provide occurrence_date_utc
    with pytest.raises(ValidationError):
        CanonicalLandslideEvent(
            event_id="evt-missing-date",
            source_record_ids=("rec-1",),
            data_origin=DataOrigin.SYNTHETIC,
            concept_class=LandslideConceptClass.HISTORICAL_LANDSLIDE_OBSERVATION,
            occurrence_date_precision=DatePrecision.YEAR,
            occurrence_date_utc=None,
        )

    # LS-0R invariant: coarse precision cannot claim is_exact_timestamp=True
    with pytest.raises(ValidationError):
        CanonicalLandslideEvent(
            event_id="evt-fake-ts",
            source_record_ids=("rec-1",),
            data_origin=DataOrigin.SYNTHETIC,
            concept_class=LandslideConceptClass.HISTORICAL_LANDSLIDE_OBSERVATION,
            occurrence_date_precision=DatePrecision.YEAR,
            occurrence_date_utc=datetime(2021, 1, 1, tzinfo=UTC),
            is_exact_timestamp=True,
        )

    # LS-0R invariant: EXACT_FOOTPRINT requires geometry_sha256
    with pytest.raises(ValidationError):
        CanonicalLandslideEvent(
            event_id="evt-missing-digest",
            source_record_ids=("rec-1",),
            data_origin=DataOrigin.SYNTHETIC,
            concept_class=LandslideConceptClass.LANDSLIDE_INVENTORY_GEOMETRY,
            occurrence_date_precision=DatePrecision.UNKNOWN,
            geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
            geometry_sha256=None,
        )

    poly_event = CanonicalLandslideEvent(
        event_id="evt-poly-001",
        source_record_ids=("rec-mta-1", "rec-acad-1"),
        duplicate_relation_ids=("dup-001",),
        data_origin=DataOrigin.SYNTHETIC,
        concept_class=LandslideConceptClass.LANDSLIDE_INVENTORY_GEOMETRY,
        occurrence_date_precision=DatePrecision.UNKNOWN,
        geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
        geometry_sha256=valid_digest,
        geometry_verified=True,
    )
    assert len(poly_event.source_record_ids) == 2
    assert poly_event.source_record_count_equals_event_count is False
    assert poly_event.is_negative_observation is False
    assert poly_event.data_origin == DataOrigin.SYNTHETIC
    assert poly_event.data_origin != DataOrigin.OBSERVED


def test_source_registry_license_fail_closed_and_no_turkey_coverage() -> None:
    by_id = {s.dataset_id: s for s in LANDSLIDE_DATA_SOURCES}

    # MTA & AFAD & MGM must fail closed
    for blocked_id in (
        "mta-national-landslide-inventory",
        "mta-turkey-geology-db",
        "mta-yerbilimleri-viewer",
        "afad-disaster-inventories",
        "afad-aras-susceptibility",
        "afad-irap-plans",
        "mgm-mevbis-stations",
    ):
        src = by_id[blocked_id]
        assert src.production_ingestion_eligible is False
        assert (
            is_source_eligible_for_ingestion(src, credentials_available=True) is False
        )

    # Copernicus EGMS has NO Türkiye coverage and must fail closed
    egms = by_id["copernicus-egms"]
    assert egms.turkey_coverage == "NONE"
    assert egms.acquisition_status == AcquisitionStatus.NO_TURKEY_COVERAGE
    assert egms.production_ingestion_eligible is False
    assert is_source_eligible_for_ingestion(egms, credentials_available=True) is False

    # Auth-required sources fail closed without credentials
    for auth_id in ("copernicus-era5-land", "nasa-gpm-imerg", "sentinel-1-sar"):
        src = by_id[auth_id]
        assert src.authentication_required is True
        assert src.acquisition_status == AcquisitionStatus.AUTH_REQUIRED
        assert (
            is_source_eligible_for_ingestion(src, credentials_available=False) is False
        )

    # Model validator itself must reject marking a license-blocked source eligible
    with pytest.raises(ValidationError):
        LandslideDataSourceSpec(
            dataset_id="illegal-source",
            provider="Test",
            dataset_title="Test",
            scope="TURKEY_NATIONAL",
            version="v1",
            official_url="https://example.org",
            doi=None,
            spatial_coverage="Türkiye",
            turkey_coverage="NATIONAL",
            temporal_coverage="2020",
            geometry_type="Polygon",
            spatial_resolution="1:25000",
            temporal_resolution="Static",
            publication_update_evidence="None",
            access_method="Manual",
            authentication_required=False,
            authentication_details="None",
            license="Unknown",
            license_status=LicenseStatus.LICENSE_REVIEW_REQUIRED,
            redistribution_rights="UNKNOWN",
            derived_product_rights="UNKNOWN",
            commercial_restrictions="UNKNOWN",
            research_only_restrictions="UNKNOWN",
            expected_download_volume="1 MiB",
            update_frequency="Static",
            data_quality_limitations="None",
            acquisition_status=AcquisitionStatus.LICENSE_REVIEW_REQUIRED,
            production_ingestion_eligible=True,
        )


def test_model_not_trained_and_no_official_warning_invariants() -> None:
    status = get_landslide_model_status()
    assert status.model_state == "MODEL_NOT_TRAINED"
    assert status.forecast_active is False
    assert status.official_warning_active is False
    assert status.trained_model_count == 0
    assert status.susceptibility_map_available is False
    assert status.temporal_hazard_map_available is False
    assert status.as_of_eligible is False
    assert status.negative_label_count == 0

    caps = {c.capability_id: c for c in get_landslide_capabilities()}
    assert caps["landslide_official_warning"].state == CapabilityState.DISABLED
    assert caps["landslide_research_forecast"].state == CapabilityState.DISABLED
    assert (
        caps["landslide_susceptibility_modeling"].state
        == CapabilityState.MODEL_NOT_TRAINED
    )
    for cap in caps.values():
        assert cap.official_warning is False
        assert cap.research_only is True

    for rel in CROSS_HAZARD_RELATIONS:
        assert rel.causal_claim_allowed is False


def test_national_geography_overview_and_pilot_candidates() -> None:
    geo = get_national_geography_overview()
    assert geo.national_scope_provinces == 81
    assert geo.validated_model_coverage == "NONE_LS0_FOUNDATION_ONLY"
    assert len(geo.pilot_region_candidates) == 6
    for c in geo.pilot_region_candidates:
        assert c.approval_status == "CANDIDATE_PENDING_USER_APPROVAL"
        expected = compute_pilot_weighted_score(
            inventory_access=c.inventory_access_score,
            geological_diversity=c.geological_diversity_score,
            rainfall_regime=c.rainfall_regime_score,
            seismic_trigger=c.seismic_trigger_score,
            data_quality=c.data_quality_score,
            independent_validation=c.independent_validation_score,
        )
        assert c.weighted_total_score == expected
    assert "EPSG:32635" in geo.regional_metric_crs_strategy
    assert "NOT_SUITABLE" in geo.mugla_5km_10km_grid_suitability


def test_zenodo_academic_inventories_license_governance() -> None:
    by_id = {s.dataset_id: s for s in LANDSLIDE_DATA_SOURCES}
    ebs = by_id["academic-ebs-rainfall-inventory-2025"]
    assert ebs.official_url == "https://zenodo.org/records/15017591"
    assert ebs.license_status == LicenseStatus.OPEN_WITH_ATTRIBUTION
    assert ebs.production_ingestion_eligible is True

    km = by_id["academic-kahramanmaras-2023-coseismic-inventory"]
    assert km.official_url == "https://zenodo.org/records/18532071"
    assert km.license_status == LicenseStatus.LICENSE_REVIEW_REQUIRED
    assert km.production_ingestion_eligible is False
    assert is_source_eligible_for_ingestion(km, credentials_available=True) is False


def test_scientific_readiness_counts_are_consistent() -> None:
    report = get_scientific_readiness()
    assert report.phase == "LS-0"
    assert report.training_ready is False
    assert report.forecast_active is False
    assert report.official_warning_active is False
    assert report.as_of_eligible is False
    assert report.total_registered_sources == len(LANDSLIDE_DATA_SOURCES)
    assert report.no_turkey_coverage_sources == 1


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/landslide/capabilities",
        "/api/v1/landslide/sources",
        "/api/v1/landslide/taxonomy",
        "/api/v1/landslide/scientific-readiness",
        "/api/v1/landslide/geography/overview",
        "/api/v1/landslide/model-status",
    ],
)
def test_landslide_readonly_endpoints_contract(client: TestClient, path: str) -> None:
    response = client.get(path)
    assert response.status_code == 200
    body = response.json()
    assert body["contract_version"] == "landslide-ls0.v1"
    assert body["module"] == "landslide"
    assert body["phase"] == "LS-0"
    assert body["hazard_type"] == HazardType.LANDSLIDE
    assert body["research_only"] is True
    assert body["official_warning"] is False
    assert body["forecast_active"] is False
    assert isinstance(body["limitations"], list) and len(body["limitations"]) >= 2


def test_landslide_sources_filtering_and_error_handling(client: TestClient) -> None:
    resp_tr = client.get("/api/v1/landslide/sources?scope=TURKEY_NATIONAL")
    assert resp_tr.status_code == 200
    data_tr = resp_tr.json()["data"]
    assert len(data_tr) >= 5
    assert all(item["scope"] == "TURKEY_NATIONAL" for item in data_tr)

    resp_elig = client.get("/api/v1/landslide/sources?eligible_only=true")
    assert resp_elig.status_code == 200
    data_elig = resp_elig.json()["data"]
    assert all(item["production_ingestion_eligible"] is True for item in data_elig)
    assert all(item["turkey_coverage"] != "NONE" for item in data_elig)

    # Invalid query parameter -> sanitized 422
    resp_bad = client.get("/api/v1/landslide/sources?scope=INVALID")
    assert resp_bad.status_code == 422

    # Request body disallowed by platform middleware -> 413
    resp_body = client.request("GET", "/api/v1/landslide/model-status", content=b"{}")
    assert resp_body.status_code == 413


def test_existing_system_endpoints_regression(client: TestClient) -> None:
    live = client.get("/health/live")
    assert live.status_code == 200
    caps = client.get("/api/v1/system/capabilities")
    assert caps.status_code == 200
    assert any(item["id"] == "landslide_analysis" for item in caps.json())


def test_security_false_positive_filter_rejects_appended_suspicious_content(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from pathlib import Path

    from scripts import quality_security

    mods = [
        "cdsapi",
        "rasterio",
        "afet360_api.wildfire.cds_client",
        "afet360_api.wildfire.gfs_pilot",
        "afet360_api.wildfire.vegetation_aoi",
        "afet360_api.wildfire.meteorology_archive",
    ]
    exact_line = "BLOCKED = {{" + ", ".join(f'"{m}"' for m in mods) + "}}"
    target_file = Path("tests/wildfire/test_wf_4a_cloud_real_pilot.py")
    finding: dict[str, object] = {
        "RuleID": "generic-api-key",
        "Commit": "a" * 40,
        "StartLine": 1077,
    }

    monkeypatch.setattr(
        quality_security, "_read_finding_line", lambda *_args, **_kwargs: exact_line
    )
    assert (
        quality_security.verified_false_positive_finding(finding, target_file, "git")
        is True
    )

    # Appending suspicious content to the same line MUST NOT be exempted
    tampered_line = exact_line + "  # appended_extra_content"
    monkeypatch.setattr(
        quality_security, "_read_finding_line", lambda *_args, **_kwargs: tampered_line
    )
    assert (
        quality_security.verified_false_positive_finding(finding, target_file, "git")
        is False
    )
