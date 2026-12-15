"""FL-2C corrected real Türkiye catalog normalization, provenance, spatial semantics, QA & dedup.

Reads already-acquired raw files in `.local/research/flood/fl2/acquisitions/` strictly READ-ONLY
(never modifies raw files and never performs new bulk downloads). Produces processing revision
`FL-2C-v1` under `.local/research/flood/fl2/processed/`.
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from shapely import STRtree, wkb as shapely_wkb, wkt as shapely_wkt  # type: ignore[import-untyped]
from shapely.geometry import mapping  # type: ignore[import-untyped]
from shapely.geometry.base import BaseGeometry  # type: ignore[import-untyped]
from shapely.ops import unary_union  # type: ignore[import-untyped]
from shapely.prepared import prep  # type: ignore[import-untyped]

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.flood.event_contracts import (  # noqa: E402
    CanonicalEventAmbiguityStatus,
    ConflictAssessmentStatus,
    DedupComparisonStatus,
    DuplicateMatchDecision,
    FloodEventType,
    GeometryRole,
    ImpactMetricType,
    RawEventImpact,
    RawHistoricalFloodRecord,
    SpatialPrecision,
    TimePrecision,
)
from afet360_api.flood.event_ingestion import (  # noqa: E402
    ConflictReport,
    FloodEventConflictDetector,
    FloodEventDeduplicator,
    FloodEventIngestionService,
    FloodEventNormalizer,
    FloodEventValidator,
    NormalizedFloodEvent,
)
from afet360_api.flood.geography import (  # noqa: E402
    TURKEY_TRANSBOUNDARY_BBOX,
    ensure_multipolygon,
)
from afet360_api.flood.provinces_ref import resolve_canonical_province  # noqa: E402
from afet360_api.flood.shapefile_reader import (  # noqa: E402
    iter_shapefile_zip,
    load_geojson_features,
)

ACQ_ROOT = REPO_ROOT / ".local" / "research" / "flood" / "fl2" / "acquisitions"
OUT_ROOT = REPO_ROOT / ".local" / "research" / "flood" / "fl2" / "processed"


def _resolve_fl1_raw_dir() -> Path:
    env_dir = os.environ.get("AFET360_FL1_RAW_DIR")
    if env_dir:
        return Path(env_dir)
    local_dir = REPO_ROOT / ".local" / "research" / "flood" / "fl1" / "raw"
    if local_dir.exists():
        return local_dir
    sibling = (
        REPO_ROOT.parent
        / "AFET360-Flood"
        / ".local"
        / "research"
        / "flood"
        / "fl1"
        / "raw"
    )
    if sibling.exists():
        return sibling
    raise FileNotFoundError(
        "FL-1 raw reference directory not found. Set AFET360_FL1_RAW_DIR."
    )


def _parse_gpkg_geom(blob: bytes | None) -> BaseGeometry | None:
    """Parse OGC GeoPackage StandardBinary geometry blob into Shapely geometry."""
    if not blob or len(blob) < 8 or blob[:2] != b"GP":
        return None
    flags = blob[3]
    env_ind = (flags >> 1) & 0x07
    env_sizes = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}
    offset = 8 + env_sizes.get(env_ind, 0)
    if offset >= len(blob):
        return None
    try:
        return shapely_wkb.loads(blob[offset:])
    except Exception:
        return None


def _parse_timestamp(val: Any) -> datetime | None:
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.lower() in ("null", "none", "nan", "nat"):
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        pass
    for fmt in (
        "%Y-%m-%d",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y/%m/%d",
        "%m/%d/%Y",
    ):
        try:
            return datetime.strptime(s[:19], fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def _load_fl1_reference_layers(
    fl1_raw: Path,
) -> tuple[
    list[tuple[str, str, BaseGeometry]],
    BaseGeometry,
    list[tuple[int, BaseGeometry]],
]:
    prov_feats = load_geojson_features(fl1_raw / "geoBoundaries-TUR-ADM1.geojson")
    provs: list[tuple[str, str, BaseGeometry]] = []
    for props, geom in prov_feats:
        mp, _, _ = ensure_multipolygon(geom)
        ref, _ = resolve_canonical_province(
            props.get("shapeISO"), props.get("shapeName")
        )
        provs.append((ref.province_code, ref.name_tr, mp))
    turkey_poly = unary_union([g for _, _, g in provs])

    hybas_l6: list[tuple[int, BaseGeometry]] = []
    for attrs, geom in iter_shapefile_zip(
        fl1_raw / "hybas_eu_lev06_v1c.zip", bbox_filter=TURKEY_TRANSBOUNDARY_BBOX
    ):
        mp, _, _ = ensure_multipolygon(geom)
        if not mp.is_empty:
            hybas_l6.append((int(attrs["HYBAS_ID"]), mp))
    return provs, turkey_poly, hybas_l6


def main() -> None:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    fl1_raw = _resolve_fl1_raw_dir()
    provs, turkey_poly, hybas_l6 = _load_fl1_reference_layers(fl1_raw)
    tr_prep = prep(turkey_poly)
    prov_tree = STRtree([g for _, _, g in provs])
    hybas_tree = STRtree([g for _, g in hybas_l6])

    # 1. Read already-acquired CEMS public activations JSON (read-only)
    cems_path = ACQ_ROOT / "cems_rapid_mapping" / "cems_turkey_flood_activations.json"
    cems_data = json.loads(cems_path.read_text(encoding="utf-8"))

    # 2. Read already-acquired DFO Global Flood Records v0.9.0 GPKG (read-only)
    gpkg_path = ACQ_ROOT / "dfo_global_flood_records_2026" / "Global_Flood_Records.gpkg"
    con = sqlite3.connect(str(gpkg_path))
    con.row_factory = sqlite3.Row
    rows = con.execute("SELECT * FROM combined_floods").fetchall()
    con.close()

    dfo_turkey_records: list[RawHistoricalFloodRecord] = []
    dfo_transboundary_only = 0
    dfo_total_global = len(rows)
    trigger_causes: Counter[str] = Counter()

    for r in rows:
        country_str = str(r["Country"] or "")
        clow = country_str.lower()
        country_match = any(tok in clow for tok in ("turkey", "türkiye", "turkiye"))
        geom = _parse_gpkg_geom(r["geom"])
        geom_intersects_tr = bool(
            geom is not None and not geom.is_empty and tr_prep.intersects(geom)
        )
        if not (country_match or geom_intersects_tr):
            continue
        if not country_match and geom_intersects_tr:
            dfo_transboundary_only += 1
            continue

        # Candidate province intersections ONLY (coarse regional polygons != verified affected provinces)
        candidate_provs: list[str] = []
        candidate_hybas_l6: list[int] = []
        if geom is not None and not geom.is_empty:
            for idx in prov_tree.query(geom, predicate="intersects"):
                candidate_provs.append(provs[idx][0])
            for idx in hybas_tree.query(geom, predicate="intersects"):
                candidate_hybas_l6.append(hybas_l6[idx][0])

        b_dt = _parse_timestamp(r["BeginDate"])
        e_dt = _parse_timestamp(r["EndDate"])
        if b_dt and e_dt and e_dt < b_dt:
            e_dt = None

        impacts: list[RawEventImpact] = []
        fat = r["NumberOfFatalities"]
        if fat is not None and str(fat).strip() != "":
            try:
                fval = float(fat)
                if fval > 0:
                    impacts.append(
                        RawEventImpact(
                            metric_type=ImpactMetricType.FATALITIES,
                            metric_value=fval,
                            unit="persons",
                            source_id="dfo_global_flood_records_2026",
                        )
                    )
                elif fval == 0:
                    impacts.append(
                        RawEventImpact(
                            metric_type=ImpactMetricType.FATALITIES,
                            metric_value=None,
                            unit="persons",
                            source_id="dfo_global_flood_records_2026",
                            uncertainty_note="Source field was 0; treated as NULL unless confirmed zero",
                        )
                    )
            except ValueError:
                pass

        disp = r["NumberOfDisplaced"]
        if disp is not None and str(disp).strip() != "":
            try:
                dval = float(disp)
                if dval > 0:
                    impacts.append(
                        RawEventImpact(
                            metric_type=ImpactMetricType.EVACUATED_PEOPLE,
                            metric_value=dval,
                            unit="persons",
                            source_id="dfo_global_flood_records_2026",
                        )
                    )
            except ValueError:
                pass

        area = r["Area"]
        if area is not None and str(area).strip() != "":
            try:
                aval = float(area)
                if aval > 0:
                    impacts.append(
                        RawEventImpact(
                            metric_type=ImpactMetricType.AFFECTED_AREA_KM2,
                            metric_value=round(aval, 3),
                            unit="km2",
                            source_id="dfo_global_flood_records_2026",
                        )
                    )
            except ValueError:
                pass

        # FL-2C: DFO broad polygons are COARSE_REGION (NOT BASIN_AREA or flood footprint)
        if geom is not None and geom.geom_type == "Point":
            sp_prec = SpatialPrecision.APPROXIMATE_POINT
            g_role = GeometryRole.POINT_ESTIMATE
        elif geom is not None and not geom.is_empty:
            sp_prec = SpatialPrecision.COARSE_REGION
            g_role = GeometryRole.COARSE_REGION_POLYGON
        else:
            sp_prec = SpatialPrecision.ADMIN_AREA
            g_role = GeometryRole.UNKNOWN

        raw_cause = str(r["MainCause"]).strip() if r["MainCause"] is not None else None
        if raw_cause:
            trigger_causes[raw_cause] += 1

        # FL-2C: MainCause is a weather/hydrological trigger cause, NOT an observed flood subtype!
        # Without explicit subtype proof, event_type MUST remain UNKNOWN.
        rep_num = str(r["ReportNumber"] or r["fid"]).strip()
        subdiv = str(r["SubdivisionName"] or "").strip()
        dfo_turkey_records.append(
            RawHistoricalFloodRecord(
                source_id="dfo_global_flood_records_2026",
                source_event_id=f"DFO-{rep_num}",
                event_name=f"DFO Flood {rep_num}: {subdiv or country_str}"[:240],
                event_type=FloodEventType.UNKNOWN,
                trigger_cause_raw=raw_cause,
                classification_basis="TRIGGER_CAUSE_ONLY_NOT_OBSERVED_SUBTYPE",
                classification_confidence="UNKNOWN",
                description=(str(r["Notes"] or "")[:500] or None),
                start_time=b_dt,
                end_time=e_dt,
                time_precision=TimePrecision.DAY if b_dt else TimePrecision.UNKNOWN,
                spatial_precision=sp_prec,
                geometry_role=g_role,
                geometry_source="DFO Global Flood Records v0.9.0 GPKG (coarse regional polygon)",
                geometry_confidence="LOW",
                location_description=subdiv or country_str,
                geometry_geojson=mapping(geom)
                if (geom is not None and not geom.is_empty)
                else None,
                province_codes=sorted(set(candidate_provs)),
                # FL-2C: SYGM official 25 basin polygons are NOT_AVAILABLE -> NEVER assign nearest-centroid!
                official_basin_codes=[],
                source_url_or_ref="https://doi.org/10.5281/zenodo.19288171",
                source_version="0.9.0",
                license="AMBIGUOUS — LICENSE_REVIEW_REQUIRED (Zenodo cc-by-4.0 vs LICENSE.txt CC0 1.0 Universal)",
                raw_metadata={
                    "ReportNumber": rep_num,
                    "GlideNumber": r["GlideNumber"],
                    "Country": country_str,
                    "SubdivisionName": subdiv,
                    "MainCause": raw_cause,
                    "Severity": r["Severity"],
                    "Source": r["Source"],
                    "province_relation_method": "COARSE_REGION_INTERSECTION_CANDIDATE",
                    "hydrobasins_l6_candidates": sorted(set(candidate_hybas_l6)),
                    "basin_relation_method": "HYDROBASINS_L6_CANDIDATE_INTERSECTION",
                    "official_basin_assignment": "NULL_OFFICIAL_POLYGONS_NOT_AVAILABLE",
                },
                impacts=impacts,
                evidence_items=[
                    {
                        "source_id": "dfo_global_flood_records_2026",
                        "evidence_type": "DFO_CATALOG_RECORD",
                        "evidence_ref": f"doi:10.5281/zenodo.19288171#DFO-{rep_num}",
                        "summary": f"DFO v0.9.0 record (Source: {str(r['Source'] or 'N/A')[:120]})",
                        "confidence": "MEDIUM",
                    }
                ],
                is_sensitive=False,
                is_synthetic=False,
                is_production=False,
            )
        )

    # 3. Convert CEMS public Türkiye flood activations (FL-2C: eventTime != activationTime!)
    cems_records: list[RawHistoricalFloodRecord] = []
    cems_sensitive_excluded = 0
    for act in cems_data["activations"]:
        if act.get("sensitive") is True:
            cems_sensitive_excluded += 1
            continue
        code = str(act.get("code") or "")
        # FL-2C: NEVER substitute activationTime into start_time!
        ev_time = _parse_timestamp(act.get("eventTime"))
        act_time = _parse_timestamp(act.get("activationTime"))
        last_upd = _parse_timestamp(act.get("lastUpdate"))
        pt = None
        if isinstance(act.get("centroid"), str):
            try:
                pt = shapely_wkt.loads(act["centroid"])
            except Exception:
                pt = None
        candidate_provs = []
        candidate_hybas_l6 = []
        if pt is not None and not pt.is_empty:
            for idx in prov_tree.query(pt, predicate="intersects"):
                candidate_provs.append(provs[idx][0])
            for idx in hybas_tree.query(pt, predicate="intersects"):
                candidate_hybas_l6.append(hybas_l6[idx][0])
        cems_records.append(
            RawHistoricalFloodRecord(
                source_id="cems_rapid_mapping",
                source_event_id=code,
                event_name=str(act.get("name") or f"CEMS {code}")[:240],
                # FL-2C: Generic CEMS "Flood" category is NOT a verified flood subtype
                event_type=FloodEventType.UNKNOWN,
                trigger_cause_raw=None,
                classification_basis="CEMS_GENERIC_FLOOD_CATEGORY_NO_SUBTYPE",
                classification_confidence="UNKNOWN",
                description=f"Public CEMS Rapid Mapping activation {code} ({act.get('n_products', 0)} products, {act.get('n_aois', 0)} AOIs)",
                start_time=ev_time,
                activation_time=act_time,
                source_last_updated_at=last_upd,
                time_precision=TimePrecision.EXACT_TIMESTAMP
                if ev_time
                else TimePrecision.UNKNOWN,
                time_confidence="HIGH" if ev_time else "UNKNOWN",
                spatial_precision=SpatialPrecision.APPROXIMATE_POINT
                if pt is not None
                else SpatialPrecision.UNKNOWN,
                geometry_role=GeometryRole.ACTIVATION_CENTROID
                if pt is not None
                else GeometryRole.UNKNOWN,
                geometry_source="Copernicus EMS Public Activation Centroid (NOT flood footprint)",
                geometry_confidence="MEDIUM",
                location_description=str(act.get("name") or ""),
                geometry_geojson=mapping(pt) if pt is not None else None,
                province_codes=sorted(set(candidate_provs)),
                official_basin_codes=[],
                source_url_or_ref=f"https://mapping.emergency.copernicus.eu/activations/{code}/",
                source_version="public-api-v1",
                license="Copernicus EMS On-Demand Mapping Terms & Conditions",
                raw_metadata={
                    "code": code,
                    "eventTime_raw": act.get("eventTime"),
                    "activationTime_raw": act.get("activationTime"),
                    "lastUpdate_raw": act.get("lastUpdate"),
                    "sensitive": act.get("sensitive"),
                    "countries": act.get("countries"),
                    "n_aois": act.get("n_aois"),
                    "n_products": act.get("n_products"),
                    "closed": act.get("closed"),
                    "province_relation_method": "ACTIVATION_CENTROID_INTERSECTION_CANDIDATE",
                    "hydrobasins_l6_candidates": sorted(set(candidate_hybas_l6)),
                    "basin_relation_method": "HYDROBASINS_L6_CANDIDATE_INTERSECTION",
                    "official_basin_assignment": "NULL_OFFICIAL_POLYGONS_NOT_AVAILABLE",
                },
                evidence_items=[
                    {
                        "source_id": "cems_rapid_mapping",
                        "evidence_type": "CEMS_PUBLIC_ACTIVATION",
                        "evidence_ref": f"https://mapping.emergency.copernicus.eu/activations/{code}/",
                        "summary": f"CEMS {code}: {act.get('n_products', 0)} public mapping products",
                        "confidence": "HIGH",
                    }
                ],
                is_sensitive=bool(act.get("sensitive") is True),
                is_synthetic=False,
                is_production=False,
            )
        )

    all_raw = dfo_turkey_records + cems_records
    svc = FloodEventIngestionService()
    dry = svc.dry_run(all_raw, allow_production_ingest=True)

    # Full FL-2C offline batch normalization, QA, dedup, conflict, and spatiotemporal stats
    # Note: DFO records are analyzed in research/audit mode (is_production=False) because
    # dfo_global_flood_records_2026 is fail-closed LICENSE_REVIEW_REQUIRED for production ingest.
    norm = FloodEventNormalizer()
    dedup = FloodEventDeduplicator()
    cdet = FloodEventConflictDetector()
    val = FloodEventValidator()

    norm_events: list[NormalizedFloodEvent] = [
        norm.normalize(r, promote_to_production=False) for r in all_raw
    ]

    dup_decisions: Counter[str] = Counter()
    manual_review_pairs: list[dict[str, Any]] = []
    cross_source_matches = 0
    conflict_count = 0
    conflict_fields: Counter[str] = Counter()
    qa_pass_counts: Counter[str] = Counter()
    qa_fail_counts: Counter[str] = Counter()
    verif_counts: Counter[str] = Counter()
    assessed_pairs = 0

    for i, ev in enumerate(norm_events):
        has_peer = False
        confirmed_cross = False
        ev_conflicts = []
        for j, peer in enumerate(norm_events):
            if i == j:
                continue
            if i < j:
                assessed_pairs += 1
            d = dedup.compare(ev, peer)
            if d.decision != DuplicateMatchDecision.DISTINCT_EVENT:
                if i < j:
                    dup_decisions[d.decision.value] += 1
                if ev.source_id != peer.source_id:
                    has_peer = True
                    if d.decision == DuplicateMatchDecision.CONFIRMED_DUPLICATE:
                        confirmed_cross = True
                    crep = cdet.assess_pair(ev, peer)
                    if crep.conflicts:
                        ev_conflicts.extend(crep.conflicts)
                        if i < j:
                            for c in crep.conflicts:
                                conflict_fields[c.field_name] += 1
                    if i < j and d.decision == DuplicateMatchDecision.MANUAL_REVIEW:
                        manual_review_pairs.append(
                            {
                                "record_a_id": ev.source_event_id,
                                "record_a_source": ev.source_id,
                                "record_a_url": ev.source_url_or_ref,
                                "record_a_event_time": ev.start_time.isoformat()
                                if ev.start_time
                                else None,
                                "record_a_activation_time": ev.activation_time.isoformat()
                                if ev.activation_time
                                else None,
                                "record_a_spatial_precision": ev.spatial_precision.value,
                                "record_a_geometry_role": ev.geometry_role.value,
                                "record_a_event_type": ev.event_type.value,
                                "record_a_trigger_cause_raw": ev.trigger_cause_raw,
                                "record_b_id": peer.source_event_id,
                                "record_b_source": peer.source_id,
                                "record_b_url": peer.source_url_or_ref,
                                "record_b_event_time": peer.start_time.isoformat()
                                if peer.start_time
                                else None,
                                "record_b_activation_time": peer.activation_time.isoformat()
                                if peer.activation_time
                                else None,
                                "record_b_spatial_precision": peer.spatial_precision.value,
                                "record_b_geometry_role": peer.geometry_role.value,
                                "record_b_event_type": peer.event_type.value,
                                "record_b_trigger_cause_raw": peer.trigger_cause_raw,
                                "decision": d.decision.value,
                                "match_score": d.match_score,
                                "evidence_factors": d.evidence_factors,
                                "conflicts": [
                                    {
                                        "field_name": c.field_name,
                                        "value_a": c.value_a,
                                        "value_b": c.value_b,
                                        "reason": c.reason,
                                    }
                                    for c in crep.conflicts
                                ],
                                "review_status": "PENDING_HUMAN_REVIEW",
                            }
                        )
        if confirmed_cross:
            cross_source_matches += 1
        if ev_conflicts:
            conflict_count += 1
            c_rep = ConflictReport(
                ConflictAssessmentStatus.CONFLICTS_FOUND, ev_conflicts
            )
        elif has_peer:
            c_rep = ConflictReport(ConflictAssessmentStatus.NO_CONFLICTS_FOUND)
        else:
            c_rep = ConflictReport(ConflictAssessmentStatus.NOT_APPLICABLE)

        qa = val.validate(
            ev,
            dedup_assessed=True,
            dedup_candidate_count=max(len(norm_events) - 1, 0),
            batch_comparison_status=DedupComparisonStatus.ASSESSED,
            database_comparison_status=DedupComparisonStatus.NOT_RUN,
            batch_candidate_count=max(len(norm_events) - 1, 0),
            database_candidate_count=0,
            conflict_report=c_rep,
            cross_source_confirmed=confirmed_cross,
        )
        verif_counts[qa.recommended_status.value] += 1
        for chk in qa.checks:
            if chk.passed:
                qa_pass_counts[chk.rule_code] += 1
            else:
                qa_fail_counts[chk.rule_code] += 1

    # Spatiotemporal coverage breakdown (with FL-2C precision & relation honesty)
    by_year: Counter[str] = Counter()
    by_month: Counter[str] = Counter()
    by_candidate_province: Counter[str] = Counter()
    by_event_type: Counter[str] = Counter()
    by_source: Counter[str] = Counter()
    by_time_prec: Counter[str] = Counter()
    by_spatial_prec: Counter[str] = Counter()
    by_geom_role: Counter[str] = Counter()
    hybas_linked_events = 0
    missing_start = 0
    missing_geom = 0
    fatalities_reported = 0
    fatalities_null = 0

    for ev in norm_events:
        by_source[ev.source_id] += 1
        by_event_type[ev.event_type.value] += 1
        by_time_prec[ev.time_precision.value] += 1
        by_spatial_prec[ev.spatial_precision.value] += 1
        by_geom_role[ev.geometry_role.value] += 1
        if ev.start_time:
            by_year[str(ev.start_time.year)] += 1
            by_month[f"{ev.start_time.month:02d}"] += 1
        else:
            missing_start += 1
        if ev.normalized_geometry is None:
            missing_geom += 1
        else:
            if (
                len(hybas_tree.query(ev.normalized_geometry, predicate="intersects"))
                > 0
            ):
                hybas_linked_events += 1
        for pc in ev.province_codes:
            by_candidate_province[pc] += 1
        has_fat = any(
            imp.metric_type == ImpactMetricType.FATALITIES
            and imp.metric_value is not None
            for imp in ev.impacts
        )
        if has_fat:
            fatalities_reported += 1
        else:
            fatalities_null += 1

    unresolved_dups = dup_decisions.get(
        DuplicateMatchDecision.MANUAL_REVIEW.value, 0
    ) + dup_decisions.get(DuplicateMatchDecision.POSSIBLE_DUPLICATE.value, 0)
    ambiguity_status = (
        CanonicalEventAmbiguityStatus.UNRESOLVED_MANUAL_REVIEW.value
        if unresolved_dups > 0
        else CanonicalEventAmbiguityStatus.RESOLVED.value
    )
    years_sorted = sorted(int(y) for y in by_year.keys())
    summary = {
        "processing_revision": "FL-2C-v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "counts": {
            "dfo_global_rows": dfo_total_global,
            "dfo_turkey_source_records": len(dfo_turkey_records),
            "dfo_transboundary_neighbor_records": dfo_transboundary_only,
            "cems_public_activations_scanned": cems_data[
                "total_public_activations_scanned"
            ],
            "cems_sensitive_excluded": cems_sensitive_excluded,
            "cems_turkey_flood_activations": len(cems_records),
            "cems_turkey_flood_source_products": cems_data[
                "turkey_flood_total_products"
            ],
            "source_record_count": len(all_raw),
            "source_product_count": cems_data["turkey_flood_total_products"],
            "candidate_event_count": len(all_raw),
            "canonical_event_count": None if unresolved_dups > 0 else len(all_raw),
            "confirmed_independent_physical_event_count": None
            if unresolved_dups > 0
            else len(all_raw),
            "unresolved_duplicate_count": unresolved_dups,
            "cross_source_verified_count": cross_source_matches,
            "canonical_event_ambiguity_status": ambiguity_status,
            "canonical_event_ambiguity_reason": (
                f"{unresolved_dups} unresolved cross-source MANUAL_REVIEW pair(s); canonical physical event count cannot be finalized without human review."
                if unresolved_dups > 0
                else "No unresolved duplicate candidates."
            ),
            "dry_run_production_eligible": dry.production_eligible,
            "dry_run_rejected": dry.records_rejected,
            "dry_run_license_blocked": dry.license_blocked,
            "synthetic_records": 0,
        },
        "temporal_coverage": {
            "min_year": years_sorted[0] if years_sorted else None,
            "max_year": years_sorted[-1] if years_sorted else None,
            "by_year": dict(sorted(by_year.items())),
            "by_month": dict(sorted(by_month.items())),
            "missing_start_time": missing_start,
            "cems_event_time_missing_count": sum(
                1 for r in cems_records if r.start_time is None
            ),
            "cems_activation_time_present_count": sum(
                1 for r in cems_records if r.activation_time is not None
            ),
        },
        "spatial_coverage": {
            "candidate_provinces_intersected": len(by_candidate_province),
            "verified_affected_provinces": 0,
            "province_relation_semantics": "COARSE_REGION_INTERSECTION_CANDIDATE (61 DFO coarse polygons) + ACTIVATION_CENTROID_INTERSECTION_CANDIDATE (2 CEMS centroids); NOT verified affected provinces",
            "authoritative_official_basins_assigned": 0,
            "official_basin_geometry_status": "NOT_AVAILABLE",
            "hydrobasins_l6_candidate_intersecting_records": hybas_linked_events,
            "missing_geometry": missing_geom,
            "top_10_candidate_provinces": by_candidate_province.most_common(10),
        },
        "quality_and_dedup": {
            "by_source": dict(by_source),
            "by_event_type": dict(by_event_type),
            "by_trigger_cause_raw": dict(sorted(trigger_causes.items())),
            "by_time_precision": dict(by_time_prec),
            "by_spatial_precision": dict(by_spatial_prec),
            "by_geometry_role": dict(by_geom_role),
            "by_verification_status": dict(verif_counts),
            "q09_accounting": {
                "batch_comparison_status": DedupComparisonStatus.ASSESSED.value,
                "database_comparison_status": DedupComparisonStatus.NOT_RUN.value,
                "batch_candidate_count": len(norm_events),
                "database_candidate_count": 0,
                "assessed_pairs_count": assessed_pairs,
                "manual_review_count": dup_decisions.get(
                    DuplicateMatchDecision.MANUAL_REVIEW.value, 0
                ),
            },
            "duplicate_decisions": dict(dup_decisions),
            "manual_review_pairs": manual_review_pairs,
            "cross_source_confirmed_events": cross_source_matches,
            "events_with_conflicts": conflict_count,
            "conflict_fields": dict(conflict_fields),
            "qa_pass_counts": dict(sorted(qa_pass_counts.items())),
            "qa_fail_counts": dict(sorted(qa_fail_counts.items())),
            "fatalities_reported_non_null": fatalities_reported,
            "fatalities_null_or_unreported": fatalities_null,
        },
    }

    (OUT_ROOT / "fl2b_real_turkey_events.json").write_text(
        json.dumps(
            {
                "processing_revision": "FL-2C-v1",
                "events": [r.model_dump(mode="json") for r in all_raw],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (OUT_ROOT / "fl2b_real_catalog_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
