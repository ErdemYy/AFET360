"""LIVE-0R + LIVE-1 Additive Read-Only Live Data APIs (/api/v1/live/*).

Strictly GET-only and additive: preserves all 748 existing GET routes untouched
and adds 8 persistent read-only LIVE-1 routes (756 total GET routes).
- Dynamically recomputes freshness against current UTC on every request.
- Strictly separates source availability, scientific data freshness, and data coverage.
- Never fabricates observations, timestamps, or forecasts when DB is empty (`CONNECTED_EMPTY`).
- Always enforces `forecast_active=False`, `official_warning=False`,
  `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection

from .adapters import build_adapter_readiness_catalog
from .freshness import evaluate_source_freshness
from .scheduler import LIVE_SCHEDULER_ACTIVE, build_live1_schedule_policies
from .source_registry import LIVE_SOURCE_REGISTRY, get_live_source, list_live_sources

router = APIRouter(prefix="/api/v1/live", tags=["live"])

DEFAULT_LIVE_STATE_DIR = Path(".local/live0")


async def _db_connection(request: Request) -> AsyncIterator[AsyncConnection]:
    try:
        async with request.app.state.engine.connect() as connection:
            yield connection
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc


Database = Annotated[AsyncConnection, Depends(_db_connection)]


async def _try_load_db_health_map(request: Request) -> tuple[bool, dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Attempt read-only lookup of live.source_health and live.scheduler_job_state; graceful fallback if offline."""
    try:
        async with request.app.state.engine.connect() as conn:
            h_rows = (
                await conn.execute(text("SELECT * FROM live.source_health"))
            ).mappings().all()
            j_rows = (
                await conn.execute(text("SELECT * FROM live.scheduler_job_state"))
            ).mappings().all()
            return (
                True,
                {str(r["source_id"]): dict(r) for r in h_rows},
                {str(r["source_id"]): dict(r) for r in j_rows},
            )
    except SQLAlchemyError:
        return False, {}, {}


async def _try_load_db_leases(request: Request) -> tuple[bool, list[dict[str, Any]]]:
    """Attempt read-only lookup of live.worker_leases; graceful fallback if offline."""
    try:
        async with request.app.state.engine.connect() as conn:
            rows = (
                await conn.execute(
                    text(
                        """
                        SELECT lease_key, owner_id, is_active, acquired_at_utc,
                               heartbeat_utc, expires_at_utc, released_at_utc, stale_recovery_count
                        FROM live.worker_leases
                        ORDER BY lease_key ASC
                        """
                    )
                )
            ).mappings().all()
            return True, [dict(r) for r in rows]
    except SQLAlchemyError:
        return False, []


def _parse_utc(val: Any) -> datetime | None:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.astimezone(UTC) if val.tzinfo is not None else val.replace(tzinfo=UTC)
    if isinstance(val, str):
        try:
            dt = datetime.fromisoformat(val)
            return dt.astimezone(UTC) if dt.tzinfo is not None else dt.replace(tzinfo=UTC)
        except ValueError:
            return None
    return None


def _build_scheduler_runtime_summary(
    *,
    now_utc: datetime,
    db_ok: bool,
    health_map: dict[str, dict[str, Any]],
    job_map: dict[str, dict[str, Any]],
    leases: list[dict[str, Any]],
    heartbeat_fresh_threshold_seconds: int = 300,
) -> dict[str, object]:
    """Truthfully separate software presence, config, scheduled jobs, active worker lease, heartbeat, and last acquisition."""
    jobs_enabled_count = sum(1 for j in job_map.values() if bool(j.get("scheduler_enabled")))
    jobs_scheduled_count = sum(1 for j in job_map.values() if j.get("next_run_at_utc") is not None)

    worker_lease = next((lease for lease in leases if str(lease.get("lease_key")) == "live:scheduler:worker"), None)
    lease_expires = _parse_utc(worker_lease.get("expires_at_utc")) if worker_lease else None
    active_worker_lease = bool(
        db_ok
        and worker_lease is not None
        and bool(worker_lease.get("is_active"))
        and lease_expires is not None
        and lease_expires > now_utc
    )
    active_worker_owner_id = str(worker_lease["owner_id"]) if active_worker_lease and worker_lease else None

    heartbeat_candidates: list[datetime] = []
    if worker_lease is not None:
        hb = _parse_utc(worker_lease.get("heartbeat_utc"))
        if hb is not None:
            heartbeat_candidates.append(hb)
    for j in job_map.values():
        hb = _parse_utc(j.get("heartbeat_utc"))
        if hb is not None:
            heartbeat_candidates.append(hb)
    latest_hb = max(heartbeat_candidates) if heartbeat_candidates else None
    hb_age_seconds = max(0, int((now_utc - latest_hb).total_seconds())) if latest_hb is not None else None
    heartbeat_fresh = bool(
        active_worker_lease
        and hb_age_seconds is not None
        and hb_age_seconds <= heartbeat_fresh_threshold_seconds
    )

    acq_candidates = [
        dt
        for h in health_map.values()
        if (dt := _parse_utc(h.get("last_successful_http_retrieval_utc"))) is not None
    ]
    last_successful_acq = max(acq_candidates) if acq_candidates else None

    if not db_ok:
        runtime_state = "UNKNOWN_DB_UNAVAILABLE"
    elif active_worker_lease and heartbeat_fresh:
        runtime_state = "RUNNING_WITH_FRESH_HEARTBEAT"
    elif active_worker_lease:
        runtime_state = "RUNNING_STALE_HEARTBEAT"
    elif not LIVE_SCHEDULER_ACTIVE:
        runtime_state = "STOPPED_CONFIG_DISABLED"
    else:
        runtime_state = "STOPPED_NO_ACTIVE_LEASE"

    return {
        "scheduler_software_present": True,
        "scheduler_config_enabled": LIVE_SCHEDULER_ACTIVE,
        "jobs_configured_count": len(job_map),
        "jobs_enabled_count": jobs_enabled_count,
        "jobs_scheduled_count": jobs_scheduled_count,
        "active_worker_lease": active_worker_lease,
        "active_worker_owner_id": active_worker_owner_id,
        "latest_heartbeat_utc": _iso(latest_hb),
        "heartbeat_age_seconds": hb_age_seconds,
        "heartbeat_fresh": heartbeat_fresh,
        "last_successful_acquisition_utc": _iso(last_successful_acq),
        "runtime_state": runtime_state,
        "continuous_operation_active": active_worker_lease and heartbeat_fresh,
        "evaluated_at_utc": now_utc.isoformat(),
    }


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


def _iso(val: Any) -> str | None:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.astimezone(UTC).isoformat()
    return str(val)


def _validate_bbox(
    min_lat: float | None,
    max_lat: float | None,
    min_lon: float | None,
    max_lon: float | None,
) -> None:
    if min_lat is not None and max_lat is not None and min_lat > max_lat:
        raise HTTPException(status_code=422, detail="min_lat must be <= max_lat")
    if min_lon is not None and max_lon is not None and min_lon > max_lon:
        raise HTTPException(status_code=422, detail="min_lon must be <= max_lon")


def _validate_time_range(start_utc: datetime | None, end_utc: datetime | None) -> None:
    if start_utc is not None and end_utc is not None and start_utc > end_utc:
        raise HTTPException(status_code=422, detail="start_utc must be <= end_utc")


# ==================== PRESERVED 6 LIVE-0 ROUTES (UPGRADED WITH DYNAMIC FRESHNESS) ====================


@router.get("/status")
async def get_live_acquisition_status(request: Request) -> dict[str, object]:
    now_utc = datetime.now(UTC)
    db_ok, health_map, job_map = await _try_load_db_health_map(request)
    leases_ok, leases = await _try_load_db_leases(request) if db_ok else (False, [])
    permitted_cnt = sum(1 for s in LIVE_SOURCE_REGISTRY if s.ingestion_permitted)

    if db_ok and health_map:
        acquired_cnt = sum(
            1 for r in health_map.values() if r.get("last_successful_http_retrieval_utc") is not None
        )
        total_transfer = sum(
            int(r.get("total_transfer_bytes") or 0) + int(r.get("failed_or_retried_bytes") or 0)
            for r in health_map.values()
        )
        storage_mode = "POSTGRESQL_PERSISTENT_LIVE_SCHEMA"
    else:
        state = _read_checkpoint_readonly()
        sources_state: dict[str, Any] = state.get("sources", {})
        acquired_cnt = sum(
            1 for st in sources_state.values() if isinstance(st, dict) and st.get("last_success_utc")
        )
        total_transfer = int(state.get("total_transfer_bytes", 0))
        storage_mode = "FALLBACK_LOCAL_METADATA"

    scheduler_runtime = _build_scheduler_runtime_summary(
        now_utc=now_utc,
        db_ok=db_ok and leases_ok,
        health_map=health_map,
        job_map=job_map,
        leases=leases,
    )

    return {
        "phase": "LIVE-0",
        "live_engine_version": "LIVE-1",
        "storage_mode": storage_mode,
        "status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
        "live_scheduler_active": LIVE_SCHEDULER_ACTIVE,
        "scheduler_runtime": scheduler_runtime,
        "forecast_active": False,
        "official_warning": False,
        "model_status": "MODEL_NOT_TRAINED",
        "model_readiness": "NOT_MODEL_READY",
        "calibration_status": "NOT_CALIBRATED",
        "registered_sources": len(LIVE_SOURCE_REGISTRY),
        "permitted_open_sources": permitted_cnt,
        "fail_closed_restricted_sources": len(LIVE_SOURCE_REGISTRY) - permitted_cnt,
        "sources_with_pilot_retrieval": acquired_cnt,
        "total_pilot_transfer_bytes": total_transfer,
        "wildfire_historical_pipeline_isolated": True,
    }


@router.get("/sources/health")
async def get_live_sources_health(
    request: Request,
    hazard_module: str | None = Query(None),
    permitted_only: bool = Query(False),
) -> dict[str, object]:
    now_utc = datetime.now(UTC)
    db_ok, health_map, job_map = await _try_load_db_health_map(request)
    state = {} if db_ok else _read_checkpoint_readonly()
    sources_state: dict[str, Any] = state.get("sources", {}) if not db_ok else {}
    sources = list_live_sources(hazard_module=hazard_module, permitted_only=permitted_only)
    items: list[dict[str, object]] = []

    for s in sources:
        sid = str(s["source_id"])
        spec = get_live_source(sid)
        assert spec is not None

        if db_ok and sid in health_map:
            h = health_map[sid]
            j = job_map.get(sid, {})
            ev = evaluate_source_freshness(
                spec,
                last_successful_http_retrieval_utc=h.get("last_successful_http_retrieval_utc"),
                last_accepted_observation_utc=h.get("last_accepted_observation_utc"),
                last_provider_publication_utc=h.get("last_provider_publication_utc"),
                last_data_revision_utc=h.get("last_data_revision_utc"),
                forecast_valid_time_utc=h.get("latest_forecast_valid_time_utc"),
                scheduler_heartbeat_utc=j.get("heartbeat_utc"),
                last_http_status=h.get("last_http_status"),
                last_run_was_not_modified=bool(h.get("last_run_was_not_modified")),
                consecutive_failures=int(j.get("consecutive_failures") or 0),
                circuit_state=str(j.get("circuit_state") or "CLOSED"),
                has_real_measurements=bool(h.get("has_real_measurements")),
                data_coverage_status=str(h.get("data_coverage_status") or "NOT_ACQUIRED"),
                now_utc=now_utc,
            )
            items.append(
                {
                    **s,
                    "health_status": ev.source_availability_status,
                    "source_availability_status": ev.source_availability_status,
                    "data_freshness_status": ev.data_freshness_status,
                    "data_coverage_status": ev.data_coverage_status,
                    "last_successful_retrieval_utc": ev.last_successful_http_retrieval_utc,
                    "last_accepted_observation_utc": ev.last_accepted_observation_utc,
                    "last_provider_publication_utc": ev.last_provider_publication_utc,
                    "last_data_revision_utc": ev.last_data_revision_utc,
                    "freshness_status": ev.data_freshness_status,
                    "freshness_seconds": ev.current_observation_age_seconds,
                    "circuit_state": str(j.get("circuit_state") or "CLOSED"),
                    "consecutive_failures": int(j.get("consecutive_failures") or 0),
                    "total_transfer_bytes": int(h.get("total_transfer_bytes") or 0),
                }
            )
        else:
            st = sources_state.get(sid) if isinstance(sources_state.get(sid), dict) else None
            ev = evaluate_source_freshness(
                spec,
                last_successful_http_retrieval_utc=st.get("last_success_utc") if st else None,
                last_accepted_observation_utc=st.get("last_accepted_observation_utc") if st else None,
                last_provider_publication_utc=st.get("last_provider_publication_utc") if st else None,
                last_data_revision_utc=st.get("last_data_revision_utc") if st else None,
                now_utc=now_utc,
            )
            items.append(
                {
                    **s,
                    "health_status": (
                        st.get("health_status")
                        if st
                        else ("NOT_ACQUIRED_YET" if s["ingestion_permitted"] else "BLOCKED_FAIL_CLOSED")
                    ),
                    "source_availability_status": ev.source_availability_status,
                    "data_freshness_status": ev.data_freshness_status,
                    "data_coverage_status": ev.data_coverage_status,
                    "last_successful_retrieval_utc": ev.last_successful_http_retrieval_utc,
                    "freshness_status": ev.data_freshness_status,
                    "freshness_seconds": ev.current_observation_age_seconds,
                }
            )

    return {
        "data_status": "POSTGRESQL_LIVE_HEALTH" if db_ok else "PILOT_OR_REGISTRY_METADATA",
        "evaluated_at_utc": now_utc.isoformat(),
        "live_scheduler_active": LIVE_SCHEDULER_ACTIVE,
        "count": len(items),
        "items": items,
    }


@router.get("/retrievals/latest")
async def get_live_last_successful_retrievals(
    request: Request,
    hazard_module: str | None = Query(None),
) -> dict[str, object]:
    db_ok, health_map, _job_map = await _try_load_db_health_map(request)
    items: list[dict[str, object]] = []

    if db_ok and health_map:
        for src in LIVE_SOURCE_REGISTRY:
            if hazard_module and src.hazard_module != hazard_module:
                continue
            h = health_map.get(src.source_id)
            if not h or h.get("last_successful_http_retrieval_utc") is None:
                continue
            items.append(
                {
                    "source_id": src.source_id,
                    "hazard_module": src.hazard_module,
                    "last_successful_retrieval_utc": _iso(h.get("last_successful_http_retrieval_utc")),
                    "last_accepted_observation_utc": _iso(h.get("last_accepted_observation_utc")),
                    "last_provider_publication_utc": _iso(h.get("last_provider_publication_utc")),
                    "last_data_revision_utc": _iso(h.get("last_data_revision_utc")),
                    "watermark": _iso(h.get("watermark_utc")),
                    "etag": h.get("etag"),
                    "last_http_status": h.get("last_http_status"),
                    "last_run_was_not_modified": bool(h.get("last_run_was_not_modified")),
                    "total_transfer_bytes": int(h.get("total_transfer_bytes") or 0),
                }
            )
    else:
        state = _read_checkpoint_readonly()
        sources_state: dict[str, Any] = state.get("sources", {})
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
    request: Request,
    hazard_module: str | None = Query(None),
) -> dict[str, object]:
    """Dynamically compute source-specific freshness at request time against current UTC."""
    now_utc = datetime.now(UTC)
    db_ok, health_map, job_map = await _try_load_db_health_map(request)
    state = {} if db_ok else _read_checkpoint_readonly()
    sources_state: dict[str, Any] = state.get("sources", {}) if not db_ok else {}
    items: list[dict[str, object]] = []

    for src in LIVE_SOURCE_REGISTRY:
        if hazard_module and src.hazard_module != hazard_module:
            continue
        if db_ok and src.source_id in health_map:
            h = health_map[src.source_id]
            j = job_map.get(src.source_id, {})
            ev = evaluate_source_freshness(
                src,
                last_successful_http_retrieval_utc=h.get("last_successful_http_retrieval_utc"),
                last_accepted_observation_utc=h.get("last_accepted_observation_utc"),
                last_provider_publication_utc=h.get("last_provider_publication_utc"),
                last_data_revision_utc=h.get("last_data_revision_utc"),
                forecast_valid_time_utc=h.get("latest_forecast_valid_time_utc"),
                scheduler_heartbeat_utc=j.get("heartbeat_utc"),
                last_http_status=h.get("last_http_status"),
                last_run_was_not_modified=bool(h.get("last_run_was_not_modified")),
                consecutive_failures=int(j.get("consecutive_failures") or 0),
                circuit_state=str(j.get("circuit_state") or "CLOSED"),
                has_real_measurements=bool(h.get("has_real_measurements")),
                data_coverage_status=str(h.get("data_coverage_status") or "NOT_ACQUIRED"),
                now_utc=now_utc,
            )
        else:
            st = sources_state.get(src.source_id) if isinstance(sources_state.get(src.source_id), dict) else None
            ev = evaluate_source_freshness(
                src,
                last_successful_http_retrieval_utc=st.get("last_success_utc") if st else None,
                last_accepted_observation_utc=st.get("last_accepted_observation_utc") if st else None,
                last_provider_publication_utc=st.get("last_provider_publication_utc") if st else None,
                last_data_revision_utc=st.get("last_data_revision_utc") if st else None,
                now_utc=now_utc,
            )
        d = ev.to_dict()
        # Backward-compatible aliases alongside the 8 separated fields
        d["expected_latency_minutes"] = src.expected_latency_minutes
        d["freshness_status"] = ev.data_freshness_status
        d["freshness_seconds"] = ev.current_observation_age_seconds
        d["last_successful_retrieval_utc"] = ev.last_successful_http_retrieval_utc
        items.append(d)

    any_retrieved = any(i["last_successful_http_retrieval_utc"] is not None for i in items)
    return {
        "data_status": "PILOT_ACTIVE" if any_retrieved else "METADATA_ONLY",
        "evaluated_at_utc": now_utc.isoformat(),
        "count": len(items),
        "items": items,
    }


@router.get("/coverage")
async def get_live_coverage(request: Request) -> dict[str, object]:
    db_ok, health_map, _job_map = await _try_load_db_health_map(request)
    by_hazard: dict[str, dict[str, int]] = {}
    per_source_coverage: list[dict[str, object]] = []

    for src in LIVE_SOURCE_REGISTRY:
        bucket = by_hazard.setdefault(
            src.hazard_module, {"total": 0, "permitted_open": 0, "fail_closed_restricted": 0, "acquired": 0}
        )
        bucket["total"] += 1
        if src.ingestion_permitted:
            bucket["permitted_open"] += 1
        else:
            bucket["fail_closed_restricted"] += 1
        h = health_map.get(src.source_id) if db_ok else None
        is_acq = bool(h and h.get("last_successful_http_retrieval_utc") is not None)
        if is_acq:
            bucket["acquired"] += 1
        per_source_coverage.append(
            {
                "source_id": src.source_id,
                "hazard_module": src.hazard_module,
                "declared_turkey_coverage": src.turkey_coverage,
                "observed_coverage_status": (
                    str(h.get("data_coverage_status"))
                    if h
                    else ("NOT_ACQUIRED" if src.ingestion_permitted else "BLOCKED_FAIL_CLOSED")
                ),
                "has_real_measurements": bool(h.get("has_real_measurements")) if h else False,
            }
        )

    return {
        "data_status": "POSTGRESQL_LIVE_COVERAGE" if db_ok else "METADATA_ONLY",
        "live_scheduler_active": LIVE_SCHEDULER_ACTIVE,
        "hazards_covered": len(by_hazard),
        "by_hazard": by_hazard,
        "sources": per_source_coverage,
        "schedule_policies": build_live1_schedule_policies(),
    }


@router.get("/audit")
async def get_live_acquisition_audit(
    request: Request,
    limit: int = Query(50, ge=1, le=200),
) -> dict[str, object]:
    try:
        async with request.app.state.engine.connect() as conn:
            rows = (
                await conn.execute(
                    text(
                        """
                        SELECT run_id, source_id, hazard_module, dataset_revision, endpoint_url,
                               http_status, not_modified, wire_transfer_bytes, failed_or_retried_bytes,
                               payload_sha256, records_read, records_inserted, records_revised,
                               records_duplicate_skipped, records_out_of_order, records_late_arriving,
                               records_quarantined, outcome_status, error_code,
                               started_at_utc, finished_at_utc, elapsed_seconds
                        FROM live.acquisition_runs
                        ORDER BY started_at_utc DESC
                        LIMIT :lim
                        """
                    ),
                    {"lim": limit},
                )
            ).mappings().all()
            items = [
                {
                    **dict(r),
                    "started_at_utc": _iso(r["started_at_utc"]),
                    "finished_at_utc": _iso(r["finished_at_utc"]),
                }
                for r in rows
            ]
            return {
                "data_status": "POPULATED" if items else "EMPTY",
                "live_scheduler_active": LIVE_SCHEDULER_ACTIVE,
                "limit": limit,
                "count": len(items),
                "items": items,
            }
    except SQLAlchemyError:
        items = _read_audit_tail_readonly(limit=limit)
        return {
            "data_status": "POPULATED" if items else "EMPTY",
            "live_scheduler_active": LIVE_SCHEDULER_ACTIVE,
            "limit": limit,
            "count": len(items),
            "items": items,
        }


# ==================== NEW ADDITIVE LIVE-1 READ-ONLY ENDPOINTS (+8 GET) ====================


@router.get("/observations")
async def get_live_observations(
    conn: Database,
    hazard_module: str | None = Query(None),
    source_id: str | None = Query(None),
    record_type: str | None = Query(None),
    location_key: str | None = Query(None),
    min_lat: float | None = Query(None, ge=-90.0, le=90.0),
    max_lat: float | None = Query(None, ge=-90.0, le=90.0),
    min_lon: float | None = Query(None, ge=-180.0, le=180.0),
    max_lon: float | None = Query(None, ge=-180.0, le=180.0),
    start_utc: datetime | None = Query(None),
    end_utc: datetime | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    _validate_bbox(min_lat, max_lat, min_lon, max_lon)
    _validate_time_range(start_utc, end_utc)

    clauses = ["1=1"]
    params: dict[str, Any] = {"lim": limit, "off": offset}
    if hazard_module:
        clauses.append("hazard_module = :hz")
        params["hz"] = hazard_module
    if source_id:
        clauses.append("source_id = :sid")
        params["sid"] = source_id
    if record_type:
        clauses.append("record_type = :rtype")
        params["rtype"] = record_type
    if location_key:
        clauses.append("location_key = :loc")
        params["loc"] = location_key
    if min_lat is not None:
        clauses.append("latitude >= :min_lat")
        params["min_lat"] = min_lat
    if max_lat is not None:
        clauses.append("latitude <= :max_lat")
        params["max_lat"] = max_lat
    if min_lon is not None:
        clauses.append("longitude >= :min_lon")
        params["min_lon"] = min_lon
    if max_lon is not None:
        clauses.append("longitude <= :max_lon")
        params["max_lon"] = max_lon
    if start_utc is not None:
        clauses.append("COALESCE(observation_time_utc, retrieval_time_utc) >= :start_utc")
        params["start_utc"] = start_utc
    if end_utc is not None:
        clauses.append("COALESCE(observation_time_utc, retrieval_time_utc) <= :end_utc")
        params["end_utc"] = end_utc

    where_sql = " AND ".join(clauses)
    total = int(
        (await conn.execute(text(f"SELECT count(*) FROM live.normalized_observations WHERE {where_sql}"), params)).scalar()
        or 0
    )
    rows = (
        await conn.execute(
            text(
                f"""
                SELECT id, source_id, provider_event_id, current_revision_id, revision_count,
                       record_type, hazard_module, data_role, location_key,
                       latitude, longitude, observation_time_utc, publication_time_utc,
                       available_at_time_utc, revision_available_at_utc, retrieval_time_utc,
                       as_of_eligible, unit, value, qc_status, is_late_arriving, payload_json
                FROM live.normalized_observations
                WHERE {where_sql}
                ORDER BY COALESCE(observation_time_utc, retrieval_time_utc) DESC, id DESC
                LIMIT :lim OFFSET :off
                """
            ),
            params,
        )
    ).mappings().all()

    items = [
        {
            **dict(r),
            "observation_time_utc": _iso(r["observation_time_utc"]),
            "publication_time_utc": _iso(r["publication_time_utc"]),
            "available_at_time_utc": _iso(r["available_at_time_utc"]),
            "revision_available_at_utc": _iso(r["revision_available_at_utc"]),
            "retrieval_time_utc": _iso(r["retrieval_time_utc"]),
        }
        for r in rows
    ]
    return {
        "data_status": "CONNECTED_POPULATED" if items else "CONNECTED_EMPTY",
        "forecast_active": False,
        "official_warning": False,
        "total": total,
        "limit": limit,
        "offset": offset,
        "count": len(items),
        "items": items,
    }


@router.get("/observations/{observation_id}/revisions")
async def get_live_observation_revisions(
    conn: Database,
    observation_id: int,
    limit: int = Query(50, ge=1, le=200),
) -> dict[str, object]:
    exists = (
        await conn.execute(
            text("SELECT id, source_id, provider_event_id FROM live.normalized_observations WHERE id = :oid"),
            {"oid": observation_id},
        )
    ).mappings().first()
    if exists is None:
        raise HTTPException(status_code=404, detail="Observation not found")

    rows = (
        await conn.execute(
            text(
                """
                SELECT id, observation_id, source_id, provider_event_id, revision_id,
                       revision_seq, record_type, observation_time_utc, publication_time_utc,
                       revision_available_at_utc, retrieval_time_utc, unit, value, qc_status,
                       is_out_of_order, is_late_arriving, payload_json, run_id, ingested_at_utc
                FROM live.observation_revisions
                WHERE observation_id = :oid
                ORDER BY revision_seq DESC
                LIMIT :lim
                """
            ),
            {"oid": observation_id, "lim": limit},
        )
    ).mappings().all()

    items = [
        {
            **dict(r),
            "observation_time_utc": _iso(r["observation_time_utc"]),
            "publication_time_utc": _iso(r["publication_time_utc"]),
            "revision_available_at_utc": _iso(r["revision_available_at_utc"]),
            "retrieval_time_utc": _iso(r["retrieval_time_utc"]),
            "ingested_at_utc": _iso(r["ingested_at_utc"]),
        }
        for r in rows
    ]
    return {
        "data_status": "CONNECTED_POPULATED" if items else "CONNECTED_EMPTY",
        "observation_id": observation_id,
        "source_id": exists["source_id"],
        "provider_event_id": exists["provider_event_id"],
        "count": len(items),
        "items": items,
    }


@router.get("/earthquakes")
async def get_live_earthquake_events(
    conn: Database,
    min_magnitude: float | None = Query(None, ge=-2.0, le=10.0),
    min_lat: float | None = Query(None, ge=-90.0, le=90.0),
    max_lat: float | None = Query(None, ge=-90.0, le=90.0),
    min_lon: float | None = Query(None, ge=-180.0, le=180.0),
    max_lon: float | None = Query(None, ge=-180.0, le=180.0),
    start_utc: datetime | None = Query(None),
    end_utc: datetime | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    _validate_bbox(min_lat, max_lat, min_lon, max_lon)
    _validate_time_range(start_utc, end_utc)

    clauses = ["record_type = 'EARTHQUAKE_EVENT'"]
    params: dict[str, Any] = {"lim": limit, "off": offset}
    if min_magnitude is not None:
        clauses.append("value >= :min_mag")
        params["min_mag"] = min_magnitude
    if min_lat is not None:
        clauses.append("latitude >= :min_lat")
        params["min_lat"] = min_lat
    if max_lat is not None:
        clauses.append("latitude <= :max_lat")
        params["max_lat"] = max_lat
    if min_lon is not None:
        clauses.append("longitude >= :min_lon")
        params["min_lon"] = min_lon
    if max_lon is not None:
        clauses.append("longitude <= :max_lon")
        params["max_lon"] = max_lon
    if start_utc is not None:
        clauses.append("observation_time_utc >= :start_utc")
        params["start_utc"] = start_utc
    if end_utc is not None:
        clauses.append("observation_time_utc <= :end_utc")
        params["end_utc"] = end_utc

    where_sql = " AND ".join(clauses)
    total = int(
        (await conn.execute(text(f"SELECT count(*) FROM live.normalized_observations WHERE {where_sql}"), params)).scalar()
        or 0
    )
    rows = (
        await conn.execute(
            text(
                f"""
                SELECT id, source_id, provider_event_id, current_revision_id, revision_count,
                       location_key, latitude, longitude, observation_time_utc,
                       publication_time_utc, revision_available_at_utc, retrieval_time_utc,
                       as_of_eligible, unit, value, qc_status, is_late_arriving, payload_json
                FROM live.normalized_observations
                WHERE {where_sql}
                ORDER BY observation_time_utc DESC NULLS LAST, id DESC
                LIMIT :lim OFFSET :off
                """
            ),
            params,
        )
    ).mappings().all()

    items = [
        {
            "id": r["id"],
            "source_id": r["source_id"],
            "provider_event_id": r["provider_event_id"],
            "current_revision_id": r["current_revision_id"],
            "revision_count": r["revision_count"],
            "place": (r["payload_json"] or {}).get("place") or r["location_key"],
            "latitude": r["latitude"],
            "longitude": r["longitude"],
            "depth_km": (r["payload_json"] or {}).get("depth_km"),
            "magnitude": r["value"],
            "mag_type": r["unit"],
            "event_time_utc": _iso(r["observation_time_utc"]),
            "publication_time_utc": _iso(r["publication_time_utc"]),
            "revision_available_at_utc": _iso(r["revision_available_at_utc"]),
            "retrieval_time_utc": _iso(r["retrieval_time_utc"]),
            "as_of_eligible": r["as_of_eligible"],
            "qc_status": r["qc_status"],
            "is_late_arriving": r["is_late_arriving"],
        }
        for r in rows
    ]
    return {
        "data_status": "CONNECTED_POPULATED" if items else "CONNECTED_EMPTY",
        "data_role": "LIVE_EVENT_DETECTION",
        "earthquake_prediction_active": False,
        "forecast_active": False,
        "official_warning": False,
        "total": total,
        "limit": limit,
        "offset": offset,
        "count": len(items),
        "items": items,
    }


@router.get("/meteorology/forecasts")
async def get_live_meteorology_provider_forecasts(
    conn: Database,
    source_id: str | None = Query(None),
    location_key: str | None = Query(None),
    min_lat: float | None = Query(None, ge=-90.0, le=90.0),
    max_lat: float | None = Query(None, ge=-90.0, le=90.0),
    min_lon: float | None = Query(None, ge=-180.0, le=180.0),
    max_lon: float | None = Query(None, ge=-180.0, le=180.0),
    start_utc: datetime | None = Query(None),
    end_utc: datetime | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    _validate_bbox(min_lat, max_lat, min_lon, max_lon)
    _validate_time_range(start_utc, end_utc)

    clauses = ["1=1"]
    params: dict[str, Any] = {"lim": limit, "off": offset}
    if source_id:
        clauses.append("source_id = :sid")
        params["sid"] = source_id
    if location_key:
        clauses.append("location_key = :loc")
        params["loc"] = location_key
    if min_lat is not None:
        clauses.append("latitude >= :min_lat")
        params["min_lat"] = min_lat
    if max_lat is not None:
        clauses.append("latitude <= :max_lat")
        params["max_lat"] = max_lat
    if min_lon is not None:
        clauses.append("longitude >= :min_lon")
        params["min_lon"] = min_lon
    if max_lon is not None:
        clauses.append("longitude <= :max_lon")
        params["max_lon"] = max_lon
    if start_utc is not None:
        clauses.append("valid_time_utc >= :start_utc")
        params["start_utc"] = start_utc
    if end_utc is not None:
        clauses.append("valid_time_utc <= :end_utc")
        params["end_utc"] = end_utc

    where_sql = " AND ".join(clauses)
    total = int(
        (await conn.execute(text(f"SELECT count(*) FROM live.provider_forecasts WHERE {where_sql}"), params)).scalar()
        or 0
    )
    rows = (
        await conn.execute(
            text(
                f"""
                SELECT id, source_id, provider_event_id, revision_id, location_key,
                       latitude, longitude, forecast_reference_time_utc, valid_time_utc,
                       publication_time_utc, retrieval_time_utc, provider_model_version,
                       strict_as_of_eligible, provider_forecast_not_afet360_model,
                       temperature_2m_degc, relative_humidity_2m_pct,
                       wind_speed_10m_kmh, wind_direction_10m_deg, precipitation_mm
                FROM live.provider_forecasts
                WHERE {where_sql}
                ORDER BY valid_time_utc ASC, id DESC
                LIMIT :lim OFFSET :off
                """
            ),
            params,
        )
    ).mappings().all()

    items = [
        {
            **dict(r),
            "forecast_reference_time_utc": _iso(r["forecast_reference_time_utc"]),
            "valid_time_utc": _iso(r["valid_time_utc"]),
            "publication_time_utc": _iso(r["publication_time_utc"]),
            "retrieval_time_utc": _iso(r["retrieval_time_utc"]),
        }
        for r in rows
    ]
    return {
        "data_status": "CONNECTED_POPULATED" if items else "CONNECTED_EMPTY",
        "provider_forecast_not_afet360_model": True,
        "pilot_scope": "LIMITED_PILOT_POINTS_NOT_NATIONAL_GRID",
        "model_status": "MODEL_NOT_TRAINED",
        "model_readiness": "NOT_MODEL_READY",
        "calibration_status": "NOT_CALIBRATED",
        "forecast_active": False,
        "official_warning": False,
        "total": total,
        "limit": limit,
        "offset": offset,
        "count": len(items),
        "items": items,
    }


@router.get("/sea-level/availability")
async def get_live_sea_level_availability(
    conn: Database,
    limit: int = Query(50, ge=1, le=200),
) -> dict[str, object]:
    now_utc = datetime.now(UTC)
    catalog_cnt = int(
        (
            await conn.execute(
                text(
                    "SELECT count(*) FROM live.normalized_observations "
                    "WHERE source_id = 'ts_ioc_slsmf_stations' AND record_type = 'STATION_CATALOG'"
                )
            )
        ).scalar()
        or 0
    )
    meas_cnt = int(
        (
            await conn.execute(
                text(
                    "SELECT count(*) FROM live.normalized_observations "
                    "WHERE source_id = 'ts_ioc_slsmf_stations' AND record_type = 'OBSERVATION' AND value IS NOT NULL"
                )
            )
        ).scalar()
        or 0
    )
    health = (
        await conn.execute(
            text("SELECT * FROM live.source_health WHERE source_id = 'ts_ioc_slsmf_stations'")
        )
    ).mappings().first()

    spec = get_live_source("ts_ioc_slsmf_stations")
    assert spec is not None
    ev = evaluate_source_freshness(
        spec,
        last_successful_http_retrieval_utc=health["last_successful_http_retrieval_utc"] if health else None,
        last_accepted_observation_utc=health["last_accepted_observation_utc"] if health else None,
        last_provider_publication_utc=health["last_provider_publication_utc"] if health else None,
        last_data_revision_utc=health["last_data_revision_utc"] if health else None,
        has_real_measurements=meas_cnt > 0,
        data_coverage_status=(
            "MEASUREMENT_SERIES_VERIFIED"
            if meas_cnt > 0
            else ("CATALOG_ONLY_NO_MEASUREMENTS" if catalog_cnt > 0 else "NOT_ACQUIRED")
        ),
        now_utc=now_utc,
    )

    stations = (
        await conn.execute(
            text(
                """
                SELECT location_key AS station_code, latitude, longitude,
                       retrieval_time_utc, payload_json
                FROM live.normalized_observations
                WHERE source_id = 'ts_ioc_slsmf_stations' AND record_type = 'STATION_CATALOG'
                ORDER BY location_key ASC
                LIMIT :lim
                """
            ),
            {"lim": limit},
        )
    ).mappings().all()

    meas_stations = (
        await conn.execute(
            text(
                """
                SELECT location_key AS station_code,
                       count(*) AS observation_count,
                       min(observation_time_utc) AS first_observation_utc,
                       max(observation_time_utc) AS last_observation_utc,
                       min(value) AS min_value,
                       max(value) AS max_value,
                       max(unit) AS unit
                FROM live.normalized_observations
                WHERE source_id = 'ts_ioc_slsmf_stations'
                  AND record_type = 'OBSERVATION'
                  AND value IS NOT NULL
                GROUP BY location_key
                ORDER BY location_key ASC
                """
            )
        )
    ).mappings().all()

    return {
        "source_id": "ts_ioc_slsmf_stations",
        "evaluated_at_utc": now_utc.isoformat(),
        "station_catalog_status": "AVAILABLE" if catalog_cnt > 0 else "NOT_AVAILABLE",
        "station_catalog_count": catalog_cnt,
        "sea_level_measurements_status": "AVAILABLE" if meas_cnt > 0 else "NOT_AVAILABLE",
        "sea_level_measurement_count": meas_cnt,
        "source_availability_status": ev.source_availability_status,
        "data_freshness_status": ev.data_freshness_status,
        "data_coverage_status": ev.data_coverage_status,
        "last_successful_http_retrieval_utc": ev.last_successful_http_retrieval_utc,
        "last_accepted_observation_utc": ev.last_accepted_observation_utc,
        "catalog_metadata_is_not_rapid_measurement": True,
        "official_warning": False,
        "measurement_stations": [
            {
                "station_code": r["station_code"],
                "observation_count": int(r["observation_count"]),
                "first_observation_utc": _iso(r["first_observation_utc"]),
                "last_observation_utc": _iso(r["last_observation_utc"]),
                "min_value": r["min_value"],
                "max_value": r["max_value"],
                "unit": r["unit"],
                "vertical_datum_status": "UNVERIFIED_STATION_DATUM",
            }
            for r in meas_stations
        ],
        "stations": [
            {
                "station_code": r["station_code"],
                "latitude": r["latitude"],
                "longitude": r["longitude"],
                "location": (r["payload_json"] or {}).get("location"),
                "country": (r["payload_json"] or {}).get("country"),
                "catalog_retrieved_at_utc": _iso(r["retrieval_time_utc"]),
            }
            for r in stations
        ],
    }


@router.get("/acquisitions/history")
async def get_live_acquisition_history(
    conn: Database,
    source_id: str | None = Query(None),
    outcome_status: str | None = Query(None),
    start_utc: datetime | None = Query(None),
    end_utc: datetime | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, object]:
    _validate_time_range(start_utc, end_utc)
    clauses = ["1=1"]
    params: dict[str, Any] = {"lim": limit, "off": offset}
    if source_id:
        clauses.append("r.source_id = :sid")
        params["sid"] = source_id
    if outcome_status:
        clauses.append("r.outcome_status = :out")
        params["out"] = outcome_status
    if start_utc is not None:
        clauses.append("r.started_at_utc >= :start_utc")
        params["start_utc"] = start_utc
    if end_utc is not None:
        clauses.append("r.started_at_utc <= :end_utc")
        params["end_utc"] = end_utc

    where_sql = " AND ".join(clauses)
    total = int(
        (await conn.execute(text(f"SELECT count(*) FROM live.acquisition_runs r WHERE {where_sql}"), params)).scalar()
        or 0
    )
    rows = (
        await conn.execute(
            text(
                f"""
                SELECT r.run_id, r.source_id, r.hazard_module, r.dataset_revision, r.endpoint_url,
                       r.http_status, r.not_modified, r.wire_transfer_bytes, r.failed_or_retried_bytes,
                       r.payload_sha256, r.etag, r.watermark_before_utc, r.watermark_after_utc,
                       r.records_read, r.records_inserted, r.records_revised,
                       r.records_duplicate_skipped, r.records_out_of_order,
                       r.records_late_arriving, r.records_quarantined,
                       r.outcome_status, r.error_code, r.error_detail,
                       r.started_at_utc, r.finished_at_utc, r.elapsed_seconds,
                       m.manifest_sha256
                FROM live.acquisition_runs r
                LEFT JOIN live.acquisition_manifests m ON m.run_id = r.run_id
                WHERE {where_sql}
                ORDER BY r.started_at_utc DESC
                LIMIT :lim OFFSET :off
                """
            ),
            params,
        )
    ).mappings().all()

    items = [
        {
            **dict(r),
            "watermark_before_utc": _iso(r["watermark_before_utc"]),
            "watermark_after_utc": _iso(r["watermark_after_utc"]),
            "started_at_utc": _iso(r["started_at_utc"]),
            "finished_at_utc": _iso(r["finished_at_utc"]),
        }
        for r in rows
    ]
    return {
        "data_status": "CONNECTED_POPULATED" if items else "CONNECTED_EMPTY",
        "total": total,
        "limit": limit,
        "offset": offset,
        "count": len(items),
        "items": items,
    }


@router.get("/scheduler/jobs")
async def get_live_scheduler_jobs(
    conn: Database,
    hazard_module: str | None = Query(None),
) -> dict[str, object]:
    clauses = ["1=1"]
    params: dict[str, Any] = {}
    if hazard_module:
        clauses.append("hazard_module = :hz")
        params["hz"] = hazard_module
    where_sql = " AND ".join(clauses)

    job_rows = (
        await conn.execute(
            text(
                f"""
                SELECT source_id, hazard_module, scheduler_enabled, interval_minutes,
                       next_run_at_utc, last_run_started_utc, last_run_finished_utc,
                       last_run_id, last_outcome, consecutive_failures, circuit_state,
                       circuit_opened_at_utc, circuit_cooldown_until_utc, backoff_until_utc,
                       heartbeat_utc, worker_owner_id, updated_at_utc
                FROM live.scheduler_job_state
                WHERE {where_sql}
                ORDER BY source_id ASC
                """
            ),
            params,
        )
    ).mappings().all()

    lease_rows = (
        await conn.execute(
            text(
                """
                SELECT lease_key, owner_id, is_active, acquired_at_utc,
                       heartbeat_utc, expires_at_utc, released_at_utc, stale_recovery_count
                FROM live.worker_leases
                ORDER BY lease_key ASC
                """
            )
        )
    ).mappings().all()

    health_rows = (
        await conn.execute(
            text("SELECT source_id, last_successful_http_retrieval_utc FROM live.source_health")
        )
    ).mappings().all()
    now_utc = datetime.now(UTC)
    scheduler_runtime = _build_scheduler_runtime_summary(
        now_utc=now_utc,
        db_ok=True,
        health_map={str(r["source_id"]): dict(r) for r in health_rows},
        job_map={str(r["source_id"]): dict(r) for r in job_rows},
        leases=[dict(r) for r in lease_rows],
    )

    jobs = [
        {
            **dict(r),
            "next_run_at_utc": _iso(r["next_run_at_utc"]),
            "last_run_started_utc": _iso(r["last_run_started_utc"]),
            "last_run_finished_utc": _iso(r["last_run_finished_utc"]),
            "circuit_opened_at_utc": _iso(r["circuit_opened_at_utc"]),
            "circuit_cooldown_until_utc": _iso(r["circuit_cooldown_until_utc"]),
            "backoff_until_utc": _iso(r["backoff_until_utc"]),
            "heartbeat_utc": _iso(r["heartbeat_utc"]),
            "updated_at_utc": _iso(r["updated_at_utc"]),
        }
        for r in job_rows
    ]
    leases = [
        {
            **dict(r),
            "acquired_at_utc": _iso(r["acquired_at_utc"]),
            "heartbeat_utc": _iso(r["heartbeat_utc"]),
            "expires_at_utc": _iso(r["expires_at_utc"]),
            "released_at_utc": _iso(r["released_at_utc"]),
        }
        for r in lease_rows
    ]
    return {
        "data_status": "CONNECTED_POPULATED" if jobs else "CONNECTED_EMPTY",
        "live_scheduler_default_active": LIVE_SCHEDULER_ACTIVE,
        "scheduler_runtime": scheduler_runtime,
        "jobs_count": len(jobs),
        "jobs": jobs,
        "leases": leases,
    }


@router.get("/adapters/readiness")
async def get_live_adapters_readiness(
    hazard_module: str | None = Query(None),
) -> dict[str, object]:
    items = build_adapter_readiness_catalog()
    if hazard_module:
        items = [i for i in items if i["hazard_module"] == hazard_module]
    return {
        "data_status": "METADATA_ONLY",
        "registered_sources": len(LIVE_SOURCE_REGISTRY),
        "count": len(items),
        "firms_map_key_requires_user_approval": True,
        "large_archive_download_disabled": True,
        "items": items,
    }
