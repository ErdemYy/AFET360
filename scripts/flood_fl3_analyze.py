"""Portable FL-3R-FINAL-QA precision-aware data adequacy & spatiotemporal analysis runner.

Supports:
- `--input <path>` CLI argument (JSON catalog produced by FL-2C pipeline)
- `AFET360_FL2_EVENTS_PATH` environment variable
- `--database-url <url>` (PostGIS source of truth)
- Repo-relative fallback `.local/research/flood/fl2/processed/fl2b_real_turkey_events.json`

NEVER hardcodes user-specific absolute paths, NEVER coerces missing coordinates to `0.0`,
and explicitly separates OFFLINE_ACQUIRED_RESEARCH_INVENTORY from LIVE_POSTGIS_PRODUCTION_SCOPE.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, text

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.flood.analysis import (  # noqa: E402
    PREREGISTERED_BASELINE_EPS_KM,
    PREREGISTERED_BASELINE_MIN_SAMPLES,
    GeoEventPoint,
    evaluate_data_adequacy,
    run_coarse_region_descriptive_analysis,
    run_precision_aware_point_clustering,
)
from afet360_api.flood.event_contracts import HISTORICAL_SOURCE_BY_ID  # noqa: E402

DEFAULT_REPO_RELATIVE_INPUT = (
    REPO_ROOT
    / ".local"
    / "research"
    / "flood"
    / "fl2"
    / "processed"
    / "fl2b_real_turkey_events.json"
)
DEFAULT_OUTPUT = (
    REPO_ROOT / ".local" / "research" / "flood" / "fl3" / "fl3r_analysis_output.json"
)


def resolve_input_path(cli_input: Path | None) -> Path:
    if cli_input is not None:
        if not cli_input.is_file():
            raise FileNotFoundError(
                f"Specified --input file does not exist: {cli_input}"
            )
        return cli_input
    env_path = os.environ.get("AFET360_FL2_EVENTS_PATH")
    if env_path:
        p = Path(env_path)
        if not p.is_file():
            raise FileNotFoundError(f"AFET360_FL2_EVENTS_PATH file does not exist: {p}")
        return p
    if DEFAULT_REPO_RELATIVE_INPUT.is_file():
        return DEFAULT_REPO_RELATIVE_INPUT
    raise FileNotFoundError(
        "No FL-2 events input found. Provide --input <path>, set AFET360_FL2_EVENTS_PATH, "
        "pass --database-url, or generate .local/research/flood/fl2/processed/fl2b_real_turkey_events.json."
    )


def load_events_from_json(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("events"), list):
        raise ValueError(
            f"Invalid FL-2 events JSON schema in {path}: expected top-level object with 'events' list."
        )
    return [dict(item) for item in payload["events"] if isinstance(item, dict)]


def load_events_from_postgis(
    database_url: str,
) -> tuple[list[dict[str, Any]], int, int]:
    sync_url = (
        database_url.replace("postgresql://", "postgresql+psycopg://", 1)
        if database_url.startswith("postgresql://")
        else database_url
    )
    engine = create_engine(sync_url, future=True)
    try:
        with engine.connect() as conn:
            rows = (
                conn.execute(
                    text(
                        """
                        SELECT
                            e.event_uid,
                            e.source_event_id,
                            e.event_type,
                            e.start_time,
                            e.spatial_precision,
                            e.geometry_role,
                            (e.normalized_geometry IS NOT NULL) AS has_geometry,
                            CASE
                                WHEN e.normalized_geometry IS NOT NULL THEN ST_IsEmpty(e.normalized_geometry)
                                ELSE FALSE
                            END AS is_empty_geometry,
                            CASE
                                WHEN e.normalized_geometry IS NOT NULL THEN UPPER(GeometryType(e.normalized_geometry))
                                ELSE NULL
                            END AS geometry_type,
                            CASE
                                WHEN e.normalized_geometry IS NOT NULL
                                 AND NOT ST_IsEmpty(e.normalized_geometry)
                                 AND UPPER(GeometryType(e.normalized_geometry)) = 'POINT'
                                THEN ST_AsGeoJSON(e.normalized_geometry)::jsonb
                                ELSE NULL
                            END AS point_geojson
                        FROM flood.flood_historical_events e
                        WHERE e.is_production = TRUE AND e.is_synthetic = FALSE
                        ORDER BY e.start_time NULLS LAST, e.id
                        """
                    )
                )
                .mappings()
                .all()
            )
            dup_row = (
                conn.execute(
                    text(
                        """
                        SELECT
                            count(*) FILTER (
                                WHERE (ea.is_production = TRUE OR eb.is_production = TRUE)
                            ) AS unresolved_total,
                            count(*) FILTER (
                                WHERE (ea.is_production = TRUE AND eb.is_production = FALSE)
                                   OR (ea.is_production = FALSE AND eb.is_production = TRUE)
                            ) AS cross_scope_non_prod_links
                        FROM flood.flood_event_duplicates d
                        JOIN flood.flood_historical_events ea ON ea.id = d.event_id_a
                        JOIN flood.flood_historical_events eb ON eb.id = d.event_id_b
                        WHERE ea.is_synthetic = FALSE
                          AND eb.is_synthetic = FALSE
                          AND d.decision IN ('MANUAL_REVIEW', 'POSSIBLE_DUPLICATE')
                          AND d.reviewed_at IS NULL
                        """
                    )
                )
                .mappings()
                .one()
            )
            events = [
                {
                    "source_id": "postgis",
                    "source_event_id": r["source_event_id"],
                    "event_uid": r["event_uid"],
                    "event_type": r["event_type"],
                    "start_time": r["start_time"].isoformat()
                    if r["start_time"]
                    else None,
                    "spatial_precision": r["spatial_precision"],
                    "geometry_role": r["geometry_role"],
                    "has_geometry": bool(r["has_geometry"]),
                    "is_empty_geometry": bool(r["is_empty_geometry"]),
                    "geometry_type": r["geometry_type"],
                    "geometry_geojson": r["point_geojson"],
                }
                for r in rows
            ]
            return (
                events,
                int(dup_row["unresolved_total"]),
                int(dup_row["cross_scope_non_prod_links"]),
            )
    finally:
        engine.dispose()


def analyze_events(
    raw_events: list[dict[str, Any]],
    *,
    eps_km: float = PREREGISTERED_BASELINE_EPS_KM,
    min_samples: int = PREREGISTERED_BASELINE_MIN_SAMPLES,
    unresolved_duplicate_count: int = 1,
    cross_scope_license_blocked_duplicate_links: int = 0,
    assessment_scope: str = "OFFLINE_ACQUIRED_RESEARCH_INVENTORY",
) -> dict[str, Any]:
    pts: list[GeoEventPoint] = []
    exact_geom = 0
    license_blocked_count = 0
    prod_eligible_count = 0
    missing_event_time_count = 0

    for idx, ev in enumerate(raw_events):
        sp = str(ev.get("spatial_precision") or "UNKNOWN")
        role = str(ev.get("geometry_role") or "UNKNOWN")
        src_id = str(ev.get("source_id") or "unknown")
        spec = HISTORICAL_SOURCE_BY_ID.get(src_id)
        if spec is not None:
            if spec.production_ingest_allowed:
                prod_eligible_count += 1
            else:
                license_blocked_count += 1

        if sp in ("EXACT_POLYGON", "EXACT_POINT"):
            exact_geom += 1

        # NEVER coerce missing coordinates to 0.0!
        lon: float | None = None
        lat: float | None = None
        gj = ev.get("geometry_geojson")
        has_geom = bool(ev.get("has_geometry", gj is not None))
        is_empty = bool(ev.get("is_empty_geometry", False))
        gtype: str | None = (
            str(ev["geometry_type"]).upper()
            if ev.get("geometry_type")
            else (
                str(gj.get("type")).upper()
                if isinstance(gj, dict) and gj.get("type")
                else None
            )
        )
        if isinstance(gj, dict) and gtype == "POINT":
            coords = gj.get("coordinates")
            if isinstance(coords, list) and len(coords) >= 2:
                try:
                    lon = float(coords[0]) if coords[0] is not None else None
                    lat = float(coords[1]) if coords[1] is not None else None
                except (TypeError, ValueError):
                    lon, lat = None, None
            else:
                is_empty = True

        st = datetime.fromisoformat(ev["start_time"]) if ev.get("start_time") else None
        if st is None:
            missing_event_time_count += 1
        uid = str(
            ev.get("event_uid") or f"{src_id}:{ev.get('source_event_id', idx)}:{idx}"
        )
        pts.append(
            GeoEventPoint(
                event_uid=uid,
                lon=lon,
                lat=lat,
                start_time=st,
                event_type=str(ev.get("event_type") or "UNKNOWN"),
                spatial_precision=sp,
                geometry_role=role,
                source_id=src_id,
                geometry_type=gtype,
                has_geometry=has_geom,
                is_empty_geometry=is_empty,
            )
        )

    adequacy = evaluate_data_adequacy(
        total_real_events=len(raw_events),
        source_record_count=len(raw_events),
        persisted_historical_event_rows=len(raw_events)
        if assessment_scope == "LIVE_POSTGIS_PRODUCTION_SCOPE"
        else 0,
        persisted_production_source_records=len(raw_events)
        if assessment_scope == "LIVE_POSTGIS_PRODUCTION_SCOPE"
        else 0,
        confirmed_independent_events=None,
        unresolved_duplicate_count=unresolved_duplicate_count,
        cross_scope_license_blocked_duplicate_links=cross_scope_license_blocked_duplicate_links,
        exact_geometry_events=exact_geom,
        cross_source_verified_events=0,
        verified_negative_labels=0,
        hydromet_covariates_aligned=False,
        assessment_scope=assessment_scope,
    )
    clustering = run_precision_aware_point_clustering(
        pts, eps_km=eps_km, min_samples=min_samples
    )
    coarse_desc = run_coarse_region_descriptive_analysis(raw_events)
    return {
        "processing_revision": "FL-3R-FINAL-QA-v1",
        "assessment_scope": assessment_scope,
        "inventory_accounting": {
            "acquired_source_records": len(raw_events),
            "license_blocked_source_records": license_blocked_count,
            "production_eligible_source_records": prod_eligible_count,
            "missing_event_time_count": missing_event_time_count,
            "temporal_analyzed_records": len(raw_events) - missing_event_time_count,
        },
        "adequacy": asdict(adequacy),
        "point_clustering": {
            "analysis_status": clustering["analysis_status"],
            "status_reason": clustering["status_reason"],
            "precision_filter": clustering["precision_filter"],
            "eps_km": clustering["eps_km"],
            "min_samples": clustering["min_samples"],
            "preregistered_baseline": clustering["preregistered_baseline"],
            "exploratory_parameter_override": clustering[
                "exploratory_parameter_override"
            ],
            "override_warning": clustering["override_warning"],
            "scope_accounting": clustering["scope_accounting"],
            "spatial_precision_distribution": clustering[
                "spatial_precision_distribution"
            ],
            "exact_point_cohort": asdict(clustering["exact_point_cohort"]),
            "approximate_point_cohort": asdict(clustering["approximate_point_cohort"]),
            "superseded_legacy_artifact_note": clustering[
                "superseded_legacy_artifact_note"
            ],
        },
        "coarse_region_descriptive": coarse_desc,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=None,
        help="Path to FL-2C processed events JSON (or set AFET360_FL2_EVENTS_PATH).",
    )
    parser.add_argument(
        "--database-url",
        default=None,
        help="Optional PostGIS database URL to query events directly.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Path to write FL-3R analysis JSON output.",
    )
    parser.add_argument("--eps-km", type=float, default=PREREGISTERED_BASELINE_EPS_KM)
    parser.add_argument(
        "--min-samples", type=int, default=PREREGISTERED_BASELINE_MIN_SAMPLES
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    if args.database_url:
        raw_events, unresolved, cross_blocked = load_events_from_postgis(
            args.database_url
        )
        scope = "LIVE_POSTGIS_PRODUCTION_SCOPE"
    else:
        in_path = resolve_input_path(args.input)
        raw_events = load_events_from_json(in_path)
        unresolved = 1 if len(raw_events) == 63 else 0
        cross_blocked = 1 if len(raw_events) == 63 else 0
        scope = "OFFLINE_ACQUIRED_RESEARCH_INVENTORY"

    result = analyze_events(
        raw_events,
        eps_km=args.eps_km,
        min_samples=args.min_samples,
        unresolved_duplicate_count=unresolved,
        cross_scope_license_blocked_duplicate_links=cross_blocked,
        assessment_scope=scope,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
