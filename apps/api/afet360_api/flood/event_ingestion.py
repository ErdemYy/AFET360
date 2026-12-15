"""Adapter-based normalization, real Q09/Q10 QA, evidence insertion, and safe PostGIS ingestion for FL-2R/FL-2A/FL-2B.

Hardened production defaults:
- Dry-run is default; DB writes require explicit `commit=True`.
- Production promotion requires explicit `allow_production_ingest=True` AND verified source license/status.
- Sources with `RESTRICTED`, `UNAVAILABLE`, `AUTH_REQUIRED`, `LICENSE_REVIEW_REQUIRED`, or `NOT_ACQUIRED`
  fail closed for production ingestion.
- Q09 performs real batch + PostgreSQL candidate deduplication (never reports PASS when unassessed).
- Q10 performs real cross-source conflict detection (dates, event_type, geometry, impacts; NULL != conflict).
- `evidence_items` are idempotently persisted to `flood.flood_event_evidence` (metadata/URL/DOI only).
"""

from __future__ import annotations

import csv
import hashlib
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from shapely import make_valid, wkb as shapely_wkb  # type: ignore[import-untyped]
from shapely.geometry import shape  # type: ignore[import-untyped]
from shapely.geometry.base import BaseGeometry  # type: ignore[import-untyped]
from sqlalchemy import Connection, Engine, text

from .event_contracts import (
    ALLOWED_PRODUCTION_INGEST_STATUSES,
    BLOCKED_PRODUCTION_INGEST_STATUSES,
    HISTORICAL_FLOOD_DATA_SOURCES,
    HISTORICAL_SOURCE_BY_ID,
    ConflictAssessmentStatus,
    DedupComparisonStatus,
    DuplicateMatchDecision,
    FloodEventStatus,
    FloodEventType,
    GeometryRole,
    RawEventImpact,
    RawHistoricalFloodRecord,
    SpatialPrecision,
    TimePrecision,
    VerificationStatus,
)
from .provinces_ref import PROVINCE_REF_BY_CODE


# ---------------------------------------------------------------------------
# 1. Source Adapters (CSV, JSON, GeoJSON — local verified inputs only)
# ---------------------------------------------------------------------------


class FloodEventSourceAdapter(ABC):
    """Abstract adapter interface; each historical source implements its own adapter."""

    source_id: str

    @abstractmethod
    def load_records(self, path: Path) -> list[RawHistoricalFloodRecord]:
        """Parse verified local source input into RawHistoricalFloodRecord items."""


class JsonFloodEventAdapter(FloodEventSourceAdapter):
    def __init__(self, source_id: str) -> None:
        self.source_id = source_id

    def load_records(self, path: Path) -> list[RawHistoricalFloodRecord]:
        raw = json.loads(path.read_text(encoding="utf-8"))
        items = raw.get("events", raw) if isinstance(raw, dict) else raw
        out: list[RawHistoricalFloodRecord] = []
        for item in items:
            # Never blindly trust raw JSON `is_production=True`; default safe False
            cleaned = dict(item)
            cleaned["source_id"] = self.source_id
            cleaned["is_production"] = False
            out.append(RawHistoricalFloodRecord.model_validate(cleaned))
        return out


class CsvFloodEventAdapter(FloodEventSourceAdapter):
    def __init__(self, source_id: str) -> None:
        self.source_id = source_id

    def load_records(self, path: Path) -> list[RawHistoricalFloodRecord]:
        records: list[RawHistoricalFloodRecord] = []
        with path.open("r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                provs = [
                    p.strip().zfill(2)
                    for p in (row.get("province_codes") or "").split(";")
                    if p.strip()
                ]
                basins = [
                    b.strip().zfill(2)
                    for b in (row.get("official_basin_codes") or "").split(";")
                    if b.strip()
                ]
                is_syn = str(row.get("is_synthetic", "")).lower() == "true"
                # Never trust a CSV boolean to auto-promote to production!
                records.append(
                    RawHistoricalFloodRecord(
                        source_id=self.source_id,
                        source_event_id=row["source_event_id"].strip(),
                        event_name=row["event_name"].strip(),
                        event_type=FloodEventType(
                            (row.get("event_type") or "UNKNOWN").strip()
                        ),
                        start_time=datetime.fromisoformat(row["start_time"])
                        if row.get("start_time")
                        else None,
                        end_time=datetime.fromisoformat(row["end_time"])
                        if row.get("end_time")
                        else None,
                        time_precision=TimePrecision(
                            (row.get("time_precision") or "UNKNOWN").strip()
                        ),
                        spatial_precision=SpatialPrecision(
                            (row.get("spatial_precision") or "UNKNOWN").strip()
                        ),
                        location_description=row.get("location_description") or None,
                        province_codes=provs,
                        official_basin_codes=basins,
                        source_url_or_ref=row.get("source_url_or_ref") or None,
                        license=row.get("license") or None,
                        is_synthetic=is_syn,
                        is_production=False,
                        raw_metadata=dict(row),
                    )
                )
        return records


class GeoJsonFloodEventAdapter(FloodEventSourceAdapter):
    def __init__(self, source_id: str) -> None:
        self.source_id = source_id

    def load_records(self, path: Path) -> list[RawHistoricalFloodRecord]:
        fc = json.loads(path.read_text(encoding="utf-8"))
        out: list[RawHistoricalFloodRecord] = []
        for feat in fc.get("features", []):
            props = dict(feat.get("properties") or {})
            props["source_id"] = self.source_id
            props["is_production"] = False
            out.append(
                RawHistoricalFloodRecord.model_validate(
                    {
                        **props,
                        "geometry_geojson": feat.get("geometry"),
                        "raw_metadata": props,
                    }
                )
            )
        return out


# ---------------------------------------------------------------------------
# 2. Normalizer (Time & Spatial Uncertainty Preserved)
# ---------------------------------------------------------------------------


@dataclass
class NormalizedFloodEvent:
    event_uid: str
    source_id: str
    source_event_id: str
    event_name: str
    event_type: FloodEventType
    event_subtype: str | None
    event_status: FloodEventStatus
    description: str | None
    start_time: datetime | None
    end_time: datetime | None
    time_precision: TimePrecision
    time_zone: str
    time_confidence: str
    severity: str | None
    severity_source: str | None
    spatial_precision: SpatialPrecision
    geometry_source: str | None
    geometry_confidence: str
    location_description: str | None
    location_uncertainty_m: float | None
    original_geometry: BaseGeometry | None
    normalized_geometry: BaseGeometry | None
    province_codes: list[str]
    official_basin_codes: list[str]
    source_url_or_ref: str | None
    published_at: datetime | None
    accessed_at: datetime | None
    source_version: str
    license: str
    raw_metadata: dict[str, Any]
    transformation_history: list[str]
    impacts: list[RawEventImpact]
    evidence_items: list[dict[str, Any]]
    is_synthetic: bool
    is_production: bool
    record_checksum: str
    activation_time: datetime | None = None
    source_last_updated_at: datetime | None = None
    geometry_role: GeometryRole = GeometryRole.UNKNOWN
    trigger_cause_raw: str | None = None
    classification_basis: str = "UNCLASSIFIED"
    classification_confidence: str = "UNKNOWN"
    is_sensitive: bool = False


class FloodEventNormalizer:
    """Normalize raw records without fabricating missing timestamps, geometries, or zeros."""

    def normalize(
        self, raw: RawHistoricalFloodRecord, *, promote_to_production: bool = False
    ) -> NormalizedFloodEvent:
        if raw.is_sensitive:
            raise ValueError(
                f"Sensitive/restricted record {raw.source_event_id!r} excluded fail-closed"
            )
        history: list[str] = []

        start_utc = self._to_utc(raw.start_time, "start_time", history)
        end_utc = self._to_utc(raw.end_time, "end_time", history)
        activation_utc = self._to_utc(raw.activation_time, "activation_time", history)
        last_updated_utc = self._to_utc(
            raw.source_last_updated_at, "source_last_updated_at", history
        )

        time_prec = raw.time_precision
        if start_utc is None and end_utc is None and time_prec != TimePrecision.UNKNOWN:
            time_prec = TimePrecision.UNKNOWN
            history.append(
                "Reset time_precision to UNKNOWN because event start_time and end_time are NULL (activation_time is never substituted)"
            )

        orig_geom: BaseGeometry | None = None
        norm_geom: BaseGeometry | None = None
        if raw.geometry_geojson is not None:
            parsed = shape(raw.geometry_geojson)
            if not parsed.is_empty:
                if parsed.is_valid:
                    orig_geom = parsed
                    norm_geom = parsed
                else:
                    repaired = make_valid(parsed)
                    orig_geom = repaired
                    norm_geom = repaired
                    history.append(
                        "Repaired invalid input geometry via shapely.make_valid"
                    )

        spatial_prec = raw.spatial_precision
        if norm_geom is None and spatial_prec in (
            SpatialPrecision.EXACT_POLYGON,
            SpatialPrecision.EXACT_POINT,
        ):
            spatial_prec = (
                SpatialPrecision.ADMIN_AREA
                if raw.province_codes
                else SpatialPrecision.UNKNOWN
            )
            history.append(
                f"Downgraded spatial_precision from {raw.spatial_precision.value} to {spatial_prec.value} because no geometry was provided"
            )

        date_tag = start_utc.strftime("%Y%m%d") if start_utc else "unknown"
        digest = hashlib.sha256(
            f"{raw.source_id}:{raw.source_event_id}:{raw.is_synthetic}".encode("utf-8")
        ).hexdigest()[:10]
        prefix = "tr-flood-syn" if raw.is_synthetic else "tr-flood"
        event_uid = f"{prefix}-{date_tag}-{digest}"

        src_spec = HISTORICAL_SOURCE_BY_ID.get(raw.source_id)
        effective_license = raw.license or (
            src_spec.license if src_spec else "UNVERIFIED_LICENSE"
        )

        # Synthetic can NEVER be production; non-synthetic requires explicit promote_to_production
        effective_prod = (
            False
            if raw.is_synthetic
            else bool(promote_to_production or raw.is_production)
        )

        checksum_payload = json.dumps(
            {
                "source_id": raw.source_id,
                "source_event_id": raw.source_event_id,
                "event_name": raw.event_name,
                "start_time": start_utc.isoformat() if start_utc else None,
                "end_time": end_utc.isoformat() if end_utc else None,
                "raw_metadata": raw.raw_metadata,
            },
            sort_keys=True,
            default=str,
        )
        rec_checksum = hashlib.sha256(checksum_payload.encode("utf-8")).hexdigest()

        return NormalizedFloodEvent(
            event_uid=event_uid,
            source_id=raw.source_id,
            source_event_id=raw.source_event_id,
            event_name=raw.event_name.strip(),
            event_type=raw.event_type,
            event_subtype=raw.event_subtype,
            event_status=FloodEventStatus.ACTIVE_RECORD,
            description=raw.description,
            start_time=start_utc,
            end_time=end_utc,
            time_precision=time_prec,
            time_zone=raw.time_zone,
            time_confidence=raw.time_confidence,
            severity=raw.severity,
            severity_source=raw.severity_source,
            spatial_precision=spatial_prec,
            geometry_source=raw.geometry_source,
            geometry_confidence=raw.geometry_confidence,
            location_description=raw.location_description,
            location_uncertainty_m=raw.location_uncertainty_m,
            original_geometry=orig_geom,
            normalized_geometry=norm_geom,
            province_codes=sorted(
                {c.strip().zfill(2) for c in raw.province_codes if c.strip()}
            ),
            official_basin_codes=sorted(
                {c.strip().zfill(2) for c in raw.official_basin_codes if c.strip()}
            ),
            source_url_or_ref=raw.source_url_or_ref,
            published_at=self._to_utc(raw.published_at, "published_at", history),
            accessed_at=self._to_utc(raw.accessed_at, "accessed_at", history),
            source_version=raw.source_version,
            license=effective_license,
            raw_metadata=raw.raw_metadata,
            transformation_history=history,
            impacts=list(raw.impacts),
            evidence_items=list(raw.evidence_items),
            is_synthetic=raw.is_synthetic,
            is_production=effective_prod,
            record_checksum=rec_checksum,
            activation_time=activation_utc,
            source_last_updated_at=last_updated_utc,
            geometry_role=raw.geometry_role,
            trigger_cause_raw=raw.trigger_cause_raw,
            classification_basis=raw.classification_basis,
            classification_confidence=raw.classification_confidence,
            is_sensitive=False,
        )

    @staticmethod
    def _to_utc(
        dt: datetime | None, field_name: str, history: list[str]
    ) -> datetime | None:
        if dt is None:
            return None
        if dt.tzinfo is None:
            history.append(f"Assumed UTC timezone for naive {field_name}")
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)


# ---------------------------------------------------------------------------
# 3. Cross-Source Conflict Detector (Real Q10)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SourceConflictDetail:
    field_name: str
    source_a: str
    value_a: Any
    source_b: str
    value_b: Any
    reason: str


@dataclass(frozen=True)
class ConflictReport:
    status: ConflictAssessmentStatus
    conflicts: list[SourceConflictDetail] = field(default_factory=list)


class FloodEventConflictDetector:
    """Real cross-source conflict assessment. Missing (NULL) values are NEVER conflicts."""

    def assess_pair(
        self, a: NormalizedFloodEvent, b: NormalizedFloodEvent
    ) -> ConflictReport:
        if a.source_id == b.source_id:
            return ConflictReport(status=ConflictAssessmentStatus.NOT_APPLICABLE)

        conflicts: list[SourceConflictDetail] = []

        # 1. Start date conflict (> 1 day difference when both present)
        if a.start_time is not None and b.start_time is not None:
            diff_days = abs((a.start_time - b.start_time).total_seconds()) / 86400.0
            if diff_days > 1.0:
                conflicts.append(
                    SourceConflictDetail(
                        field_name="start_time",
                        source_a=a.source_id,
                        value_a=a.start_time.isoformat(),
                        source_b=b.source_id,
                        value_b=b.start_time.isoformat(),
                        reason=f"Reported start dates differ by {diff_days:.2f} days",
                    )
                )

        # 2. Event type conflict (both known and different)
        if (
            a.event_type != FloodEventType.UNKNOWN
            and b.event_type != FloodEventType.UNKNOWN
            and a.event_type != b.event_type
        ):
            conflicts.append(
                SourceConflictDetail(
                    field_name="event_type",
                    source_a=a.source_id,
                    value_a=a.event_type.value,
                    source_b=b.source_id,
                    value_b=b.event_type.value,
                    reason="Sources classify flood mechanism differently",
                )
            )

        # 3. Geometry conflict (both present and spatially disjoint)
        if (
            a.normalized_geometry is not None
            and b.normalized_geometry is not None
            and not a.normalized_geometry.intersects(b.normalized_geometry)
        ):
            conflicts.append(
                SourceConflictDetail(
                    field_name="geometry",
                    source_a=a.source_id,
                    value_a=a.spatial_precision.value,
                    source_b=b.source_id,
                    value_b=b.spatial_precision.value,
                    reason="Reported geometries are spatially disjoint",
                )
            )

        # 4. Impact metric conflicts (same metric_type + unit, both non-NULL, differing values)
        imp_b_map = {
            (i.metric_type, i.unit): i for i in b.impacts if i.metric_value is not None
        }
        for imp_a in a.impacts:
            if imp_a.metric_value is None:
                continue
            imp_b = imp_b_map.get((imp_a.metric_type, imp_a.unit))
            if imp_b is None or imp_b.metric_value is None:
                continue
            if abs(imp_a.metric_value - imp_b.metric_value) > 1e-6:
                conflicts.append(
                    SourceConflictDetail(
                        field_name=f"impact:{imp_a.metric_type.value}",
                        source_a=a.source_id,
                        value_a=imp_a.metric_value,
                        source_b=b.source_id,
                        value_b=imp_b.metric_value,
                        reason=f"Conflicting {imp_a.metric_type.value} ({imp_a.unit}) across sources; both values preserved",
                    )
                )

        if conflicts:
            return ConflictReport(
                status=ConflictAssessmentStatus.CONFLICTS_FOUND,
                conflicts=conflicts,
            )
        return ConflictReport(status=ConflictAssessmentStatus.NO_CONFLICTS_FOUND)


# ---------------------------------------------------------------------------
# 4. Ten-Rule Data Quality Validator (Real Q09 & Q10 — never fake PASS!)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class QualityCheckResult:
    rule_code: str
    passed: bool
    severity: str  # INFO | WARNING | ERROR
    message: str


@dataclass
class ValidationReport:
    checks: list[QualityCheckResult]
    recommended_status: VerificationStatus
    has_blocking_errors: bool


class FloodEventValidator:
    """Evaluates all 10 mandatory FL-2 data quality rules without ever faking Q09/Q10 PASS."""

    def validate(
        self,
        event: NormalizedFloodEvent,
        *,
        dedup_assessed: bool = False,
        dedup_candidate_count: int = 0,
        batch_comparison_status: DedupComparisonStatus | None = None,
        database_comparison_status: DedupComparisonStatus | None = None,
        batch_candidate_count: int = 0,
        database_candidate_count: int = 0,
        conflict_report: ConflictReport | None = None,
        cross_source_confirmed: bool = False,
    ) -> ValidationReport:
        checks: list[QualityCheckResult] = []
        now = datetime.now(timezone.utc)

        # Q01: Source ID registered
        src_spec = HISTORICAL_SOURCE_BY_ID.get(event.source_id)
        src_ok = src_spec is not None
        checks.append(
            QualityCheckResult(
                "Q01_SOURCE_ID_PRESENT",
                src_ok,
                "ERROR" if not src_ok else "INFO",
                "Source ID registered in FL-2 registry"
                if src_ok
                else f"Unregistered or missing source_id: {event.source_id!r}",
            )
        )

        # Q02: Event time plausible
        time_plausible = True
        time_msg = "Event timestamps plausible or explicitly NULL"
        for label, dt in (
            ("start_time", event.start_time),
            ("end_time", event.end_time),
        ):
            if dt is not None and (dt.year < 1900 or dt > now):
                time_plausible = False
                time_msg = f"Implausible {label}: {dt.isoformat()}"
                break
        checks.append(
            QualityCheckResult(
                "Q02_EVENT_TIME_PLAUSIBLE",
                time_plausible,
                "ERROR" if not time_plausible else "INFO",
                time_msg,
            )
        )

        # Q03: End time >= start time
        order_ok = (
            event.start_time is None
            or event.end_time is None
            or event.end_time >= event.start_time
        )
        checks.append(
            QualityCheckResult(
                "Q03_END_TIME_AFTER_START",
                order_ok,
                "ERROR" if not order_ok else "INFO",
                "Chronological order valid"
                if order_ok
                else "end_time precedes start_time",
            )
        )

        # Q04: Geometry valid
        geom_ok = event.normalized_geometry is None or bool(
            event.normalized_geometry.is_valid
        )
        checks.append(
            QualityCheckResult(
                "Q04_GEOMETRY_VALID",
                geom_ok,
                "ERROR" if not geom_ok else "INFO",
                "Geometry valid or explicitly absent"
                if geom_ok
                else "Invalid geometry",
            )
        )

        # Q05: SRID 4326 bounds
        srid_ok = True
        if event.normalized_geometry is not None:
            minx, miny, maxx, maxy = event.normalized_geometry.bounds
            srid_ok = -180.0 <= minx <= maxx <= 180.0 and -90.0 <= miny <= maxy <= 90.0
        checks.append(
            QualityCheckResult(
                "Q05_SRID_4326",
                srid_ok,
                "ERROR" if not srid_ok else "INFO",
                "WGS84 SRID 4326 bounds valid"
                if srid_ok
                else "Geometry coordinates outside WGS84 SRID 4326 range",
            )
        )

        # Q06: Geographic relation verifiable
        bad_provs = [c for c in event.province_codes if c not in PROVINCE_REF_BY_CODE]
        geo_rel_ok = not bad_provs and (
            bool(event.province_codes)
            or bool(event.official_basin_codes)
            or event.normalized_geometry is not None
        )
        checks.append(
            QualityCheckResult(
                "Q06_GEO_RELATION_VERIFIABLE",
                geo_rel_ok,
                "WARNING" if not geo_rel_ok else "INFO",
                "Geographic relation verifiable"
                if geo_rel_ok
                else f"Missing or invalid geographic reference (bad_provinces={bad_provs})",
            )
        )

        # Q07: Source license defined & not blocked for production
        lic_blocked = bool(
            src_spec
            and event.is_production
            and src_spec.ingestion_status in BLOCKED_PRODUCTION_INGEST_STATUSES
        )
        lic_ok = (
            bool(event.license)
            and event.license != "UNVERIFIED_LICENSE"
            and not lic_blocked
        )
        checks.append(
            QualityCheckResult(
                "Q07_SOURCE_LICENSE_DEFINED",
                lic_ok,
                "ERROR" if lic_blocked else ("WARNING" if not lic_ok else "INFO"),
                f"License & ingestion policy verified ({event.license})"
                if lic_ok
                else (
                    f"Source blocked for production ingestion (status={src_spec.ingestion_status.value})"
                    if lic_blocked and src_spec
                    else "Source license unverified"
                ),
            )
        )

        # Q08: Impact NULL semantics
        impact_ok = all(
            imp.metric_value is None
            or imp.metric_value > 0
            or imp.explicit_zero_confirmed
            for imp in event.impacts
        )
        checks.append(
            QualityCheckResult(
                "Q08_IMPACT_NULL_SEMANTICS",
                impact_ok,
                "ERROR" if not impact_ok else "INFO",
                "Impact NULL vs explicit-zero semantics valid"
                if impact_ok
                else "Unconfirmed zero impact value detected",
            )
        )

        # Q09: Real deduplication check with explicit batch vs DB separation (NEVER PASS when NOT_ASSESSED!)
        eff_batch_status = batch_comparison_status or (
            DedupComparisonStatus.ASSESSED
            if dedup_assessed
            else DedupComparisonStatus.NOT_ASSESSED
        )
        eff_db_status = database_comparison_status or (
            DedupComparisonStatus.NOT_ASSESSED
            if not dedup_assessed
            else DedupComparisonStatus.NOT_RUN
        )
        q09_passed = (
            eff_batch_status == DedupComparisonStatus.ASSESSED
            or eff_db_status == DedupComparisonStatus.ASSESSED
        )
        if q09_passed:
            b_cnt = batch_candidate_count or dedup_candidate_count
            q09_msg = (
                f"batch={eff_batch_status.value} ({b_cnt} candidates), "
                f"database={eff_db_status.value} ({database_candidate_count} candidates)"
            )
        else:
            q09_msg = (
                f"NOT_ASSESSED: batch={eff_batch_status.value}, "
                f"database={eff_db_status.value}"
            )
        checks.append(
            QualityCheckResult(
                "Q09_DEDUP_CHECK_PERFORMED",
                q09_passed,
                "INFO" if q09_passed else "WARNING",
                q09_msg,
            )
        )

        # Q10: Real cross-source conflict check (NEVER NO_CONFLICTS_FOUND when NOT_ASSESSED!)
        eff_conflict = conflict_report or ConflictReport(
            status=ConflictAssessmentStatus.NOT_ASSESSED
        )
        if eff_conflict.status == ConflictAssessmentStatus.NOT_ASSESSED:
            q10_pass = False
            q10_sev = "WARNING"
            q10_msg = "NOT_ASSESSED: cross-source conflict comparison was not executed"
        elif eff_conflict.status == ConflictAssessmentStatus.NOT_APPLICABLE:
            q10_pass = True
            q10_sev = "INFO"
            q10_msg = "NOT_APPLICABLE: single-source event (no peer source record)"
        elif eff_conflict.status == ConflictAssessmentStatus.NO_CONFLICTS_FOUND:
            q10_pass = True
            q10_sev = "INFO"
            q10_msg = "NO_CONFLICTS_FOUND: cross-source attributes consistent"
        else:
            q10_pass = False
            q10_sev = "WARNING"
            summary_fields = ", ".join(c.field_name for c in eff_conflict.conflicts)
            q10_msg = (
                f"CONFLICTS_FOUND ({len(eff_conflict.conflicts)}): {summary_fields}"
            )
        checks.append(
            QualityCheckResult(
                "Q10_CROSS_SOURCE_CONFLICT_CHECK", q10_pass, q10_sev, q10_msg
            )
        )

        has_errors = any(not c.passed and c.severity == "ERROR" for c in checks)
        if has_errors:
            status = VerificationStatus.REJECTED
        elif eff_conflict.status == ConflictAssessmentStatus.CONFLICTS_FOUND:
            status = VerificationStatus.CONFLICTING
        elif cross_source_confirmed:
            status = VerificationStatus.CROSS_SOURCE_VERIFIED
        elif src_ok and geo_rel_ok and lic_ok and dedup_assessed:
            status = VerificationStatus.SOURCE_VERIFIED
        else:
            status = VerificationStatus.NEEDS_REVIEW

        return ValidationReport(
            checks=checks,
            recommended_status=status,
            has_blocking_errors=has_errors,
        )


# ---------------------------------------------------------------------------
# 5. Conservative Deduplicator
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DuplicateAssessment:
    decision: DuplicateMatchDecision
    match_score: float
    evidence_factors: dict[str, Any]


class FloodEventDeduplicator:
    """Conservative multi-factor deduplication avoiding false merges across distinct flood days."""

    def compare(
        self, a: NormalizedFloodEvent, b: NormalizedFloodEvent
    ) -> DuplicateAssessment:
        factors: dict[str, Any] = {}

        if a.source_id == b.source_id and a.source_event_id == b.source_event_id:
            return DuplicateAssessment(
                decision=DuplicateMatchDecision.CONFIRMED_DUPLICATE,
                match_score=1.0,
                evidence_factors={"exact_source_event_id_match": True},
            )

        day_diff: float | None = None
        temporal_proxy_used = False
        if a.start_time is not None and b.start_time is not None:
            day_diff = abs((a.start_time - b.start_time).total_seconds()) / 86400.0
            factors["start_time_diff_days"] = round(day_diff, 3)
        else:
            # Non-authoritative fallback check using activation_time ONLY for MANUAL_REVIEW flagging
            t_a = a.start_time or a.activation_time
            t_b = b.start_time or b.activation_time
            if t_a is not None and t_b is not None:
                proxy_diff = abs((t_a - t_b).total_seconds()) / 86400.0
                factors["activation_time_proxy_diff_days"] = round(proxy_diff, 3)
                if proxy_diff > 7.0:
                    return DuplicateAssessment(
                        decision=DuplicateMatchDecision.DISTINCT_EVENT,
                        match_score=0.05,
                        evidence_factors={
                            **factors,
                            "reason": "activation_time_proxy_gap_gt_7_days",
                        },
                    )
                temporal_proxy_used = True
                day_diff = proxy_diff

        if day_diff is not None and not temporal_proxy_used and day_diff > 3.0:
            return DuplicateAssessment(
                decision=DuplicateMatchDecision.DISTINCT_EVENT,
                match_score=0.05,
                evidence_factors={**factors, "reason": "temporal_gap_gt_3_days"},
            )

        shared_provinces = sorted(set(a.province_codes) & set(b.province_codes))
        shared_basins = sorted(
            set(a.official_basin_codes) & set(b.official_basin_codes)
        )
        geom_intersects = False
        if a.normalized_geometry is not None and b.normalized_geometry is not None:
            geom_intersects = bool(
                a.normalized_geometry.intersects(b.normalized_geometry)
            )
        same_type = (
            a.event_type == b.event_type and a.event_type != FloodEventType.UNKNOWN
        )
        cross_ref = a.source_event_id in str(
            b.raw_metadata
        ) or b.source_event_id in str(a.raw_metadata)
        factors.update(
            {
                "shared_provinces": shared_provinces,
                "shared_basins": shared_basins,
                "geom_intersects": geom_intersects,
                "same_event_type": same_type,
                "cross_reference_found": cross_ref,
            }
        )

        if not (shared_provinces or shared_basins or geom_intersects or cross_ref):
            return DuplicateAssessment(
                decision=DuplicateMatchDecision.DISTINCT_EVENT,
                match_score=0.1,
                evidence_factors={**factors, "reason": "no_spatial_or_admin_overlap"},
            )

        if temporal_proxy_used:
            # Activation time is NEVER authoritative event start time -> never auto-merge!
            return DuplicateAssessment(
                decision=DuplicateMatchDecision.MANUAL_REVIEW,
                match_score=0.50,
                evidence_factors={
                    **factors,
                    "temporal_signal": "activation_time_proxy_manual_review_only",
                    "reason": "spatial_overlap_with_activation_time_proxy_requires_manual_review",
                },
            )

        if day_diff is not None and day_diff > 1.0 and not cross_ref:
            return DuplicateAssessment(
                decision=DuplicateMatchDecision.MANUAL_REVIEW,
                match_score=0.55,
                evidence_factors={
                    **factors,
                    "reason": "multi_day_window_requires_manual_review",
                },
            )

        score = 0.0
        if day_diff is not None and day_diff <= 1.0:
            score += 0.35
        if geom_intersects:
            score += 0.35
        elif shared_provinces or shared_basins:
            score += 0.25
        if same_type:
            score += 0.15
        if cross_ref:
            score += 0.25
        score = min(round(score, 3), 1.0)

        # Same province + close date alone is NOT enough for CONFIRMED_DUPLICATE;
        # requires cross-reference OR exact date + geometry intersection + same type.
        if cross_ref or (
            day_diff is not None and day_diff <= 1.0 and geom_intersects and same_type
        ):
            decision = DuplicateMatchDecision.CONFIRMED_DUPLICATE
        elif score >= 0.65:
            decision = DuplicateMatchDecision.POSSIBLE_DUPLICATE
        elif score >= 0.40:
            decision = DuplicateMatchDecision.MANUAL_REVIEW
        else:
            decision = DuplicateMatchDecision.DISTINCT_EVENT

        return DuplicateAssessment(
            decision=decision,
            match_score=score,
            evidence_factors=factors,
        )


# ---------------------------------------------------------------------------
# 6. Dry-Run Report & Safe Transactional Idempotent PostGIS Ingestion Service
# ---------------------------------------------------------------------------


@dataclass
class DryRunReport:
    records_found: int
    records_normalized: int
    records_rejected: int
    license_blocked: int
    production_eligible: int
    potential_duplicates: int
    conflicts_detected: int
    attributions: list[str]
    estimated_payload_bytes: int
    rejection_reasons: list[str] = field(default_factory=list)
    batch_comparison_status: str = DedupComparisonStatus.ASSESSED.value
    database_comparison_status: str = DedupComparisonStatus.NOT_RUN.value
    batch_candidate_count: int = 0
    database_candidate_count: int = 0
    assessed_pairs_count: int = 0
    manual_review_count: int = 0


@dataclass
class EventIngestionResult:
    mode: str  # DRY_RUN | COMMITTED
    sources_seeded: int
    records_received: int
    events_upserted: int
    evidence_upserted: int
    records_rejected: int
    license_blocked: int
    duplicate_links_recorded: int
    conflicts_detected: int
    errors: list[str] = field(default_factory=list)
    batch_comparison_status: str = DedupComparisonStatus.NOT_ASSESSED.value
    database_comparison_status: str = DedupComparisonStatus.NOT_RUN.value
    batch_candidate_count: int = 0
    database_candidate_count: int = 0
    assessed_pairs_count: int = 0
    manual_review_count: int = 0


class FloodEventIngestionService:
    """Safe, transactional, idempotent PostGIS ingestion for FL-2 historical flood events."""

    def __init__(self) -> None:
        self.normalizer = FloodEventNormalizer()
        self.validator = FloodEventValidator()
        self.deduplicator = FloodEventDeduplicator()
        self.conflict_detector = FloodEventConflictDetector()

    def seed_data_sources(self, conn: Connection) -> int:
        conn.execute(
            text(
                """
                INSERT INTO flood.flood_data_sources (
                    source_id, organization, dataset_name, category,
                    geographic_coverage, temporal_coverage, event_types,
                    spatial_precision, temporal_precision, access_method,
                    license, redistribution, reliability, limitations,
                    ingestion_status, reference_url, updated_at
                ) VALUES (
                    :source_id, :organization, :dataset_name, :category,
                    :geographic_coverage, :temporal_coverage, :event_types,
                    :spatial_precision, :temporal_precision, :access_method,
                    :license, :redistribution, :reliability, CAST(:limitations AS jsonb),
                    :ingestion_status, :reference_url, now()
                )
                ON CONFLICT (source_id) DO UPDATE SET
                    organization = EXCLUDED.organization,
                    dataset_name = EXCLUDED.dataset_name,
                    category = EXCLUDED.category,
                    geographic_coverage = EXCLUDED.geographic_coverage,
                    temporal_coverage = EXCLUDED.temporal_coverage,
                    event_types = EXCLUDED.event_types,
                    spatial_precision = EXCLUDED.spatial_precision,
                    temporal_precision = EXCLUDED.temporal_precision,
                    access_method = EXCLUDED.access_method,
                    license = EXCLUDED.license,
                    redistribution = EXCLUDED.redistribution,
                    reliability = EXCLUDED.reliability,
                    limitations = EXCLUDED.limitations,
                    ingestion_status = EXCLUDED.ingestion_status,
                    reference_url = EXCLUDED.reference_url,
                    updated_at = now()
                """
            ),
            [
                {
                    "source_id": s.source_id,
                    "organization": s.organization,
                    "dataset_name": s.dataset_name,
                    "category": s.category.value,
                    "geographic_coverage": s.geographic_coverage,
                    "temporal_coverage": s.temporal_coverage,
                    "event_types": [et.value for et in s.event_types],
                    "spatial_precision": s.spatial_precision,
                    "temporal_precision": s.temporal_precision,
                    "access_method": s.access_method,
                    "license": s.license,
                    "redistribution": s.redistribution,
                    "reliability": s.reliability,
                    "limitations": json.dumps(s.limitations, ensure_ascii=False),
                    "ingestion_status": s.ingestion_status.value,
                    "reference_url": s.reference_url,
                }
                for s in HISTORICAL_FLOOD_DATA_SOURCES
            ],
        )
        return len(HISTORICAL_FLOOD_DATA_SOURCES)

    def _check_source_policy(
        self, source_id: str, *, is_production: bool
    ) -> tuple[bool, str | None]:
        spec = HISTORICAL_SOURCE_BY_ID.get(source_id)
        if spec is None:
            return False, f"Unregistered source_id: {source_id!r}"
        if is_production and (
            spec.ingestion_status not in ALLOWED_PRODUCTION_INGEST_STATUSES
            or not spec.production_ingest_allowed
        ):
            return (
                False,
                f"Source {source_id!r} blocked for production ingestion "
                f"(status={spec.ingestion_status.value}, production_ingest_allowed={spec.production_ingest_allowed})",
            )
        return True, None

    def _fetch_db_candidates(
        self, conn: Connection, norm: NormalizedFloodEvent
    ) -> list[tuple[int, NormalizedFloodEvent]]:
        """Pre-filter active DB events within +-4 days (or NULL start_time) to avoid O(n^2) scans."""
        params: dict[str, Any] = {"uid": norm.event_uid}
        if norm.start_time is not None:
            t_min = norm.start_time - timedelta(days=4)
            t_max = norm.start_time + timedelta(days=4)
            time_clause = (
                "(e.start_time BETWEEN :t_min AND :t_max OR e.start_time IS NULL)"
            )
            params.update({"t_min": t_min, "t_max": t_max})
        else:
            time_clause = "e.start_time IS NULL"

        rows = (
            conn.execute(
                text(
                    f"""
                    SELECT e.id, e.event_uid, es.source_id, e.source_event_id, e.event_name,
                           e.event_type, e.start_time, e.end_time, e.activation_time,
                           e.source_last_updated_at, e.time_precision,
                           e.spatial_precision, e.geometry_role,
                           e.is_synthetic, e.is_production,
                           ST_AsEWKB(e.normalized_geometry) AS geom_wkb
                    FROM flood.flood_historical_events e
                    LEFT JOIN flood.flood_event_sources es ON es.event_id = e.id
                    WHERE e.event_uid <> :uid
                      AND e.event_status = 'ACTIVE_RECORD'
                      AND e.is_synthetic = :is_syn
                      AND {time_clause}
                    LIMIT 250
                    """
                ),
                {**params, "is_syn": norm.is_synthetic},
            )
            .mappings()
            .all()
        )
        candidates: list[tuple[int, NormalizedFloodEvent]] = []
        seen_ids: set[int] = set()
        for r in rows:
            eid = int(r["id"])
            if eid in seen_ids:
                continue
            seen_ids.add(eid)
            geom = (
                shapely_wkb.loads(bytes(r["geom_wkb"]))
                if r["geom_wkb"] is not None
                else None
            )
            prov_rows = (
                conn.execute(
                    text(
                        """
                    SELECT p.province_code
                    FROM flood.flood_event_provinces ep
                    JOIN flood.flood_provinces p ON p.province_id = ep.province_id
                    WHERE ep.event_id = :eid
                    """
                    ),
                    {"eid": eid},
                )
                .scalars()
                .all()
            )
            imp_rows = (
                conn.execute(
                    text(
                        """
                        SELECT source_id, metric_type, metric_value,
                               explicit_zero_confirmed, unit
                        FROM flood.flood_event_impacts
                        WHERE event_id = :eid
                        """
                    ),
                    {"eid": eid},
                )
                .mappings()
                .all()
            )
            candidates.append(
                (
                    eid,
                    NormalizedFloodEvent(
                        event_uid=str(r["event_uid"]),
                        source_id=str(r["source_id"] or "unknown"),
                        source_event_id=str(r["source_event_id"]),
                        event_name=str(r["event_name"]),
                        event_type=FloodEventType(str(r["event_type"])),
                        event_subtype=None,
                        event_status=FloodEventStatus.ACTIVE_RECORD,
                        description=None,
                        start_time=r["start_time"],
                        end_time=r["end_time"],
                        time_precision=TimePrecision(str(r["time_precision"])),
                        time_zone="UTC",
                        time_confidence="UNKNOWN",
                        severity=None,
                        severity_source=None,
                        spatial_precision=SpatialPrecision(str(r["spatial_precision"])),
                        geometry_source=None,
                        geometry_confidence="UNKNOWN",
                        location_description=None,
                        location_uncertainty_m=None,
                        original_geometry=geom,
                        normalized_geometry=geom,
                        province_codes=[str(p) for p in prov_rows],
                        official_basin_codes=[],
                        source_url_or_ref=None,
                        published_at=None,
                        accessed_at=None,
                        source_version="db",
                        license="db",
                        raw_metadata={},
                        transformation_history=[],
                        impacts=[
                            RawEventImpact.model_validate(dict(ir)) for ir in imp_rows
                        ],
                        evidence_items=[],
                        is_synthetic=bool(r["is_synthetic"]),
                        is_production=bool(r["is_production"]),
                        record_checksum="",
                        activation_time=r["activation_time"],
                        source_last_updated_at=r["source_last_updated_at"],
                        geometry_role=GeometryRole(
                            str(r["geometry_role"] or "UNKNOWN")
                        ),
                    ),
                )
            )
        return candidates

    def dry_run(
        self,
        records: list[RawHistoricalFloodRecord],
        *,
        allow_production_ingest: bool = False,
    ) -> DryRunReport:
        normalized: list[NormalizedFloodEvent] = []
        rejection_reasons: list[str] = []
        license_blocked = 0
        est_bytes = 0

        for idx, rec in enumerate(records):
            est_bytes += len(rec.model_dump_json().encode("utf-8"))
            try:
                norm = self.normalizer.normalize(
                    rec, promote_to_production=allow_production_ingest
                )
            except Exception as exc:
                rejection_reasons.append(f"record[{idx}]: normalize error: {exc}")
                continue

            ok_policy, policy_err = self._check_source_policy(
                norm.source_id, is_production=norm.is_production
            )
            if not ok_policy:
                license_blocked += 1
                rejection_reasons.append(f"{norm.event_uid}: {policy_err}")
                continue
            normalized.append(norm)

        potential_dups = 0
        manual_review_cnt = 0
        assessed_pairs = 0
        conflicts_found = 0
        prod_eligible = 0
        attributions: set[str] = set()

        for i, ev in enumerate(normalized):
            peer_conflicts: list[SourceConflictDetail] = []
            has_peer_source = False
            for j, peer in enumerate(normalized):
                if i == j:
                    continue
                if i < j:
                    assessed_pairs += 1
                dup = self.deduplicator.compare(ev, peer)
                if dup.decision != DuplicateMatchDecision.DISTINCT_EVENT:
                    if i < j:
                        potential_dups += 1
                        if dup.decision == DuplicateMatchDecision.MANUAL_REVIEW:
                            manual_review_cnt += 1
                    if ev.source_id != peer.source_id:
                        has_peer_source = True
                        crep = self.conflict_detector.assess_pair(ev, peer)
                        if crep.conflicts:
                            peer_conflicts.extend(crep.conflicts)
            if peer_conflicts:
                conflicts_found += 1
                c_report = ConflictReport(
                    ConflictAssessmentStatus.CONFLICTS_FOUND, peer_conflicts
                )
            elif has_peer_source:
                c_report = ConflictReport(ConflictAssessmentStatus.NO_CONFLICTS_FOUND)
            else:
                c_report = ConflictReport(ConflictAssessmentStatus.NOT_APPLICABLE)

            qa = self.validator.validate(
                ev,
                dedup_assessed=True,
                dedup_candidate_count=max(len(normalized) - 1, 0),
                batch_comparison_status=DedupComparisonStatus.ASSESSED,
                database_comparison_status=DedupComparisonStatus.NOT_RUN,
                batch_candidate_count=max(len(normalized) - 1, 0),
                database_candidate_count=0,
                conflict_report=c_report,
            )
            if qa.has_blocking_errors:
                rejection_reasons.append(
                    f"{ev.event_uid}: QA rejected ({[c.rule_code for c in qa.checks if not c.passed and c.severity == 'ERROR']})"
                )
            else:
                if ev.is_production and not ev.is_synthetic:
                    prod_eligible += 1
                spec = HISTORICAL_SOURCE_BY_ID.get(ev.source_id)
                if spec:
                    attributions.add(
                        f"{spec.organization} — {spec.dataset_name} ({spec.license})"
                    )

        return DryRunReport(
            records_found=len(records),
            records_normalized=len(normalized),
            records_rejected=len(rejection_reasons),
            license_blocked=license_blocked,
            production_eligible=prod_eligible,
            potential_duplicates=potential_dups,
            conflicts_detected=conflicts_found,
            attributions=sorted(attributions),
            estimated_payload_bytes=est_bytes,
            rejection_reasons=rejection_reasons,
            batch_comparison_status=DedupComparisonStatus.ASSESSED.value,
            database_comparison_status=DedupComparisonStatus.NOT_RUN.value,
            batch_candidate_count=len(normalized),
            database_candidate_count=0,
            assessed_pairs_count=assessed_pairs,
            manual_review_count=manual_review_cnt,
        )

    def ingest_records(
        self,
        engine: Engine,
        records: list[RawHistoricalFloodRecord],
        *,
        allow_production_ingest: bool = False,
        commit: bool = False,
    ) -> EventIngestionResult:
        """Ingest records idempotently into PostGIS. Defaults to safe dry-run unless commit=True."""
        if not commit:
            dr = self.dry_run(records, allow_production_ingest=allow_production_ingest)
            return EventIngestionResult(
                mode="DRY_RUN",
                sources_seeded=0,
                records_received=dr.records_found,
                events_upserted=0,
                evidence_upserted=0,
                records_rejected=dr.records_rejected,
                license_blocked=dr.license_blocked,
                duplicate_links_recorded=dr.potential_duplicates,
                conflicts_detected=dr.conflicts_detected,
                errors=dr.rejection_reasons,
                batch_comparison_status=dr.batch_comparison_status,
                database_comparison_status=dr.database_comparison_status,
                batch_candidate_count=dr.batch_candidate_count,
                database_candidate_count=dr.database_candidate_count,
                assessed_pairs_count=dr.assessed_pairs_count,
                manual_review_count=dr.manual_review_count,
            )

        normalized: list[NormalizedFloodEvent] = []
        errors: list[str] = []
        rejected = 0
        license_blocked = 0

        for idx, rec in enumerate(records):
            try:
                norm = self.normalizer.normalize(
                    rec, promote_to_production=allow_production_ingest
                )
            except Exception as exc:
                rejected += 1
                errors.append(f"record[{idx}] normalize failed: {exc}")
                continue
            ok_policy, policy_err = self._check_source_policy(
                norm.source_id, is_production=norm.is_production
            )
            if not ok_policy:
                rejected += 1
                license_blocked += 1
                errors.append(f"{norm.event_uid}: {policy_err}")
                continue
            normalized.append(norm)

        upserted = 0
        evidence_upserted = 0
        dup_links = 0
        conflicts_detected = 0
        total_db_candidates = 0
        total_batch_candidates = 0
        total_assessed_pairs = 0
        total_manual_reviews = 0
        ingested_pairs: list[tuple[int, NormalizedFloodEvent]] = []

        with engine.begin() as conn:
            sources_seeded = self.seed_data_sources(conn)

            for norm in normalized:
                # 1. Real Q09 & Q10 against BOTH existing DB candidates AND already-processed batch records
                db_candidates = self._fetch_db_candidates(conn, norm)
                total_db_candidates += len(db_candidates)
                all_candidates: list[tuple[int, NormalizedFloodEvent]] = list(
                    db_candidates
                )
                seen_uids = {c[1].event_uid for c in all_candidates}
                batch_added = 0
                for bid, bev in ingested_pairs:
                    if (
                        bev.event_uid != norm.event_uid
                        and bev.event_uid not in seen_uids
                    ):
                        all_candidates.append((bid, bev))
                        seen_uids.add(bev.event_uid)
                        batch_added += 1
                total_batch_candidates += batch_added

                matched_dups: list[
                    tuple[int, DuplicateAssessment, NormalizedFloodEvent]
                ] = []
                peer_conflicts: list[SourceConflictDetail] = []
                cross_source_confirmed = False
                has_peer_source = False

                for cid, cand in all_candidates:
                    total_assessed_pairs += 1
                    assessment = self.deduplicator.compare(norm, cand)
                    if assessment.decision != DuplicateMatchDecision.DISTINCT_EVENT:
                        matched_dups.append((cid, assessment, cand))
                        if assessment.decision == DuplicateMatchDecision.MANUAL_REVIEW:
                            total_manual_reviews += 1
                        if norm.source_id != cand.source_id:
                            has_peer_source = True
                            if (
                                assessment.decision
                                == DuplicateMatchDecision.CONFIRMED_DUPLICATE
                            ):
                                cross_source_confirmed = True
                            crep = self.conflict_detector.assess_pair(norm, cand)
                            if crep.conflicts:
                                peer_conflicts.extend(crep.conflicts)

                if peer_conflicts:
                    conflicts_detected += 1
                    c_report = ConflictReport(
                        ConflictAssessmentStatus.CONFLICTS_FOUND, peer_conflicts
                    )
                elif has_peer_source:
                    c_report = ConflictReport(
                        ConflictAssessmentStatus.NO_CONFLICTS_FOUND
                    )
                else:
                    c_report = ConflictReport(ConflictAssessmentStatus.NOT_APPLICABLE)

                qa = self.validator.validate(
                    norm,
                    dedup_assessed=True,
                    dedup_candidate_count=len(all_candidates),
                    batch_comparison_status=DedupComparisonStatus.ASSESSED,
                    database_comparison_status=DedupComparisonStatus.ASSESSED,
                    batch_candidate_count=batch_added,
                    database_candidate_count=len(db_candidates),
                    conflict_report=c_report,
                    cross_source_confirmed=cross_source_confirmed,
                )
                if qa.has_blocking_errors:
                    rejected += 1
                    errors.append(
                        f"{norm.event_uid}: rejected by QA ({[c.rule_code for c in qa.checks if not c.passed and c.severity == 'ERROR']})"
                    )
                    continue

                orig_wkb = (
                    norm.original_geometry.wkb
                    if norm.original_geometry is not None
                    else None
                )
                norm_wkb = (
                    norm.normalized_geometry.wkb
                    if norm.normalized_geometry is not None
                    else None
                )

                event_id = int(
                    conn.execute(
                        text(
                            """
                            INSERT INTO flood.flood_historical_events (
                                event_uid, source_event_id, event_name, event_type,
                                event_subtype, event_status, description,
                                start_time, end_time, activation_time, source_last_updated_at,
                                time_precision, time_zone, time_confidence,
                                severity, severity_source, spatial_precision, geometry_role,
                                geometry_source, geometry_confidence,
                                trigger_cause_raw, classification_basis, classification_confidence,
                                location_description, location_uncertainty_m,
                                original_geometry, normalized_geometry,
                                verification_status, is_synthetic, is_production, updated_at
                            ) VALUES (
                                :event_uid, :source_event_id, :event_name, :event_type,
                                :event_subtype, :event_status, :description,
                                :start_time, :end_time, :activation_time, :source_last_updated_at,
                                :time_precision, :time_zone, :time_confidence,
                                :severity, :severity_source, :spatial_precision, :geometry_role,
                                :geometry_source, :geometry_confidence,
                                :trigger_cause_raw, :classification_basis, :classification_confidence,
                                :location_description, :location_uncertainty_m,
                                CASE WHEN :orig_wkb IS NOT NULL THEN ST_GeomFromWKB(:orig_wkb, 4326) END,
                                CASE WHEN :norm_wkb IS NOT NULL THEN ST_GeomFromWKB(:norm_wkb, 4326) END,
                                :verification_status, :is_synthetic, :is_production, now()
                            )
                            ON CONFLICT (event_uid) DO UPDATE SET
                                event_name = EXCLUDED.event_name,
                                event_type = EXCLUDED.event_type,
                                description = EXCLUDED.description,
                                start_time = EXCLUDED.start_time,
                                end_time = EXCLUDED.end_time,
                                activation_time = EXCLUDED.activation_time,
                                source_last_updated_at = EXCLUDED.source_last_updated_at,
                                time_precision = EXCLUDED.time_precision,
                                spatial_precision = EXCLUDED.spatial_precision,
                                geometry_role = EXCLUDED.geometry_role,
                                trigger_cause_raw = EXCLUDED.trigger_cause_raw,
                                classification_basis = EXCLUDED.classification_basis,
                                classification_confidence = EXCLUDED.classification_confidence,
                                original_geometry = EXCLUDED.original_geometry,
                                normalized_geometry = EXCLUDED.normalized_geometry,
                                verification_status = EXCLUDED.verification_status,
                                updated_at = now()
                            RETURNING id
                            """
                        ),
                        {
                            "event_uid": norm.event_uid,
                            "source_event_id": norm.source_event_id,
                            "event_name": norm.event_name,
                            "event_type": norm.event_type.value,
                            "event_subtype": norm.event_subtype,
                            "event_status": norm.event_status.value,
                            "description": norm.description,
                            "start_time": norm.start_time,
                            "end_time": norm.end_time,
                            "activation_time": norm.activation_time,
                            "source_last_updated_at": norm.source_last_updated_at,
                            "time_precision": norm.time_precision.value,
                            "time_zone": norm.time_zone,
                            "time_confidence": norm.time_confidence,
                            "severity": norm.severity,
                            "severity_source": norm.severity_source,
                            "spatial_precision": norm.spatial_precision.value,
                            "geometry_role": norm.geometry_role.value,
                            "geometry_source": norm.geometry_source,
                            "geometry_confidence": norm.geometry_confidence,
                            "trigger_cause_raw": norm.trigger_cause_raw,
                            "classification_basis": norm.classification_basis,
                            "classification_confidence": norm.classification_confidence,
                            "location_description": norm.location_description,
                            "location_uncertainty_m": norm.location_uncertainty_m,
                            "orig_wkb": orig_wkb,
                            "norm_wkb": norm_wkb,
                            "verification_status": qa.recommended_status.value,
                            "is_synthetic": norm.is_synthetic,
                            "is_production": norm.is_production,
                        },
                    ).scalar_one()
                )
                upserted += 1
                ingested_pairs.append((event_id, norm))

                # Event-source link
                conn.execute(
                    text(
                        """
                        INSERT INTO flood.flood_event_sources (
                            event_id, source_id, source_event_id, source_url_or_ref,
                            published_at, accessed_at, source_version, license,
                            verification_status
                        ) VALUES (
                            :event_id, :source_id, :source_event_id, :source_url_or_ref,
                            :published_at, :accessed_at, :source_version, :license,
                            :verification_status
                        )
                        ON CONFLICT (event_id, source_id, source_event_id) DO UPDATE SET
                            source_url_or_ref = EXCLUDED.source_url_or_ref,
                            source_version = EXCLUDED.source_version,
                            verification_status = EXCLUDED.verification_status
                        """
                    ),
                    {
                        "event_id": event_id,
                        "source_id": norm.source_id,
                        "source_event_id": norm.source_event_id,
                        "source_url_or_ref": norm.source_url_or_ref,
                        "published_at": norm.published_at,
                        "accessed_at": norm.accessed_at,
                        "source_version": norm.source_version,
                        "license": norm.license,
                        "verification_status": qa.recommended_status.value,
                    },
                )

                # Immutable verbatim source record
                conn.execute(
                    text(
                        """
                        INSERT INTO flood.flood_event_source_records (
                            event_id, source_id, source_event_id, record_checksum,
                            original_summary, raw_metadata, transformation_history,
                            copyright_safe_metadata_only
                        ) VALUES (
                            :event_id, :source_id, :source_event_id, :record_checksum,
                            :original_summary, CAST(:raw_metadata AS jsonb),
                            CAST(:transformation_history AS jsonb), TRUE
                        )
                        ON CONFLICT (source_id, source_event_id, record_checksum) DO NOTHING
                        """
                    ),
                    {
                        "event_id": event_id,
                        "source_id": norm.source_id,
                        "source_event_id": norm.source_event_id,
                        "record_checksum": norm.record_checksum,
                        "original_summary": norm.description,
                        "raw_metadata": json.dumps(norm.raw_metadata, default=str),
                        "transformation_history": json.dumps(
                            norm.transformation_history
                        ),
                    },
                )

                # REAL IDEMPOTENT EVIDENCE INSERTION (copyright-safe metadata/URL/DOI only)
                for ev_item in norm.evidence_items:
                    ev_source_id = str(ev_item.get("source_id") or norm.source_id)
                    if ev_source_id not in HISTORICAL_SOURCE_BY_ID:
                        continue
                    ev_type = str(ev_item.get("evidence_type") or "SOURCE_REFERENCE")[
                        :48
                    ]
                    ev_ref = str(ev_item.get("evidence_ref") or "").strip()
                    if not ev_ref:
                        continue
                    ev_summary = (
                        str(ev_item["summary"])[:500]
                        if ev_item.get("summary") is not None
                        else None
                    )
                    ev_conf = str(ev_item.get("confidence") or "UNKNOWN")[:32]
                    res = conn.execute(
                        text(
                            """
                            INSERT INTO flood.flood_event_evidence (
                                event_id, source_id, evidence_type, evidence_ref,
                                summary, confidence
                            )
                            SELECT :eid, :sid, :etype, :eref, :esum, :econf
                            WHERE NOT EXISTS (
                                SELECT 1 FROM flood.flood_event_evidence
                                WHERE event_id = :eid
                                  AND source_id = :sid
                                  AND evidence_type = :etype
                                  AND evidence_ref = :eref
                            )
                            """
                        ),
                        {
                            "eid": event_id,
                            "sid": ev_source_id,
                            "etype": ev_type,
                            "eref": ev_ref,
                            "esum": ev_summary,
                            "econf": ev_conf,
                        },
                    )
                    evidence_upserted += int(res.rowcount or 0)

                # Impacts (NULL semantics preserved)
                for imp in norm.impacts:
                    conn.execute(
                        text(
                            """
                            INSERT INTO flood.flood_event_impacts (
                                event_id, source_id, metric_type, metric_value,
                                explicit_zero_confirmed, unit, reported_period,
                                verification_status, uncertainty_note, estimation_method
                            ) VALUES (
                                :event_id, :source_id, :metric_type, :metric_value,
                                :explicit_zero_confirmed, :unit, :reported_period,
                                :verification_status, :uncertainty_note, :estimation_method
                            )
                            ON CONFLICT (event_id, source_id, metric_type, unit) DO UPDATE SET
                                metric_value = EXCLUDED.metric_value,
                                explicit_zero_confirmed = EXCLUDED.explicit_zero_confirmed,
                                verification_status = EXCLUDED.verification_status,
                                uncertainty_note = EXCLUDED.uncertainty_note
                            """
                        ),
                        {
                            "event_id": event_id,
                            "source_id": imp.source_id,
                            "metric_type": imp.metric_type.value,
                            "metric_value": imp.metric_value,
                            "explicit_zero_confirmed": imp.explicit_zero_confirmed,
                            "unit": imp.unit,
                            "reported_period": imp.reported_period,
                            "verification_status": imp.verification_status.value,
                            "uncertainty_note": imp.uncertainty_note,
                            "estimation_method": imp.estimation_method,
                        },
                    )

                # 10-rule quality checks
                for chk in qa.checks:
                    conn.execute(
                        text(
                            """
                            INSERT INTO flood.flood_event_quality_checks (
                                event_id, rule_code, passed, severity, message, checked_at
                            ) VALUES (
                                :event_id, :rule_code, :passed, :severity, :message, now()
                            )
                            ON CONFLICT (event_id, rule_code) DO UPDATE SET
                                passed = EXCLUDED.passed,
                                severity = EXCLUDED.severity,
                                message = EXCLUDED.message,
                                checked_at = now()
                            """
                        ),
                        {
                            "event_id": event_id,
                            "rule_code": chk.rule_code,
                            "passed": chk.passed,
                            "severity": chk.severity,
                            "message": chk.message,
                        },
                    )

                # Record DB + batch duplicate links
                for cid, assessment, _cand in matched_dups:
                    if cid == event_id:
                        continue
                    low_id, high_id = (
                        (event_id, cid) if event_id < cid else (cid, event_id)
                    )
                    conn.execute(
                        text(
                            """
                            INSERT INTO flood.flood_event_duplicates (
                                event_id_a, event_id_b, decision, match_score, evidence_factors
                            ) VALUES (
                                :a, :b, :dec, :score, CAST(:factors AS jsonb)
                            )
                            ON CONFLICT (event_id_a, event_id_b) DO UPDATE SET
                                decision = EXCLUDED.decision,
                                match_score = EXCLUDED.match_score,
                                evidence_factors = EXCLUDED.evidence_factors
                            """
                        ),
                        {
                            "a": low_id,
                            "b": high_id,
                            "dec": assessment.decision.value,
                            "score": assessment.match_score,
                            "factors": json.dumps(assessment.evidence_factors),
                        },
                    )
                    dup_links += 1

                # Province/basin/river links (distinguish coarse candidate intersections from verified links)
                prov_rel_method = (
                    "COARSE_REGION_INTERSECTION_CANDIDATE"
                    if norm.spatial_precision == SpatialPrecision.COARSE_REGION
                    else "ADMIN_CODE_VERIFIED"
                )
                prov_conf = (
                    "LOW"
                    if norm.spatial_precision == SpatialPrecision.COARSE_REGION
                    else "MEDIUM"
                )
                prov_note = (
                    "Coarse regional polygon overlap; candidate province only, not verified affected province"
                    if norm.spatial_precision == SpatialPrecision.COARSE_REGION
                    else "Administrative province code from source record"
                )
                for pcode in norm.province_codes:
                    conn.execute(
                        text(
                            """
                            INSERT INTO flood.flood_event_provinces (
                                event_id, province_id, relation_method, spatial_precision,
                                confidence, evidence_note
                            )
                            SELECT :eid, p.province_id, :rmethod, :sp, :conf, :enote
                            FROM flood.flood_provinces p
                            WHERE p.province_code = :pcode
                            ON CONFLICT (event_id, province_id) DO NOTHING
                            """
                        ),
                        {
                            "eid": event_id,
                            "pcode": pcode,
                            "rmethod": prov_rel_method,
                            "sp": norm.spatial_precision.value,
                            "conf": prov_conf,
                            "enote": prov_note,
                        },
                    )

                for bcode in norm.official_basin_codes:
                    conn.execute(
                        text(
                            """
                            INSERT INTO flood.flood_event_basins (
                                event_id, official_basin_code, authority_status, relation_method
                            )
                            SELECT :eid, b.official_basin_code, 'OFFICIAL_METADATA_ONLY', 'OFFICIAL_BASIN_CODE_METADATA'
                            FROM flood.flood_basin_registry b
                            WHERE b.official_basin_code = :bcode
                              AND NOT EXISTS (
                                  SELECT 1 FROM flood.flood_event_basins eb
                                  WHERE eb.event_id = :eid AND eb.official_basin_code = b.official_basin_code
                              )
                            """
                        ),
                        {"eid": event_id, "bcode": bcode},
                    )

                if norm.normalized_geometry is not None and norm.spatial_precision in (
                    SpatialPrecision.EXACT_POLYGON,
                    SpatialPrecision.EXACT_POINT,
                ):
                    conn.execute(
                        text(
                            """
                            INSERT INTO flood.flood_event_provinces (
                                event_id, province_id, relation_method, spatial_precision, overlap_area_km2
                            )
                            SELECT
                                e.id,
                                p.province_id,
                                'POSTGIS_ST_INTERSECTS',
                                e.spatial_precision,
                                CASE
                                    WHEN GeometryType(e.normalized_geometry) IN ('POLYGON', 'MULTIPOLYGON')
                                    THEN ROUND((ST_Area(ST_Intersection(e.normalized_geometry, p.geom)::geography) / 1000000.0)::numeric, 4)::double precision
                                    ELSE NULL
                                END
                            FROM flood.flood_historical_events e
                            JOIN flood.flood_provinces p
                              ON ST_Intersects(e.normalized_geometry, p.geom)
                            WHERE e.id = :eid
                            ON CONFLICT (event_id, province_id) DO UPDATE SET
                                relation_method = EXCLUDED.relation_method,
                                overlap_area_km2 = EXCLUDED.overlap_area_km2
                            """
                        ),
                        {"eid": event_id},
                    )
                    conn.execute(
                        text(
                            """
                            INSERT INTO flood.flood_event_basins (
                                event_id, hybas_id, authority_status, relation_method, overlap_area_km2
                            )
                            SELECT
                                e.id,
                                b.hybas_id,
                                'ALTERNATIVE_GEOMETRY_AVAILABLE',
                                'POSTGIS_ST_INTERSECTS_HYDROBASINS',
                                CASE
                                    WHEN GeometryType(e.normalized_geometry) IN ('POLYGON', 'MULTIPOLYGON')
                                    THEN ROUND((ST_Area(ST_Intersection(e.normalized_geometry, b.geom)::geography) / 1000000.0)::numeric, 4)::double precision
                                    ELSE NULL
                                END
                            FROM flood.flood_historical_events e
                            JOIN flood.flood_basins b
                              ON b.basin_level = 6 AND ST_Intersects(e.normalized_geometry, b.geom)
                            WHERE e.id = :eid
                              AND NOT EXISTS (
                                  SELECT 1 FROM flood.flood_event_basins eb
                                  WHERE eb.event_id = e.id AND eb.hybas_id = b.hybas_id
                              )
                            """
                        ),
                        {"eid": event_id},
                    )
                    conn.execute(
                        text(
                            """
                            INSERT INTO flood.flood_event_rivers (
                                event_id, hyriv_id, relation_method, distance_m
                            )
                            SELECT
                                e.id,
                                r.hyriv_id,
                                'POSTGIS_ST_DWITHIN_500M',
                                ROUND(ST_Distance(e.normalized_geometry::geography, r.geom::geography)::numeric, 2)::double precision
                            FROM flood.flood_historical_events e
                            JOIN flood.flood_river_reaches r
                              ON ST_DWithin(e.normalized_geometry::geography, r.geom::geography, 500.0)
                            WHERE e.id = :eid
                            ON CONFLICT (event_id, hyriv_id) DO NOTHING
                            """
                        ),
                        {"eid": event_id},
                    )

        return EventIngestionResult(
            mode="COMMITTED",
            sources_seeded=sources_seeded,
            records_received=len(records),
            events_upserted=upserted,
            evidence_upserted=evidence_upserted,
            records_rejected=rejected,
            license_blocked=license_blocked,
            duplicate_links_recorded=dup_links,
            conflicts_detected=conflicts_detected,
            errors=errors,
            batch_comparison_status=DedupComparisonStatus.ASSESSED.value,
            database_comparison_status=DedupComparisonStatus.ASSESSED.value,
            batch_candidate_count=total_batch_candidates,
            database_candidate_count=total_db_candidates,
            assessed_pairs_count=total_assessed_pairs,
            manual_review_count=total_manual_reviews,
        )
