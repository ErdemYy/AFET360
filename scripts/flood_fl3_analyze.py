"""Offline FL-3 data adequacy & exploratory spatiotemporal analysis runner over real FL-2B catalog."""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from shapely.geometry import shape  # type: ignore[import-untyped]

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.flood.analysis import (  # noqa: E402
    GeoEventPoint,
    evaluate_data_adequacy,
    run_haversine_dbscan,
)

FL2B_EVENTS = Path(
    r"C:\Users\Erdem\Documents\AFET360-Flood-FL2\.local\research\flood\fl2\processed\fl2b_real_turkey_events.json"
)
OUT_DIR = REPO_ROOT / ".local" / "research" / "flood" / "fl3"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    raw_events = json.loads(FL2B_EVENTS.read_text(encoding="utf-8"))["events"]
    pts: list[GeoEventPoint] = []
    exact_geom = 0
    for idx, ev in enumerate(raw_events):
        sp = ev.get("spatial_precision", "UNKNOWN")
        if sp in ("EXACT_POLYGON", "EXACT_POINT"):
            exact_geom += 1
        gj = ev.get("geometry_geojson")
        if not gj:
            continue
        g = shape(gj)
        c = g.representative_point()
        st = datetime.fromisoformat(ev["start_time"]) if ev.get("start_time") else None
        pts.append(
            GeoEventPoint(
                event_uid=f"{ev['source_id']}:{ev['source_event_id']}:{idx}",
                lon=float(c.x),
                lat=float(c.y),
                start_time=st,
                event_type=str(ev.get("event_type") or "UNKNOWN"),
                spatial_precision=str(sp),
                basin_code=(ev.get("official_basin_codes") or [None])[0],
            )
        )

    adequacy = evaluate_data_adequacy(
        total_real_events=len(raw_events),
        exact_geometry_events=exact_geom,
        cross_source_verified_events=0,
        verified_negative_labels=0,
        hydromet_covariates_aligned=False,
    )
    clustering = run_haversine_dbscan(pts, eps_km=120.0, min_samples=3)
    result = {
        "adequacy": asdict(adequacy),
        "exploratory_clustering": asdict(clustering),
    }
    (OUT_DIR / "fl3_analysis_output.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
