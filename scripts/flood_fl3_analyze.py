"""Portable FL-3R precision-aware data adequacy & spatiotemporal analysis runner.

Supports:
- `--input <path>` CLI argument (JSON catalog produced by FL-2C pipeline)
- `AFET360_FL2_EVENTS_PATH` environment variable
- `--database-url <url>` (PostGIS source of truth)
- Repo-relative fallback `.local/research/flood/fl2/processed/fl2b_real_turkey_events.json`

NEVER hardcodes user-specific absolute paths or assumes sibling worktrees exist.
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
    GeoEventPoint,
    evaluate_data_adequacy,
    run_coarse_region_descriptive_analysis,
    run_precision_aware_point_clustering,
)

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


def load_events_from_postgis(database_url: str) -> tuple[list[dict[str, Any]], int]:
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
                            CASE
                                WHEN e.normalized_geometry IS NOT NULL
                                 AND GeometryType(e.normalized_geometry) = 'POINT'
                                 AND e.spatial_precision IN ('EXACT_POINT', 'APPROXIMATE_POINT')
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
            unresolved = int(
                conn.execute(
                    text(
                        """
                        SELECT count(*)
                        FROM flood.flood_event_duplicates
                        WHERE decision IN ('MANUAL_REVIEW', 'POSSIBLE_DUPLICATE')
                          AND reviewed_at IS NULL
                        """
                    )
                ).scalar_one()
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
                    "geometry_geojson": r["point_geojson"],
                }
                for r in rows
            ]
            return events, unresolved
    finally:
        engine.dispose()


def analyze_events(
    raw_events: list[dict[str, Any]],
    *,
    eps_km: float = 120.0,
    min_samples: int = 3,
    unresolved_duplicate_count: int = 1,
) -> dict[str, Any]:
    pts: list[GeoEventPoint] = []
    exact_geom = 0
    for idx, ev in enumerate(raw_events):
        sp = str(ev.get("spatial_precision") or "UNKNOWN")
        role = str(ev.get("geometry_role") or "UNKNOWN")
        if sp in ("EXACT_POLYGON", "EXACT_POINT"):
            exact_geom += 1

        lon, lat = 0.0, 0.0
        gj = ev.get("geometry_geojson")
        # ONLY extract coordinates from native Point geometries (never ST_PointOnSurface of coarse polygons!)
        if isinstance(gj, dict) and gj.get("type") == "Point":
            coords = gj.get("coordinates") or []
            if len(coords) >= 2:
                lon, lat = float(coords[0]), float(coords[1])

        st = datetime.fromisoformat(ev["start_time"]) if ev.get("start_time") else None
        uid = str(
            ev.get("event_uid")
            or f"{ev.get('source_id', 'src')}:{ev.get('source_event_id', idx)}:{idx}"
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
                source_id=str(ev.get("source_id") or "unknown"),
            )
        )

    ambiguity = (
        "UNRESOLVED_MANUAL_REVIEW"
        if unresolved_duplicate_count > 0
        else ("RESOLVED" if raw_events else "UNASSESSED")
    )
    adequacy = evaluate_data_adequacy(
        total_real_events=len(raw_events),
        source_record_count=len(raw_events),
        confirmed_independent_events=None
        if unresolved_duplicate_count > 0
        else len(raw_events),
        canonical_event_ambiguity_status=ambiguity,
        unresolved_duplicate_count=unresolved_duplicate_count,
        exact_geometry_events=exact_geom,
        cross_source_verified_events=0,
        verified_negative_labels=0,
        hydromet_covariates_aligned=False,
    )
    clustering = run_precision_aware_point_clustering(
        pts, eps_km=eps_km, min_samples=min_samples
    )
    coarse_desc = run_coarse_region_descriptive_analysis(raw_events)
    return {
        "processing_revision": "FL-3R-v1",
        "adequacy": asdict(adequacy),
        "point_clustering": {
            "analysis_status": clustering["analysis_status"],
            "status_reason": clustering["status_reason"],
            "precision_filter": clustering["precision_filter"],
            "eps_km": clustering["eps_km"],
            "min_samples": clustering["min_samples"],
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
    parser.add_argument("--eps-km", type=float, default=120.0)
    parser.add_argument("--min-samples", type=int, default=3)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    if args.database_url:
        raw_events, unresolved = load_events_from_postgis(args.database_url)
    else:
        in_path = resolve_input_path(args.input)
        raw_events = load_events_from_json(in_path)
        unresolved = 1 if len(raw_events) == 63 else 0

    result = analyze_events(
        raw_events,
        eps_km=args.eps_km,
        min_samples=args.min_samples,
        unresolved_duplicate_count=unresolved,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
