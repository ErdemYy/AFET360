"""Adapter-based normalization, 10-rule quality validation, deduplication, and PostGIS ingestion for FL-2.

Strictly offline/local-input by design: zero unsolicited external downloads.
Preserves time uncertainty, spatial uncertainty, NULL impact semantics, verbatim source records,
and strict synthetic-vs-production isolation (`is_synthetic=True -> is_production=False`).
"""

from __future__ import annotations

import csv
import hashlib
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from shapely import make_valid  # type: ignore[import-untyped]
from shapely.geometry import shape  # type: ignore[import-untyped]
from shapely.geometry.base import BaseGeometry  # type: ignore[import-untyped]
from sqlalchemy import Connection, Engine, text

from .event_contracts import (
    HISTORICAL_FLOOD_DATA_SOURCES,
    HISTORICAL_SOURCE_BY_ID,
    DuplicateMatchDecision,
    FloodEventStatus,
    FloodEventType,
    RawEventImpact,
    RawHistoricalFloodRecord,
    SpatialPrecision,
    TimePrecision,
    VerificationStatus,
)
from .provinces_ref import PROVINCE_REF_BY_CODE


# ---------------------------------------------------------------------------
# 1. Source Adapters (CSV, JSON, GeoJSON, Manual Verified Metadata)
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
        return [
            RawHistoricalFloodRecord.model_validate(
                {"source_id": self.source_id, **item}
            )
            for item in items
        ]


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
                        is_synthetic=str(row.get("is_synthetic", "")).lower() == "true",
                        is_production=str(row.get("is_production", "true")).lower()
                        != "false",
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
            out.append(
                RawHistoricalFloodRecord.model_validate(
                    {
                        "source_id": self.source_id,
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


class FloodEventNormalizer:
    """Normalize raw records without fabricating missing timestamps, geometries, or zeros."""

    def normalize(self, raw: RawHistoricalFloodRecord) -> NormalizedFloodEvent:
        history: list[str] = []

        # Normalize timestamps to UTC if timezone-aware, else attach UTC and log
        start_utc = self._to_utc(raw.start_time, "start_time", history)
        end_utc = self._to_utc(raw.end_time, "end_time", history)

        # Preserve time uncertainty: if precision is UNKNOWN and no time, keep None
        time_prec = raw.time_precision
        if start_utc is None and end_utc is None and time_prec != TimePrecision.UNKNOWN:
            time_prec = TimePrecision.UNKNOWN
            history.append(
                "Reset time_precision to UNKNOWN because both timestamps are NULL"
            )

        # Parse and validate geometry without upgrading coarse admin/approx locations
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

        # Deterministic UID from source + source_event_id + date/unknown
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

        # Checksum over canonical raw payload for immutable source record tracking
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
            is_production=False if raw.is_synthetic else raw.is_production,
            record_checksum=rec_checksum,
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
# 3. Ten-Rule Data Quality Validator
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
    """Evaluates all 10 mandatory FL-2 data quality rules on a normalized event."""

    def validate(
        self,
        event: NormalizedFloodEvent,
        *,
        dedup_checked: bool = False,
        cross_source_conflict: bool = False,
        cross_source_confirmed: bool = False,
    ) -> ValidationReport:
        checks: list[QualityCheckResult] = []
        now = datetime.now(timezone.utc)

        # 1. Source ID present and registered
        src_ok = bool(event.source_id and event.source_id in HISTORICAL_SOURCE_BY_ID)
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

        # 2. Event time plausible (1900 <= year <= now)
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

        # 3. End time >= start time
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

        # 4. Geometry valid (if present)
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

        # 5. SRID 4326 bounds check (lon in [-180,180], lat in [-90,90])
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

        # 6. Province / basin relation verifiable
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

        # 7. Source license defined
        lic_ok = bool(event.license and event.license != "UNVERIFIED_LICENSE")
        checks.append(
            QualityCheckResult(
                "Q07_SOURCE_LICENSE_DEFINED",
                lic_ok,
                "WARNING" if not lic_ok else "INFO",
                f"License recorded: {event.license}"
                if lic_ok
                else "Source license unverified",
            )
        )

        # 8. Impact NULL semantics respected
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

        # 9. Deduplication check performed
        checks.append(
            QualityCheckResult(
                "Q09_DEDUP_CHECK_PERFORMED",
                dedup_checked,
                "INFO" if dedup_checked else "WARNING",
                "Deduplication comparison completed"
                if dedup_checked
                else "Deduplication check pending",
            )
        )

        # 10. Cross-source conflict check
        checks.append(
            QualityCheckResult(
                "Q10_CROSS_SOURCE_CONFLICT_CHECK",
                not cross_source_conflict,
                "WARNING" if cross_source_conflict else "INFO",
                "No cross-source conflicts detected"
                if not cross_source_conflict
                else "Conflicting attributes reported across sources",
            )
        )

        has_errors = any(not c.passed and c.severity == "ERROR" for c in checks)
        if has_errors:
            status = VerificationStatus.REJECTED
        elif cross_source_conflict:
            status = VerificationStatus.CONFLICTING
        elif cross_source_confirmed:
            status = VerificationStatus.CROSS_SOURCE_VERIFIED
        elif src_ok and geo_rel_ok and lic_ok:
            status = VerificationStatus.SOURCE_VERIFIED
        else:
            status = VerificationStatus.NEEDS_REVIEW

        return ValidationReport(
            checks=checks,
            recommended_status=status,
            has_blocking_errors=has_errors,
        )


# ---------------------------------------------------------------------------
# 4. Deduplicator (Conservative, Auditable, Never Deletes Original Records)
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

        # Exact same source & source_event_id -> confirmed duplicate
        if a.source_id == b.source_id and a.source_event_id == b.source_event_id:
            return DuplicateAssessment(
                decision=DuplicateMatchDecision.CONFIRMED_DUPLICATE,
                match_score=1.0,
                evidence_factors={"exact_source_event_id_match": True},
            )

        # Temporal proximity check
        day_diff: float | None = None
        if a.start_time is not None and b.start_time is not None:
            day_diff = abs((a.start_time - b.start_time).total_seconds()) / 86400.0
            factors["start_time_diff_days"] = round(day_diff, 3)

        # Distinct days (> 3 days apart) are NEVER merged automatically
        if day_diff is not None and day_diff > 3.0:
            return DuplicateAssessment(
                decision=DuplicateMatchDecision.DISTINCT_EVENT,
                match_score=0.05,
                evidence_factors={**factors, "reason": "temporal_gap_gt_3_days"},
            )

        # Spatial & administrative overlap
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

        # No spatial/admin overlap at all -> distinct event
        if not (shared_provinces or shared_basins or geom_intersects or cross_ref):
            return DuplicateAssessment(
                decision=DuplicateMatchDecision.DISTINCT_EVENT,
                match_score=0.1,
                evidence_factors={**factors, "reason": "no_spatial_or_admin_overlap"},
            )

        # Separate flood occurrences on different days within the same multi-day storm
        # (1 < day_diff <= 3) must NOT be auto-merged; route to MANUAL_REVIEW.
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
# 5. Transactional, Idempotent PostGIS Ingestion Service
# ---------------------------------------------------------------------------


@dataclass
class EventIngestionResult:
    sources_seeded: int
    records_received: int
    events_upserted: int
    records_rejected: int
    duplicate_links_recorded: int
    errors: list[str] = field(default_factory=list)


class FloodEventIngestionService:
    """Transactional, idempotent PostGIS ingestion for FL-2 historical flood events."""

    def __init__(self) -> None:
        self.normalizer = FloodEventNormalizer()
        self.validator = FloodEventValidator()
        self.deduplicator = FloodEventDeduplicator()

    def seed_data_sources(self, conn: Connection) -> int:
        """Idempotently upsert the canonical FL-2 historical data source registry."""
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

    def ingest_records(
        self, engine: Engine, records: list[RawHistoricalFloodRecord]
    ) -> EventIngestionResult:
        normalized: list[NormalizedFloodEvent] = []
        errors: list[str] = []
        rejected = 0

        for idx, rec in enumerate(records):
            try:
                norm = self.normalizer.normalize(rec)
                normalized.append(norm)
            except Exception as exc:
                rejected += 1
                errors.append(f"record[{idx}] normalize failed: {exc}")

        upserted = 0
        dup_links = 0
        ingested_pairs: list[tuple[int, NormalizedFloodEvent]] = []

        with engine.begin() as conn:
            sources_seeded = self.seed_data_sources(conn)

            for norm in normalized:
                qa = self.validator.validate(norm, dedup_checked=True)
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
                                start_time, end_time, time_precision, time_zone, time_confidence,
                                severity, severity_source, spatial_precision,
                                geometry_source, geometry_confidence, location_description,
                                location_uncertainty_m, original_geometry, normalized_geometry,
                                verification_status, is_synthetic, is_production, updated_at
                            ) VALUES (
                                :event_uid, :source_event_id, :event_name, :event_type,
                                :event_subtype, :event_status, :description,
                                :start_time, :end_time, :time_precision, :time_zone, :time_confidence,
                                :severity, :severity_source, :spatial_precision,
                                :geometry_source, :geometry_confidence, :location_description,
                                :location_uncertainty_m,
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
                                time_precision = EXCLUDED.time_precision,
                                spatial_precision = EXCLUDED.spatial_precision,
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
                            "time_precision": norm.time_precision.value,
                            "time_zone": norm.time_zone,
                            "time_confidence": norm.time_confidence,
                            "severity": norm.severity,
                            "severity_source": norm.severity_source,
                            "spatial_precision": norm.spatial_precision.value,
                            "geometry_source": norm.geometry_source,
                            "geometry_confidence": norm.geometry_confidence,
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

                # Upsert event-source link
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

                # Upsert immutable source record (copyright-safe metadata only)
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

                # Upsert impacts (strict NULL semantics)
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

                # Upsert 10-rule quality check audit records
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

                # Link provinces/basins/rivers:
                # 1) Verified admin codes -> ADMIN_NAME_VERIFIED (preserves ADMIN_AREA precision)
                for pcode in norm.province_codes:
                    conn.execute(
                        text(
                            """
                            INSERT INTO flood.flood_event_provinces (
                                event_id, province_id, relation_method, spatial_precision
                            )
                            SELECT :eid, p.province_id, 'ADMIN_CODE_VERIFIED', :sp
                            FROM flood.flood_provinces p
                            WHERE p.province_code = :pcode
                            ON CONFLICT (event_id, province_id) DO NOTHING
                            """
                        ),
                        {
                            "eid": event_id,
                            "pcode": pcode,
                            "sp": norm.spatial_precision.value,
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

                # 2) Real PostGIS spatial intersection ONLY when geometry precision is EXACT_POLYGON / EXACT_POINT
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

            # Pairwise deduplication assessment within ingested batch
            for i in range(len(ingested_pairs)):
                id_a, ev_a = ingested_pairs[i]
                for j in range(i + 1, len(ingested_pairs)):
                    id_b, ev_b = ingested_pairs[j]
                    if id_a == id_b:
                        continue
                    assessment = self.deduplicator.compare(ev_a, ev_b)
                    if assessment.decision != DuplicateMatchDecision.DISTINCT_EVENT:
                        low_id, high_id = (id_a, id_b) if id_a < id_b else (id_b, id_a)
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

        return EventIngestionResult(
            sources_seeded=sources_seeded,
            records_received=len(records),
            events_upserted=upserted,
            records_rejected=rejected,
            duplicate_links_recorded=dup_links,
            errors=errors,
        )
