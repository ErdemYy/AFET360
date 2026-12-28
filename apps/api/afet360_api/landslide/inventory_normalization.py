"""LS-2 / LS-2R Historical Landslide Inventory normalization, archive safety, and quality gates.

Enforces AFET360 scientific and security boundaries:
- Safe ZIP archive validation with early abort BEFORE decompression/CRC verification,
  bounded streaming decompression, duplicate-member checks, Windows path edge-case checks,
  and suspicious executable/script extension blocking.
- Explicit checksum contract separating expected_checksum_provided, upstream_parity_verified,
  and local_integrity_digest_recorded (absent expected checksum never implies parity PASS).
- Strict geometry role/type validation (Polygon/MultiPolygon only for footprints/coverage;
  Point/MultiPoint only for APPROXIMATE_POINT), finite-coordinate & WGS84 bounds checks,
  post-repair geometry-type verification, scientific GeometryCollection polygonal extraction
  policy with area-diff thresholds, ring orientation normalization, and positive geodesic area.
- Independent, non-overlapping 5-dimension accounting (Acquisition/Parse, Geometry Quality,
  Ingestion Eligibility, Canonical Assessment, Persisted Live DB) preventing double counting
  and keeping repair_pending separate from repair_completed/accepted.
- Dataset/revision consistency and license/redistribution fail-closed enforcement on ingestion.
- Zero negative-label generation (positive-unlabeled readiness only).
"""

from __future__ import annotations

import hashlib
import json
import math
import stat
import zipfile
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, model_validator
from pyproj import CRS, Geod, Transformer
from shapely.geometry import (  # type: ignore[import-untyped]
    GeometryCollection,
    MultiPolygon,
    Polygon,
    shape,
)
from shapely.geometry.base import BaseGeometry  # type: ignore[import-untyped]
from shapely.geometry.polygon import orient  # type: ignore[import-untyped]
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
STREAM_READ_CHUNK_BYTES = 64 * 1024  # 64 KiB
DEFAULT_MAX_REPAIR_RELATIVE_AREA_DIFF = 0.05  # 5% scientific repair policy bound

POLYGONAL_ROLES = frozenset(
    {
        "LANDSLIDE_FOOTPRINT",
        "SOURCE_SCARP",
        "RUNOUT_AREA",
        "COARSE_REGION",
        "MAPPING_COVERAGE",
    }
)
POINT_ROLES = frozenset({"APPROXIMATE_POINT"})
POLYGONAL_TYPES = frozenset({"Polygon", "MultiPolygon"})
POINT_TYPES = frozenset({"Point", "MultiPoint"})

SUSPICIOUS_ARCHIVE_EXTENSIONS = frozenset(
    {
        ".exe",
        ".dll",
        ".bat",
        ".cmd",
        ".ps1",
        ".psm1",
        ".sh",
        ".vbs",
        ".vbe",
        ".js",
        ".jse",
        ".msi",
        ".scr",
        ".com",
        ".pif",
        ".lnk",
        ".hta",
        ".jar",
    }
)

WINDOWS_RESERVED_DEVICE_NAMES = frozenset(
    {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{i}" for i in range(1, 10)),
        *(f"LPT{i}" for i in range(1, 10)),
    }
)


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
    actual_decompressed_bytes: int = 0
    max_compression_ratio: float
    early_aborted: bool = False
    decompression_checked: bool = False
    violations: tuple[str, ...] = ()
    members: tuple[str, ...] = ()


class ChecksumVerificationResult(Contract):
    file_path: str
    size_bytes: int
    md5: str
    sha256: str
    expected_md5: str | None = None
    expected_sha256: str | None = None
    expected_checksum_provided: bool
    md5_verified: bool
    sha256_verified: bool
    upstream_parity_status: Literal["VERIFIED", "MISMATCH", "NOT_PROVIDED"]
    upstream_parity_verified: bool
    local_integrity_digest_recorded: bool = True
    passed: bool


class NormalizedGeometryRecord(Contract):
    geometry_id: str
    geometry_role: GeometryRole
    geometry_precision: GeometryPrecision
    source_crs: str
    target_crs: Literal["EPSG:4326"] = "EPSG:4326"
    geometry_type_before: str
    geometry_type_after: str
    before_repair_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    after_repair_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    was_repaired: bool
    repair_method: str | None = None
    dropped_component_count: int = Field(default=0, ge=0)
    dropped_component_types: tuple[str, ...] = ()
    hole_count: int = Field(default=0, ge=0)
    ring_orientation_normalized: bool = False
    area_km2_geodesic: float | None = None
    area_diff_km2: float = 0.0
    relative_area_diff: float = Field(default=0.0, ge=0.0)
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


# ---------------------------------------------------------------------------
# LS-2R Independent 5-Dimension Canonical Accounting Contracts
# ---------------------------------------------------------------------------


class AcquisitionParseAccounting(Contract):
    """Dimension A: Raw acquisition and parsing totals (mutually exclusive partition)."""

    acquired_record_count: int = Field(ge=0)
    parsed_record_count: int = Field(ge=0)
    parse_failed_record_count: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _validate_partition(self) -> AcquisitionParseAccounting:
        if (
            self.parsed_record_count + self.parse_failed_record_count
            != self.acquired_record_count
        ):
            raise ValueError(
                "parsed_record_count + parse_failed_record_count must equal acquired_record_count"
            )
        return self


class GeometryQualityAccounting(Contract):
    """Dimension B: Geometry quality partition over parsed records.

    Strictly separates directly valid, repair completed, repair pending (NOT accepted),
    and geometry rejected.
    """

    directly_valid_count: int = Field(ge=0)
    repair_completed_count: int = Field(default=0, ge=0)
    repair_pending_count: int = Field(default=0, ge=0)
    geometry_rejected_count: int = Field(default=0, ge=0)

    @property
    def total_assessed(self) -> int:
        return (
            self.directly_valid_count
            + self.repair_completed_count
            + self.repair_pending_count
            + self.geometry_rejected_count
        )


class IngestionEligibilityAccounting(Contract):
    """Dimension C: Ingestion eligibility partition over acquired records.

    Pending repairs remain held in `pending_repair_hold_count` until explicitly repaired
    and verified; they are never pre-counted as `eligible_accepted_count`.
    """

    eligible_accepted_count: int = Field(ge=0)
    pending_repair_hold_count: int = Field(default=0, ge=0)
    rejected_record_count: int = Field(default=0, ge=0)
    excluded_record_count: int = Field(default=0, ge=0)

    @property
    def total_classified(self) -> int:
        return (
            self.eligible_accepted_count
            + self.pending_repair_hold_count
            + self.rejected_record_count
            + self.excluded_record_count
        )


class CanonicalAssessmentAccounting(Contract):
    """Dimension D: Cross-source canonical deduplication assessment (orthogonal to ingestion)."""

    canonical_resolved_count: int = Field(default=0, ge=0)
    canonical_unresolved_count: int = Field(ge=0)
    candidate_event_count: int = Field(ge=0)
    deduplication_verified: bool = False
    confirmed_independent_event_count: int | None = Field(default=None, ge=0)
    negative_label_count: Literal[0] = 0

    @model_validator(mode="after")
    def _validate_canonical(self) -> CanonicalAssessmentAccounting:
        if (
            not self.deduplication_verified
            and self.confirmed_independent_event_count is not None
        ):
            raise ValueError(
                "confirmed_independent_event_count must be None when deduplication_verified is False"
            )
        if not self.deduplication_verified and self.canonical_resolved_count > 0:
            raise ValueError(
                "canonical_resolved_count must be 0 when deduplication_verified is False"
            )
        return self

    @property
    def total_evaluated(self) -> int:
        return self.canonical_resolved_count + self.canonical_unresolved_count


class PersistedDbAccounting(Contract):
    """Dimension E: Live persisted PostGIS row counts (never substituted with offline manifests)."""

    persisted_inventory_record_count: int = Field(default=0, ge=0)
    persisted_event_count: int = Field(default=0, ge=0)
    persisted_geometry_count: int = Field(default=0, ge=0)
    live_db_synced: bool = False


class CanonicalAccountingSummary(Contract):
    """LS-2R multi-dimensional scientific accounting contract.

    Each dimension partitions its domain into mutually exclusive states; orthogonal
    dimensions (such as geometry acceptance vs. canonical deduplication) are never summed
    against each other.
    """

    source_dataset_id: str
    acquisition_parse: AcquisitionParseAccounting
    geometry_quality: GeometryQualityAccounting
    ingestion_eligibility: IngestionEligibilityAccounting
    canonical_assessment: CanonicalAssessmentAccounting
    persisted_db: PersistedDbAccounting = Field(default_factory=PersistedDbAccounting)
    footprint_feature_count: int = Field(ge=0)
    matched_point_feature_count: int = Field(default=0, ge=0)
    rainfall_episode_count: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _validate_cross_dimension_invariants(self) -> CanonicalAccountingSummary:
        acquired = self.acquisition_parse.acquired_record_count
        parsed = self.acquisition_parse.parsed_record_count

        if self.geometry_quality.total_assessed != parsed:
            raise ValueError(
                "Geometry quality partition sum must equal parsed_record_count "
                f"({self.geometry_quality.total_assessed} != {parsed})"
            )
        if self.ingestion_eligibility.total_classified != acquired:
            raise ValueError(
                "Ingestion eligibility partition sum must equal acquired_record_count "
                f"({self.ingestion_eligibility.total_classified} != {acquired})"
            )
        if self.canonical_assessment.total_evaluated != acquired:
            raise ValueError(
                "Canonical assessment partition sum must equal acquired_record_count "
                f"({self.canonical_assessment.total_evaluated} != {acquired})"
            )
        max_geometrically_ready = (
            self.geometry_quality.directly_valid_count
            + self.geometry_quality.repair_completed_count
        )
        if self.ingestion_eligibility.eligible_accepted_count > max_geometrically_ready:
            raise ValueError(
                "eligible_accepted_count cannot exceed directly_valid_count + repair_completed_count "
                "(repair_pending records must never be counted as accepted)"
            )
        if (
            self.ingestion_eligibility.pending_repair_hold_count
            > self.geometry_quality.repair_pending_count
        ):
            raise ValueError(
                "pending_repair_hold_count cannot exceed repair_pending_count"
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
    directly_valid_count: int = Field(ge=0, default=0)
    repair_completed_count: int = Field(ge=0, default=0)
    repair_pending_count: int = Field(ge=0, default=0)
    quarantine_reasons: dict[str, int] = Field(default_factory=dict)


def verify_file_checksums(
    file_path: Path,
    *,
    expected_md5: str | None = None,
    expected_sha256: str | None = None,
) -> ChecksumVerificationResult:
    """Compute MD5 and SHA-256 digests in bounded chunks with strict parity semantics.

    Absence of expected checksums records the local integrity digests but NEVER reports
    `upstream_parity_verified=True` or `passed=True`.
    """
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

    norm_expected_md5 = expected_md5.lower() if expected_md5 else None
    norm_expected_sha256 = expected_sha256.lower() if expected_sha256 else None
    expected_provided = (
        norm_expected_md5 is not None or norm_expected_sha256 is not None
    )

    md5_verified = norm_expected_md5 is not None and actual_md5 == norm_expected_md5
    sha256_verified = (
        norm_expected_sha256 is not None and actual_sha256 == norm_expected_sha256
    )

    if not expected_provided:
        parity_status: Literal["VERIFIED", "MISMATCH", "NOT_PROVIDED"] = "NOT_PROVIDED"
        parity_verified = False
    else:
        md5_ok = norm_expected_md5 is None or md5_verified
        sha256_ok = norm_expected_sha256 is None or sha256_verified
        if md5_ok and sha256_ok:
            parity_status = "VERIFIED"
            parity_verified = True
        else:
            parity_status = "MISMATCH"
            parity_verified = False

    return ChecksumVerificationResult(
        file_path=str(file_path),
        size_bytes=size_bytes,
        md5=actual_md5,
        sha256=actual_sha256,
        expected_md5=norm_expected_md5,
        expected_sha256=norm_expected_sha256,
        expected_checksum_provided=expected_provided,
        md5_verified=md5_verified,
        sha256_verified=sha256_verified,
        upstream_parity_status=parity_status,
        upstream_parity_verified=parity_verified,
        local_integrity_digest_recorded=True,
        passed=parity_verified,
    )


def _check_archive_member_path(name: str) -> list[str]:
    issues: list[str] = []
    if "\x00" in name:
        issues.append(f"null_byte_member:{name!r}")
    if name.startswith("\\\\") or name.startswith("//"):
        issues.append(f"unc_path_member:{name}")
    normalized = name.replace("\\", "/")
    if normalized.startswith("/") or (len(normalized) >= 2 and normalized[1] == ":"):
        issues.append(f"path_traversal:{name}")
    parts = [p for p in normalized.split("/") if p]
    if ".." in parts:
        issues.append(f"path_traversal:{name}")
    for part in parts:
        stem = part.split(".")[0].upper()
        if stem in WINDOWS_RESERVED_DEVICE_NAMES:
            issues.append(f"windows_reserved_name:{name}")
            break
        if part.endswith(" ") or part.endswith("."):
            issues.append(f"windows_trailing_char:{name}")
            break
    if not normalized.endswith("/"):
        ext = Path(normalized).suffix.lower()
        if ext in SUSPICIOUS_ARCHIVE_EXTENSIONS:
            issues.append(f"suspicious_file_type:{name}:{ext}")
    return issues


def validate_zip_archive_safety(
    zip_path: Path,
    *,
    max_uncompressed_bytes: int = MAX_ARCHIVE_UNCOMPRESSED_BYTES,
    max_members: int = MAX_ARCHIVE_MEMBER_COUNT,
    max_ratio: float = MAX_ARCHIVE_COMPRESSION_RATIO,
) -> ArchiveSafetyReport:
    """Inspect a ZIP archive fail-closed BEFORE any decompression occurs.

    Aborts early if member count, declared uncompressed bytes, compression ratio,
    path traversal, Windows edge cases, duplicate names, suspicious file types,
    or symlink checks fail. When pre-checks pass, verifies member CRCs using bounded
    streaming decompression so spoofed ZIP headers cannot trigger unbounded expansion.
    """
    violations: list[str] = []
    members: list[str] = []
    seen_normalized: set[str] = set()
    total_compressed = 0
    total_uncompressed = 0
    actual_decompressed = 0
    worst_ratio = 0.0
    early_aborted = False
    decompression_checked = False

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            infos = zf.infolist()
            if len(infos) > max_members:
                violations.append(f"member_count_exceeded:{len(infos)}>{max_members}")

            for info in infos:
                name = info.filename
                members.append(name)
                norm_key = name.replace("\\", "/").lower()
                if norm_key in seen_normalized:
                    violations.append(f"duplicate_member:{name}")
                else:
                    seen_normalized.add(norm_key)

                violations.extend(_check_archive_member_path(name))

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
                elif info.file_size > 0:
                    violations.append(f"zero_compressed_size_nonzero_payload:{name}")

            if total_uncompressed > max_uncompressed_bytes:
                violations.append(
                    f"uncompressed_size_exceeded:{total_uncompressed}>{max_uncompressed_bytes}"
                )

            # Fail-closed early abort: NEVER decompress if any metadata/security check failed.
            if violations:
                early_aborted = True
            else:
                decompression_checked = True
                for info in infos:
                    if info.is_dir():
                        continue
                    member_read = 0
                    try:
                        with zf.open(info, "r") as member_stream:
                            while True:
                                chunk = member_stream.read(STREAM_READ_CHUNK_BYTES)
                                if not chunk:
                                    break
                                member_read += len(chunk)
                                actual_decompressed += len(chunk)
                                if actual_decompressed > max_uncompressed_bytes:
                                    violations.append(
                                        f"actual_decompressed_size_exceeded:{actual_decompressed}>{max_uncompressed_bytes}"
                                    )
                                    early_aborted = True
                                    break
                                if (
                                    info.compress_size > 0
                                    and member_read > 1024 * 1024
                                    and (member_read / info.compress_size) > max_ratio
                                ):
                                    violations.append(
                                        f"actual_compression_ratio_exceeded:{info.filename}"
                                    )
                                    early_aborted = True
                                    break
                    except (zipfile.BadZipFile, RuntimeError, OSError) as exc:
                        violations.append(
                            f"corrupt_member:{info.filename}:{type(exc).__name__}"
                        )
                        break
                    if early_aborted:
                        break
    except (zipfile.BadZipFile, OSError) as exc:
        violations.append(f"bad_zip:{type(exc).__name__}")
        early_aborted = True

    return ArchiveSafetyReport(
        archive_path=str(zip_path),
        is_safe=len(violations) == 0,
        member_count=len(members),
        total_compressed_bytes=total_compressed,
        total_uncompressed_bytes=total_uncompressed,
        actual_decompressed_bytes=actual_decompressed,
        max_compression_ratio=round(worst_ratio, 2),
        early_aborted=early_aborted,
        decompression_checked=decompression_checked,
        violations=tuple(violations),
        members=tuple(members),
    )


def _iter_coords(geom: BaseGeometry) -> list[tuple[float, float]]:
    coords: list[tuple[float, float]] = []
    if geom.is_empty:
        return coords
    gtype = geom.geom_type
    if gtype == "Point":
        coords.append((float(geom.x), float(geom.y)))
    elif gtype in {"LineString", "LinearRing"}:
        coords.extend((float(c[0]), float(c[1])) for c in geom.coords)
    elif gtype == "Polygon":
        coords.extend((float(c[0]), float(c[1])) for c in geom.exterior.coords)
        for interior in geom.interiors:
            coords.extend((float(c[0]), float(c[1])) for c in interior.coords)
    elif hasattr(geom, "geoms"):
        for sub in geom.geoms:
            coords.extend(_iter_coords(sub))
    return coords


def _has_finite_coords(geom: BaseGeometry) -> bool:
    for x, y in _iter_coords(geom):
        if not (math.isfinite(x) and math.isfinite(y)):
            return False
    return True


def _within_wgs84_bounds(geom: BaseGeometry) -> bool:
    for lon, lat in _iter_coords(geom):
        if not (-180.0 <= lon <= 180.0 and -90.0 <= lat <= 90.0):
            return False
    return True


def _count_polygon_holes(geom: BaseGeometry) -> int:
    if geom.geom_type == "Polygon":
        return len(geom.interiors)
    if geom.geom_type == "MultiPolygon":
        return sum(len(p.interiors) for p in geom.geoms)
    return 0


def _orient_polygonal(geom: BaseGeometry) -> tuple[BaseGeometry, bool]:
    if geom.geom_type == "Polygon":
        oriented = orient(geom, sign=1.0)
        return oriented, oriented.wkb != geom.wkb
    if geom.geom_type == "MultiPolygon":
        oriented = MultiPolygon([orient(p, sign=1.0) for p in geom.geoms])
        return oriented, oriented.wkb != geom.wkb
    return geom, False


def _geodesic_area_km2(geom_wgs84: BaseGeometry) -> float | None:
    if geom_wgs84.is_empty:
        return None
    if geom_wgs84.geom_type not in POLYGONAL_TYPES:
        return None
    area_m2, _ = WGS84_GEOD.geometry_area_perimeter(geom_wgs84)
    return round(abs(float(area_m2)) / 1_000_000.0, 9)


def _extract_polygonal_from_collection(
    gc: GeometryCollection,
) -> tuple[BaseGeometry | None, tuple[str, ...]]:
    polygons: list[Polygon] = []
    dropped: list[str] = []

    def _collect(g: BaseGeometry) -> None:
        if g.is_empty:
            dropped.append(f"Empty:{g.geom_type}")
        elif g.geom_type == "Polygon":
            polygons.append(g)
        elif g.geom_type == "MultiPolygon":
            polygons.extend(list(g.geoms))
        elif g.geom_type == "GeometryCollection":
            for child in g.geoms:
                _collect(child)
        else:
            dropped.append(g.geom_type)

    _collect(gc)
    if not polygons:
        return None, tuple(dropped)
    extracted: BaseGeometry = (
        polygons[0] if len(polygons) == 1 else MultiPolygon(polygons)
    )
    return extracted, tuple(dropped)


def _quarantine_record(
    *,
    geometry_id: str,
    geometry_role: GeometryRole,
    geometry_precision: GeometryPrecision,
    source_crs: str,
    geom_type_before: str,
    geom_type_after: str,
    before_sha256: str,
    after_sha256: str,
    wkt_wgs84: str,
    reason: str,
    repair_method: str | None = None,
    dropped_types: tuple[str, ...] = (),
    area_km2: float | None = None,
    area_diff_km2: float = 0.0,
    relative_area_diff: float = 0.0,
) -> NormalizedGeometryRecord:
    return NormalizedGeometryRecord(
        geometry_id=geometry_id,
        geometry_role=geometry_role,
        geometry_precision=geometry_precision,
        source_crs=source_crs,
        geometry_type_before=geom_type_before,
        geometry_type_after=geom_type_after,
        before_repair_sha256=before_sha256,
        after_repair_sha256=after_sha256,
        was_repaired=False,
        repair_method=repair_method,
        dropped_component_count=len(dropped_types),
        dropped_component_types=dropped_types,
        area_km2_geodesic=area_km2,
        area_diff_km2=area_diff_km2,
        relative_area_diff=relative_area_diff,
        wkt_wgs84=wkt_wgs84,
        quarantined=True,
        quarantine_reason=reason,
    )


def normalize_inventory_geometry(
    *,
    geometry_id: str,
    geom_input: BaseGeometry | dict[str, Any],
    source_crs: str,
    geometry_role: GeometryRole,
    geometry_precision: GeometryPrecision,
    allow_polygonal_extraction: bool = True,
    max_repair_relative_area_diff: float = DEFAULT_MAX_REPAIR_RELATIVE_AREA_DIFF,
) -> NormalizedGeometryRecord:
    """Normalize a geometry to EPSG:4326 with strict scientific role/type & repair policy."""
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
    geom_type_before = geom.geom_type

    if geom.is_empty:
        empty_hash = hashlib.sha256(b"EMPTY_GEOMETRY").hexdigest()
        return _quarantine_record(
            geometry_id=geometry_id,
            geometry_role=geometry_role,
            geometry_precision=geometry_precision,
            source_crs=source_crs,
            geom_type_before=geom_type_before,
            geom_type_after="GeometryCollection",
            before_sha256=empty_hash,
            after_sha256=empty_hash,
            wkt_wgs84="GEOMETRYCOLLECTION EMPTY",
            reason="EMPTY_GEOMETRY",
        )

    if not _has_finite_coords(geom):
        non_finite_hash = hashlib.sha256(b"NON_FINITE_COORDINATES").hexdigest()
        return _quarantine_record(
            geometry_id=geometry_id,
            geometry_role=geometry_role,
            geometry_precision=geometry_precision,
            source_crs=source_crs,
            geom_type_before=geom_type_before,
            geom_type_after=geom_type_before,
            before_sha256=non_finite_hash,
            after_sha256=non_finite_hash,
            wkt_wgs84="GEOMETRYCOLLECTION EMPTY",
            reason="NON_FINITE_COORDINATES",
        )

    # Strict role vs geometry type enforcement BEFORE reprojection
    if geometry_role.value in POINT_ROLES and geom_type_before not in POINT_TYPES:
        raise ValueError(
            "APPROXIMATE_POINT role must remain a Point/MultiPoint; never buffer points into polygons"
        )

    requires_polygon = (
        geometry_role.value in POLYGONAL_ROLES
        or geometry_precision == GeometryPrecision.EXACT_FOOTPRINT
    )
    if requires_polygon and geom_type_before not in POLYGONAL_TYPES:
        if geom_type_before in POINT_TYPES:
            raise ValueError(
                "Point geometries cannot be classified as polygonal footprint or EXACT_FOOTPRINT"
            )
        raw_hash = hashlib.sha256(geom.wkb).hexdigest()
        return _quarantine_record(
            geometry_id=geometry_id,
            geometry_role=geometry_role,
            geometry_precision=geometry_precision,
            source_crs=source_crs,
            geom_type_before=geom_type_before,
            geom_type_after=geom_type_before,
            before_sha256=raw_hash,
            after_sha256=raw_hash,
            wkt_wgs84=geom.wkt,
            reason=f"INVALID_GEOMETRY_TYPE_FOR_ROLE:{geom_type_before}",
        )

    src = CRS.from_user_input(source_crs)
    dst = CRS.from_epsg(4326)
    if src != dst:
        transformer = Transformer.from_crs(src, dst, always_xy=True)
        geom_wgs84 = shapely_transform(transformer.transform, geom)
    else:
        geom_wgs84 = geom

    if not _has_finite_coords(geom_wgs84):
        nf_hash = hashlib.sha256(b"NON_FINITE_AFTER_REPROJECTION").hexdigest()
        return _quarantine_record(
            geometry_id=geometry_id,
            geometry_role=geometry_role,
            geometry_precision=geometry_precision,
            source_crs=source_crs,
            geom_type_before=geom_type_before,
            geom_type_after=geom_wgs84.geom_type,
            before_sha256=nf_hash,
            after_sha256=nf_hash,
            wkt_wgs84="GEOMETRYCOLLECTION EMPTY",
            reason="NON_FINITE_AFTER_REPROJECTION",
        )

    before_sha256 = hashlib.sha256(geom_wgs84.wkb).hexdigest()

    if not _within_wgs84_bounds(geom_wgs84):
        return _quarantine_record(
            geometry_id=geometry_id,
            geometry_role=geometry_role,
            geometry_precision=geometry_precision,
            source_crs=source_crs,
            geom_type_before=geom_type_before,
            geom_type_after=geom_wgs84.geom_type,
            before_sha256=before_sha256,
            after_sha256=before_sha256,
            wkt_wgs84=geom_wgs84.wkt,
            reason="OUT_OF_WGS84_BOUNDS",
        )

    before_area = _geodesic_area_km2(geom_wgs84)
    was_repaired = False
    repair_method: str | None = None
    dropped_types: tuple[str, ...] = ()
    repaired_geom = geom_wgs84

    if not geom_wgs84.is_valid:
        repaired_geom = make_valid(geom_wgs84)
        was_repaired = True
        repair_method = "shapely.validation.make_valid"

        if not repaired_geom.is_valid or repaired_geom.is_empty:
            return _quarantine_record(
                geometry_id=geometry_id,
                geometry_role=geometry_role,
                geometry_precision=geometry_precision,
                source_crs=source_crs,
                geom_type_before=geom_type_before,
                geom_type_after=repaired_geom.geom_type,
                before_sha256=before_sha256,
                after_sha256=before_sha256,
                wkt_wgs84=geom_wgs84.wkt,
                reason="UNREPAIRABLE_INVALID_GEOMETRY",
                repair_method=repair_method,
            )

        if requires_polygon and repaired_geom.geom_type == "GeometryCollection":
            if not allow_polygonal_extraction:
                return _quarantine_record(
                    geometry_id=geometry_id,
                    geometry_role=geometry_role,
                    geometry_precision=geometry_precision,
                    source_crs=source_crs,
                    geom_type_before=geom_type_before,
                    geom_type_after=repaired_geom.geom_type,
                    before_sha256=before_sha256,
                    after_sha256=hashlib.sha256(repaired_geom.wkb).hexdigest(),
                    wkt_wgs84=geom_wgs84.wkt,
                    reason="REPAIR_PRODUCED_GEOMETRY_COLLECTION",
                    repair_method=repair_method,
                )
            extracted, dropped_types = _extract_polygonal_from_collection(repaired_geom)
            if extracted is None or extracted.is_empty or not extracted.is_valid:
                return _quarantine_record(
                    geometry_id=geometry_id,
                    geometry_role=geometry_role,
                    geometry_precision=geometry_precision,
                    source_crs=source_crs,
                    geom_type_before=geom_type_before,
                    geom_type_after=repaired_geom.geom_type,
                    before_sha256=before_sha256,
                    after_sha256=before_sha256,
                    wkt_wgs84=geom_wgs84.wkt,
                    reason="REPAIR_COLLAPSED_TO_NON_POLYGONAL",
                    repair_method="shapely.validation.make_valid+extract_polygonal_components",
                    dropped_types=dropped_types,
                )
            repaired_geom = extracted
            repair_method = "shapely.validation.make_valid+extract_polygonal_components"

        if requires_polygon and repaired_geom.geom_type not in POLYGONAL_TYPES:
            return _quarantine_record(
                geometry_id=geometry_id,
                geometry_role=geometry_role,
                geometry_precision=geometry_precision,
                source_crs=source_crs,
                geom_type_before=geom_type_before,
                geom_type_after=repaired_geom.geom_type,
                before_sha256=before_sha256,
                after_sha256=hashlib.sha256(repaired_geom.wkb).hexdigest(),
                wkt_wgs84=geom_wgs84.wkt,
                reason=f"REPAIR_COLLAPSED_TO_NON_POLYGONAL:{repaired_geom.geom_type}",
                repair_method=repair_method,
            )

    ring_orientation_normalized = False
    if requires_polygon:
        repaired_geom, ring_orientation_normalized = _orient_polygonal(repaired_geom)

    after_sha256 = hashlib.sha256(repaired_geom.wkb).hexdigest()
    after_area = _geodesic_area_km2(repaired_geom)

    if requires_polygon and (after_area is None or after_area <= 0.0):
        return _quarantine_record(
            geometry_id=geometry_id,
            geometry_role=geometry_role,
            geometry_precision=geometry_precision,
            source_crs=source_crs,
            geom_type_before=geom_type_before,
            geom_type_after=repaired_geom.geom_type,
            before_sha256=before_sha256,
            after_sha256=after_sha256,
            wkt_wgs84=repaired_geom.wkt,
            reason="NON_POSITIVE_GEODESIC_AREA",
            repair_method=repair_method,
            dropped_types=dropped_types,
            area_km2=after_area,
        )

    area_diff = (
        round(abs(after_area - before_area), 9)
        if (before_area is not None and after_area is not None)
        else 0.0
    )
    rel_area_diff = (
        round(area_diff / before_area, 6)
        if (before_area is not None and before_area > 0.0)
        else 0.0
    )

    if (
        was_repaired
        and requires_polygon
        and rel_area_diff > max_repair_relative_area_diff
    ):
        return _quarantine_record(
            geometry_id=geometry_id,
            geometry_role=geometry_role,
            geometry_precision=geometry_precision,
            source_crs=source_crs,
            geom_type_before=geom_type_before,
            geom_type_after=repaired_geom.geom_type,
            before_sha256=before_sha256,
            after_sha256=after_sha256,
            wkt_wgs84=repaired_geom.wkt,
            reason=f"REPAIR_AREA_POLICY_EXCEEDED:{rel_area_diff:.4f}>{max_repair_relative_area_diff:.4f}",
            repair_method=repair_method,
            dropped_types=dropped_types,
            area_km2=after_area,
            area_diff_km2=area_diff,
            relative_area_diff=rel_area_diff,
        )

    return NormalizedGeometryRecord(
        geometry_id=geometry_id,
        geometry_role=geometry_role,
        geometry_precision=geometry_precision,
        source_crs=source_crs,
        geometry_type_before=geom_type_before,
        geometry_type_after=repaired_geom.geom_type,
        before_repair_sha256=before_sha256,
        after_repair_sha256=after_sha256,
        was_repaired=was_repaired,
        repair_method=repair_method,
        dropped_component_count=len(dropped_types),
        dropped_component_types=dropped_types,
        hole_count=_count_polygon_holes(repaired_geom),
        ring_orientation_normalized=ring_orientation_normalized,
        area_km2_geodesic=after_area,
        area_diff_km2=area_diff,
        relative_area_diff=rel_area_diff,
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
    """Idempotently persist an LS-2 historical inventory bundle into an isolated PostGIS DB.

    Enforces fail-closed dataset/revision ownership and source registry license consistency
    before inserting any rows.
    """
    rev_row = (
        (
            await conn.execute(
                text(
                    """
                    SELECT
                        sr.dataset_id,
                        sr.license_status,
                        sr.production_ingestion_eligible,
                        sr.redistribution_eligible,
                        rev.dataset_id AS rev_dataset_id
                    FROM landslide.landslide_source_revisions rev
                    JOIN landslide.landslide_source_registry sr
                      ON sr.dataset_id = rev.dataset_id
                    WHERE rev.revision_id = CAST(:rev_id AS uuid)
                    """
                ),
                {"rev_id": source_revision_id},
            )
        )
        .mappings()
        .first()
    )
    if rev_row is None:
        raise ValueError(
            f"Source revision {source_revision_id} does not exist in landslide_source_revisions"
        )
    if str(rev_row["rev_dataset_id"]) != source_dataset_id:
        raise ValueError(
            f"Source revision {source_revision_id} belongs to dataset "
            f"{rev_row['rev_dataset_id']!r}, not {source_dataset_id!r}"
        )
    if not bool(rev_row["production_ingestion_eligible"]):
        raise ValueError(
            f"Source dataset {source_dataset_id!r} is not production_ingestion_eligible"
        )
    registry_license_status = str(rev_row["license_status"])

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
        rec_license = rec.get("license_status", registry_license_status)
        if rec_license != registry_license_status:
            raise ValueError(
                f"Inventory record {rec['record_id']!r} license_status {rec_license!r} "
                f"contradicts source registry license_status {registry_license_status!r}"
            )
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
                "license_status": rec_license,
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
                    directly_valid_count, repair_completed_count, repair_pending_count,
                    quarantine_reasons
                ) VALUES (
                    :quality_id, :source_dataset_id, CAST(:source_revision_id AS uuid),
                    :check_name, :status, :acquired_count, :parsed_count,
                    :accepted_count, :rejected_count, :excluded_count, :unresolved_count,
                    :directly_valid_count, :repair_completed_count, :repair_pending_count,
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
                "directly_valid_count": dq.directly_valid_count,
                "repair_completed_count": dq.repair_completed_count,
                "repair_pending_count": dq.repair_pending_count,
                "quarantine_reasons": json.dumps(dq.quarantine_reasons),
            },
        )
        counts["quality_checks"] += 1

    return counts
