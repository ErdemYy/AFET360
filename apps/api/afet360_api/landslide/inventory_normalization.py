"""LS-2 Historical Landslide Inventory normalization, archive safety, and quality gates.

Enforces AFET360 scientific and security boundaries:
- Safe ZIP archive validation (path traversal, symlink, zip-bomb, corruption checks).
- Dual checksum verification (upstream MD5 parity + local SHA-256 integrity).
- Explicit CRS normalization to EPSG:4326 with before/after repair SHA-256 and geodesic area diff.
- Strict separation of LANDSLIDE_FOOTPRINT, MAPPING_COVERAGE, and APPROXIMATE_POINT.
- Duplicate candidate evaluation (DISTINCT / POSSIBLE_DUPLICATE / MANUAL_REVIEW / CONFIRMED_DUPLICATE)
  without automatic canonical merging.
- Canonical accounting separating acquired records, footprints, rainfall episodes, candidate events,
  and confirmed independent events (None when unverified).
- Zero negative-label generation in LS-2 (positive-unlabeled readiness only).
"""

from __future__ import annotations

import hashlib
import json
import stat
import zipfile
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, model_validator
from pyproj import CRS, Geod, Transformer
from shapely.geometry import shape  # type: ignore[import-untyped]
from shapely.geometry.base import BaseGeometry  # type: ignore[import-untyped]
from shapely.ops import transform as shapely_transform  # type: ignore[import-untyped]
from shapely.validation import make_valid  # type: ignore[import-untyped]
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from ..science.common import Contract, DataOrigin
from .contracts import (
    DatePrecision,
    GeometryPrecision,
    LandslideConceptClass,
)
from .taxonomy import (
    ActivityState,
    MaterialClass,
    MovementType,
    TriggerType,
)

WGS84_GEOD = Geod(ellps="WGS84")
MAX_ARCHIVE_UNCOMPRESSED_BYTES = 512 * 1024 * 1024  # 512 MiB
MAX_ARCHIVE_MEMBER_COUNT = 2000
MAX_ARCHIVE_COMPRESSION_RATIO = 100.0


class GeometryRole(StrEnum):
    LANDSLIDE_FOOTPRINT = "LANDSLIDE_FOOTPRINT"
    SOURCE_SCARP = "SOURCE_SCARP"
    RUNOUT_AREA = "RUNOUT_AREA"
    APPROXIMATE_POINT = "APPROXIMATE_POINT"
    COARSE_REGION = "COARSE_REGION"
    MAPPING_COVERAGE = "MAPPING_COVERAGE"


class DuplicateDecisionStatus(StrEnum):
    DISTINCT = "DISTINCT"
    POSSIBLE_DUPLICATE = "POSSIBLE_DUPLICATE"
    MANUAL_REVIEW = "MANUAL_REVIEW"
    CONFIRMED_DUPLICATE = "CONFIRMED_DUPLICATE"


class DataQualityStatus(StrEnum):
    PASS = "PASS"
    CONFLICTS_FOUND = "CONFLICTS_FOUND"
    FAIL = "FAIL"
    NOT_ASSESSED = "NOT_ASSESSED"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class ArchiveSafetyReport(Contract):
    archive_path: str
    is_safe: bool
    member_count: int
    total_compressed_bytes: int
    total_uncompressed_bytes: int
    max_compression_ratio: float
    violations: tuple[str, ...] = ()
    members: tuple[str, ...] = ()


class ChecksumVerificationResult(Contract):
    file_path: str
    size_bytes: int
    md5: str
    sha256: str
    expected_md5: str | None = None
    expected_sha256: str | None = None
    md5_verified: bool
    sha256_verified: bool
    passed: bool


class NormalizedGeometryRecord(Contract):
    geometry_id: str
    geometry_role: GeometryRole
    geometry_precision: GeometryPrecision
    source_crs: str
    target_crs: Literal["EPSG:4326"] = "EPSG:4326"
    before_repair_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    after_repair_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    was_repaired: bool
    repair_method: str | None = None
    area_km2_geodesic: float | None = None
    area_diff_km2: float = 0.0
    wkt_wgs84: str
    quarantined: bool = False
    quarantine_reason: str | None = None

    @model_validator(mode="after")
    def _validate_role_precision(self) -> NormalizedGeometryRecord:
        if (
            self.geometry_role == GeometryRole.MAPPING_COVERAGE
            and self.geometry_precision == GeometryPrecision.EXACT_FOOTPRINT
        ):
            raise ValueError(
                "MAPPING_COVERAGE polygon must never be labeled EXACT_FOOTPRINT"
            )
        return self


class DuplicateCandidateAssessment(Contract):
    relation_id: str
    record_id_a: str
    record_id_b: str
    decision_status: DuplicateDecisionStatus
    spatial_overlap_ratio: float = Field(ge=0.0, le=1.0)
    temporal_overlap: bool | None = None
    auto_merged: Literal[False] = False
    evidence_notes: str

    @model_validator(mode="after")
    def _validate_distinct_ids(self) -> DuplicateCandidateAssessment:
        if self.record_id_a == self.record_id_b:
            raise ValueError("Duplicate relation requires two distinct record IDs")
        return self


class CanonicalAccountingSummary(Contract):
    source_dataset_id: str
    acquired_record_count: int = Field(ge=0)
    parsed_record_count: int = Field(ge=0)
    accepted_record_count: int = Field(ge=0)
    rejected_record_count: int = Field(ge=0)
    excluded_record_count: int = Field(ge=0)
    unresolved_record_count: int = Field(ge=0)
    footprint_feature_count: int = Field(ge=0)
    rainfall_episode_count: int | None = Field(default=None, ge=0)
    candidate_event_count: int = Field(ge=0)
    deduplication_verified: bool = False
    confirmed_independent_event_count: int | None = Field(default=None, ge=0)
    negative_label_count: Literal[0] = 0

    @model_validator(mode="after")
    def _validate_accounting(self) -> CanonicalAccountingSummary:
        if (
            not self.deduplication_verified
            and self.confirmed_independent_event_count is not None
        ):
            raise ValueError(
                "confirmed_independent_event_count must be None when deduplication_verified is False"
            )
        if self.parsed_record_count > self.acquired_record_count:
            raise ValueError("parsed_record_count cannot exceed acquired_record_count")
        if (
            self.accepted_record_count
            + self.rejected_record_count
            + self.excluded_record_count
            + self.unresolved_record_count
            > self.acquired_record_count
        ):
            raise ValueError(
                "Sum of accepted, rejected, excluded, and unresolved records cannot exceed acquired_record_count"
            )
        return self


class DataQualityCheckResult(Contract):
    quality_id: str
    source_dataset_id: str
    check_name: str
    status: DataQualityStatus
    acquired_count: int = Field(ge=0, default=0)
    parsed_count: int = Field(ge=0, default=0)
    accepted_count: int = Field(ge=0, default=0)
    rejected_count: int = Field(ge=0, default=0)
    excluded_count: int = Field(ge=0, default=0)
    unresolved_count: int = Field(ge=0, default=0)
    quarantine_reasons: dict[str, int] = Field(default_factory=dict)


def verify_file_checksums(
    file_path: Path,
    *,
    expected_md5: str | None = None,
    expected_sha256: str | None = None,
) -> ChecksumVerificationResult:
    """Compute MD5 and SHA-256 digests in bounded chunks and enforce expected parity."""
    md5_hash = hashlib.md5()  # noqa: S324  # upstream Zenodo parity only
    sha256_hash = hashlib.sha256()
    size_bytes = 0
    with file_path.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            size_bytes += len(chunk)
            md5_hash.update(chunk)
            sha256_hash.update(chunk)

    actual_md5 = md5_hash.hexdigest()
    actual_sha256 = sha256_hash.hexdigest()
    md5_ok = expected_md5 is None or actual_md5 == expected_md5.lower()
    sha256_ok = expected_sha256 is None or actual_sha256 == expected_sha256.lower()
    return ChecksumVerificationResult(
        file_path=str(file_path),
        size_bytes=size_bytes,
        md5=actual_md5,
        sha256=actual_sha256,
        expected_md5=expected_md5.lower() if expected_md5 else None,
        expected_sha256=expected_sha256.lower() if expected_sha256 else None,
        md5_verified=md5_ok,
        sha256_verified=sha256_ok,
        passed=md5_ok and sha256_ok,
    )


def validate_zip_archive_safety(
    zip_path: Path,
    *,
    max_uncompressed_bytes: int = MAX_ARCHIVE_UNCOMPRESSED_BYTES,
    max_members: int = MAX_ARCHIVE_MEMBER_COUNT,
    max_ratio: float = MAX_ARCHIVE_COMPRESSION_RATIO,
) -> ArchiveSafetyReport:
    """Inspect a ZIP archive before extraction to block traversal, symlinks, and zip bombs."""
    violations: list[str] = []
    members: list[str] = []
    total_compressed = 0
    total_uncompressed = 0
    worst_ratio = 0.0

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            infos = zf.infolist()
            if len(infos) > max_members:
                violations.append(f"member_count_exceeded:{len(infos)}>{max_members}")
            for info in infos:
                name = info.filename
                members.append(name)
                normalized = name.replace("\\", "/")
                parts = [p for p in normalized.split("/") if p]
                if (
                    normalized.startswith("/")
                    or (len(normalized) >= 2 and normalized[1] == ":")
                    or ".." in parts
                ):
                    violations.append(f"path_traversal:{name}")
                unix_mode = info.external_attr >> 16
                if stat.S_ISLNK(unix_mode):
                    violations.append(f"symlink_member:{name}")
                total_compressed += info.compress_size
                total_uncompressed += info.file_size
                if info.compress_size > 0:
                    ratio = info.file_size / info.compress_size
                    worst_ratio = max(worst_ratio, ratio)
                    if ratio > max_ratio and info.file_size > 1024 * 1024:
                        violations.append(
                            f"compression_ratio_exceeded:{name}:{ratio:.1f}"
                        )
            if total_uncompressed > max_uncompressed_bytes:
                violations.append(
                    f"uncompressed_size_exceeded:{total_uncompressed}>{max_uncompressed_bytes}"
                )
            corrupt_member = zf.testzip()
            if corrupt_member is not None:
                violations.append(f"corrupt_member:{corrupt_member}")
    except (zipfile.BadZipFile, OSError) as exc:
        violations.append(f"bad_zip:{type(exc).__name__}")

    return ArchiveSafetyReport(
        archive_path=str(zip_path),
        is_safe=len(violations) == 0,
        member_count=len(members),
        total_compressed_bytes=total_compressed,
        total_uncompressed_bytes=total_uncompressed,
        max_compression_ratio=round(worst_ratio, 2),
        violations=tuple(violations),
        members=tuple(members),
    )


def _geodesic_area_km2(geom_wgs84: BaseGeometry) -> float | None:
    if geom_wgs84.is_empty:
        return None
    if geom_wgs84.geom_type in {"Point", "MultiPoint", "LineString", "MultiLineString"}:
        return None
    area_m2, _ = WGS84_GEOD.geometry_area_perimeter(geom_wgs84)
    return round(abs(float(area_m2)) / 1_000_000.0, 6)


def normalize_inventory_geometry(
    *,
    geometry_id: str,
    geom_input: BaseGeometry | dict[str, Any],
    source_crs: str,
    geometry_role: GeometryRole,
    geometry_precision: GeometryPrecision,
) -> NormalizedGeometryRecord:
    """Normalize a geometry to EPSG:4326 with explicit repair audit and role invariants."""
    if (
        geometry_role == GeometryRole.MAPPING_COVERAGE
        and geometry_precision == GeometryPrecision.EXACT_FOOTPRINT
    ):
        raise ValueError(
            "Coverage polygon cannot be assigned geometry_precision=EXACT_FOOTPRINT"
        )

    geom: BaseGeometry = (
        shape(geom_input) if isinstance(geom_input, dict) else geom_input
    )

    if geom.is_empty:
        empty_hash = hashlib.sha256(b"EMPTY_GEOMETRY").hexdigest()
        return NormalizedGeometryRecord(
            geometry_id=geometry_id,
            geometry_role=geometry_role,
            geometry_precision=geometry_precision,
            source_crs=source_crs,
            before_repair_sha256=empty_hash,
            after_repair_sha256=empty_hash,
            was_repaired=False,
            wkt_wgs84="GEOMETRYCOLLECTION EMPTY",
            quarantined=True,
            quarantine_reason="EMPTY_GEOMETRY",
        )

    if geometry_role == GeometryRole.APPROXIMATE_POINT and geom.geom_type not in {
        "Point",
        "MultiPoint",
    }:
        raise ValueError(
            "APPROXIMATE_POINT role must remain a Point/MultiPoint; never buffer points into polygons"
        )
    if geometry_precision == GeometryPrecision.EXACT_FOOTPRINT and geom.geom_type in {
        "Point",
        "MultiPoint",
    }:
        raise ValueError("Point geometries cannot be classified as EXACT_FOOTPRINT")

    src = CRS.from_user_input(source_crs)
    dst = CRS.from_epsg(4326)
    if src != dst:
        transformer = Transformer.from_crs(src, dst, always_xy=True)
        geom_wgs84 = shapely_transform(transformer.transform, geom)
    else:
        geom_wgs84 = geom

    before_sha256 = hashlib.sha256(geom_wgs84.wkb).hexdigest()
    before_area = _geodesic_area_km2(geom_wgs84)

    was_repaired = False
    repair_method: str | None = None
    repaired_geom = geom_wgs84
    if not geom_wgs84.is_valid:
        repaired_geom = make_valid(geom_wgs84)
        was_repaired = True
        repair_method = "shapely.validation.make_valid"
        if not repaired_geom.is_valid or repaired_geom.is_empty:
            return NormalizedGeometryRecord(
                geometry_id=geometry_id,
                geometry_role=geometry_role,
                geometry_precision=geometry_precision,
                source_crs=source_crs,
                before_repair_sha256=before_sha256,
                after_repair_sha256=before_sha256,
                was_repaired=False,
                repair_method=repair_method,
                wkt_wgs84=geom_wgs84.wkt,
                quarantined=True,
                quarantine_reason="UNREPAIRABLE_INVALID_GEOMETRY",
            )

    after_sha256 = hashlib.sha256(repaired_geom.wkb).hexdigest()
    after_area = _geodesic_area_km2(repaired_geom)
    area_diff = (
        round(abs(after_area - before_area), 6)
        if (before_area is not None and after_area is not None)
        else 0.0
    )

    return NormalizedGeometryRecord(
        geometry_id=geometry_id,
        geometry_role=geometry_role,
        geometry_precision=geometry_precision,
        source_crs=source_crs,
        before_repair_sha256=before_sha256,
        after_repair_sha256=after_sha256,
        was_repaired=was_repaired,
        repair_method=repair_method,
        area_km2_geodesic=after_area,
        area_diff_km2=area_diff,
        wkt_wgs84=repaired_geom.wkt,
        quarantined=False,
    )


def evaluate_duplicate_candidate(
    *,
    relation_id: str,
    record_id_a: str,
    record_id_b: str,
    geom_a: BaseGeometry,
    geom_b: BaseGeometry,
    window_a: tuple[datetime, datetime] | None = None,
    window_b: tuple[datetime, datetime] | None = None,
    same_source_event_id: bool = False,
) -> DuplicateCandidateAssessment:
    """Assess whether two inventory records may represent the same physical landslide.

    Never auto-merges into a canonical event; emits DISTINCT, POSSIBLE_DUPLICATE,
    or MANUAL_REVIEW so human/scientific adjudication remains explicit.
    """
    overlap_ratio = 0.0
    if not geom_a.is_empty and not geom_b.is_empty:
        inter_area = float(geom_a.intersection(geom_b).area)
        min_area = min(float(geom_a.area), float(geom_b.area))
        if min_area > 0.0:
            overlap_ratio = min(1.0, max(0.0, inter_area / min_area))
        elif geom_a.equals(geom_b):
            overlap_ratio = 1.0

    temporal_overlap: bool | None = None
    if window_a is not None and window_b is not None:
        temporal_overlap = not (window_a[1] < window_b[0] or window_b[1] < window_a[0])

    if same_source_event_id or (overlap_ratio >= 0.5 and temporal_overlap is not False):
        status = DuplicateDecisionStatus.POSSIBLE_DUPLICATE
        notes = "Spatial/event overlap exceeds candidate threshold; requires scientific review before canonical merge."
    elif overlap_ratio > 0.05 and temporal_overlap is not False:
        status = DuplicateDecisionStatus.MANUAL_REVIEW
        notes = "Partial spatial overlap detected; assigned MANUAL_REVIEW without auto-merging."
    else:
        status = DuplicateDecisionStatus.DISTINCT
        notes = (
            "No significant spatial/temporal overlap detected within evaluated pair."
        )

    return DuplicateCandidateAssessment(
        relation_id=relation_id,
        record_id_a=record_id_a,
        record_id_b=record_id_b,
        decision_status=status,
        spatial_overlap_ratio=round(overlap_ratio, 4),
        temporal_overlap=temporal_overlap,
        evidence_notes=notes,
    )


async def ingest_ls2_inventory_bundle(
    conn: AsyncConnection,
    *,
    source_dataset_id: str,
    source_revision_id: str,
    inventory_records: list[dict[str, Any]],
    events: list[dict[str, Any]],
    event_source_links: list[dict[str, Any]],
    geometries: list[NormalizedGeometryRecord],
    geometry_links: dict[str, tuple[str | None, str | None]],
    duplicate_relations: list[DuplicateCandidateAssessment],
    trigger_evidences: list[dict[str, Any]],
    mapping_coverages: list[dict[str, Any]],
    quality_checks: list[DataQualityCheckResult],
) -> dict[str, int]:
    """Idempotently persist an LS-2 historical inventory bundle into an isolated PostGIS DB."""
    counts = {
        "inventory_records": 0,
        "events": 0,
        "event_source_links": 0,
        "geometries": 0,
        "duplicate_relations": 0,
        "trigger_evidences": 0,
        "mapping_coverages": 0,
        "quality_checks": 0,
    }

    for rec in inventory_records:
        await conn.execute(
            text(
                """
                INSERT INTO landslide.landslide_inventory_records (
                    record_id, source_dataset_id, source_revision_id, upstream_record_id,
                    rainfall_episode_id, data_origin, license_status,
                    movement_type, material_class, activity_state, trigger_type,
                    occurrence_date_utc, occurrence_date_precision,
                    occurrence_window_start_utc, occurrence_window_end_utc,
                    mapping_date_utc, observation_date_utc,
                    geometry_precision, province_id, raw_attributes
                ) VALUES (
                    :record_id, :source_dataset_id, CAST(:source_revision_id AS uuid), :upstream_record_id,
                    :rainfall_episode_id, :data_origin, :license_status,
                    :movement_type, :material_class, :activity_state, :trigger_type,
                    :occurrence_date_utc, :occurrence_date_precision,
                    :occurrence_window_start_utc, :occurrence_window_end_utc,
                    :mapping_date_utc, :observation_date_utc,
                    :geometry_precision, :province_id, CAST(:raw_attributes AS jsonb)
                )
                ON CONFLICT (record_id) DO NOTHING
                """
            ),
            {
                "record_id": rec["record_id"],
                "source_dataset_id": source_dataset_id,
                "source_revision_id": source_revision_id,
                "upstream_record_id": rec.get("upstream_record_id"),
                "rainfall_episode_id": rec.get("rainfall_episode_id"),
                "data_origin": rec.get("data_origin", DataOrigin.OBSERVED.value),
                "license_status": rec.get("license_status", "ELIGIBLE_OPEN"),
                "movement_type": rec.get("movement_type", MovementType.UNKNOWN.value),
                "material_class": rec.get(
                    "material_class", MaterialClass.UNKNOWN.value
                ),
                "activity_state": rec.get(
                    "activity_state", ActivityState.UNKNOWN.value
                ),
                "trigger_type": rec.get("trigger_type", TriggerType.UNKNOWN.value),
                "occurrence_date_utc": rec.get("occurrence_date_utc"),
                "occurrence_date_precision": rec.get(
                    "occurrence_date_precision", DatePrecision.UNKNOWN.value
                ),
                "occurrence_window_start_utc": rec.get("occurrence_window_start_utc"),
                "occurrence_window_end_utc": rec.get("occurrence_window_end_utc"),
                "mapping_date_utc": rec.get("mapping_date_utc"),
                "observation_date_utc": rec.get("observation_date_utc"),
                "geometry_precision": rec.get(
                    "geometry_precision", GeometryPrecision.UNKNOWN.value
                ),
                "province_id": rec.get("province_id"),
                "raw_attributes": json.dumps(rec.get("raw_attributes", {})),
            },
        )
        counts["inventory_records"] += 1

    for evt in events:
        await conn.execute(
            text(
                """
                INSERT INTO landslide.landslide_events (
                    event_id, concept_class, data_origin, rainfall_episode_id,
                    movement_type, material_class, activity_state, trigger_type,
                    occurrence_date_utc, occurrence_date_precision,
                    occurrence_window_start_utc, occurrence_window_end_utc,
                    deduplication_method, deduplication_verified,
                    confirmed_independent_event, is_negative_observation, province_id
                ) VALUES (
                    :event_id, :concept_class, :data_origin, :rainfall_episode_id,
                    :movement_type, :material_class, :activity_state, :trigger_type,
                    :occurrence_date_utc, :occurrence_date_precision,
                    :occurrence_window_start_utc, :occurrence_window_end_utc,
                    :deduplication_method, :deduplication_verified,
                    :confirmed_independent_event, FALSE, :province_id
                )
                ON CONFLICT (event_id) DO NOTHING
                """
            ),
            {
                "event_id": evt["event_id"],
                "concept_class": evt.get(
                    "concept_class",
                    LandslideConceptClass.HISTORICAL_LANDSLIDE_OBSERVATION.value,
                ),
                "data_origin": evt.get("data_origin", DataOrigin.OBSERVED.value),
                "rainfall_episode_id": evt.get("rainfall_episode_id"),
                "movement_type": evt.get("movement_type", MovementType.UNKNOWN.value),
                "material_class": evt.get(
                    "material_class", MaterialClass.UNKNOWN.value
                ),
                "activity_state": evt.get(
                    "activity_state", ActivityState.UNKNOWN.value
                ),
                "trigger_type": evt.get("trigger_type", TriggerType.UNKNOWN.value),
                "occurrence_date_utc": evt.get("occurrence_date_utc"),
                "occurrence_date_precision": evt.get(
                    "occurrence_date_precision", DatePrecision.UNKNOWN.value
                ),
                "occurrence_window_start_utc": evt.get("occurrence_window_start_utc"),
                "occurrence_window_end_utc": evt.get("occurrence_window_end_utc"),
                "deduplication_method": evt.get(
                    "deduplication_method", "UNVERIFIED_DEFAULT"
                ),
                "deduplication_verified": bool(
                    evt.get("deduplication_verified", False)
                ),
                "confirmed_independent_event": bool(
                    evt.get("confirmed_independent_event", False)
                ),
                "province_id": evt.get("province_id"),
            },
        )
        counts["events"] += 1

    for link in event_source_links:
        await conn.execute(
            text(
                """
                INSERT INTO landslide.landslide_event_source_records (
                    event_id, record_id, link_role
                ) VALUES (:event_id, :record_id, :link_role)
                ON CONFLICT (event_id, record_id) DO NOTHING
                """
            ),
            {
                "event_id": link["event_id"],
                "record_id": link["record_id"],
                "link_role": link.get("link_role", "PRIMARY_SOURCE"),
            },
        )
        counts["event_source_links"] += 1

    for geom in geometries:
        if geom.quarantined:
            continue
        rec_id, evt_id = geometry_links.get(geom.geometry_id, (None, None))
        await conn.execute(
            text(
                """
                INSERT INTO landslide.landslide_geometries (
                    geometry_id, record_id, event_id, geometry_role, geometry_precision,
                    source_crs, before_repair_sha256, after_repair_sha256,
                    was_repaired, repair_method, area_km2_geodesic, area_diff_km2, geom
                ) VALUES (
                    :geometry_id, :record_id, :event_id, :geometry_role, :geometry_precision,
                    :source_crs, :before_repair_sha256, :after_repair_sha256,
                    :was_repaired, :repair_method, :area_km2_geodesic, :area_diff_km2,
                    ST_GeomFromText(:wkt_wgs84, 4326)
                )
                ON CONFLICT (geometry_id) DO NOTHING
                """
            ),
            {
                "geometry_id": geom.geometry_id,
                "record_id": rec_id,
                "event_id": evt_id,
                "geometry_role": geom.geometry_role.value,
                "geometry_precision": geom.geometry_precision.value,
                "source_crs": geom.source_crs,
                "before_repair_sha256": geom.before_repair_sha256,
                "after_repair_sha256": geom.after_repair_sha256,
                "was_repaired": geom.was_repaired,
                "repair_method": geom.repair_method,
                "area_km2_geodesic": geom.area_km2_geodesic,
                "area_diff_km2": geom.area_diff_km2,
                "wkt_wgs84": geom.wkt_wgs84,
            },
        )
        counts["geometries"] += 1

    for dup in duplicate_relations:
        await conn.execute(
            text(
                """
                INSERT INTO landslide.landslide_duplicate_relations (
                    relation_id, record_id_a, record_id_b, decision_status,
                    spatial_overlap_ratio, temporal_overlap, evidence_json
                ) VALUES (
                    :relation_id, :record_id_a, :record_id_b, :decision_status,
                    :spatial_overlap_ratio, :temporal_overlap, CAST(:evidence_json AS jsonb)
                )
                ON CONFLICT (relation_id) DO NOTHING
                """
            ),
            {
                "relation_id": dup.relation_id,
                "record_id_a": dup.record_id_a,
                "record_id_b": dup.record_id_b,
                "decision_status": dup.decision_status.value,
                "spatial_overlap_ratio": dup.spatial_overlap_ratio,
                "temporal_overlap": dup.temporal_overlap,
                "evidence_json": json.dumps({"notes": dup.evidence_notes}),
            },
        )
        counts["duplicate_relations"] += 1

    for trig in trigger_evidences:
        await conn.execute(
            text(
                """
                INSERT INTO landslide.landslide_trigger_evidence (
                    evidence_id, event_id, trigger_type, rainfall_episode_id,
                    evidence_class, temporal_ordering, causal_claim_allowed, details_json
                ) VALUES (
                    :evidence_id, :event_id, :trigger_type, :rainfall_episode_id,
                    :evidence_class, :temporal_ordering, FALSE, CAST(:details_json AS jsonb)
                )
                ON CONFLICT (evidence_id) DO NOTHING
                """
            ),
            {
                "evidence_id": trig["evidence_id"],
                "event_id": trig["event_id"],
                "trigger_type": trig["trigger_type"],
                "rainfall_episode_id": trig.get("rainfall_episode_id"),
                "evidence_class": trig["evidence_class"],
                "temporal_ordering": trig["temporal_ordering"],
                "details_json": json.dumps(trig.get("details_json", {})),
            },
        )
        counts["trigger_evidences"] += 1

    for cov in mapping_coverages:
        await conn.execute(
            text(
                """
                INSERT INTO landslide.landslide_mapping_coverage (
                    coverage_id, source_dataset_id, source_revision_id,
                    coverage_scope, mapping_method, period_start_utc, period_end_utc,
                    negative_label_eligible, bias_notes, geom
                ) VALUES (
                    :coverage_id, :source_dataset_id, CAST(:source_revision_id AS uuid),
                    :coverage_scope, :mapping_method, :period_start_utc, :period_end_utc,
                    FALSE, :bias_notes,
                    CASE WHEN :wkt_wgs84 IS NULL THEN NULL ELSE ST_Multi(ST_GeomFromText(:wkt_wgs84, 4326)) END
                )
                ON CONFLICT (coverage_id) DO NOTHING
                """
            ),
            {
                "coverage_id": cov["coverage_id"],
                "source_dataset_id": source_dataset_id,
                "source_revision_id": source_revision_id,
                "coverage_scope": cov["coverage_scope"],
                "mapping_method": cov["mapping_method"],
                "period_start_utc": cov.get("period_start_utc"),
                "period_end_utc": cov.get("period_end_utc"),
                "bias_notes": cov["bias_notes"],
                "wkt_wgs84": cov.get("wkt_wgs84"),
            },
        )
        counts["mapping_coverages"] += 1

    for dq in quality_checks:
        await conn.execute(
            text(
                """
                INSERT INTO landslide.landslide_data_quality (
                    quality_id, source_dataset_id, source_revision_id,
                    check_name, status, acquired_count, parsed_count,
                    accepted_count, rejected_count, excluded_count, unresolved_count,
                    quarantine_reasons
                ) VALUES (
                    :quality_id, :source_dataset_id, CAST(:source_revision_id AS uuid),
                    :check_name, :status, :acquired_count, :parsed_count,
                    :accepted_count, :rejected_count, :excluded_count, :unresolved_count,
                    CAST(:quarantine_reasons AS jsonb)
                )
                ON CONFLICT (quality_id) DO NOTHING
                """
            ),
            {
                "quality_id": dq.quality_id,
                "source_dataset_id": source_dataset_id,
                "source_revision_id": source_revision_id,
                "check_name": dq.check_name,
                "status": dq.status.value,
                "acquired_count": dq.acquired_count,
                "parsed_count": dq.parsed_count,
                "accepted_count": dq.accepted_count,
                "rejected_count": dq.rejected_count,
                "excluded_count": dq.excluded_count,
                "unresolved_count": dq.unresolved_count,
                "quarantine_reasons": json.dumps(dq.quarantine_reasons),
            },
        )
        counts["quality_checks"] += 1

    return counts
