"""EQ-3 Active Faults & Geological Data — domain contracts, geometry validation, and WGS84 geodesic proximity."""

from __future__ import annotations

from datetime import UTC, datetime
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Literal
from uuid import UUID, uuid5

from pydantic import Field, StrictBool, StrictInt, StrictStr
from pyproj import Geod
from shapely import validation as shapely_validation  # type: ignore[import-untyped]
from shapely.geometry import LineString, MultiLineString, box, mapping, shape  # type: ignore[import-untyped]
from shapely.ops import linemerge  # type: ignore[import-untyped]

from afet360_api.earthquake.contracts import AOI_BY_KEY
from afet360_api.science.common import Contract, ScientificNumber, UtcTime
from afet360_api.science.spatial import BoundingBox

_WGS84_GEOD = Geod(ellps="WGS84")
_EQ3_NAMESPACE = UUID("36000000-0000-4000-8000-0000000000e3")

FAULT_GEOMETRY_METHOD_VERSION = "eq3.fault_geometry.v1"
FAULT_PROXIMITY_METHOD_VERSION = "eq3.fault_proximity.geodesic.v1"
OUTER_BUFFER_POLICY_VERSION = "eq3.outer_buffer.v1"
OUTER_BUFFER_DEG = 0.5  # ~44-56 km around AOI strictly for edge-effect protection; NOT a new AOI

GEM_GAF_SOURCE_CODE = "gem_gaf_db"
GEM_GAF_DATASET_CODE = "gem-gaf-db-harmonized-v1"
GEM_GAF_REPOSITORY = "GEMScienceTools/gem-global-active-faults"
GEM_GAF_PINNED_COMMIT = "56816508ad92fd6846dad1163b1c8c01376a2cd1"
GEM_GAF_DOI = "10.1177/8755293020944182"
GEM_GAF_LICENSE_SPDX = "CC-BY-SA-4.0"
GEM_GAF_ATTRIBUTION = (
    "Styron, R., & Pagani, M. (2020). The GEM Global Active Faults Database. "
    "Earthquake Spectra, 36(1_suppl), 160-180. doi:10.1177/8755293020944182 "
    "(Licensed under CC BY-SA 4.0)"
)

ALLOWED_FAULT_LICENSES = frozenset({"CC-BY-SA-4.0", "CC-BY-4.0", "CC0-1.0", "PUBLIC-DOMAIN"})

MAX_GEOJSON_FEATURES = 500
MAX_GEOJSON_RESPONSE_BYTES = 2 * 1024 * 1024  # 2 MiB


class FaultUncertaintyTuple(Contract):
    """GEM GAF-DB (most_likely, min, max) uncertainty representation. Missing bounds remain None."""

    most_likely: ScientificNumber | None = None
    min_value: ScientificNumber | None = None
    max_value: ScientificNumber | None = None
    unit: StrictStr


class FaultMeasurementUncertainty(Contract):
    """Fault parameter uncertainties preserved verbatim without fabricating missing values."""

    average_dip: FaultUncertaintyTuple | None = None
    average_rake: FaultUncertaintyTuple | None = None
    net_slip_rate: FaultUncertaintyTuple | None = None
    upper_seis_depth: FaultUncertaintyTuple | None = None
    lower_seis_depth: FaultUncertaintyTuple | None = None
    epistemic_quality: StrictInt | None = None
    accuracy_scale_denominator: StrictInt | None = None
    missing_attributes: tuple[StrictStr, ...] = ()


class FaultSourceReference(Contract):
    """Per-segment source, license, DOI, and share-alike provenance."""

    source_code: StrictStr = GEM_GAF_SOURCE_CODE
    dataset_code: StrictStr = GEM_GAF_DATASET_CODE
    catalog_name: StrictStr | None = None
    catalog_id: StrictStr
    reference_text: StrictStr | None = None
    doi: StrictStr = GEM_GAF_DOI
    license_spdx: StrictStr = GEM_GAF_LICENSE_SPDX
    attribution: StrictStr = GEM_GAF_ATTRIBUTION
    share_alike_required: StrictBool = True
    pinned_commit_sha: StrictStr = GEM_GAF_PINNED_COMMIT


class FaultGeometryRevision(Contract):
    """Immutable raw or derived AOI-clipped geometry revision."""

    revision_id: UUID
    segment_id: UUID
    geometry_role: Literal["RAW_IMMUTABLE", "DERIVED_AOI_CLIPPED"]
    crs: Literal["EPSG:4326"] = "EPSG:4326"
    geometry_type: Literal["LineString", "MultiLineString"]
    vertex_count: StrictInt = Field(ge=2)
    geodesic_length_km: ScientificNumber = Field(ge=0.0)
    was_repaired: StrictBool = False
    repair_reason: StrictStr | None = None
    aoi_code: StrictStr | None = None
    outer_buffer_deg: ScientificNumber | None = None
    geometry_sha256: StrictStr
    wkt: StrictStr


class ActiveFaultDataset(Contract):
    """Versioned active fault dataset metadata with license and buffer provenance."""

    dataset_id: UUID
    dataset_code: StrictStr
    source_code: StrictStr
    dataset_version: StrictStr
    pinned_commit_sha: StrictStr
    doi: StrictStr
    license_spdx: StrictStr
    license_verified: StrictBool
    share_alike_required: StrictBool = True
    attribution: StrictStr
    raw_file_sha256: StrictStr
    raw_file_bytes: StrictInt = Field(ge=0)
    total_global_features: StrictInt = Field(ge=0)
    valid_buffered_segments: StrictInt = Field(ge=0)
    aegean_aoi_segments: StrictInt = Field(ge=0)
    mugla_offshore_segments: StrictInt = Field(ge=0)
    invalid_features_rejected: StrictInt = Field(ge=0)
    duplicate_features_flagged: StrictInt = Field(ge=0)
    aoi_code: StrictStr
    outer_buffer_policy_version: StrictStr = OUTER_BUFFER_POLICY_VERSION
    outer_buffer_deg: ScientificNumber = OUTER_BUFFER_DEG
    outer_buffer_is_new_aoi: Literal[False] = False
    coverage_west: ScientificNumber
    coverage_south: ScientificNumber
    coverage_east: ScientificNumber
    coverage_north: ScientificNumber
    method_version: StrictStr = FAULT_GEOMETRY_METHOD_VERSION
    retrieved_at: UtcTime
    as_of_eligible: Literal[False] = False
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False


class ActiveFaultSegment(Contract):
    """Validated active fault segment with immutable raw geometry and optional AOI-clipped derivative."""

    segment_id: UUID
    dataset_id: UUID
    catalog_id: StrictStr
    catalog_name: StrictStr | None = None
    fault_name: StrictStr | None = None
    slip_type: StrictStr | None = None
    intersects_aegean_aoi: StrictBool
    intersects_aegean_buffer: StrictBool
    intersects_mugla_offshore: StrictBool
    raw_geometry_sha256: StrictStr
    raw_geometry_wkt: StrictStr
    derived_clipped_wkt: StrictStr | None = None
    geodesic_length_km: ScientificNumber = Field(ge=0.0)
    bbox_west: ScientificNumber
    bbox_south: ScientificNumber
    bbox_east: ScientificNumber
    bbox_north: ScientificNumber
    uncertainty: FaultMeasurementUncertainty
    source_reference: FaultSourceReference
    was_repaired: StrictBool = False
    repair_reason: StrictStr | None = None
    validation_status: Literal["VALID", "REPAIRED_VALID"] = "VALID"
    is_duplicate_flagged: StrictBool = False
    as_of_eligible: Literal[False] = False
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False


class FaultProximityResult(Contract):
    """2D surface WGS84 geodesic point-to-line proximity result — NEVER causal fault association."""

    proximity_id: UUID
    event_id: StrictStr
    dataset_id: UUID
    event_latitude: ScientificNumber
    event_longitude: ScientificNumber
    event_depth_km: ScientificNumber | None = None
    nearest_segment_id: UUID | None = None
    nearest_catalog_id: StrictStr | None = None
    nearest_slip_type: StrictStr | None = None
    nearest_point_latitude: ScientificNumber | None = None
    nearest_point_longitude: ScientificNumber | None = None
    distance_m: ScientificNumber | None = None
    distance_km: ScientificNumber | None = None
    distance_metric: Literal["WGS84_GEODESIC_SURFACE_2D_POINT_TO_LINE"] = (
        "WGS84_GEODESIC_SURFACE_2D_POINT_TO_LINE"
    )
    is_3d_fault_plane_distance: Literal[False] = False
    distance_to_coverage_boundary_km: ScientificNumber | None = None
    coverage_status: Literal["OK", "BOUNDARY_LIMITED", "INSUFFICIENT_FAULT_COVERAGE"]
    boundary_warning: StrictStr | None = None
    fault_association_confirmed: Literal[False] = False
    causal_attribution: Literal["NOT_ESTABLISHED"] = "NOT_ESTABLISHED"
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False
    method_version: StrictStr = FAULT_PROXIMITY_METHOD_VERSION


class FaultSourceReadiness(Contract):
    """License and access readiness status for each geological fault source."""

    source_code: StrictStr
    name: StrictStr
    status: Literal[
        "READY_OPEN_LICENSE",
        "BLOCKED_REDISTRIBUTION_RESTRICTED",
        "BLOCKED_RIGHTS_UNKNOWN",
        "BLOCKED_NO_HTTPS",
        "BLOCKED_TLS_CHAIN",
    ]
    license_spdx: StrictStr | None = None
    allowed_for_ingestion: StrictBool
    reason: StrictStr


class FaultDatasetReadiness(Contract):
    """Readiness matrix for EQ-3 active fault sources."""

    module: Literal["earthquake_active_faults"] = "earthquake_active_faults"
    phase: Literal["EQ-3"] = "EQ-3"
    automatic_collection_enabled: Literal[False] = False
    outer_buffer_policy_version: StrictStr = OUTER_BUFFER_POLICY_VERSION
    outer_buffer_deg: ScientificNumber = OUTER_BUFFER_DEG
    sources: tuple[FaultSourceReadiness, ...]
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False


class FaultIngestionBundle(Contract):
    """Complete deterministic output of ingesting a fault dataset for an AOI."""

    dataset: ActiveFaultDataset
    segments: tuple[ActiveFaultSegment, ...]
    revisions: tuple[FaultGeometryRevision, ...]
    rejected_details: tuple[StrictStr, ...] = ()


def get_fault_readiness() -> FaultDatasetReadiness:
    """Return EQ-3 geological fault source readiness while keeping restricted sources blocked."""
    return FaultDatasetReadiness(
        sources=(
            FaultSourceReadiness(
                source_code=GEM_GAF_SOURCE_CODE,
                name="GEM Global Active Faults Database (GEM GAF-DB)",
                status="READY_OPEN_LICENSE",
                license_spdx=GEM_GAF_LICENSE_SPDX,
                allowed_for_ingestion=True,
                reason=(
                    "Open CC-BY-SA-4.0 data license verified in LICENSE.txt and README.md "
                    f"(pinned commit {GEM_GAF_PINNED_COMMIT[:12]}, DOI {GEM_GAF_DOI})."
                ),
            ),
            FaultSourceReadiness(
                source_code="mta_active_faults",
                name="MTA Active Fault Map of Turkey",
                status="BLOCKED_REDISTRIBUTION_RESTRICTED",
                license_spdx=None,
                allowed_for_ingestion=False,
                reason="Redistribution and automated ingestion restricted; requires explicit MTA written permission.",
            ),
            FaultSourceReadiness(
                source_code="afad_tdth",
                name="AFAD Earthquake / Fault Services",
                status="BLOCKED_RIGHTS_UNKNOWN",
                license_spdx=None,
                allowed_for_ingestion=False,
                reason="Explicit machine-readable open redistribution license not verified; fail-closed.",
            ),
            FaultSourceReadiness(
                source_code="koeri_boun",
                name="KOERI (Kandilli Observatory)",
                status="BLOCKED_NO_HTTPS",
                license_spdx=None,
                allowed_for_ingestion=False,
                reason="No verified HTTPS endpoint with open data license; fail-closed.",
            ),
            FaultSourceReadiness(
                source_code="efehr_eshm20",
                name="EFEHR / ESHM20 Fault & Hazard Services",
                status="BLOCKED_TLS_CHAIN",
                license_spdx="CC-BY-4.0",
                allowed_for_ingestion=False,
                reason="Upstream TLS certificate chain verification failed; fail-closed until verified.",
            ),
        )
    )


def verify_fault_license_gate(license_spdx: str | None) -> None:
    """Fail-closed license gate: reject unknown or restricted fault licenses before ingestion."""
    if not license_spdx or license_spdx.strip().upper() not in ALLOWED_FAULT_LICENSES:
        raise ValueError(
            f"Fault ingestion blocked by license gate: license_spdx={license_spdx!r} "
            f"is not in allowed open licenses {sorted(ALLOWED_FAULT_LICENSES)}."
        )


def buffered_bbox(bbox: BoundingBox, buffer_deg: float = OUTER_BUFFER_DEG) -> BoundingBox:
    """Expand an AOI bounding box by buffer_deg strictly for edge-effect protection (NOT a new AOI)."""
    return BoundingBox(
        west=max(-180.0, round(bbox.west - buffer_deg, 6)),
        east=min(180.0, round(bbox.east + buffer_deg, 6)),
        south=max(-90.0, round(bbox.south - buffer_deg, 6)),
        north=min(90.0, round(bbox.north + buffer_deg, 6)),
    )


def parse_gem_tuple(raw: Any, unit: str) -> FaultUncertaintyTuple | None:
    """Parse GEM '(most_likely,min,max)' tuple strings without fabricating missing values."""
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    if text.startswith("(") and text.endswith(")"):
        text = text[1:-1]
    parts = [p.strip() for p in text.split(",")]
    vals: list[float | None] = []
    for p in parts[:3]:
        if not p:
            vals.append(None)
        else:
            try:
                num = float(p)
                vals.append(num if math.isfinite(num) else None)
            except ValueError:
                vals.append(None)
    while len(vals) < 3:
        vals.append(None)
    if all(v is None for v in vals):
        return None
    return FaultUncertaintyTuple(
        most_likely=vals[0],
        min_value=vals[1],
        max_value=vals[2],
        unit=unit,
    )


def _parse_optional_int(raw: Any) -> int | None:
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    try:
        return int(float(text))
    except ValueError:
        return None


def _extract_lines(geom: LineString | MultiLineString) -> list[list[tuple[float, float]]]:
    if isinstance(geom, LineString):
        return [[(float(c[0]), float(c[1])) for c in geom.coords]]
    return [[(float(c[0]), float(c[1])) for c in part.coords] for part in geom.geoms]


def _validate_wgs84_coords(lines: list[list[tuple[float, float]]]) -> tuple[bool, str | None]:
    if not lines:
        return False, "empty_geometry"
    for line in lines:
        if len(line) < 2:
            return False, "insufficient_vertices"
        for lon, lat in line:
            if not (math.isfinite(lon) and math.isfinite(lat)):
                return False, "non_finite_coordinate"
            if lon < -180.0 or lon > 180.0 or lat < -90.0 or lat > 90.0:
                return False, "coordinate_out_of_wgs84_bounds"
    return True, None


def compute_geodesic_length_km(geom: LineString | MultiLineString) -> float:
    """Compute exact WGS84 ellipsoidal length of a LineString or MultiLineString in km."""
    total_m = 0.0
    for line in _extract_lines(geom):
        lons = [pt[0] for pt in line]
        lats = [pt[1] for pt in line]
        total_m += abs(_WGS84_GEOD.line_length(lons, lats))
    return round(total_m / 1000.0, 6)


def _geometry_vertex_count(geom: LineString | MultiLineString) -> int:
    return sum(len(line) for line in _extract_lines(geom))


def _canonical_multiline(geom: LineString | MultiLineString) -> MultiLineString:
    if isinstance(geom, MultiLineString):
        return geom
    return MultiLineString([geom])


def _normalize_clipped_geometry(clipped: Any) -> LineString | MultiLineString | None:
    if clipped is None or clipped.is_empty:
        return None
    if isinstance(clipped, (LineString, MultiLineString)):
        return clipped
    if hasattr(clipped, "geoms"):
        line_parts = [g for g in clipped.geoms if isinstance(g, (LineString, MultiLineString)) and not g.is_empty]
        if not line_parts:
            return None
        merged = linemerge(line_parts)
        if isinstance(merged, (LineString, MultiLineString)) and not merged.is_empty:
            return merged
    return None


def ingest_gem_geojson(
    geojson_data: dict[str, Any],
    *,
    raw_file_sha256: str,
    raw_file_bytes: int,
    aoi_code: str = "eq-aoi-aegean-v1",
    outer_buffer_deg: float = OUTER_BUFFER_DEG,
    license_spdx: str = GEM_GAF_LICENSE_SPDX,
    pinned_commit_sha: str = GEM_GAF_PINNED_COMMIT,
    retrieved_at: datetime | None = None,
) -> FaultIngestionBundle:
    """Validate, filter, and package GEM GAF-DB GeoJSON into immutable raw + clipped fault records."""
    verify_fault_license_gate(license_spdx)
    if aoi_code not in AOI_BY_KEY:
        raise ValueError(f"Unknown earthquake AOI code: {aoi_code!r}")

    aegean_aoi = AOI_BY_KEY[aoi_code].bounds_wgs84
    mugla_aoi = AOI_BY_KEY["eq-aoi-mugla-offshore-v1"].bounds_wgs84
    buf_bounds = buffered_bbox(aegean_aoi, buffer_deg=outer_buffer_deg)

    aegean_box = box(aegean_aoi.west, aegean_aoi.south, aegean_aoi.east, aegean_aoi.north)
    mugla_box = box(mugla_aoi.west, mugla_aoi.south, mugla_aoi.east, mugla_aoi.north)
    buf_box = box(buf_bounds.west, buf_bounds.south, buf_bounds.east, buf_bounds.north)

    features = geojson_data.get("features")
    if not isinstance(features, list):
        raise ValueError("Invalid GeoJSON FeatureCollection: missing 'features' list.")

    dataset_id = uuid5(
        _EQ3_NAMESPACE,
        f"{GEM_GAF_DATASET_CODE}:{pinned_commit_sha}:{raw_file_sha256}:{aoi_code}:{outer_buffer_deg}",
    )
    ts = retrieved_at or datetime.now(UTC)

    segments: list[ActiveFaultSegment] = []
    revisions: list[FaultGeometryRevision] = []
    rejected_details: list[str] = []
    seen_geom_hashes: set[str] = set()
    invalid_count = 0
    duplicate_count = 0
    aegean_count = 0
    mugla_count = 0

    for idx, feat in enumerate(features):
        if not isinstance(feat, dict):
            invalid_count += 1
            rejected_details.append(f"feature[{idx}]: not_a_dict")
            continue
        geom_obj = feat.get("geometry")
        props = feat.get("properties") or {}
        if not isinstance(geom_obj, dict):
            invalid_count += 1
            rejected_details.append(f"feature[{idx}]: missing_geometry")
            continue
        gtype = geom_obj.get("type")
        if gtype not in {"LineString", "MultiLineString"}:
            invalid_count += 1
            rejected_details.append(f"feature[{idx}]: unsupported_geometry_type={gtype}")
            continue

        try:
            geom = shape(geom_obj)
        except Exception as exc:  # noqa: BLE001
            invalid_count += 1
            rejected_details.append(f"feature[{idx}]: shape_parse_error={exc}")
            continue

        if geom.is_empty:
            invalid_count += 1
            rejected_details.append(f"feature[{idx}]: empty_geometry")
            continue

        # Fast spatial filter: only process features intersecting the buffered AOI
        if not geom.intersects(buf_box):
            continue

        was_repaired = False
        repair_reason: str | None = None
        if not geom.is_valid:
            reason_str = shapely_validation.explain_validity(geom)
            repaired = shapely_validation.make_valid(geom)
            norm_repaired = _normalize_clipped_geometry(repaired)
            if norm_repaired is None or not norm_repaired.is_valid:
                invalid_count += 1
                rejected_details.append(f"feature[{idx}]: unrepairable_invalid_geometry={reason_str}")
                continue
            geom = norm_repaired
            was_repaired = True
            repair_reason = f"shapely.make_valid: {reason_str}"

        lines = _extract_lines(geom)
        coords_ok, coord_err = _validate_wgs84_coords(lines)
        if not coords_ok:
            invalid_count += 1
            rejected_details.append(f"feature[{idx}]: {coord_err}")
            continue

        geod_len_km = compute_geodesic_length_km(geom)
        if geod_len_km <= 0.0:
            invalid_count += 1
            rejected_details.append(f"feature[{idx}]: zero_length_geometry")
            continue

        # Preserve immutable raw geometry (canonicalized to MultiLineString WKT for PostGIS uniformity)
        raw_ml = _canonical_multiline(geom)
        raw_wkt = raw_ml.wkt
        raw_sha = hashlib.sha256(raw_wkt.encode("utf-8")).hexdigest()

        is_dup = raw_sha in seen_geom_hashes
        if is_dup:
            duplicate_count += 1
        seen_geom_hashes.add(raw_sha)

        catalog_id = str(props.get("catalog_id") or f"GEM_ROW_{idx}").strip()
        catalog_name = str(props.get("catalog_name")).strip() if props.get("catalog_name") else None
        fault_name = (
            str(props.get("name") or props.get("fz_name")).strip()
            if (props.get("name") or props.get("fz_name"))
            else None
        )
        slip_type = str(props.get("slip_type")).strip() if props.get("slip_type") else None

        avg_dip = parse_gem_tuple(props.get("average_dip"), "degrees")
        avg_rake = parse_gem_tuple(props.get("average_rake"), "degrees")
        slip_rate = parse_gem_tuple(props.get("net_slip_rate"), "mm/yr")
        upper_depth = parse_gem_tuple(props.get("upper_seis_depth"), "km")
        lower_depth = parse_gem_tuple(props.get("lower_seis_depth"), "km")
        epistemic_q = _parse_optional_int(props.get("epistemic_quality"))
        accuracy_denom = _parse_optional_int(props.get("accuracy"))

        missing_attrs = tuple(
            name
            for name, val in (
                ("fault_name", fault_name),
                ("slip_type", slip_type),
                ("average_dip", avg_dip),
                ("average_rake", avg_rake),
                ("net_slip_rate", slip_rate),
                ("upper_seis_depth", upper_depth),
                ("lower_seis_depth", lower_depth),
                ("epistemic_quality", epistemic_q),
                ("accuracy_scale_denominator", accuracy_denom),
            )
            if val is None
        )

        intersects_aegean = bool(geom.intersects(aegean_box))
        intersects_mugla = bool(geom.intersects(mugla_box))
        if intersects_aegean:
            aegean_count += 1
        if intersects_mugla:
            mugla_count += 1

        clipped_geom = _normalize_clipped_geometry(geom.intersection(buf_box))
        derived_clipped_wkt = (
            _canonical_multiline(clipped_geom).wkt if clipped_geom is not None else None
        )

        minx, miny, maxx, maxy = geom.bounds
        seg_id = uuid5(_EQ3_NAMESPACE, f"{dataset_id}:{catalog_id}:{raw_sha}:{idx}")

        seg = ActiveFaultSegment(
            segment_id=seg_id,
            dataset_id=dataset_id,
            catalog_id=catalog_id,
            catalog_name=catalog_name,
            fault_name=fault_name,
            slip_type=slip_type,
            intersects_aegean_aoi=intersects_aegean,
            intersects_aegean_buffer=True,
            intersects_mugla_offshore=intersects_mugla,
            raw_geometry_sha256=raw_sha,
            raw_geometry_wkt=raw_wkt,
            derived_clipped_wkt=derived_clipped_wkt,
            geodesic_length_km=geod_len_km,
            bbox_west=round(minx, 6),
            bbox_south=round(miny, 6),
            bbox_east=round(maxx, 6),
            bbox_north=round(maxy, 6),
            uncertainty=FaultMeasurementUncertainty(
                average_dip=avg_dip,
                average_rake=avg_rake,
                net_slip_rate=slip_rate,
                upper_seis_depth=upper_depth,
                lower_seis_depth=lower_depth,
                epistemic_quality=epistemic_q,
                accuracy_scale_denominator=accuracy_denom,
                missing_attributes=missing_attrs,
            ),
            source_reference=FaultSourceReference(
                catalog_name=catalog_name,
                catalog_id=catalog_id,
                reference_text=str(props.get("reference")).strip() if props.get("reference") else None,
                license_spdx=license_spdx,
                pinned_commit_sha=pinned_commit_sha,
            ),
            was_repaired=was_repaired,
            repair_reason=repair_reason,
            validation_status="REPAIRED_VALID" if was_repaired else "VALID",
            is_duplicate_flagged=is_dup,
        )
        segments.append(seg)

        # Immutable raw revision
        revisions.append(
            FaultGeometryRevision(
                revision_id=uuid5(_EQ3_NAMESPACE, f"rev:raw:{seg_id}:{raw_sha}"),
                segment_id=seg_id,
                geometry_role="RAW_IMMUTABLE",
                geometry_type="MultiLineString",
                vertex_count=_geometry_vertex_count(raw_ml),
                geodesic_length_km=geod_len_km,
                was_repaired=was_repaired,
                repair_reason=repair_reason,
                aoi_code=None,
                outer_buffer_deg=None,
                geometry_sha256=raw_sha,
                wkt=raw_wkt,
            )
        )
        # Derived buffered-AOI clipped revision
        if clipped_geom is not None and derived_clipped_wkt is not None:
            clip_ml = _canonical_multiline(clipped_geom)
            clip_sha = hashlib.sha256(derived_clipped_wkt.encode("utf-8")).hexdigest()
            revisions.append(
                FaultGeometryRevision(
                    revision_id=uuid5(_EQ3_NAMESPACE, f"rev:clip:{seg_id}:{clip_sha}"),
                    segment_id=seg_id,
                    geometry_role="DERIVED_AOI_CLIPPED",
                    geometry_type="MultiLineString",
                    vertex_count=_geometry_vertex_count(clip_ml),
                    geodesic_length_km=compute_geodesic_length_km(clip_ml),
                    was_repaired=was_repaired,
                    repair_reason=repair_reason,
                    aoi_code=aoi_code,
                    outer_buffer_deg=outer_buffer_deg,
                    geometry_sha256=clip_sha,
                    wkt=derived_clipped_wkt,
                )
            )

    dataset = ActiveFaultDataset(
        dataset_id=dataset_id,
        dataset_code=GEM_GAF_DATASET_CODE,
        source_code=GEM_GAF_SOURCE_CODE,
        dataset_version=f"commit-{pinned_commit_sha[:12]}",
        pinned_commit_sha=pinned_commit_sha,
        doi=GEM_GAF_DOI,
        license_spdx=license_spdx,
        license_verified=True,
        share_alike_required=(license_spdx.upper() == "CC-BY-SA-4.0"),
        attribution=GEM_GAF_ATTRIBUTION,
        raw_file_sha256=raw_file_sha256,
        raw_file_bytes=raw_file_bytes,
        total_global_features=len(features),
        valid_buffered_segments=len(segments),
        aegean_aoi_segments=aegean_count,
        mugla_offshore_segments=mugla_count,
        invalid_features_rejected=invalid_count,
        duplicate_features_flagged=duplicate_count,
        aoi_code=aoi_code,
        outer_buffer_policy_version=OUTER_BUFFER_POLICY_VERSION,
        outer_buffer_deg=outer_buffer_deg,
        coverage_west=buf_bounds.west,
        coverage_south=buf_bounds.south,
        coverage_east=buf_bounds.east,
        coverage_north=buf_bounds.north,
        retrieved_at=ts,
    )
    return FaultIngestionBundle(
        dataset=dataset,
        segments=tuple(segments),
        revisions=tuple(revisions),
        rejected_details=tuple(rejected_details[:50]),
    )


def load_gem_geojson_file(
    path: Path,
    *,
    aoi_code: str = "eq-aoi-aegean-v1",
    outer_buffer_deg: float = OUTER_BUFFER_DEG,
) -> FaultIngestionBundle:
    """Load and ingest a local GEM GAF-DB GeoJSON file with SHA-256 verification."""
    raw_bytes = path.read_bytes()
    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    data = json.loads(raw_bytes.decode("utf-8"))
    return ingest_gem_geojson(
        data,
        raw_file_sha256=sha256,
        raw_file_bytes=len(raw_bytes),
        aoi_code=aoi_code,
        outer_buffer_deg=outer_buffer_deg,
    )


# ---------------------------------------------------------------------------
# WGS84 Ellipsoidal Point-to-Line Geodesic Proximity Engine
# ---------------------------------------------------------------------------

_INV_PHI = (math.sqrt(5.0) - 1.0) / 2.0  # ~0.61803398875
_INV_PHI2 = (3.0 - math.sqrt(5.0)) / 2.0  # ~0.38196601125


def _approx_point_to_segment_km(
    lon: float,
    lat: float,
    lon1: float,
    lat1: float,
    lon2: float,
    lat2: float,
) -> float:
    """Fast local equirectangular approximation in km strictly for candidate pre-filtering."""
    cos_lat = math.cos(math.radians(lat))
    px, py = lon * cos_lat, lat
    ax, ay = lon1 * cos_lat, lat1
    bx, by = lon2 * cos_lat, lat2
    dx, dy = bx - ax, by - ay
    denom = dx * dx + dy * dy
    if denom <= 1e-18:
        t = 0.0
    else:
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / denom))
    cx, cy = ax + t * dx, ay + t * dy
    return math.hypot(px - cx, py - cy) * 111.195


def point_to_geodesic_segment_m(
    lon: float,
    lat: float,
    lon1: float,
    lat1: float,
    lon2: float,
    lat2: float,
    *,
    iterations: int = 18,
) -> tuple[float, float, float]:
    """Exact WGS84 ellipsoidal distance (m) and nearest (lon, lat) on geodesic arc A->B.

    Uses golden-section search along the WGS84 geodesic from A to B; achieves sub-meter
    precision without projecting to a single UTM zone and without vertex-only approximation.
    """
    az12, _, seg_len_m = _WGS84_GEOD.inv(lon1, lat1, lon2, lat2)
    if seg_len_m <= 1e-6:
        _, _, d0 = _WGS84_GEOD.inv(lon, lat, lon1, lat1)
        return float(d0), lon1, lat1

    def dist_at(t: float) -> tuple[float, float, float]:
        if t <= 0.0:
            qlon, qlat = lon1, lat1
        elif t >= 1.0:
            qlon, qlat = lon2, lat2
        else:
            qlon, qlat, _ = _WGS84_GEOD.fwd(lon1, lat1, az12, t * seg_len_m)
        _, _, d_m = _WGS84_GEOD.inv(lon, lat, qlon, qlat)
        return float(d_m), float(qlon), float(qlat)

    a, b = 0.0, 1.0
    c = a + _INV_PHI2 * (b - a)
    d = a + _INV_PHI * (b - a)
    fc = dist_at(c)
    fd = dist_at(d)

    for _ in range(iterations):
        if fc[0] <= fd[0]:
            b = d
            d = c
            fd = fc
            c = a + _INV_PHI2 * (b - a)
            fc = dist_at(c)
        else:
            a = c
            c = d
            fc = fd
            d = a + _INV_PHI * (b - a)
            fd = dist_at(d)

    # Compare endpoints explicitly so boundary optima are exact.
    candidates = [dist_at(0.0), dist_at(1.0), fc, fd]
    return min(candidates, key=lambda item: item[0])


def point_to_linestring_geodesic_m(
    lon: float,
    lat: float,
    lines: list[list[tuple[float, float]]],
) -> tuple[float, float, float]:
    """Compute exact WGS84 point-to-polyline distance (m) and nearest (lon, lat)."""
    edge_approx: list[tuple[float, tuple[float, float], tuple[float, float]]] = []
    min_approx = math.inf
    for line in lines:
        for i in range(len(line) - 1):
            p1, p2 = line[i], line[i + 1]
            approx = _approx_point_to_segment_km(lon, lat, p1[0], p1[1], p2[0], p2[1])
            edge_approx.append((approx, p1, p2))
            if approx < min_approx:
                min_approx = approx

    # Evaluate exact WGS84 geodesic on edges within a tight safety envelope around min_approx
    threshold = min_approx * 1.05 + 0.5
    best: tuple[float, float, float] = (math.inf, lon, lat)
    for approx, p1, p2 in edge_approx:
        if approx <= threshold:
            res = point_to_geodesic_segment_m(lon, lat, p1[0], p1[1], p2[0], p2[1])
            if res[0] < best[0]:
                best = res
    return best


def distance_to_bbox_boundary_km(lon: float, lat: float, bounds: BoundingBox) -> float:
    """Minimum WGS84 geodesic distance (km) from an interior point to the 4 coverage bbox edges."""
    _, _, d_west = _WGS84_GEOD.inv(lon, lat, bounds.west, lat)
    _, _, d_east = _WGS84_GEOD.inv(lon, lat, bounds.east, lat)
    _, _, d_south = _WGS84_GEOD.inv(lon, lat, lon, bounds.south)
    _, _, d_north = _WGS84_GEOD.inv(lon, lat, lon, bounds.north)
    return float(round(min(abs(d_west), abs(d_east), abs(d_south), abs(d_north)) / 1000.0, 6))


class FaultProximityIndex:
    """In-memory WGS84 geodesic point-to-line proximity calculator with AOI edge-effect detection."""

    def __init__(
        self,
        dataset: ActiveFaultDataset,
        segments: tuple[ActiveFaultSegment, ...] | list[ActiveFaultSegment],
    ) -> None:
        self.dataset = dataset
        self.segments = tuple(segments)
        self.coverage_bounds = BoundingBox(
            west=dataset.coverage_west,
            south=dataset.coverage_south,
            east=dataset.coverage_east,
            north=dataset.coverage_north,
        )
        # Pre-parse immutable raw coordinates once for fast exact geodesic batch queries
        self._parsed_lines: list[list[list[tuple[float, float]]]] = []
        for seg in self.segments:
            from shapely import wkt as shapely_wkt

            geom = shapely_wkt.loads(seg.raw_geometry_wkt)
            self._parsed_lines.append(_extract_lines(geom))

    def compute_proximity(
        self,
        *,
        event_id: str,
        latitude: float,
        longitude: float,
        depth_km: float | None = None,
    ) -> FaultProximityResult:
        """Compute 2D surface WGS84 geodesic point-to-line distance to nearest active fault."""
        prox_id = uuid5(
            _EQ3_NAMESPACE,
            f"prox:{self.dataset.dataset_id}:{event_id}:{latitude:.6f}:{longitude:.6f}",
        )
        if not self.segments:
            return FaultProximityResult(
                proximity_id=prox_id,
                event_id=event_id,
                dataset_id=self.dataset.dataset_id,
                event_latitude=latitude,
                event_longitude=longitude,
                event_depth_km=depth_km,
                coverage_status="INSUFFICIENT_FAULT_COVERAGE",
                boundary_warning="No active fault segments available in dataset.",
            )

        inside_coverage = (
            self.coverage_bounds.west <= longitude <= self.coverage_bounds.east
            and self.coverage_bounds.south <= latitude <= self.coverage_bounds.north
        )
        if not inside_coverage:
            return FaultProximityResult(
                proximity_id=prox_id,
                event_id=event_id,
                dataset_id=self.dataset.dataset_id,
                event_latitude=latitude,
                event_longitude=longitude,
                event_depth_km=depth_km,
                coverage_status="INSUFFICIENT_FAULT_COVERAGE",
                boundary_warning=(
                    "Event coordinates lie outside active fault dataset buffered coverage bounds "
                    f"[{self.coverage_bounds.west}, {self.coverage_bounds.south}, "
                    f"{self.coverage_bounds.east}, {self.coverage_bounds.north}]."
                ),
            )

        # Fast approximate lower bound across all segments using bbox pruning
        cos_lat = math.cos(math.radians(latitude))
        seg_approx: list[tuple[float, int]] = []
        min_approx = math.inf
        for idx, seg in enumerate(self.segments):
            # Conservative bbox lower bound in km
            dx_deg = max(seg.bbox_west - longitude, 0.0, longitude - seg.bbox_east)
            dy_deg = max(seg.bbox_south - latitude, 0.0, latitude - seg.bbox_north)
            bbox_lb_km = math.hypot(dx_deg * cos_lat, dy_deg) * 110.0
            if bbox_lb_km > min_approx * 1.06 + 1.0:
                continue
            best_seg_approx = math.inf
            for line in self._parsed_lines[idx]:
                for i in range(len(line) - 1):
                    p1, p2 = line[i], line[i + 1]
                    d_approx = _approx_point_to_segment_km(longitude, latitude, p1[0], p1[1], p2[0], p2[1])
                    if d_approx < best_seg_approx:
                        best_seg_approx = d_approx
            seg_approx.append((best_seg_approx, idx))
            if best_seg_approx < min_approx:
                min_approx = best_seg_approx

        envelope = min_approx * 1.05 + 1.0
        best_dist_m = math.inf
        best_lon = longitude
        best_lat = latitude
        best_idx = -1
        for approx_km, idx in seg_approx:
            if approx_km <= envelope:
                d_m, qlon, qlat = point_to_linestring_geodesic_m(
                    longitude, latitude, self._parsed_lines[idx]
                )
                if d_m < best_dist_m:
                    best_dist_m = d_m
                    best_lon = qlon
                    best_lat = qlat
                    best_idx = idx

        nearest_seg = self.segments[best_idx]
        dist_m_round = round(best_dist_m, 2)
        dist_km_round = round(best_dist_m / 1000.0, 4)
        dist_to_boundary_km = distance_to_bbox_boundary_km(
            longitude, latitude, self.coverage_bounds
        )

        if dist_km_round > dist_to_boundary_km:
            coverage_status: Literal["OK", "BOUNDARY_LIMITED", "INSUFFICIENT_FAULT_COVERAGE"] = (
                "BOUNDARY_LIMITED"
            )
            boundary_warning: str | None = (
                f"Nearest mapped fault ({dist_km_round:.2f} km) is farther than the fault coverage "
                f"boundary ({dist_to_boundary_km:.2f} km); an unmapped fault outside the buffered "
                "domain could be closer."
            )
        else:
            coverage_status = "OK"
            boundary_warning = None

        return FaultProximityResult(
            proximity_id=prox_id,
            event_id=event_id,
            dataset_id=self.dataset.dataset_id,
            event_latitude=latitude,
            event_longitude=longitude,
            event_depth_km=depth_km,
            nearest_segment_id=nearest_seg.segment_id,
            nearest_catalog_id=nearest_seg.catalog_id,
            nearest_slip_type=nearest_seg.slip_type,
            nearest_point_latitude=round(best_lat, 6),
            nearest_point_longitude=round(best_lon, 6),
            distance_m=dist_m_round,
            distance_km=dist_km_round,
            distance_to_coverage_boundary_km=dist_to_boundary_km,
            coverage_status=coverage_status,
            boundary_warning=boundary_warning,
        )


def build_bounded_geojson(
    dataset: ActiveFaultDataset,
    segments: list[ActiveFaultSegment],
    *,
    bbox: BoundingBox | None = None,
    limit: int = 200,
    geometry_mode: Literal["raw", "clipped"] = "clipped",
) -> dict[str, Any]:
    """Build a bounded GeoJSON FeatureCollection with CC-BY-SA-4.0 attribution and size guardrails."""
    from shapely import wkt as shapely_wkt

    if limit < 1 or limit > MAX_GEOJSON_FEATURES:
        raise ValueError(f"GeoJSON feature limit must be between 1 and {MAX_GEOJSON_FEATURES}.")

    filtered = segments
    if bbox is not None:
        filtered = [
            s
            for s in segments
            if not (
                s.bbox_east < bbox.west
                or s.bbox_west > bbox.east
                or s.bbox_north < bbox.south
                or s.bbox_south > bbox.north
            )
        ]

    truncated = len(filtered) > limit
    selected = filtered[:limit]
    features: list[dict[str, Any]] = []
    for seg in selected:
        wkt_str = (
            seg.derived_clipped_wkt
            if (geometry_mode == "clipped" and seg.derived_clipped_wkt)
            else seg.raw_geometry_wkt
        )
        geom = shapely_wkt.loads(wkt_str)
        features.append(
            {
                "type": "Feature",
                "id": str(seg.segment_id),
                "geometry": mapping(geom),
                "properties": {
                    "segment_id": str(seg.segment_id),
                    "catalog_id": seg.catalog_id,
                    "catalog_name": seg.catalog_name,
                    "fault_name": seg.fault_name,
                    "slip_type": seg.slip_type,
                    "geodesic_length_km": seg.geodesic_length_km,
                    "intersects_aegean_aoi": seg.intersects_aegean_aoi,
                    "intersects_mugla_offshore": seg.intersects_mugla_offshore,
                    "validation_status": seg.validation_status,
                    "license_spdx": seg.source_reference.license_spdx,
                },
            }
        )

    payload = {
        "type": "FeatureCollection",
        "metadata": {
            "dataset_id": str(dataset.dataset_id),
            "dataset_code": dataset.dataset_code,
            "pinned_commit_sha": dataset.pinned_commit_sha,
            "doi": dataset.doi,
            "license_spdx": dataset.license_spdx,
            "share_alike_required": dataset.share_alike_required,
            "attribution": dataset.attribution,
            "geometry_mode": geometry_mode,
            "feature_count": len(features),
            "total_matching_features": len(filtered),
            "truncated": truncated,
            "official_warning": False,
            "official_early_warning": False,
            "as_of_eligible": False,
        },
        "features": features,
    }
    encoded_size = len(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    if encoded_size > MAX_GEOJSON_RESPONSE_BYTES:
        raise ValueError(
            f"GeoJSON response size ({encoded_size} bytes) exceeds {MAX_GEOJSON_RESPONSE_BYTES} byte limit; "
            "narrow bbox or lower limit."
        )
    return payload
