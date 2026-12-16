"""LS-2 / LS-2R Historical Landslide Inventory unit, API, archive-safety, SoilGrids, and isolated PostGIS tests."""

from __future__ import annotations

import asyncio
import math
import os
import stat
import uuid
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import httpx
import numpy as np
import pytest
import rasterio  # type: ignore[import-untyped]
from fastapi.testclient import TestClient
from pydantic import SecretStr
from rasterio.transform import from_bounds  # type: ignore[import-untyped]
from shapely.geometry import (  # type: ignore[import-untyped]
    GeometryCollection,
    LineString,
    MultiLineString,
    Point,
    Polygon,
)
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import create_async_engine

from afet360_api.config import Settings
from afet360_api.landslide.contracts import DatePrecision, GeometryPrecision
from afet360_api.landslide.inventory_normalization import (
    AcquisitionParseAccounting,
    CanonicalAccountingSummary,
    CanonicalAssessmentAccounting,
    DataQualityCheckResult,
    DataQualityStatus,
    DuplicateDecisionStatus,
    GeometryQualityAccounting,
    GeometryRole,
    IngestionEligibilityAccounting,
    PersistedDbAccounting,
    evaluate_duplicate_candidate,
    ingest_ls2_inventory_bundle,
    normalize_inventory_geometry,
    validate_zip_archive_safety,
    verify_file_checksums,
)
from afet360_api.landslide.soilgrids_validation import (
    SOILGRIDS_DEPTHS,
    SOILGRIDS_PROPERTIES,
    SOILGRIDS_STATS,
    validate_soilgrids_pilot_directory,
)
from afet360_api.main import create_app
from scripts.operations_test_db import isolated_database

REPO_ROOT = Path(__file__).resolve().parents[2]
_QUARANTINE_CANDIDATES = (
    REPO_ROOT / ".local" / "landslide" / "quarantine",
    REPO_ROOT.parent / "AFET360" / ".local" / "landslide" / "quarantine",
)
LOCAL_QUARANTINE = next(
    (p for p in _QUARANTINE_CANDIDATES if p.exists()),
    _QUARANTINE_CANDIDATES[0],
)
ZENODO_15017591_ZIP = (
    LOCAL_QUARANTINE / "zenodo_15017591" / "Turkiye_Eastern_Black_Sea_LSE_Database.zip"
)
SOILGRIDS_DIR = LOCAL_QUARANTINE / "soilgrids_2_0_ebs_pilot"
SOILGRIDS_REPORT = SOILGRIDS_DIR / "soilgrids_quality_report.json"


def _make_client_no_db() -> TestClient:
    app = create_app(
        Settings(
            env="test",
            database_url=SecretStr(
                "postgresql+psycopg://testuser:testpass@127.0.0.1:5432/afet360_test"
            ),
        )
    )
    app.state.engine = None
    return TestClient(app, base_url="http://localhost")


# ---------------------------------------------------------------------------
# 1. Archive safety (early abort, bounded decompression, edge cases) & checksum
# ---------------------------------------------------------------------------


def test_archive_safety_rejects_path_traversal_and_aborts_early(tmp_path: Path) -> None:
    bad_zip = tmp_path / "traversal.zip"
    with zipfile.ZipFile(bad_zip, "w") as zf:
        zf.writestr("../escape.txt", "blocked")
    report = validate_zip_archive_safety(bad_zip)
    assert not report.is_safe
    assert report.early_aborted is True
    assert report.decompression_checked is False
    assert report.actual_decompressed_bytes == 0
    assert any(v.startswith("path_traversal:") for v in report.violations)


def test_archive_safety_rejects_symlink_and_aborts_early(tmp_path: Path) -> None:
    sym_zip = tmp_path / "symlink.zip"
    with zipfile.ZipFile(sym_zip, "w") as zf:
        info = zipfile.ZipInfo("link.txt")
        info.create_system = 3  # Unix
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        zf.writestr(info, "/etc/passwd")
    report = validate_zip_archive_safety(sym_zip)
    assert not report.is_safe
    assert report.early_aborted is True
    assert report.decompression_checked is False
    assert any(v.startswith("symlink_member:") for v in report.violations)


def test_archive_safety_rejects_oversized_uncompressed_before_decompression(
    tmp_path: Path,
) -> None:
    big_zip = tmp_path / "oversized.zip"
    with zipfile.ZipFile(big_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("zeros.bin", b"\x00" * 50_000)
    report = validate_zip_archive_safety(big_zip, max_uncompressed_bytes=10_000)
    assert not report.is_safe
    assert report.early_aborted is True
    assert report.decompression_checked is False
    assert any(v.startswith("uncompressed_size_exceeded:") for v in report.violations)


def test_archive_safety_rejects_duplicates_windows_names_and_suspicious_types(
    tmp_path: Path,
) -> None:
    edge_zip = tmp_path / "edge.zip"
    with zipfile.ZipFile(edge_zip, "w") as zf:
        zf.writestr("data/a.txt", "first")
        zf.writestr("data/A.txt", "duplicate-case")
        zf.writestr("folder/CON.txt", "reserved")
        zf.writestr("payload.ps1", "Write-Host 'nope'")
    report = validate_zip_archive_safety(edge_zip)
    assert not report.is_safe
    assert report.early_aborted is True
    assert any(v.startswith("duplicate_member:") for v in report.violations)
    assert any(v.startswith("windows_reserved_name:") for v in report.violations)
    assert any(v.startswith("suspicious_file_type:") for v in report.violations)


def test_archive_safety_accepts_clean_zip_with_bounded_stream_check(
    tmp_path: Path,
) -> None:
    clean_zip = tmp_path / "clean.zip"
    payload = '{"type":"FeatureCollection","features":[]}'
    with zipfile.ZipFile(clean_zip, "w") as zf:
        zf.writestr("data/inventory.geojson", payload)
    report = validate_zip_archive_safety(clean_zip)
    assert report.is_safe
    assert report.early_aborted is False
    assert report.decompression_checked is True
    assert report.actual_decompressed_bytes == len(payload.encode("utf-8"))
    assert report.member_count == 1
    assert report.violations == ()


def test_checksum_missing_expected_is_never_upstream_parity_pass(
    tmp_path: Path,
) -> None:
    sample = tmp_path / "sample.bin"
    sample.write_bytes(b"afet360-landslide-ls2r")

    no_expected = verify_file_checksums(sample)
    assert no_expected.expected_checksum_provided is False
    assert no_expected.local_integrity_digest_recorded is True
    assert no_expected.upstream_parity_status == "NOT_PROVIDED"
    assert no_expected.upstream_parity_verified is False
    assert no_expected.passed is False
    assert len(no_expected.md5) == 32
    assert len(no_expected.sha256) == 64

    verified = verify_file_checksums(
        sample, expected_md5=no_expected.md5, expected_sha256=no_expected.sha256
    )
    assert verified.expected_checksum_provided is True
    assert verified.upstream_parity_status == "VERIFIED"
    assert verified.upstream_parity_verified is True
    assert verified.passed is True

    bad_md5 = verify_file_checksums(sample, expected_md5="0" * 32)
    assert bad_md5.upstream_parity_status == "MISMATCH"
    assert bad_md5.upstream_parity_verified is False
    assert bad_md5.passed is False

    bad_sha = verify_file_checksums(sample, expected_sha256="f" * 64)
    assert bad_sha.upstream_parity_status == "MISMATCH"
    assert bad_sha.passed is False


# ---------------------------------------------------------------------------
# 2. Geometry normalization, role/type enforcement, repair policy & bounds
# ---------------------------------------------------------------------------


def test_geometry_normalization_repairs_self_intersection_and_reprojects() -> None:
    # Polygon in UTM Zone 37N (Rize area) with a small corner self-intersection (area diff < 1%)
    pinched_utm = Polygon(
        [
            (630000, 4540000),
            (630500, 4540000),
            (630500, 4540500),
            (630000, 4540500),
            (630010, 4540510),
            (629990, 4540510),
            (630000, 4540500),
            (630000, 4540000),
        ]
    )
    norm = normalize_inventory_geometry(
        geometry_id="geom-pinched-1",
        geom_input=pinched_utm,
        source_crs="EPSG:32637",
        geometry_role=GeometryRole.LANDSLIDE_FOOTPRINT,
        geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
    )
    assert not norm.quarantined
    assert norm.was_repaired
    assert norm.geometry_type_after in {"Polygon", "MultiPolygon"}
    assert norm.repair_method == "shapely.validation.make_valid"
    assert norm.before_repair_sha256 != norm.after_repair_sha256
    assert norm.area_km2_geodesic is not None and norm.area_km2_geodesic > 0.0
    assert norm.relative_area_diff <= 0.05

    # Symmetric bow-tie where signed area cancels before repair -> quarantined by area policy
    bowtie_utm = Polygon(
        [
            (630000, 4540000),
            (630500, 4540500),
            (630500, 4540000),
            (630000, 4540500),
            (630000, 4540000),
        ]
    )
    norm_bowtie = normalize_inventory_geometry(
        geometry_id="geom-bowtie-policy",
        geom_input=bowtie_utm,
        source_crs="EPSG:32637",
        geometry_role=GeometryRole.LANDSLIDE_FOOTPRINT,
        geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
    )
    assert norm_bowtie.quarantined
    assert norm_bowtie.quarantine_reason is not None
    assert norm_bowtie.quarantine_reason.startswith("REPAIR_AREA_POLICY_EXCEEDED:")


def test_geometry_rejects_linestring_multilinestring_and_collection_for_footprint() -> (
    None
):
    line = LineString([(40.5, 41.0), (40.6, 41.1)])
    norm_line = normalize_inventory_geometry(
        geometry_id="geom-line-1",
        geom_input=line,
        source_crs="EPSG:4326",
        geometry_role=GeometryRole.LANDSLIDE_FOOTPRINT,
        geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
    )
    assert norm_line.quarantined
    assert norm_line.quarantine_reason == "INVALID_GEOMETRY_TYPE_FOR_ROLE:LineString"

    mline = MultiLineString([[(40.5, 41.0), (40.6, 41.1)]])
    norm_mline = normalize_inventory_geometry(
        geometry_id="geom-mline-1",
        geom_input=mline,
        source_crs="EPSG:4326",
        geometry_role=GeometryRole.LANDSLIDE_FOOTPRINT,
        geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
    )
    assert norm_mline.quarantined
    assert (
        norm_mline.quarantine_reason == "INVALID_GEOMETRY_TYPE_FOR_ROLE:MultiLineString"
    )

    gc = GeometryCollection(
        [
            Polygon([(40.5, 41.0), (40.51, 41.0), (40.51, 41.01), (40.5, 41.01)]),
            Point(40.55, 41.05),
        ]
    )
    norm_gc = normalize_inventory_geometry(
        geometry_id="geom-gc-1",
        geom_input=gc,
        source_crs="EPSG:4326",
        geometry_role=GeometryRole.LANDSLIDE_FOOTPRINT,
        geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
    )
    assert norm_gc.quarantined
    assert (
        norm_gc.quarantine_reason == "INVALID_GEOMETRY_TYPE_FOR_ROLE:GeometryCollection"
    )


def test_geometry_repair_handles_degenerate_polygon_and_collection_policy() -> None:
    # Polygon with a dangling spike that make_valid turns into GeometryCollection(Polygon, LineString)
    spiked = Polygon(
        [
            (40.50, 41.00),
            (40.52, 41.00),
            (40.52, 41.02),
            (40.50, 41.02),
            (40.50, 41.00),
            (40.49, 40.99),
            (40.50, 41.00),
        ]
    )
    strict_reject = normalize_inventory_geometry(
        geometry_id="geom-spike-strict",
        geom_input=spiked,
        source_crs="EPSG:4326",
        geometry_role=GeometryRole.LANDSLIDE_FOOTPRINT,
        geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
        allow_polygonal_extraction=False,
    )
    assert strict_reject.quarantined
    assert strict_reject.quarantine_reason == "REPAIR_PRODUCED_GEOMETRY_COLLECTION"

    extracted = normalize_inventory_geometry(
        geometry_id="geom-spike-extract",
        geom_input=spiked,
        source_crs="EPSG:4326",
        geometry_role=GeometryRole.LANDSLIDE_FOOTPRINT,
        geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
        allow_polygonal_extraction=True,
    )
    assert not extracted.quarantined
    assert extracted.geometry_type_after == "Polygon"
    assert extracted.dropped_component_count >= 1
    assert "LineString" in extracted.dropped_component_types
    assert (
        extracted.repair_method
        == "shapely.validation.make_valid+extract_polygonal_components"
    )

    # Collapsed zero-area polygon -> make_valid produces LineString -> quarantined
    collapsed = Polygon([(40.5, 41.0), (40.6, 41.0), (40.55, 41.0), (40.5, 41.0)])
    norm_collapsed = normalize_inventory_geometry(
        geometry_id="geom-collapsed",
        geom_input=collapsed,
        source_crs="EPSG:4326",
        geometry_role=GeometryRole.LANDSLIDE_FOOTPRINT,
        geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
    )
    assert norm_collapsed.quarantined
    assert norm_collapsed.quarantine_reason is not None
    assert "REPAIR_COLLAPSED_TO_NON_POLYGONAL" in norm_collapsed.quarantine_reason


def test_geometry_quarantines_non_finite_and_out_of_bounds_coords() -> None:
    nan_poly = Polygon([(40.50, 41.0), (math.nan, 41.0), (40.51, 41.01), (40.50, 41.0)])
    norm_nan = normalize_inventory_geometry(
        geometry_id="geom-nan",
        geom_input=nan_poly,
        source_crs="EPSG:4326",
        geometry_role=GeometryRole.LANDSLIDE_FOOTPRINT,
        geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
    )
    assert norm_nan.quarantined
    assert norm_nan.quarantine_reason == "NON_FINITE_COORDINATES"

    oob_poly = Polygon([(210.0, 41.0), (210.1, 41.0), (210.1, 41.1), (210.0, 41.1)])
    norm_oob = normalize_inventory_geometry(
        geometry_id="geom-oob",
        geom_input=oob_poly,
        source_crs="EPSG:4326",
        geometry_role=GeometryRole.LANDSLIDE_FOOTPRINT,
        geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
    )
    assert norm_oob.quarantined
    assert norm_oob.quarantine_reason == "OUT_OF_WGS84_BOUNDS"


def test_geometry_quarantines_empty_geometry() -> None:
    norm = normalize_inventory_geometry(
        geometry_id="geom-empty-1",
        geom_input=Polygon(),
        source_crs="EPSG:4326",
        geometry_role=GeometryRole.LANDSLIDE_FOOTPRINT,
        geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
    )
    assert norm.quarantined
    assert norm.quarantine_reason == "EMPTY_GEOMETRY"


def test_coverage_polygon_rejected_as_exact_footprint() -> None:
    poly = Polygon([(40.5, 41.0), (40.6, 41.0), (40.6, 41.1), (40.5, 41.1)])
    with pytest.raises(ValueError, match="EXACT_FOOTPRINT"):
        normalize_inventory_geometry(
            geometry_id="cov-1",
            geom_input=poly,
            source_crs="EPSG:4326",
            geometry_role=GeometryRole.MAPPING_COVERAGE,
            geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
        )


def test_point_cannot_be_buffered_or_marked_exact_footprint() -> None:
    poly = Polygon([(40.5, 41.0), (40.6, 41.0), (40.6, 41.1), (40.5, 41.1)])
    with pytest.raises(ValueError, match="APPROXIMATE_POINT"):
        normalize_inventory_geometry(
            geometry_id="pt-poly-1",
            geom_input=poly,
            source_crs="EPSG:4326",
            geometry_role=GeometryRole.APPROXIMATE_POINT,
            geometry_precision=GeometryPrecision.APPROXIMATE_POINT,
        )
    with pytest.raises(ValueError, match="Point geometries"):
        normalize_inventory_geometry(
            geometry_id="pt-fp-1",
            geom_input=Point(40.55, 41.05),
            source_crs="EPSG:4326",
            geometry_role=GeometryRole.LANDSLIDE_FOOTPRINT,
            geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
        )


# ---------------------------------------------------------------------------
# 3. Duplicate ambiguity & LS-2R 5-dimension independent canonical accounting
# ---------------------------------------------------------------------------


def test_duplicate_candidate_never_auto_merges() -> None:
    p1 = Polygon([(40.50, 41.00), (40.52, 41.00), (40.52, 41.02), (40.50, 41.02)])
    p2 = Polygon(
        [(40.505, 41.005), (40.525, 41.005), (40.525, 41.025), (40.505, 41.025)]
    )
    p3 = Polygon([(41.00, 41.00), (41.02, 41.00), (41.02, 41.02), (41.00, 41.02)])

    dup = evaluate_duplicate_candidate(
        relation_id="dup-1",
        record_id_a="rec-a",
        record_id_b="rec-b",
        geom_a=p1,
        geom_b=p2,
        window_a=(datetime(2021, 7, 14, tzinfo=UTC), datetime(2021, 7, 15, tzinfo=UTC)),
        window_b=(datetime(2021, 7, 14, tzinfo=UTC), datetime(2021, 7, 16, tzinfo=UTC)),
    )
    assert dup.decision_status == DuplicateDecisionStatus.POSSIBLE_DUPLICATE
    assert dup.auto_merged is False
    assert dup.temporal_overlap is True

    distinct = evaluate_duplicate_candidate(
        relation_id="dup-2",
        record_id_a="rec-a",
        record_id_b="rec-c",
        geom_a=p1,
        geom_b=p3,
    )
    assert distinct.decision_status == DuplicateDecisionStatus.DISTINCT
    assert distinct.auto_merged is False


def test_real_zenodo_10206_10194_12_independent_accounting_dimensions() -> None:
    """Real offline Zenodo 15017591 counts must be valid without cross-dimension double counting."""
    summary = CanonicalAccountingSummary(
        source_dataset_id="zenodo_15017591",
        acquisition_parse=AcquisitionParseAccounting(
            acquired_record_count=10206,
            parsed_record_count=10206,
            parse_failed_record_count=0,
        ),
        geometry_quality=GeometryQualityAccounting(
            directly_valid_count=10194,
            repair_completed_count=0,
            repair_pending_count=12,
            geometry_rejected_count=0,
        ),
        ingestion_eligibility=IngestionEligibilityAccounting(
            eligible_accepted_count=10194,
            pending_repair_hold_count=12,
            rejected_record_count=0,
            excluded_record_count=0,
        ),
        canonical_assessment=CanonicalAssessmentAccounting(
            canonical_resolved_count=0,
            canonical_unresolved_count=10206,
            candidate_event_count=10206,
            deduplication_verified=False,
            confirmed_independent_event_count=None,
        ),
        persisted_db=PersistedDbAccounting(
            persisted_inventory_record_count=0,
            persisted_event_count=0,
            persisted_geometry_count=0,
            live_db_synced=False,
        ),
        footprint_feature_count=10206,
        matched_point_feature_count=10206,
        rainfall_episode_count=8,
    )
    assert summary.canonical_assessment.confirmed_independent_event_count is None
    assert summary.canonical_assessment.negative_label_count == 0
    assert summary.geometry_quality.repair_pending_count == 12
    assert summary.ingestion_eligibility.eligible_accepted_count == 10194

    # Must reject pre-counting repair_pending (12) as eligible_accepted (10206)
    with pytest.raises(ValueError, match="repair_pending"):
        CanonicalAccountingSummary(
            source_dataset_id="zenodo_15017591",
            acquisition_parse=AcquisitionParseAccounting(
                acquired_record_count=10206,
                parsed_record_count=10206,
                parse_failed_record_count=0,
            ),
            geometry_quality=GeometryQualityAccounting(
                directly_valid_count=10194,
                repair_completed_count=0,
                repair_pending_count=12,
                geometry_rejected_count=0,
            ),
            ingestion_eligibility=IngestionEligibilityAccounting(
                eligible_accepted_count=10206,
                pending_repair_hold_count=0,
                rejected_record_count=0,
                excluded_record_count=0,
            ),
            canonical_assessment=CanonicalAssessmentAccounting(
                canonical_resolved_count=0,
                canonical_unresolved_count=10206,
                candidate_event_count=10206,
                deduplication_verified=False,
                confirmed_independent_event_count=None,
            ),
            footprint_feature_count=10206,
            rainfall_episode_count=8,
        )

    # Must reject confirmed_independent_event_count when deduplication_verified is False
    with pytest.raises(ValueError, match="confirmed_independent_event_count"):
        CanonicalAssessmentAccounting(
            canonical_resolved_count=0,
            canonical_unresolved_count=100,
            candidate_event_count=100,
            deduplication_verified=False,
            confirmed_independent_event_count=95,
        )


# ---------------------------------------------------------------------------
# 4. SoilGrids synthetic unit test (nodata=None zero-coded semantics)
# ---------------------------------------------------------------------------


def test_soilgrids_validation_separates_unresolved_zero_coded_from_water(
    tmp_path: Path,
) -> None:
    tf = from_bounds(40.4, 40.8, 41.0, 41.2, 4, 4)
    for prop in SOILGRIDS_PROPERTIES:
        for depth in SOILGRIDS_DEPTHS:
            for stat_name in SOILGRIDS_STATS:
                arr = np.zeros((4, 4), dtype=np.int16)
                # Top 2 rows zero-coded (unverified), bottom 2 rows valid soil
                if prop == "clay":
                    val = (
                        200
                        if stat_name == "mean"
                        else (100 if stat_name == "Q0.05" else 350)
                    )
                elif prop == "sand":
                    val = (
                        400
                        if stat_name == "mean"
                        else (250 if stat_name == "Q0.05" else 550)
                    )
                elif prop == "silt":
                    val = (
                        400
                        if stat_name == "mean"
                        else (250 if stat_name == "Q0.05" else 550)
                    )
                else:  # bdod cg/cm3
                    val = (
                        120
                        if stat_name == "mean"
                        else (90 if stat_name == "Q0.05" else 150)
                    )
                arr[2:, :] = val
                with rasterio.open(
                    tmp_path / f"{prop}_{depth}_{stat_name}.tif",
                    "w",
                    driver="GTiff",
                    height=4,
                    width=4,
                    count=1,
                    dtype="int16",
                    crs="EPSG:4326",
                    transform=tf,
                    nodata=None,
                ) as dst:
                    dst.write(arr, 1)

    report_no_mask = validate_soilgrids_pilot_directory(tmp_path)
    assert report_no_mask.raster_count == 24
    assert report_no_mask.grid_aligned is True
    assert report_no_mask.independent_land_water_mask_used is False
    assert report_no_mask.geotechnical_conversion_prohibited is True
    assert all(r.valid_soil_pixel_count == 8 for r in report_no_mask.rasters)
    assert all(r.unresolved_zero_coded_pixel_count == 8 for r in report_no_mask.rasters)
    assert all(r.water_pixel_count == 0 for r in report_no_mask.rasters)
    assert all(q.quantile_order_valid for q in report_no_mask.quantile_checks)
    assert all(
        t.closure_within_tolerance for t in report_no_mask.texture_closure_checks
    )

    # With independent water mask covering row 0 (4 pixels) only:
    water_mask = np.zeros((4, 4), dtype=bool)
    water_mask[0, :] = True
    report_with_mask = validate_soilgrids_pilot_directory(
        tmp_path, independent_water_mask=water_mask, mask_source="test_dem_sea_mask"
    )
    assert report_with_mask.independent_land_water_mask_used is True
    assert all(r.water_pixel_count == 4 for r in report_with_mask.rasters)
    assert all(
        r.unresolved_zero_coded_pixel_count == 4 for r in report_with_mask.rasters
    )


# ---------------------------------------------------------------------------
# 5. API unavailable (503) & query validation across all 11 LS-2 endpoints
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/landslide/events",
        "/api/v1/landslide/events/statistics",
        "/api/v1/landslide/events/geojson",
        "/api/v1/landslide/events/evt-1",
        "/api/v1/landslide/events/evt-1/sources",
        "/api/v1/landslide/events/evt-1/geometry",
        "/api/v1/landslide/inventory",
        "/api/v1/landslide/inventory/statistics",
        "/api/v1/landslide/inventory/rec-1",
        "/api/v1/landslide/coverage",
        "/api/v1/landslide/data-quality",
    ],
)
def test_ls2_endpoints_return_503_when_db_unavailable(path: str) -> None:
    client = _make_client_no_db()
    resp = client.get(path)
    assert resp.status_code == 503


def test_ls2_endpoints_enforce_bbox_and_pagination_limits() -> None:
    from afet360_api.landslide.geography_routes import landslide_connection

    app = create_app(
        Settings(
            env="test",
            database_url=SecretStr(
                "postgresql+psycopg://testuser:testpass@127.0.0.1:5432/afet360_test"
            ),
        )
    )

    async def _dummy_conn() -> object:
        yield object()

    app.dependency_overrides[landslide_connection] = _dummy_conn
    client = TestClient(app, base_url="http://localhost")
    assert client.get("/api/v1/landslide/events?limit=500").status_code == 422
    assert client.get("/api/v1/landslide/events?sort_by=DROP_TABLE").status_code == 422
    assert client.get("/api/v1/landslide/events/geojson?limit=999").status_code == 422
    assert client.get("/api/v1/landslide/inventory?limit=500").status_code == 422


# ---------------------------------------------------------------------------
# 6. Real local artifact verification (skipped cleanly in CI when local cache absent)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not ZENODO_15017591_ZIP.exists(),
    reason="Local quarantined Zenodo 15017591 ZIP is excluded from Git/CI",
)
def test_real_zenodo_15017591_checksum_and_archive_safety() -> None:
    chk = verify_file_checksums(
        ZENODO_15017591_ZIP,
        expected_md5="7f3f6f0b1aea228962df140f50408a97",
        expected_sha256="bfb098e9b6b5059320ae76c45bbf198132d8cbfe5c8a1b6b643ff2254d39239c",
    )
    assert chk.passed
    assert chk.upstream_parity_verified is True
    assert chk.size_bytes == 5_677_777
    safety = validate_zip_archive_safety(ZENODO_15017591_ZIP)
    assert safety.is_safe
    assert safety.decompression_checked is True
    assert safety.member_count > 0


@pytest.mark.skipif(
    not SOILGRIDS_DIR.exists(),
    reason="Local quarantined SoilGrids 2.0 pilot rasters are excluded from Git/CI",
)
def test_real_soilgrids_pilot_mask_unit_and_quantile_validation() -> None:
    report = validate_soilgrids_pilot_directory(SOILGRIDS_DIR)
    assert report.raster_count == 24
    assert report.grid_aligned is True
    assert report.independent_land_water_mask_used is False
    assert report.geotechnical_conversion_prohibited is True
    for r in report.rasters:
        assert r.total_pixels == 44255
        assert r.valid_soil_pixel_count == 27110
        assert r.unresolved_zero_coded_pixel_count == 17145
        assert r.water_pixel_count == 0
        assert r.range_valid is True
    for q in report.quantile_checks:
        assert q.quantile_order_valid is True
        assert q.q05_le_q95_count == 27110
    for t in report.texture_closure_checks:
        assert t.valid_soil_pixel_count == 27110
        assert t.closure_within_tolerance is True


# ---------------------------------------------------------------------------
# 7. Isolated PostGIS integration test (runs in CI when AFET360_RUN_OPERATIONS_DB_TESTS=1)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_OPERATIONS_DB_TESTS") != "1",
    reason="Requires isolated PostGIS database with ls_0004_inventory_integrity_hardening applied",
)
def test_ls2_isolated_postgis_ingestion_and_api() -> None:
    async def _run(owner_url: str, runtime_url: str) -> None:
        engine = create_async_engine(owner_url)
        rev_open_id = str(uuid.uuid4())
        rev_restricted_id = str(uuid.uuid4())

        try:
            async with engine.begin() as conn:
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_source_registry (
                            dataset_id, provider, dataset_title, scope, turkey_coverage,
                            license_status, acquisition_status, production_ingestion_eligible,
                            redistribution_eligible, official_url, license_text, attribution
                        ) VALUES
                        ('ls2_test_open_ccby4', 'Zenodo Test', 'Open CC BY 4.0 Inventory', 'TURKEY_REGIONAL', 'REGIONAL_ONLY',
                         'OPEN_VERIFIED', 'METADATA_PROBED_ONLY', TRUE, TRUE,
                         'https://zenodo.org/records/15017591', 'CC BY 4.0', 'Test'),
                        ('ls2_test_restricted', 'Restricted Test', 'Restricted Source', 'TURKEY_NATIONAL', 'NATIONAL',
                         'RESTRICTED_INSTITUTIONAL', 'LICENSE_REVIEW_REQUIRED', FALSE, FALSE,
                         'https://example.org/restricted', 'No Redistribution', 'Test')
                        ON CONFLICT (dataset_id) DO NOTHING
                        """
                    )
                )
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_source_revisions (
                            revision_id, dataset_id, version_label, content_sha256, retrieved_at,
                            byte_size, manifest_json
                        ) VALUES
                        (CAST(:r1 AS uuid), 'ls2_test_open_ccby4', 'v1-test', :h1, now(), 1024, '{}'::jsonb),
                        (CAST(:r2 AS uuid), 'ls2_test_restricted', 'v1-rest', :h2, now(), 1024, '{}'::jsonb)
                        ON CONFLICT (revision_id) DO NOTHING
                        """
                    ),
                    {
                        "r1": rev_open_id,
                        "r2": rev_restricted_id,
                        "h1": "a" * 64,
                        "h2": "b" * 64,
                    },
                )

                # 7a. Cross-dataset revision mismatch MUST fail-closed in ingestion helper
                with pytest.raises(ValueError, match="belongs to dataset"):
                    await ingest_ls2_inventory_bundle(
                        conn,
                        source_dataset_id="ls2_test_open_ccby4",
                        source_revision_id=rev_restricted_id,
                        inventory_records=[],
                        events=[],
                        event_source_links=[],
                        geometries=[],
                        geometry_links={},
                        duplicate_relations=[],
                        trigger_evidences=[],
                        mapping_coverages=[],
                        quality_checks=[],
                    )

                # 7b. Cross-dataset revision mismatch MUST ALSO fail at PostgreSQL FK level
                with pytest.raises(IntegrityError):
                    async with conn.begin_nested():
                        await conn.execute(
                            text(
                                """
                                INSERT INTO landslide.landslide_inventory_records (
                                    record_id, source_dataset_id, source_revision_id,
                                    data_origin, license_status, occurrence_date_precision, geometry_precision
                                ) VALUES (
                                    'ls2-rec-mismatch', 'ls2_test_open_ccby4', CAST(:r2 AS uuid),
                                    'OBSERVED', 'OPEN_VERIFIED', 'UNKNOWN', 'UNKNOWN'
                                )
                                """
                            ),
                            {"r2": rev_restricted_id},
                        )

                # 7c. Empty geometry MUST be rejected at PostgreSQL level (even though ST_IsValid=TRUE)
                with pytest.raises(IntegrityError):
                    async with conn.begin_nested():
                        await conn.execute(
                            text(
                                """
                                INSERT INTO landslide.landslide_geometries (
                                    geometry_id, geometry_role, geometry_precision, source_crs,
                                    before_repair_sha256, after_repair_sha256, geom
                                ) VALUES (
                                    'ls2-geom-empty-sql', 'LANDSLIDE_FOOTPRINT', 'EXACT_FOOTPRINT', 'EPSG:4326',
                                    :h1, :h1, ST_GeomFromText('POLYGON EMPTY', 4326)
                                )
                                """
                            ),
                            {"h1": "c" * 64},
                        )

                fp_geom = normalize_inventory_geometry(
                    geometry_id="ls2-test-geom-fp",
                    geom_input=Polygon(
                        [(40.50, 41.00), (40.51, 41.00), (40.51, 41.01), (40.50, 41.01)]
                    ),
                    source_crs="EPSG:4326",
                    geometry_role=GeometryRole.LANDSLIDE_FOOTPRINT,
                    geometry_precision=GeometryPrecision.EXACT_FOOTPRINT,
                )
                cov_geom = normalize_inventory_geometry(
                    geometry_id="ls2-test-geom-cov",
                    geom_input=Polygon(
                        [(40.40, 40.90), (40.70, 40.90), (40.70, 41.15), (40.40, 41.15)]
                    ),
                    source_crs="EPSG:4326",
                    geometry_role=GeometryRole.MAPPING_COVERAGE,
                    geometry_precision=GeometryPrecision.COARSE_REGION,
                )

                inv_records = [
                    {
                        "record_id": "ls2-rec-dated-1",
                        "upstream_record_id": "EBS-001",
                        "rainfall_episode_id": "EP-2021-07",
                        "data_origin": "OBSERVED",
                        "license_status": "OPEN_VERIFIED",
                        "trigger_type": "RAINFALL",
                        "occurrence_date_utc": datetime(2021, 7, 14, tzinfo=UTC),
                        "occurrence_date_precision": DatePrecision.EXACT_DATE.value,
                        "geometry_precision": GeometryPrecision.EXACT_FOOTPRINT.value,
                    },
                    {
                        "record_id": "ls2-rec-undated-1",
                        "upstream_record_id": "EBS-002",
                        "data_origin": "OBSERVED",
                        "license_status": "OPEN_VERIFIED",
                        "occurrence_date_utc": None,
                        "occurrence_date_precision": DatePrecision.UNKNOWN.value,
                        "geometry_precision": GeometryPrecision.EXACT_FOOTPRINT.value,
                    },
                    {
                        "record_id": "ls2-rec-synth-1",
                        "upstream_record_id": "SYNTH-001",
                        "data_origin": "SYNTHETIC",
                        "license_status": "OPEN_VERIFIED",
                        "occurrence_date_utc": datetime(2021, 7, 14, tzinfo=UTC),
                        "occurrence_date_precision": DatePrecision.EXACT_DATE.value,
                        "geometry_precision": GeometryPrecision.EXACT_FOOTPRINT.value,
                    },
                ]
                evts_payload = [
                    {
                        "event_id": "ls2-evt-dated-1",
                        "concept_class": "HISTORICAL_LANDSLIDE_OBSERVATION",
                        "data_origin": "OBSERVED",
                        "rainfall_episode_id": "EP-2021-07",
                        "trigger_type": "RAINFALL",
                        "occurrence_date_utc": datetime(2021, 7, 14, tzinfo=UTC),
                        "occurrence_date_precision": DatePrecision.EXACT_DATE.value,
                        "deduplication_method": "UNVERIFIED_DEFAULT",
                        "deduplication_verified": False,
                        "confirmed_independent_event": False,
                    },
                    {
                        "event_id": "ls2-evt-synth-1",
                        "concept_class": "HISTORICAL_LANDSLIDE_OBSERVATION",
                        "data_origin": "SYNTHETIC",
                        "occurrence_date_utc": datetime(2021, 7, 14, tzinfo=UTC),
                        "occurrence_date_precision": DatePrecision.EXACT_DATE.value,
                    },
                ]
                src_links = [
                    {"event_id": "ls2-evt-dated-1", "record_id": "ls2-rec-dated-1"},
                ]
                geom_links: dict[str, tuple[str | None, str | None]] = {
                    "ls2-test-geom-fp": ("ls2-rec-dated-1", "ls2-evt-dated-1"),
                    "ls2-test-geom-cov": ("ls2-rec-dated-1", "ls2-evt-dated-1"),
                }
                trigs = [
                    {
                        "evidence_id": "ls2-trig-1",
                        "event_id": "ls2-evt-dated-1",
                        "trigger_type": "RAINFALL",
                        "rainfall_episode_id": "EP-2021-07",
                        "evidence_class": "CORRELATIONAL_OBSERVATION",
                        "temporal_ordering": "RAINFALL_PRECEDES_MAPPED_SLIDE",
                    }
                ]
                covs = [
                    {
                        "coverage_id": "ls2-cov-1",
                        "coverage_scope": "EASTERN_BLACK_SEA_PILOT",
                        "mapping_method": "HIGH_RES_OPTICAL_INTERPRETATION",
                        "bias_notes": "Event-based mapping; absence does not imply stability.",
                    }
                ]
                dqs = [
                    DataQualityCheckResult(
                        quality_id="ls2-dq-1",
                        source_dataset_id="ls2_test_open_ccby4",
                        check_name="checksum_and_archive_safety",
                        status=DataQualityStatus.PASS,
                        acquired_count=2,
                        parsed_count=2,
                        accepted_count=2,
                        directly_valid_count=2,
                        repair_completed_count=0,
                        repair_pending_count=0,
                    )
                ]

                for _ in range(2):
                    await ingest_ls2_inventory_bundle(
                        conn,
                        source_dataset_id="ls2_test_open_ccby4",
                        source_revision_id=rev_open_id,
                        inventory_records=inv_records,
                        events=evts_payload,
                        event_source_links=src_links,
                        geometries=[fp_geom, cov_geom],
                        geometry_links=geom_links,
                        duplicate_relations=[],
                        trigger_evidences=trigs,
                        mapping_coverages=covs,
                        quality_checks=dqs,
                    )

                # Seed a license-restricted event + record + geometry directly to verify zero API leakage
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_inventory_records (
                            record_id, source_dataset_id, source_revision_id,
                            data_origin, license_status, occurrence_date_utc,
                            occurrence_date_precision, geometry_precision
                        ) VALUES (
                            'ls2-rec-restricted-1', 'ls2_test_restricted', CAST(:r2 AS uuid),
                            'OBSERVED', 'RESTRICTED_INSTITUTIONAL', now(), 'EXACT_DATE', 'EXACT_FOOTPRINT'
                        ) ON CONFLICT (record_id) DO NOTHING
                        """
                    ),
                    {"r2": rev_restricted_id},
                )
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_events (
                            event_id, concept_class, data_origin, trigger_type,
                            occurrence_date_utc, occurrence_date_precision
                        ) VALUES (
                            'ls2-evt-restricted-1', 'HISTORICAL_LANDSLIDE_OBSERVATION', 'OBSERVED',
                            'RAINFALL', now(), 'EXACT_DATE'
                        ) ON CONFLICT (event_id) DO NOTHING
                        """
                    )
                )
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_event_source_records (event_id, record_id)
                        VALUES ('ls2-evt-restricted-1', 'ls2-rec-restricted-1')
                        ON CONFLICT DO NOTHING
                        """
                    )
                )
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_geometries (
                            geometry_id, record_id, event_id, geometry_role, geometry_precision,
                            source_crs, before_repair_sha256, after_repair_sha256, geom
                        ) VALUES (
                            'ls2-geom-restricted-1', 'ls2-rec-restricted-1', 'ls2-evt-restricted-1',
                            'LANDSLIDE_FOOTPRINT', 'EXACT_FOOTPRINT', 'EPSG:4326',
                            :h, :h, ST_GeomFromText('POLYGON((40.5 41.0, 40.51 41.0, 40.51 41.01, 40.5 41.01, 40.5 41.0))', 4326)
                        ) ON CONFLICT (geometry_id) DO NOTHING
                        """
                    ),
                    {"h": "d" * 64},
                )

            # Query via read-only afet360_app runtime role
            app = create_app(Settings(env="test", database_url=SecretStr(runtime_url)))
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport, base_url="http://localhost"
                ) as ac:
                    evts = (await ac.get("/api/v1/landslide/events")).json()
                    evt_ids = [e["event_id"] for e in evts["data"]["events"]]
                    assert "ls2-evt-dated-1" in evt_ids
                    assert "ls2-evt-synth-1" not in evt_ids
                    assert "ls2-evt-restricted-1" not in evt_ids

                    stats = (await ac.get("/api/v1/landslide/events/statistics")).json()
                    assert stats["data"]["candidate_event_count"] == 1
                    assert stats["data"]["confirmed_independent_event_count"] is None
                    assert stats["data"]["negative_label_count"] == 0

                    gj = (await ac.get("/api/v1/landslide/events/geojson")).json()
                    gj_evt_ids = {
                        f["properties"]["event_id"] for f in gj["data"]["features"]
                    }
                    assert "ls2-evt-dated-1" in gj_evt_ids
                    assert "ls2-evt-restricted-1" not in gj_evt_ids

                    assert (
                        await ac.get("/api/v1/landslide/events/ls2-evt-restricted-1")
                    ).status_code == 404
                    assert (
                        await ac.get(
                            "/api/v1/landslide/events/ls2-evt-restricted-1/sources"
                        )
                    ).status_code == 404
                    assert (
                        await ac.get(
                            "/api/v1/landslide/events/ls2-evt-restricted-1/geometry"
                        )
                    ).status_code == 404

                    inv = (await ac.get("/api/v1/landslide/inventory")).json()
                    rec_ids = [r["record_id"] for r in inv["data"]["records"]]
                    assert "ls2-rec-dated-1" in rec_ids
                    assert "ls2-rec-restricted-1" not in rec_ids
                    assert (
                        await ac.get("/api/v1/landslide/inventory/ls2-rec-restricted-1")
                    ).status_code == 404
        finally:
            await engine.dispose()

    with isolated_database() as (urls, _owner, _runtime):
        asyncio.run(_run(urls.owner, urls.runtime))
