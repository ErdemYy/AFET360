"""FL-2A (CEMS full public scan) + FL-2B real Türkiye catalog normalization, spatial linking, QA, dedup & coverage."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import ssl
import sys
import time
import urllib.request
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
    ConflictAssessmentStatus,
    DuplicateMatchDecision,
    FloodEventType,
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
    assign_nearest_official_basin,
    ensure_multipolygon,
)
from afet360_api.flood.provinces_ref import resolve_canonical_province  # noqa: E402
from afet360_api.flood.shapefile_reader import (  # noqa: E402
    iter_shapefile_zip,
    load_geojson_features,
)

ACQ_ROOT = REPO_ROOT / ".local" / "research" / "flood" / "fl2" / "acquisitions"
OUT_ROOT = REPO_ROOT / ".local" / "research" / "flood" / "fl2" / "processed"
FL1_RAW = Path(r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1\raw")
USER_AGENT = "AFET360-FL2B-Research/1.0"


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


def _parse_date(val: Any) -> datetime | None:
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.lower() in ("null", "none", "nan", "nat"):
        return None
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
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _classify_event_type(main_cause: str | None) -> FloodEventType:
    if not main_cause:
        return FloodEventType.UNKNOWN
    mc = main_cause.lower()
    if "dam" in mc or "levee" in mc or "reservoir" in mc:
        return FloodEventType.DAM_OR_RESERVOIR_RELATED
    if "torrential" in mc or "flash" in mc or "brief" in mc:
        return FloodEventType.FLASH_FLOOD
    if "surge" in mc or "coastal" in mc or "tsunami" in mc:
        return FloodEventType.COASTAL_FLOOD
    if "heavy rain" in mc or "rain" in mc or "snowmelt" in mc:
        return FloodEventType.RIVERINE_FLOOD
    return FloodEventType.UNKNOWN


def _load_fl1_reference_layers() -> tuple[
    list[tuple[str, str, BaseGeometry]],
    BaseGeometry,
    list[tuple[int, BaseGeometry]],
]:
    prov_feats = load_geojson_features(FL1_RAW / "geoBoundaries-TUR-ADM1.geojson")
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
        FL1_RAW / "hybas_eu_lev06_v1c.zip", bbox_filter=TURKEY_TRANSBOUNDARY_BBOX
    ):
        mp, _, _ = ensure_multipolygon(geom)
        if not mp.is_empty:
            hybas_l6.append((int(attrs["HYBAS_ID"]), mp))
    return provs, turkey_poly, hybas_l6


def _fetch_all_cems_turkey_floods(turkey_poly: BaseGeometry) -> dict[str, Any]:
    out_dir = ACQ_ROOT / "cems_rapid_mapping"
    out_dir.mkdir(parents=True, exist_ok=True)
    ctx = ssl.create_default_context()
    url: str | None = (
        "https://mapping.emergency.copernicus.eu/activations/api/activations/?format=json&limit=100"
    )
    all_items: list[dict[str, Any]] = []
    pages = 0
    while url and pages < 20:
        pages += 1
        if url.startswith("http://"):
            url = "https://" + url[7:]
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:
            payload = json.loads(resp.read(10_000_000).decode("utf-8"))
        all_items.extend(payload.get("results") or [])
        url = payload.get("next")
        if url:
            time.sleep(0.25)

    tr_prep = prep(turkey_poly)
    tr_floods: list[dict[str, Any]] = []
    total_products = 0
    for act in all_items:
        cat = act.get("category") or {}
        cat_slug = str(cat.get("slug") or cat.get("name") or "").lower()
        if "flood" not in cat_slug:
            continue
        countries = [
            str(c.get("short_name") or c).lower() for c in (act.get("countries") or [])
        ]
        country_match = any(
            tok in c for c in countries for tok in ("turkey", "türkiye", "turkiye")
        )
        centroid_wkt = act.get("centroid")
        geom_match = False
        if isinstance(centroid_wkt, str) and centroid_wkt.strip():
            try:
                pt = shapely_wkt.loads(centroid_wkt)
                geom_match = bool(tr_prep.intersects(pt))
            except Exception:
                geom_match = False
        if country_match or geom_match:
            n_prod = int(act.get("n_products") or 0)
            total_products += n_prod
            tr_floods.append(
                {
                    **act,
                    "country_match": country_match,
                    "centroid_intersects_turkey": geom_match,
                }
            )

    out_path = out_dir / "cems_turkey_flood_activations.json"
    out_obj = {
        "source_url": "https://mapping.emergency.copernicus.eu/activations/api/activations/?format=json&limit=100",
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "total_public_activations_scanned": len(all_items),
        "turkey_flood_activations_count": len(tr_floods),
        "turkey_flood_total_products": total_products,
        "activations": tr_floods,
    }
    out_path.write_text(
        json.dumps(out_obj, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    out_obj["sha256"] = hashlib.sha256(out_path.read_bytes()).hexdigest()
    out_obj["file_size_bytes"] = out_path.stat().st_size
    return out_obj


def main() -> None:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    provs, turkey_poly, hybas_l6 = _load_fl1_reference_layers()
    tr_prep = prep(turkey_poly)
    prov_tree = STRtree([g for _, _, g in provs])
    hybas_tree = STRtree([g for _, g in hybas_l6])

    # 1. CEMS full public scan (all 1,073 public activations)
    cems_data = _fetch_all_cems_turkey_floods(turkey_poly)

    # 2. DFO Global Flood Records v0.9.0 (GPKG 5,503 rows)
    gpkg_path = ACQ_ROOT / "dfo_global_flood_records_2026" / "Global_Flood_Records.gpkg"
    con = sqlite3.connect(str(gpkg_path))
    con.row_factory = sqlite3.Row
    rows = con.execute("SELECT * FROM combined_floods").fetchall()
    con.close()

    dfo_turkey_records: list[RawHistoricalFloodRecord] = []
    dfo_transboundary_only = 0
    dfo_total_global = len(rows)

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

        # Match provinces & basins via real spatial intersection
        matched_provs: list[str] = []
        matched_basins: set[str] = set()
        if geom is not None and not geom.is_empty:
            for idx in prov_tree.query(geom, predicate="intersects"):
                matched_provs.append(provs[idx][0])
            c = geom.representative_point()
            matched_basins.add(assign_nearest_official_basin(c.x, c.y))

        b_dt = _parse_date(r["BeginDate"])
        e_dt = _parse_date(r["EndDate"])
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
                    # Source explicitly recorded 0, but DFO often uses 0 for unreported -> store NULL!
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

        sp_prec = (
            SpatialPrecision.APPROXIMATE_POINT
            if (geom is not None and geom.geom_type == "Point")
            else (
                SpatialPrecision.BASIN_AREA
                if geom is not None
                else SpatialPrecision.ADMIN_AREA
            )
        )
        rep_num = str(r["ReportNumber"] or r["fid"]).strip()
        subdiv = str(r["SubdivisionName"] or "").strip()
        dfo_turkey_records.append(
            RawHistoricalFloodRecord(
                source_id="dfo_global_flood_records_2026",
                source_event_id=f"DFO-{rep_num}",
                event_name=f"DFO Flood {rep_num}: {subdiv or country_str}"[:240],
                event_type=_classify_event_type(r["MainCause"]),
                description=(str(r["Notes"] or "")[:500] or None),
                start_time=b_dt,
                end_time=e_dt,
                time_precision=TimePrecision.DAY if b_dt else TimePrecision.UNKNOWN,
                spatial_precision=sp_prec,
                geometry_source="DFO Global Flood Records v0.9.0 GPKG",
                geometry_confidence="MEDIUM",
                location_description=subdiv or country_str,
                geometry_geojson=mapping(geom)
                if (geom is not None and not geom.is_empty)
                else None,
                province_codes=sorted(set(matched_provs)),
                official_basin_codes=sorted(matched_basins),
                source_url_or_ref="https://doi.org/10.5281/zenodo.19288171",
                source_version="0.9.0",
                license="CC0 1.0 Universal",
                raw_metadata={
                    "ReportNumber": rep_num,
                    "GlideNumber": r["GlideNumber"],
                    "Country": country_str,
                    "SubdivisionName": subdiv,
                    "MainCause": r["MainCause"],
                    "Severity": r["Severity"],
                    "Source": r["Source"],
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
                is_synthetic=False,
                is_production=False,
            )
        )

    # 3. Convert CEMS public Türkiye flood activations (1 activation = 1 event; products recorded as evidence!)
    cems_records: list[RawHistoricalFloodRecord] = []
    for act in cems_data["activations"]:
        code = str(act.get("code") or "")
        act_time = _parse_date(act.get("activationTime"))
        pt = None
        if isinstance(act.get("centroid"), str):
            try:
                pt = shapely_wkt.loads(act["centroid"])
            except Exception:
                pt = None
        matched_provs = []
        matched_basins = set()
        if pt is not None and not pt.is_empty:
            for idx in prov_tree.query(pt, predicate="intersects"):
                matched_provs.append(provs[idx][0])
            matched_basins.add(assign_nearest_official_basin(pt.x, pt.y))
        cems_records.append(
            RawHistoricalFloodRecord(
                source_id="cems_rapid_mapping",
                source_event_id=code,
                event_name=str(act.get("name") or f"CEMS {code}")[:240],
                event_type=FloodEventType.FLASH_FLOOD
                if "flash" in str(act.get("name") or "").lower()
                else FloodEventType.RIVERINE_FLOOD,
                description=f"Public CEMS Rapid Mapping activation {code} ({act.get('n_products', 0)} products, {act.get('n_aois', 0)} AOIs)",
                start_time=act_time,
                time_precision=TimePrecision.EXACT_TIMESTAMP
                if act_time
                else TimePrecision.UNKNOWN,
                spatial_precision=SpatialPrecision.APPROXIMATE_POINT
                if pt is not None
                else SpatialPrecision.UNKNOWN,
                geometry_source="Copernicus EMS Public Activation Centroid",
                geometry_confidence="HIGH",
                location_description=str(act.get("name") or ""),
                geometry_geojson=mapping(pt) if pt is not None else None,
                province_codes=sorted(set(matched_provs)),
                official_basin_codes=sorted(matched_basins),
                source_url_or_ref=f"https://mapping.emergency.copernicus.eu/activations/{code}/",
                source_version="public-api-v1",
                license="Copernicus EMS On-Demand Mapping Terms & Conditions",
                raw_metadata={
                    "code": code,
                    "activationTime": act.get("activationTime"),
                    "lastUpdate": act.get("lastUpdate"),
                    "n_aois": act.get("n_aois"),
                    "n_products": act.get("n_products"),
                    "closed": act.get("closed"),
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
                is_synthetic=False,
                is_production=False,
            )
        )

    all_raw = dfo_turkey_records + cems_records
    svc = FloodEventIngestionService()
    dry = svc.dry_run(all_raw, allow_production_ingest=True)

    # Full FL-2B normalization, QA, dedup, conflict, and spatiotemporal stats
    norm = FloodEventNormalizer()
    dedup = FloodEventDeduplicator()
    cdet = FloodEventConflictDetector()
    val = FloodEventValidator()

    norm_events: list[NormalizedFloodEvent] = [
        norm.normalize(r, promote_to_production=True) for r in all_raw
    ]

    dup_decisions: Counter[str] = Counter()
    cross_source_matches = 0
    conflict_count = 0
    conflict_fields: Counter[str] = Counter()
    qa_pass_counts: Counter[str] = Counter()
    qa_fail_counts: Counter[str] = Counter()
    verif_counts: Counter[str] = Counter()

    for i, ev in enumerate(norm_events):
        has_peer = False
        confirmed_cross = False
        ev_conflicts = []
        for j, peer in enumerate(norm_events):
            if i == j:
                continue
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
            conflict_report=c_rep,
            cross_source_confirmed=confirmed_cross,
        )
        verif_counts[qa.recommended_status.value] += 1
        for chk in qa.checks:
            if chk.passed:
                qa_pass_counts[chk.rule_code] += 1
            else:
                qa_fail_counts[chk.rule_code] += 1

    # Spatiotemporal coverage breakdown
    by_year: Counter[str] = Counter()
    by_month: Counter[str] = Counter()
    by_province: Counter[str] = Counter()
    by_official_basin: Counter[str] = Counter()
    by_event_type: Counter[str] = Counter()
    by_source: Counter[str] = Counter()
    by_time_prec: Counter[str] = Counter()
    by_spatial_prec: Counter[str] = Counter()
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
            by_province[pc] += 1
        for bc in ev.official_basin_codes:
            by_official_basin[bc] += 1
        has_fat = any(
            imp.metric_type == ImpactMetricType.FATALITIES
            and imp.metric_value is not None
            for imp in ev.impacts
        )
        if has_fat:
            fatalities_reported += 1
        else:
            fatalities_null += 1

    years_sorted = sorted(int(y) for y in by_year.keys())
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "counts": {
            "dfo_global_rows": dfo_total_global,
            "dfo_turkey_events": len(dfo_turkey_records),
            "dfo_transboundary_neighbor_events": dfo_transboundary_only,
            "cems_public_activations_scanned": cems_data[
                "total_public_activations_scanned"
            ],
            "cems_turkey_flood_activations": len(cems_records),
            "cems_turkey_flood_total_products": cems_data[
                "turkey_flood_total_products"
            ],
            "total_unique_source_records": len(all_raw),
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
        },
        "spatial_coverage": {
            "provinces_represented": len(by_province),
            "official_basins_represented": len(by_official_basin),
            "hydrobasins_l6_intersecting_events": hybas_linked_events,
            "missing_geometry": missing_geom,
            "top_10_provinces": by_province.most_common(10),
            "by_official_basin": dict(sorted(by_official_basin.items())),
        },
        "quality_and_dedup": {
            "by_source": dict(by_source),
            "by_event_type": dict(by_event_type),
            "by_time_precision": dict(by_time_prec),
            "by_spatial_precision": dict(by_spatial_prec),
            "by_verification_status": dict(verif_counts),
            "duplicate_decisions": dict(dup_decisions),
            "cross_source_confirmed_events": cross_source_matches,
            "events_with_conflicts": conflict_count,
            "conflict_fields": dict(conflict_fields),
            "qa_pass_counts": dict(sorted(qa_pass_counts.items())),
            "qa_fail_counts": dict(sorted(qa_fail_counts.items())),
            "fatalities_reported_non_null": fatalities_reported,
            "fatalities_null_or_unreported": fatalities_null,
        },
    }

    # Save normalized real Türkiye catalog (local research artifact, gitignored)
    (OUT_ROOT / "fl2b_real_turkey_events.json").write_text(
        json.dumps(
            {"events": [r.model_dump(mode="json") for r in all_raw]},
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
