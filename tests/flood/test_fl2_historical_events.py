"""Targeted unit and PostGIS integration tests for FL-2 National Historical Flood Event Catalog.

Covers all 16 FL-2 test groups:
1. Migration SQL contract & grants
2. Model & schema contracts
3. Source registry metadata & license constraints
4. Event normalization (CSV/JSON/GeoJSON adapters)
5. Time uncertainty preservation (NULL timestamps, DAY/MONTH/YEAR/UNKNOWN)
6. Spatial uncertainty preservation (EXACT_POLYGON vs ADMIN_AREA vs UNKNOWN)
7. Deduplication (CONFIRMED_DUPLICATE, POSSIBLE_DUPLICATE, MANUAL_REVIEW, DISTINCT_EVENT)
8. 10-rule data quality validation
9. Impact NULL vs explicit-zero semantics
10-15. Live PostGIS 17-3.6 (`isolated_database()`) idempotent ingestion, spatial associations,
       API filtering/pagination, GeoJSON geometry, least-privilege & fail-closed 503/422,
       and strict synthetic-vs-production isolation.
"""

from __future__ import annotations

import asyncio
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from afet360_api.config import Settings
from afet360_api.flood.event_contracts import (
    ALLOWED_PRODUCTION_INGEST_STATUSES,
    HISTORICAL_FLOOD_DATA_SOURCES,
    HISTORICAL_SOURCE_BY_ID,
    ConflictAssessmentStatus,
    DedupComparisonStatus,
    DuplicateMatchDecision,
    FloodEventType,
    GeometryRole,
    ImpactMetricType,
    RawEventImpact,
    RawHistoricalFloodRecord,
    SourceCategory,
    SourceIngestionStatus,
    SpatialPrecision,
    TimePrecision,
    VerificationStatus,
)
from afet360_api.flood.event_ingestion import (
    ConflictReport,
    CsvFloodEventAdapter,
    FloodEventConflictDetector,
    FloodEventDeduplicator,
    FloodEventIngestionService,
    FloodEventNormalizer,
    FloodEventValidator,
    GeoJsonFloodEventAdapter,
    JsonFloodEventAdapter,
)
from scripts.flood_fl2_seed_sources import build_parser as build_fl2_cli_parser
from afet360_api.flood.routes import router as flood_router
from afet360_api.main import create_app
from scripts.operations_test_db import isolated_database


# ---------------------------------------------------------------------------
# 1-3. Migration Contract, Source Registry & Schema Contracts
# ---------------------------------------------------------------------------


def test_fl2_migration_sql_contract_and_grants() -> None:
    root = Path(__file__).resolve().parents[2]
    mig_py = (
        root / "infrastructure/alembic/versions/0013_flood_historical_events.py"
    ).read_text(encoding="utf-8")
    mig_sql = (
        root / "infrastructure/alembic/versions/0013_flood_historical_events.sql"
    ).read_text(encoding="utf-8")

    assert 'revision = "fl_0003_flood_hist_events"' in mig_py
    assert 'down_revision = "fl_0002_flood_geo_enrichment"' in mig_py
    for tbl in (
        "flood.flood_data_sources",
        "flood.flood_historical_events",
        "flood.flood_event_sources",
        "flood.flood_event_source_records",
        "flood.flood_event_evidence",
        "flood.flood_event_provinces",
        "flood.flood_event_basins",
        "flood.flood_event_rivers",
        "flood.flood_event_impacts",
        "flood.flood_event_duplicates",
        "flood.flood_event_quality_checks",
    ):
        assert f"CREATE TABLE IF NOT EXISTS {tbl}" in mig_sql
    assert "USING GIST (original_geometry)" in mig_sql
    assert "USING GIST (normalized_geometry)" in mig_sql
    assert "NOT (is_synthetic AND is_production)" in mig_sql
    assert "explicit_zero_confirmed = TRUE" in mig_sql
    assert "GRANT SELECT ON ALL TABLES IN SCHEMA flood TO afet360_app;" in mig_sql


def test_historical_source_registry_categories_and_honest_statuses() -> None:
    assert len(HISTORICAL_FLOOD_DATA_SOURCES) >= 10
    ids = [s.source_id for s in HISTORICAL_FLOOD_DATA_SOURCES]
    assert len(ids) == len(set(ids))
    cats = {s.category for s in HISTORICAL_FLOOD_DATA_SOURCES}
    assert SourceCategory.OFFICIAL_NATIONAL in cats
    assert SourceCategory.OFFICIAL_INTERNATIONAL in cats
    assert SourceCategory.SCIENTIFIC_RESEARCH in cats
    by_id = {s.source_id: s for s in HISTORICAL_FLOOD_DATA_SOURCES}
    assert by_id["tr_afad_tabb"].category == SourceCategory.OFFICIAL_NATIONAL
    assert (
        by_id["cred_emdat"].redistribution == "PROHIBITED_NON_COMMERCIAL_ACADEMIC_ONLY"
    )
    assert "CC BY-NC 4.0" in by_id["dfo_global_flood_db"].license
    assert "dfo_global_flood_records_2026" in by_id
    assert (
        "10.5281/zenodo.19288171" in by_id["dfo_global_flood_records_2026"].dataset_name
    )


def test_fl2r_q09_q10_never_fake_pass_and_detect_real_conflicts() -> None:
    norm = FloodEventNormalizer()
    val = FloodEventValidator()
    cdet = FloodEventConflictDetector()

    ev_a = norm.normalize(
        RawHistoricalFloodRecord(
            source_id="cems_rapid_mapping",
            source_event_id="EMSR-A",
            event_name="Flood A",
            event_type=FloodEventType.FLASH_FLOOD,
            start_time=datetime(2021, 8, 11, tzinfo=timezone.utc),
            time_precision=TimePrecision.DAY,
            province_codes=["37"],
            impacts=[
                RawEventImpact(
                    metric_type=ImpactMetricType.FATALITIES,
                    metric_value=10,
                    unit="persons",
                    source_id="cems_rapid_mapping",
                ),
                RawEventImpact(
                    metric_type=ImpactMetricType.INJURIES,
                    metric_value=None,
                    unit="persons",
                    source_id="cems_rapid_mapping",
                ),
            ],
            is_synthetic=True,
        )
    )
    rep_unassessed = val.validate(ev_a, dedup_assessed=False, conflict_report=None)
    qmap = {c.rule_code: c for c in rep_unassessed.checks}
    assert qmap["Q09_DEDUP_CHECK_PERFORMED"].passed is False
    assert "NOT_ASSESSED" in qmap["Q09_DEDUP_CHECK_PERFORMED"].message
    assert qmap["Q10_CROSS_SOURCE_CONFLICT_CHECK"].passed is False
    assert "NOT_ASSESSED" in qmap["Q10_CROSS_SOURCE_CONFLICT_CHECK"].message

    ev_b = norm.normalize(
        RawHistoricalFloodRecord(
            source_id="dfo_global_flood_db",
            source_event_id="DFO-B",
            event_name="Flood B",
            event_type=FloodEventType.RIVERINE_FLOOD,
            start_time=datetime(2021, 8, 11, tzinfo=timezone.utc),
            time_precision=TimePrecision.DAY,
            province_codes=["37"],
            impacts=[
                RawEventImpact(
                    metric_type=ImpactMetricType.FATALITIES,
                    metric_value=14,
                    unit="persons",
                    source_id="dfo_global_flood_db",
                ),
                RawEventImpact(
                    metric_type=ImpactMetricType.INJURIES,
                    metric_value=5,
                    unit="persons",
                    source_id="dfo_global_flood_db",
                ),
            ],
            is_synthetic=True,
        )
    )
    crep = cdet.assess_pair(ev_a, ev_b)
    assert crep.status == ConflictAssessmentStatus.CONFLICTS_FOUND
    cfields = {c.field_name for c in crep.conflicts}
    assert "event_type" in cfields
    assert "impact:FATALITIES" in cfields
    assert "impact:INJURIES" not in cfields

    rep_conf = val.validate(ev_a, dedup_assessed=True, conflict_report=crep)
    assert rep_conf.recommended_status == VerificationStatus.CONFLICTING


def test_fl2r_dry_run_and_license_gate_fail_closed() -> None:
    svc = FloodEventIngestionService()
    blocked_rec = RawHistoricalFloodRecord(
        source_id="cred_emdat",
        source_event_id="EMDAT-1",
        event_name="Blocked License Event",
        is_synthetic=False,
        is_production=False,
    )
    dr = svc.dry_run([blocked_rec], allow_production_ingest=True)
    assert dr.license_blocked == 1
    assert dr.production_eligible == 0

    parser = build_fl2_cli_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["--dry-run", "--commit"])


# ---------------------------------------------------------------------------
# 4-9. Normalization, Time/Spatial Uncertainty, Impacts, QA & Deduplication
# ---------------------------------------------------------------------------


def test_impact_null_semantics_rejects_unconfirmed_zero() -> None:
    # Unreported value MUST be None (NULL)
    imp_null = RawEventImpact(
        metric_type=ImpactMetricType.FATALITIES,
        metric_value=None,
        unit="persons",
        source_id="cems_rapid_mapping",
    )
    assert imp_null.metric_value is None

    # Unconfirmed zero MUST fail validation
    with pytest.raises(ValidationError):
        RawEventImpact(
            metric_type=ImpactMetricType.FATALITIES,
            metric_value=0,
            explicit_zero_confirmed=False,
            unit="persons",
            source_id="cems_rapid_mapping",
        )

    # Explicitly confirmed zero is permitted
    imp_zero = RawEventImpact(
        metric_type=ImpactMetricType.FATALITIES,
        metric_value=0,
        explicit_zero_confirmed=True,
        unit="persons",
        source_id="cems_rapid_mapping",
    )
    assert imp_zero.metric_value == 0


def test_synthetic_fixture_cannot_be_marked_production() -> None:
    with pytest.raises(ValidationError):
        RawHistoricalFloodRecord(
            source_id="cems_rapid_mapping",
            source_event_id="SYN-BAD",
            event_name="Invalid Synthetic",
            is_synthetic=True,
            is_production=True,
        )


def test_normalizer_preserves_time_and_spatial_uncertainty() -> None:
    norm = FloodEventNormalizer()
    # Missing timestamps -> time_precision forced to UNKNOWN (never fabricates date)
    rec = RawHistoricalFloodRecord(
        source_id="tr_sygm_basin_plans",
        source_event_id="SYGM-NO-TIME",
        event_name="Coarse Basin Event",
        time_precision=TimePrecision.DAY,
        spatial_precision=SpatialPrecision.EXACT_POLYGON,  # claimed without geometry!
        province_codes=["37"],
        is_synthetic=True,
        is_production=False,
    )
    ev = norm.normalize(rec)
    assert ev.start_time is None
    assert ev.end_time is None
    assert ev.time_precision == TimePrecision.UNKNOWN
    # Missing geometry downgrades EXACT_POLYGON -> ADMIN_AREA (never invents polygon)
    assert ev.spatial_precision == SpatialPrecision.ADMIN_AREA
    assert ev.normalized_geometry is None
    assert ev.is_synthetic is True and ev.is_production is False


def test_adapters_parse_csv_json_and_geojson(tmp_path: Path) -> None:
    csv_file = tmp_path / "events.csv"
    csv_file.write_text(
        "source_event_id,event_name,event_type,start_time,time_precision,spatial_precision,province_codes,is_synthetic,is_production\n"
        "CSV-1,Test CSV Event,FLASH_FLOOD,2021-08-11T00:00:00+00:00,DAY,ADMIN_AREA,37,true,false\n",
        encoding="utf-8",
    )
    csv_recs = CsvFloodEventAdapter("tr_sygm_basin_plans").load_records(csv_file)
    assert len(csv_recs) == 1
    assert csv_recs[0].province_codes == ["37"]
    assert csv_recs[0].is_synthetic is True

    json_file = tmp_path / "events.json"
    json_file.write_text(
        json.dumps(
            {
                "events": [
                    {
                        "source_event_id": "JSON-1",
                        "event_name": "Test JSON Event",
                        "is_synthetic": True,
                        "is_production": False,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    json_recs = JsonFloodEventAdapter("dfo_global_flood_db").load_records(json_file)
    assert len(json_recs) == 1 and json_recs[0].event_type == FloodEventType.UNKNOWN

    gj_file = tmp_path / "events.geojson"
    gj_file.write_text(
        json.dumps(
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "properties": {
                            "source_event_id": "GJ-1",
                            "event_name": "Test GeoJSON Footprint",
                            "spatial_precision": "EXACT_POLYGON",
                            "is_synthetic": True,
                            "is_production": False,
                        },
                        "geometry": {
                            "type": "Polygon",
                            "coordinates": [
                                [
                                    [34.0, 41.9],
                                    [34.1, 41.9],
                                    [34.1, 42.0],
                                    [34.0, 42.0],
                                    [34.0, 41.9],
                                ]
                            ],
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    gj_recs = GeoJsonFloodEventAdapter("cems_rapid_mapping").load_records(gj_file)
    assert len(gj_recs) == 1 and gj_recs[0].geometry_geojson is not None


def test_ten_rule_validator_detects_end_before_start_and_bad_srid() -> None:
    norm = FloodEventNormalizer()
    val = FloodEventValidator()
    bad_rec = RawHistoricalFloodRecord(
        source_id="cems_rapid_mapping",
        source_event_id="BAD-1",
        event_name="Bad Order & SRID",
        start_time=datetime(2022, 5, 10, tzinfo=timezone.utc),
        end_time=datetime(2022, 5, 8, tzinfo=timezone.utc),
        time_precision=TimePrecision.DAY,
        spatial_precision=SpatialPrecision.EXACT_POINT,
        geometry_geojson={"type": "Point", "coordinates": [500.0, 200.0]},
        is_synthetic=True,
        is_production=False,
    )
    rep = val.validate(norm.normalize(bad_rec), dedup_assessed=True)
    assert len(rep.checks) == 10
    assert rep.has_blocking_errors is True
    assert rep.recommended_status == VerificationStatus.REJECTED
    failed_codes = {c.rule_code for c in rep.checks if not c.passed}
    assert "Q03_END_TIME_AFTER_START" in failed_codes
    assert "Q05_SRID_4326" in failed_codes


def test_deduplicator_distinguishes_confirmed_manual_review_and_distinct() -> None:
    norm = FloodEventNormalizer()
    dedup = FloodEventDeduplicator()
    poly = {
        "type": "Polygon",
        "coordinates": [
            [[34.0, 41.9], [34.1, 41.9], [34.1, 42.0], [34.0, 42.0], [34.0, 41.9]]
        ],
    }
    ev_a = norm.normalize(
        RawHistoricalFloodRecord(
            source_id="cems_rapid_mapping",
            source_event_id="EMSR-537",
            event_name="Bozkurt Flash Flood",
            event_type=FloodEventType.FLASH_FLOOD,
            start_time=datetime(2021, 8, 11, tzinfo=timezone.utc),
            time_precision=TimePrecision.DAY,
            spatial_precision=SpatialPrecision.EXACT_POLYGON,
            geometry_geojson=poly,
            province_codes=["37"],
            is_synthetic=True,
            is_production=False,
        )
    )
    ev_b_same = norm.normalize(
        RawHistoricalFloodRecord(
            source_id="dfo_global_flood_db",
            source_event_id="DFO-537",
            event_name="Kastamonu Flood",
            event_type=FloodEventType.FLASH_FLOOD,
            start_time=datetime(2021, 8, 11, 6, 0, tzinfo=timezone.utc),
            time_precision=TimePrecision.DAY,
            spatial_precision=SpatialPrecision.EXACT_POLYGON,
            geometry_geojson=poly,
            province_codes=["37"],
            is_synthetic=True,
            is_production=False,
        )
    )
    # Multi-day storm (2 days later in same province) -> MANUAL_REVIEW, never auto-merged!
    ev_c_multiday = norm.normalize(
        RawHistoricalFloodRecord(
            source_id="tr_sygm_basin_plans",
            source_event_id="SYGM-DAY3",
            event_name="Kastamonu Follow-up Flood",
            event_type=FloodEventType.FLASH_FLOOD,
            start_time=datetime(2021, 8, 13, 12, 0, tzinfo=timezone.utc),
            time_precision=TimePrecision.DAY,
            spatial_precision=SpatialPrecision.ADMIN_AREA,
            province_codes=["37"],
            is_synthetic=True,
            is_production=False,
        )
    )
    # 10 days later -> DISTINCT_EVENT
    ev_d_distinct = norm.normalize(
        RawHistoricalFloodRecord(
            source_id="tr_sygm_basin_plans",
            source_event_id="SYGM-SEP",
            event_name="Later Event",
            start_time=datetime(2021, 8, 25, tzinfo=timezone.utc),
            time_precision=TimePrecision.DAY,
            province_codes=["37"],
            is_synthetic=True,
            is_production=False,
        )
    )

    assert (
        dedup.compare(ev_a, ev_b_same).decision
        == DuplicateMatchDecision.CONFIRMED_DUPLICATE
    )
    assert (
        dedup.compare(ev_a, ev_c_multiday).decision
        == DuplicateMatchDecision.MANUAL_REVIEW
    )
    assert (
        dedup.compare(ev_a, ev_d_distinct).decision
        == DuplicateMatchDecision.DISTINCT_EVENT
    )


def test_fl2_api_fails_closed_503_without_database() -> None:
    app = FastAPI()
    app.include_router(flood_router)
    client = TestClient(app, base_url="http://localhost")
    for ep in (
        "/api/v1/flood/events",
        "/api/v1/flood/events/statistics",
        "/api/v1/flood/events/geojson",
        "/api/v1/flood/sources",
        "/api/v1/flood/data-quality",
    ):
        assert client.get(ep).status_code == 503


# ---------------------------------------------------------------------------
# FL-2C Scientific Data Semantics, Provenance, License & QA Regression Tests
# ---------------------------------------------------------------------------


def test_fl2c_migration_sql_contract_and_grants() -> None:
    root = Path(__file__).resolve().parents[2]
    mig_py = (
        root / "infrastructure/alembic/versions/0014_flood_fl2c_semantics.py"
    ).read_text(encoding="utf-8")
    mig_sql = (
        root / "infrastructure/alembic/versions/0014_flood_fl2c_semantics.sql"
    ).read_text(encoding="utf-8")
    assert 'revision = "fl_0004_flood_fl2c_semantics"' in mig_py
    assert 'down_revision = "fl_0003_flood_hist_events"' in mig_py
    for col in (
        "activation_time",
        "source_last_updated_at",
        "geometry_role",
        "trigger_cause_raw",
        "classification_basis",
        "classification_confidence",
    ):
        assert col in mig_sql
    assert "'COARSE_REGION'" in mig_sql
    assert "'COARSE_REGION_POLYGON'" in mig_sql
    assert "'ACTIVATION_CENTROID'" in mig_sql
    assert "GRANT SELECT ON ALL TABLES IN SCHEMA flood TO afet360_app;" in mig_sql


def test_fl2c_cems_event_time_never_substitutes_activation_time_and_excludes_sensitive() -> (
    None
):
    norm = FloodEventNormalizer()
    # Missing eventTime -> start_time stays NULL & time_precision=UNKNOWN even when activation_time is present
    cems_rec = RawHistoricalFloodRecord(
        source_id="cems_rapid_mapping",
        source_event_id="EMSR364",
        event_name="Flood in Arakli- Turkey",
        event_type=FloodEventType.UNKNOWN,
        start_time=None,
        activation_time=datetime(2019, 6, 19, 9, 29, tzinfo=timezone.utc),
        source_last_updated_at=datetime(2019, 6, 20, 12, 0, tzinfo=timezone.utc),
        time_precision=TimePrecision.EXACT_TIMESTAMP,  # wrongly claimed -> must reset to UNKNOWN!
        spatial_precision=SpatialPrecision.APPROXIMATE_POINT,
        geometry_role=GeometryRole.ACTIVATION_CENTROID,
        geometry_geojson={"type": "Point", "coordinates": [40.00414, 40.75413]},
        is_sensitive=False,
        is_synthetic=True,
    )
    ev = norm.normalize(cems_rec)
    assert ev.start_time is None
    assert ev.time_precision == TimePrecision.UNKNOWN
    assert ev.activation_time == datetime(2019, 6, 19, 9, 29, tzinfo=timezone.utc)
    assert ev.source_last_updated_at == datetime(
        2019, 6, 20, 12, 0, tzinfo=timezone.utc
    )
    assert ev.geometry_role == GeometryRole.ACTIVATION_CENTROID

    # Sensitive activation MUST fail closed
    sensitive_rec = RawHistoricalFloodRecord(
        source_id="cems_rapid_mapping",
        source_event_id="EMSR-SENS",
        event_name="Sensitive Activation",
        is_sensitive=True,
        is_synthetic=True,
    )
    with pytest.raises(ValueError, match="Sensitive/restricted"):
        norm.normalize(sensitive_rec)


def test_fl2c_dfo_license_ambiguity_fails_closed_and_preserves_gfd_v1_separation() -> (
    None
):
    dfo_rec_spec = HISTORICAL_SOURCE_BY_ID["dfo_global_flood_records_2026"]
    gfd_spec = HISTORICAL_SOURCE_BY_ID["dfo_global_flood_db"]

    assert (
        dfo_rec_spec.ingestion_status == SourceIngestionStatus.LICENSE_REVIEW_REQUIRED
    )
    assert dfo_rec_spec.production_ingest_allowed is False
    assert dfo_rec_spec.concept_doi == "10.5281/zenodo.19288170"
    assert dfo_rec_spec.version_doi == "10.5281/zenodo.19288171"
    assert (
        SourceIngestionStatus.LICENSE_REVIEW_REQUIRED
        not in ALLOWED_PRODUCTION_INGEST_STATUSES
    )
    assert (
        SourceIngestionStatus.METADATA_VERIFIED_ONLY
        not in ALLOWED_PRODUCTION_INGEST_STATUSES
    )

    assert gfd_spec.source_id != dfo_rec_spec.source_id
    assert "CC BY-NC 4.0" in gfd_spec.license
    assert gfd_spec.ingestion_status == SourceIngestionStatus.AUTH_REQUIRED
    assert gfd_spec.production_ingest_allowed is False

    svc = FloodEventIngestionService()
    dfo_sample = RawHistoricalFloodRecord(
        source_id="dfo_global_flood_records_2026",
        source_event_id="DFO-4764",
        event_name="DFO Coarse Sample",
        event_type=FloodEventType.UNKNOWN,
        trigger_cause_raw="Torrential rain",
        classification_basis="TRIGGER_CAUSE_ONLY_NOT_OBSERVED_SUBTYPE",
        spatial_precision=SpatialPrecision.COARSE_REGION,
        geometry_role=GeometryRole.COARSE_REGION_POLYGON,
        is_synthetic=False,
        is_production=False,
    )
    dr = svc.dry_run([dfo_sample], allow_production_ingest=True)
    assert dr.license_blocked == 1
    assert dr.production_eligible == 0
    assert dr.database_comparison_status == DedupComparisonStatus.NOT_RUN.value


def test_fl2c_trigger_cause_vs_event_type_coarse_region_and_q09_q10_statuses() -> None:
    norm = FloodEventNormalizer()
    val = FloodEventValidator()
    dedup = FloodEventDeduplicator()
    cdet = FloodEventConflictDetector()

    dfo_ev = norm.normalize(
        RawHistoricalFloodRecord(
            source_id="dfo_global_flood_records_2026",
            source_event_id="DFO-4764",
            event_name="DFO 4764",
            event_type=FloodEventType.UNKNOWN,
            trigger_cause_raw="Torrential rain",
            classification_basis="TRIGGER_CAUSE_ONLY_NOT_OBSERVED_SUBTYPE",
            classification_confidence="UNKNOWN",
            start_time=datetime(2019, 6, 18, tzinfo=timezone.utc),
            time_precision=TimePrecision.DAY,
            spatial_precision=SpatialPrecision.COARSE_REGION,
            geometry_role=GeometryRole.COARSE_REGION_POLYGON,
            province_codes=["61"],
            official_basin_codes=[],
            is_synthetic=True,
        )
    )
    assert dfo_ev.event_type == FloodEventType.UNKNOWN
    assert dfo_ev.trigger_cause_raw == "Torrential rain"
    assert dfo_ev.spatial_precision == SpatialPrecision.COARSE_REGION
    assert dfo_ev.official_basin_codes == []

    cems_ev = norm.normalize(
        RawHistoricalFloodRecord(
            source_id="cems_rapid_mapping",
            source_event_id="EMSR364",
            event_name="Flood in Arakli- Turkey",
            event_type=FloodEventType.UNKNOWN,
            start_time=None,
            activation_time=datetime(2019, 6, 19, 9, 29, tzinfo=timezone.utc),
            time_precision=TimePrecision.UNKNOWN,
            spatial_precision=SpatialPrecision.APPROXIMATE_POINT,
            geometry_role=GeometryRole.ACTIVATION_CENTROID,
            province_codes=["61"],
            official_basin_codes=[],
            is_synthetic=True,
        )
    )
    # Activation time proxy + shared province -> MANUAL_REVIEW, NEVER CONFIRMED_DUPLICATE!
    dup = dedup.compare(dfo_ev, cems_ev)
    assert dup.decision == DuplicateMatchDecision.MANUAL_REVIEW
    assert (
        dup.evidence_factors.get("temporal_signal")
        == "activation_time_proxy_manual_review_only"
    )

    # Q09 explicit batch vs DB status reporting
    rep = val.validate(
        dfo_ev,
        dedup_assessed=True,
        batch_comparison_status=DedupComparisonStatus.ASSESSED,
        database_comparison_status=DedupComparisonStatus.NOT_RUN,
        batch_candidate_count=1,
        database_candidate_count=0,
        conflict_report=cdet.assess_pair(dfo_ev, cems_ev),
    )
    qmap = {c.rule_code: c for c in rep.checks}
    assert "batch=ASSESSED" in qmap["Q09_DEDUP_CHECK_PERFORMED"].message
    assert "database=NOT_RUN" in qmap["Q09_DEDUP_CHECK_PERFORMED"].message
    assert "NO_CONFLICTS_FOUND" in qmap["Q10_CROSS_SOURCE_CONFLICT_CHECK"].message

    # Verify all 4 Q10 statuses explicitly
    for st, expected_pass in (
        (ConflictAssessmentStatus.NOT_ASSESSED, False),
        (ConflictAssessmentStatus.NOT_APPLICABLE, True),
        (ConflictAssessmentStatus.NO_CONFLICTS_FOUND, True),
        (ConflictAssessmentStatus.CONFLICTS_FOUND, False),
    ):
        r = val.validate(
            dfo_ev,
            dedup_assessed=True,
            conflict_report=ConflictReport(status=st),
        )
        q10 = {c.rule_code: c for c in r.checks}["Q10_CROSS_SOURCE_CONFLICT_CHECK"]
        assert q10.passed is expected_pass
        assert st.value in q10.message


# ---------------------------------------------------------------------------
# 10-15. Real PostGIS 17-3.6 Integration Tests (CI & Local Opt-In)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_OPERATIONS_DB_TESTS") != "1",
    reason="Explicit opt-in for isolated PostGIS integration",
)
def test_fl2_postgis_ingestion_spatial_links_api_and_synthetic_isolation() -> None:
    """Runs against real PostGIS 17-3.6 via isolated_database()."""
    with isolated_database() as (_, owner, runtime):
        # Seed minimal FL-1 geography so FK & ST_Intersects links are tested for real
        with owner.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO flood.flood_basin_registry (
                        basin_id, official_basin_code, basin_name_tr, basin_name_en,
                        authority_status, geometry_status, transboundary_status,
                        regulated_basin, source, source_version, provenance_id
                    ) VALUES (
                        'tr-basin-13', '13', 'Batı Karadeniz Havzası', 'Western Black Sea Basin',
                        'OFFICIAL_METADATA_ONLY', 'NOT_AVAILABLE', 'DOMESTIC',
                        FALSE, 'SYGM', '25-Basin', 'prov-test'
                    ) ON CONFLICT (basin_id) DO NOTHING
                    """
                )
            )
            conn.execute(
                text(
                    """
                    INSERT INTO flood.flood_provinces (
                        province_id, province_code, province_name_tr, province_name_en,
                        source, source_feature_id, source_version, authority_status,
                        geom, bbox_wgs84, area_km2_geodesic, area_km2_laea,
                        geometry_quality_status, name_verification_status,
                        license, checksum, provenance_id
                    ) VALUES (
                        'tr-prov-37', '37', 'Kastamonu', 'Kastamonu',
                        'geoBoundaries', 'TR-37', 'gbOpen', 'NON_AUTHORITATIVE_OPEN',
                        ST_Multi(ST_GeomFromText('POLYGON((33.5 41.2, 34.6 41.2, 34.6 42.1, 33.5 42.1, 33.5 41.2))', 4326)),
                        ARRAY[33.5, 41.2, 34.6, 42.1]::DOUBLE PRECISION[],
                        13064.0, 13064.0, 'VALID', 'VERIFIED_EXACT_MATCH',
                        'CC BY-SA 2.0', 'chk', 'prov-test'
                    ) ON CONFLICT (province_id) DO NOTHING
                    """
                )
            )
            conn.execute(
                text(
                    """
                    INSERT INTO flood.flood_basins (
                        hybas_id, pfaf_id, main_bas, next_down, basin_level,
                        official_basin_code, authority_status, sub_area_km2, up_area_km2,
                        geom, source, source_version, provenance_id,
                        coverage_scope, intersects_turkey, within_turkey, bbox_wgs84
                    ) VALUES (
                        2060099999, 211099, 2060099999, 0, 6, '13',
                        'ALTERNATIVE_GEOMETRY_AVAILABLE', 950.0, 950.0,
                        ST_Multi(ST_GeomFromText('POLYGON((33.8 41.6, 34.3 41.6, 34.3 42.05, 33.8 42.05, 33.8 41.6))', 4326)),
                        'HydroBASINS v1c', 'v1c', 'prov-test',
                        'WITHIN_TURKEY', TRUE, TRUE, ARRAY[33.8, 41.6, 34.3, 42.05]::DOUBLE PRECISION[]
                    ) ON CONFLICT (hybas_id) DO NOTHING
                    """
                )
            )
            conn.execute(
                text(
                    """
                    INSERT INTO flood.flood_river_reaches (
                        hyriv_id, next_down, main_riv, strahler_order, length_km, up_area_km2,
                        geom, source, source_version, provenance_id,
                        coverage_scope, intersects_turkey, within_turkey, bbox_wgs84
                    ) VALUES (
                        20099999, 0, 20099999, 4, 24.0, 320.0,
                        ST_Multi(ST_GeomFromText('LINESTRING(34.02 41.92, 34.08 41.98)', 4326)),
                        'HydroRIVERS v10', 'v10', 'prov-test',
                        'WITHIN_TURKEY', TRUE, TRUE, ARRAY[34.02, 41.92, 34.08, 41.98]::DOUBLE PRECISION[]
                    ) ON CONFLICT (hyriv_id) DO NOTHING
                    """
                )
            )

        svc = FloodEventIngestionService()
        fixture_records = [
            # Synthetic fixture (MUST NOT leak into production API responses!)
            RawHistoricalFloodRecord(
                source_id="cems_rapid_mapping",
                source_event_id="SYN-FIXTURE-01",
                event_name="Synthetic Test Fixture (Must Be Excluded)",
                event_type=FloodEventType.FLASH_FLOOD,
                start_time=datetime(2021, 8, 11, tzinfo=timezone.utc),
                time_precision=TimePrecision.DAY,
                spatial_precision=SpatialPrecision.EXACT_POLYGON,
                geometry_geojson={
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [34.0, 41.9],
                            [34.1, 41.9],
                            [34.1, 42.0],
                            [34.0, 42.0],
                            [34.0, 41.9],
                        ]
                    ],
                },
                official_basin_codes=["13"],
                is_synthetic=True,
                is_production=False,
            ),
            # Simulated production-mode record solely inside isolated test DB to exercise full API queries
            RawHistoricalFloodRecord(
                source_id="cems_rapid_mapping",
                source_event_id="TEST-PROD-01",
                event_name="Isolated DB Test Flood Footprint",
                event_type=FloodEventType.FLASH_FLOOD,
                start_time=datetime(2021, 8, 11, tzinfo=timezone.utc),
                end_time=datetime(2021, 8, 12, tzinfo=timezone.utc),
                time_precision=TimePrecision.DAY,
                spatial_precision=SpatialPrecision.EXACT_POLYGON,
                geometry_geojson={
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [34.0, 41.9],
                            [34.1, 41.9],
                            [34.1, 42.0],
                            [34.0, 42.0],
                            [34.0, 41.9],
                        ]
                    ],
                },
                official_basin_codes=["13"],
                impacts=[
                    RawEventImpact(
                        metric_type=ImpactMetricType.FATALITIES,
                        metric_value=None,  # unreported -> NULL
                        unit="persons",
                        source_id="cems_rapid_mapping",
                    ),
                    RawEventImpact(
                        metric_type=ImpactMetricType.AFFECTED_AREA_KM2,
                        metric_value=12.4,
                        unit="km2",
                        source_id="cems_rapid_mapping",
                    ),
                ],
                evidence_items=[
                    {
                        "source_id": "cems_rapid_mapping",
                        "evidence_type": "SATELLITE_DELINEATION",
                        "evidence_ref": "EMSR-TEST-01-DEL-v1",
                        "summary": "Public CEMS delineation product metadata",
                        "confidence": "HIGH",
                    }
                ],
                is_synthetic=False,
                is_production=False,
            ),
        ]

        # Dry-run writes 0 rows
        dr = svc.ingest_records(
            owner, fixture_records, allow_production_ingest=True, commit=False
        )
        assert dr.mode == "DRY_RUN" and dr.events_upserted == 0

        # Idempotent double commit -> 0 duplicate events and 0 duplicate evidence rows
        r1 = svc.ingest_records(
            owner, fixture_records, allow_production_ingest=True, commit=True
        )
        r2 = svc.ingest_records(
            owner, fixture_records, allow_production_ingest=True, commit=True
        )
        assert r1.mode == "COMMITTED"
        assert r1.sources_seeded >= 11
        assert r1.events_upserted == 2 and r2.events_upserted == 2
        assert r1.evidence_upserted == 1 and r2.evidence_upserted == 0
        assert r1.records_rejected == 0

        # Least-privilege check: afet360_app can SELECT, cannot DELETE
        with pytest.raises(DBAPIError), runtime.begin() as rconn:
            rconn.execute(text("DELETE FROM flood.flood_historical_events"))

        runtime_url = runtime.url.render_as_string(hide_password=False)

        async def _verify_api() -> None:
            app = create_app(Settings(database_url=runtime_url))  # type: ignore[call-arg,arg-type]
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport, base_url="http://localhost"
                ) as client:
                    # 1. Sources endpoint returns all seeded candidate sources
                    r_src = await client.get("/api/v1/flood/sources")
                    assert r_src.status_code == 200
                    assert r_src.json()["data"]["total"] >= 10

                    # 2. Events list strictly excludes synthetic fixture (only 1 production record!)
                    r_list = await client.get(
                        "/api/v1/flood/events?province_id=37&event_type=FLASH_FLOOD"
                    )
                    assert r_list.status_code == 200
                    assert r_list.json()["data"]["total"] == 1
                    ev = r_list.json()["data"]["items"][0]
                    assert ev["is_synthetic"] is False
                    assert ev["time_precision"] == "DAY"
                    assert ev["spatial_precision"] == "EXACT_POLYGON"
                    assert "activation_time" in ev
                    assert "geometry_role" in ev
                    assert "trigger_cause_raw" in ev
                    assert "classification_basis" in ev
                    ev_uid = ev["event_uid"]

                    # 3. Statistics reports synthetic_records_excluded == 1 and strict canonical accounting
                    r_stats = await client.get("/api/v1/flood/events/statistics")
                    assert r_stats.status_code == 200
                    sdata = r_stats.json()["data"]
                    assert sdata["assessment_scope"] == "LIVE_POSTGIS_PRODUCTION_SCOPE"
                    assert sdata["persisted_historical_event_rows"] == 1
                    assert sdata["persisted_production_source_records"] == 1
                    assert sdata["total_real_events"] == 1
                    assert sdata["source_record_count"] == 1
                    # Zero unresolved duplicate links does NOT prove canonical independence!
                    assert sdata["confirmed_independent_physical_event_count"] is None
                    assert (
                        sdata["canonical_assessment_status"]
                        == "UNVERIFIED_CANONICAL_INDEPENDENCE"
                    )
                    assert "by_geometry_role" in sdata
                    assert sdata["synthetic_records_excluded"] == 1

                    # 4. Event detail includes PostGIS spatial province, HydroBASINS, official basin, and river links
                    r_det = await client.get(f"/api/v1/flood/events/{ev_uid}")
                    assert r_det.status_code == 200
                    det = r_det.json()["data"]
                    assert len(det["provinces"]) == 1
                    assert (
                        det["provinces"][0]["relation_method"]
                        == "POSTGIS_ST_INTERSECTS"
                    )
                    assert (
                        len(det["basins"]) == 2
                    )  # 1 official metadata + 1 HydroBASINS L6
                    assert len(det["rivers"]) == 1

                    # 5. Event sources & impacts (preserving NULL fatalities!)
                    r_esrc = await client.get(f"/api/v1/flood/events/{ev_uid}/sources")
                    assert r_esrc.status_code == 200
                    assert len(r_esrc.json()["data"]["sources"]) == 1

                    r_imp = await client.get(f"/api/v1/flood/events/{ev_uid}/impacts")
                    assert r_imp.status_code == 200
                    imp_map = {
                        i["metric_type"]: i["metric_value"]
                        for i in r_imp.json()["data"]["impacts"]
                    }
                    assert imp_map["FATALITIES"] is None
                    assert imp_map["AFFECTED_AREA_KM2"] == pytest.approx(12.4)

                    # 6. Event GeoJSON & collection GeoJSON
                    r_g = await client.get(f"/api/v1/flood/events/{ev_uid}/geometry")
                    assert r_g.status_code == 200
                    assert r_g.headers["content-type"].startswith(
                        "application/geo+json"
                    )
                    assert r_g.json()["geometry"]["type"] == "Polygon"
                    assert r_g.json()["properties"]["srid"] == 4326

                    r_fc = await client.get(
                        "/api/v1/flood/events/geojson?bbox=33.5,41.2,34.6,42.1"
                    )
                    assert r_fc.status_code == 200
                    assert len(r_fc.json()["features"]) == 1

                    # 7. Data quality endpoint
                    r_qa = await client.get("/api/v1/flood/data-quality")
                    assert r_qa.status_code == 200
                    assert len(r_qa.json()["data"]["quality_rules"]) == 10

                    # 8. Invalid date range returns 422
                    assert (
                        await client.get(
                            "/api/v1/flood/events?start_date=2022-05-10T00:00:00Z&end_date=2022-05-01T00:00:00Z"
                        )
                    ).status_code == 422

        asyncio.run(_verify_api())
