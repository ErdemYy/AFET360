"""LIVE-0 Additive Read-Only Live Data Foundation APIs (/api/v1/live/*).

Strictly GET-only and additive: preserves all 742 existing GET routes untouched.
Never fabricates timestamps, observations, or success status for unacquired sources.
Always enforces `live_scheduler_active=False`, `forecast_active=False`,
`official_warning=False`, `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Query

from .scheduler import LIVE_SCHEDULER_ACTIVE, build_live1_schedule_policies
from .source_registry import LIVE_SOURCE_REGISTRY, list_live_sources

router = APIRouter(prefix="/api/v1/live", tags=["live"])

DEFAULT_LIVE_STATE_DIR = Path(".local/live0")


def _read_checkpoint_readonly(state_dir: Path = DEFAULT_LIVE_STATE_DIR) -> dict[str, Any]:
    cp = state_dir / "live0_checkpoint.json"
    if not cp.is_file():
        return {"sources": {}, "total_transfer_bytes": 0}
    try:
        raw = json.loads(cp.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {"sources": {}, "total_transfer_bytes": 0}
    except Exception:
        return {"sources": {}, "total_transfer_bytes": 0}


def _read_audit_tail_readonly(
    limit: int, state_dir: Path = DEFAULT_LIVE_STATE_DIR
) -> list[dict[str, Any]]:
    af = state_dir / "live0_audit_log.jsonl"
    if not af.is_file():
        return []
    lines = af.read_text(encoding="utf-8").splitlines()
    items: list[dict[str, Any]] = []
    for raw in reversed(lines[-limit:]):
        try:
            items.append(json.loads(raw))
        except Exception:
            continue
    return items


@router.get("/status")
async def get_live_acquisition_status() -> dict[str, object]:
    state = _read_checkpoint_readonly()
    sources_state: dict[str, Any] = state.get("sources", {})
    permitted_cnt = sum(1 for s in LIVE_SOURCE_REGISTRY if s.ingestion_permitted)
    acquired_cnt = sum(
        1 for st in sources_state.values() if isinstance(st, dict) and st.get("last_success_utc")
    )
    return {
        "phase": "LIVE-0",
        "status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
        "live_scheduler_active": LIVE_SCHEDULER_ACTIVE,
        "forecast_active": False,
        "official_warning": False,
        "model_readiness": "NOT_MODEL_READY",
        "calibration_status": "NOT_CALIBRATED",
        "registered_sources": len(LIVE_SOURCE_REGISTRY),
        "permitted_open_sources": permitted_cnt,
        "fail_closed_restricted_sources": len(LIVE_SOURCE_REGISTRY) - permitted_cnt,
        "sources_with_pilot_retrieval": acquired_cnt,
        "total_pilot_transfer_bytes": int(state.get("total_transfer_bytes", 0)),
        "wildfire_historical_pipeline_isolated": True,
    }


@router.get("/sources/health")
async def get_live_sources_health(
    hazard_module: str | None = Query(None),
    permitted_only: bool = Query(False),
) -> dict[str, object]:
    state = _read_checkpoint_readonly()
    sources_state: dict[str, Any] = state.get("sources", {})
    sources = list_live_sources(hazard_module=hazard_module, permitted_only=permitted_only)
    items: list[dict[str, object]] = []
    for s in sources:
        sid = str(s["source_id"])
        st = sources_state.get(sid) if isinstance(sources_state.get(sid), dict) else None
        items.append(
            {
                **s,
                "health_status": (
                    st.get("health_status")
                    if st
                    else ("NOT_ACQUIRED_YET" if s["ingestion_permitted"] else "BLOCKED_FAIL_CLOSED")
                ),
                "last_successful_retrieval_utc": st.get("last_success_utc") if st else None,
                "freshness_status": st.get("freshness_status") if st else "NEVER_ACQUIRED",
                "freshness_seconds": st.get("freshness_seconds") if st else None,
            }
        )
    return {
        "data_status": "PILOT_OR_REGISTRY_METADATA",
        "live_scheduler_active": LIVE_SCHEDULER_ACTIVE,
        "count": len(items),
        "items": items,
    }


@router.get("/retrievals/latest")
async def get_live_last_successful_retrievals(
    hazard_module: str | None = Query(None),
) -> dict[str, object]:
    state = _read_checkpoint_readonly()
    sources_state: dict[str, Any] = state.get("sources", {})
    items: list[dict[str, object]] = []
    for src in LIVE_SOURCE_REGISTRY:
        if hazard_module and src.hazard_module != hazard_module:
            continue
        st = sources_state.get(src.source_id)
        if not isinstance(st, dict) or not st.get("last_success_utc"):
            continue
        items.append(
            {
                "source_id": src.source_id,
                "hazard_module": src.hazard_module,
                "last_successful_retrieval_utc": st.get("last_success_utc"),
                "watermark": st.get("watermark"),
                "last_payload_sha256": st.get("last_payload_sha256"),
                "last_transfer_bytes": st.get("last_transfer_bytes"),
                "health_status": st.get("health_status"),
            }
        )
    return {
        "data_status": "CONNECTED_POPULATED" if items else "NEVER_ACQUIRED",
        "count": len(items),
        "items": items,
    }


@router.get("/freshness")
async def get_live_data_freshness(
    hazard_module: str | None = Query(None),
) -> dict[str, object]:
    state = _read_checkpoint_readonly()
    sources_state: dict[str, Any] = state.get("sources", {})
    items: list[dict[str, object]] = []
    for src in LIVE_SOURCE_REGISTRY:
        if hazard_module and src.hazard_module != hazard_module:
            continue
        st = sources_state.get(src.source_id) if isinstance(sources_state.get(src.source_id), dict) else None
        items.append(
            {
                "source_id": src.source_id,
                "hazard_module": src.hazard_module,
                "data_role": src.data_role,
                "expected_latency_minutes": src.expected_latency_minutes,
                "freshness_status": st.get("freshness_status") if st else "NEVER_ACQUIRED",
                "freshness_seconds": st.get("freshness_seconds") if st else None,
                "last_successful_retrieval_utc": st.get("last_success_utc") if st else None,
            }
        )
    return {
        "data_status": "METADATA_ONLY" if not any(i["last_successful_retrieval_utc"] for i in items) else "PILOT_ACTIVE",
        "count": len(items),
        "items": items,
    }


@router.get("/coverage")
async def get_live_coverage() -> dict[str, object]:
    by_hazard: dict[str, dict[str, int]] = {}
    for src in LIVE_SOURCE_REGISTRY:
        bucket = by_hazard.setdefault(
            src.hazard_module, {"total": 0, "permitted_open": 0, "fail_closed_restricted": 0}
        )
        bucket["total"] += 1
        if src.ingestion_permitted:
            bucket["permitted_open"] += 1
        else:
            bucket["fail_closed_restricted"] += 1
    return {
        "data_status": "METADATA_ONLY",
        "live_scheduler_active": LIVE_SCHEDULER_ACTIVE,
        "hazards_covered": len(by_hazard),
        "by_hazard": by_hazard,
        "schedule_policies": build_live1_schedule_policies(),
    }


@router.get("/audit")
async def get_live_acquisition_audit(
    limit: int = Query(50, ge=1, le=200),
) -> dict[str, object]:
    items = _read_audit_tail_readonly(limit=limit)
    return {
        "data_status": "POPULATED" if items else "EMPTY",
        "live_scheduler_active": LIVE_SCHEDULER_ACTIVE,
        "limit": limit,
        "count": len(items),
        "items": items,
    }
