"""LIVE-1 Persistent PostgreSQL Repository (`live` schema).

Provides atomic transactional persistence for:
- Source registry revisions (`live.source_registry_revisions`)
- Provider event identity + append-only revision history (`live.normalized_observations`, `live.observation_revisions`)
- External provider forecasts (`live.provider_forecasts`)
- Acquisition runs, quarantine, and immutable SHA-256 manifests
- Source health, ETag/Last-Modified/watermark checkpoints (advanced ONLY on commit!), and persistent rate-limit budgets
- Persistent scheduler job state (`live.scheduler_job_state`)
- Single worker & per-source DB leases with stale-lease recovery and owner/token validation (`live.worker_leases`)

Uses ZERO DELETE statements so the minimum-privilege `afet360_live_ingestor` role requires
no DELETE or TRUNCATE privileges anywhere.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import hashlib
import json
from typing import Any
from uuid import uuid4

from sqlalchemy import Connection, Engine, text

from .ingestion import (
    AcquisitionManifest,
    FetchResult,
    NormalizedLiveRecord,
    PersistentRateLimitBudget,
    QuarantineItem,
)
from .source_registry import LIVE_SOURCE_REGISTRY, LiveSourceSpec


class LeaseConflictError(RuntimeError):
    """Raised when an active non-expired DB lease is held by another owner."""


class LeaseOwnershipError(PermissionError):
    """Raised when a caller attempts to renew or release a lease it does not own."""


@dataclass(frozen=True)
class PersistedBatchSummary:
    run_id: str
    source_id: str
    records_read: int
    records_inserted: int
    records_revised: int
    records_duplicate_skipped: int
    records_out_of_order: int
    records_late_arriving: int
    records_quarantined: int
    watermark_before_utc: datetime | None
    watermark_after_utc: datetime | None
    outcome_status: str
    manifest_sha256: str


@dataclass(frozen=True)
class LeaseHandle:
    lease_key: str
    owner_id: str
    lease_token: str
    acquired_at_utc: datetime
    expires_at_utc: datetime
    recovered_stale: bool


def _to_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _canonical_sha256(obj: Any) -> str:
    encoded = json.dumps(obj, sort_keys=True, default=str, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class LiveRepository:
    """Transactional PostgreSQL persistence engine for the `live` schema."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def sync_source_registry(self, now_utc: datetime | None = None) -> int:
        """Persist immutable snapshots of all 29 registered sources and initialize job/health rows."""
        now = _to_utc(now_utc) or datetime.now(UTC)
        inserted = 0
        with self.engine.begin() as conn:
            for spec in LIVE_SOURCE_REGISTRY:
                spec_dict = spec.to_dict()
                rev_hash = _canonical_sha256(spec_dict)
                res = conn.execute(
                    text(
                        """
                        INSERT INTO live.source_registry_revisions (
                            source_id, registry_revision_hash, hazard_module, provider,
                            access_status, ingestion_permitted, license_id, endpoint_url,
                            recommended_interval_minutes, expected_latency_minutes,
                            rate_limit_rpm, spec_json, recorded_at_utc
                        ) VALUES (
                            :source_id, :rev_hash, :hazard_module, :provider,
                            :access_status, :ingestion_permitted, :license_id, :endpoint_url,
                            :interval_min, :latency_min, :rpm, CAST(:spec_json AS jsonb), :now
                        )
                        ON CONFLICT (source_id, registry_revision_hash) DO NOTHING
                        """
                    ),
                    {
                        "source_id": spec.source_id,
                        "rev_hash": rev_hash,
                        "hazard_module": spec.hazard_module,
                        "provider": spec.provider,
                        "access_status": spec.access_status,
                        "ingestion_permitted": spec.ingestion_permitted,
                        "license_id": spec.license_id,
                        "endpoint_url": spec.endpoint_url,
                        "interval_min": spec.recommended_interval_minutes,
                        "latency_min": spec.expected_latency_minutes,
                        "rpm": spec.rate_limit_rpm,
                        "spec_json": json.dumps(spec_dict, ensure_ascii=False),
                        "now": now,
                    },
                )
                inserted += int(res.rowcount or 0)

                conn.execute(
                    text(
                        """
                        INSERT INTO live.source_health (
                            source_id, hazard_module, data_coverage_status, updated_at_utc
                        ) VALUES (
                            :source_id, :hazard_module, :coverage, :now
                        )
                        ON CONFLICT (source_id) DO NOTHING
                        """
                    ),
                    {
                        "source_id": spec.source_id,
                        "hazard_module": spec.hazard_module,
                        "coverage": "NOT_ACQUIRED" if spec.ingestion_permitted else "BLOCKED_FAIL_CLOSED",
                        "now": now,
                    },
                )

                conn.execute(
                    text(
                        """
                        INSERT INTO live.scheduler_job_state (
                            source_id, hazard_module, scheduler_enabled, interval_minutes, updated_at_utc
                        ) VALUES (
                            :source_id, :hazard_module, FALSE, :interval_min, :now
                        )
                        ON CONFLICT (source_id) DO NOTHING
                        """
                    ),
                    {
                        "source_id": spec.source_id,
                        "hazard_module": spec.hazard_module,
                        "interval_min": spec.recommended_interval_minutes,
                        "now": now,
                    },
                )
        return inserted

    def get_source_health(self, source_id: str) -> dict[str, Any] | None:
        with self.engine.connect() as conn:
            row = conn.execute(
                text("SELECT * FROM live.source_health WHERE source_id = :sid"),
                {"sid": source_id},
            ).mappings().first()
            return dict(row) if row is not None else None

    def get_total_transfer_bytes(self) -> int:
        with self.engine.connect() as conn:
            val = conn.scalar(
                text(
                    "SELECT COALESCE(SUM(wire_transfer_bytes + failed_or_retried_bytes), 0) "
                    "FROM live.acquisition_runs"
                )
            )
            return int(val or 0)

    def load_rate_budget(self, spec: LiveSourceSpec) -> PersistentRateLimitBudget:
        row = self.get_source_health(spec.source_id)
        raw = row.get("rate_limit_state_json") if row else None
        return PersistentRateLimitBudget.from_dict(
            raw if isinstance(raw, dict) else None,
            source_id=spec.source_id,
            max_requests_per_minute=max(spec.rate_limit_rpm, 1),
            max_requests_per_day=max(spec.rate_limit_rpm * 60 * 24, 1440),
        )

    def persist_acquisition_batch(
        self,
        spec: LiveSourceSpec,
        *,
        run_id: str,
        dataset_revision: str,
        fetch_res: FetchResult,
        records: list[NormalizedLiveRecord],
        quarantined: list[QuarantineItem],
        rate_budget: PersistentRateLimitBudget | None = None,
        data_coverage_status: str | None = None,
        started_at_utc: datetime | None = None,
    ) -> PersistedBatchSummary:
        """Atomically persist records, revisions, quarantine, run audit, manifest, and checkpoints.

        ETag, Last-Modified, and watermark advance ONLY if the entire transaction commits!
        """
        started = _to_utc(started_at_utc) or fetch_res.retrieved_at_utc
        finished = _to_utc(fetch_res.retrieved_at_utc) or datetime.now(UTC)

        with self.engine.begin() as conn:
            # Ensure source_health row exists & lock row for monotonic watermark/checkpoint update
            conn.execute(
                text(
                    """
                    INSERT INTO live.source_health (source_id, hazard_module, updated_at_utc)
                    VALUES (:sid, :hz, :now)
                    ON CONFLICT (source_id) DO NOTHING
                    """
                ),
                {"sid": spec.source_id, "hz": spec.hazard_module, "now": finished},
            )
            health_row = conn.execute(
                text("SELECT * FROM live.source_health WHERE source_id = :sid FOR UPDATE"),
                {"sid": spec.source_id},
            ).mappings().one()

            watermark_before: datetime | None = _to_utc(health_row["watermark_utc"])
            latest_watermark: datetime | None = watermark_before
            last_obs_utc: datetime | None = _to_utc(health_row["last_accepted_observation_utc"])
            last_pub_utc: datetime | None = _to_utc(health_row["last_provider_publication_utc"])
            last_rev_utc: datetime | None = _to_utc(health_row["last_data_revision_utc"])
            latest_fvalid_utc: datetime | None = _to_utc(health_row["latest_forecast_valid_time_utc"])
            has_real_measurements: bool = bool(health_row["has_real_measurements"])

            rec_inserted = 0
            rec_revised = 0
            rec_dup = 0
            rec_ooo = 0
            rec_late = 0

            if not fetch_res.not_modified:
                for rec in records:
                    ev_id = rec.effective_provider_event_id()
                    rev_id = rec.effective_revision_id()
                    obs_t = _to_utc(rec.temporal.observation_time)
                    pub_t = _to_utc(rec.temporal.publication_time)
                    avail_t = _to_utc(rec.temporal.available_at_time)
                    rev_t = _to_utc(rec.temporal.revision_available_at)
                    ret_t = _to_utc(rec.temporal.retrieval_time) or finished
                    valid_t = _to_utc(rec.temporal.valid_time)
                    fref_t = _to_utc(rec.temporal.forecast_reference_time)
                    as_of_ok, _ = rec.temporal.evaluate_as_of_eligibility()

                    if rec.record_type == "PROVIDER_FORECAST":
                        if valid_t is None or rec.latitude is None or rec.longitude is None:
                            continue
                        p = rec.payload
                        ins = conn.execute(
                            text(
                                """
                                INSERT INTO live.provider_forecasts (
                                    source_id, provider_event_id, revision_id, hazard_module,
                                    location_key, latitude, longitude, geom,
                                    forecast_reference_time_utc, valid_time_utc,
                                    publication_time_utc, retrieval_time_utc,
                                    provider_model_version, strict_as_of_eligible,
                                    provider_forecast_not_afet360_model,
                                    temperature_2m_degc, relative_humidity_2m_pct,
                                    wind_speed_10m_kmh, wind_direction_10m_deg,
                                    precipitation_mm, payload_json, run_id, ingested_at_utc
                                ) VALUES (
                                    :sid, :ev_id, :rev_id, :hz,
                                    :loc_key, :lat, :lon, ST_SetSRID(ST_MakePoint(:lon, :lat), 4326),
                                    :fref_t, :valid_t,
                                    :pub_t, :ret_t,
                                    :model_ver, :as_of_ok,
                                    TRUE,
                                    :t2m, :rh, :wspd, :wdir, :prcp,
                                    CAST(:payload AS jsonb), :run_id, :now
                                )
                                ON CONFLICT (source_id, provider_event_id, revision_id) DO NOTHING
                                RETURNING id
                                """
                            ),
                            {
                                "sid": spec.source_id,
                                "ev_id": ev_id,
                                "rev_id": rev_id,
                                "hz": spec.hazard_module,
                                "loc_key": rec.location_key or f"{rec.latitude:.4f},{rec.longitude:.4f}",
                                "lat": rec.latitude,
                                "lon": rec.longitude,
                                "fref_t": fref_t,
                                "valid_t": valid_t,
                                "pub_t": pub_t,
                                "ret_t": ret_t,
                                "model_ver": str(p.get("provider_model_version") or "UNSPECIFIED"),
                                "as_of_ok": bool(as_of_ok),
                                "t2m": p.get("temperature_2m_degc"),
                                "rh": p.get("relative_humidity_2m_pct"),
                                "wspd": p.get("wind_speed_10m_kmh"),
                                "wdir": p.get("wind_direction_10m_deg"),
                                "prcp": p.get("precipitation_mm"),
                                "payload": json.dumps(p, ensure_ascii=False),
                                "run_id": run_id,
                                "now": finished,
                            },
                        ).scalar()
                        if ins is None:
                            rec_dup += 1
                        else:
                            rec_inserted += 1
                            if latest_fvalid_utc is None or valid_t > latest_fvalid_utc:
                                latest_fvalid_utc = valid_t
                            if fref_t is not None and (latest_watermark is None or fref_t > latest_watermark):
                                latest_watermark = fref_t
                            if pub_t is not None and (last_pub_utc is None or pub_t > last_pub_utc):
                                last_pub_utc = pub_t
                        continue

                    # Observations, Earthquake Events, Station Catalog
                    existing_rev = conn.execute(
                        text(
                            """
                            SELECT id FROM live.observation_revisions
                            WHERE source_id = :sid
                              AND provider_event_id = :ev_id
                              AND revision_id = :rev_id
                            """
                        ),
                        {"sid": spec.source_id, "ev_id": ev_id, "rev_id": rev_id},
                    ).scalar()
                    if existing_rev is not None:
                        rec_dup += 1
                        continue

                    is_late = bool(
                        obs_t is not None
                        and watermark_before is not None
                        and obs_t < watermark_before
                    )
                    if is_late:
                        rec_late += 1

                    existing_obs = conn.execute(
                        text(
                            """
                            SELECT id, revision_count, revision_available_at_utc,
                                   publication_time_utc, observation_time_utc
                            FROM live.normalized_observations
                            WHERE source_id = :sid AND provider_event_id = :ev_id
                            FOR UPDATE
                            """
                        ),
                        {"sid": spec.source_id, "ev_id": ev_id},
                    ).mappings().first()

                    has_geom = rec.latitude is not None and rec.longitude is not None
                    geom_sql = "ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)" if has_geom else "NULL"

                    if existing_obs is None:
                        obs_id = conn.execute(
                            text(
                                f"""
                                INSERT INTO live.normalized_observations (
                                    source_id, provider_event_id, current_revision_id, revision_count,
                                    record_type, hazard_module, data_role, location_key,
                                    latitude, longitude, geom,
                                    observation_time_utc, publication_time_utc,
                                    available_at_time_utc, revision_available_at_utc,
                                    retrieval_time_utc, as_of_eligible, unit, value, qc_status,
                                    is_late_arriving, payload_json,
                                    first_ingested_at_utc, last_updated_at_utc, last_run_id
                                ) VALUES (
                                    :sid, :ev_id, :rev_id, 1,
                                    :rec_type, :hz, :data_role, :loc_key,
                                    :lat, :lon, {geom_sql},
                                    :obs_t, :pub_t,
                                    :avail_t, :rev_t,
                                    :ret_t, :as_of_ok, :unit, :val, :qc,
                                    :is_late, CAST(:payload AS jsonb),
                                    :now, :now, :run_id
                                )
                                RETURNING id
                                """
                            ),
                            {
                                "sid": spec.source_id,
                                "ev_id": ev_id,
                                "rev_id": rev_id,
                                "rec_type": rec.record_type,
                                "hz": spec.hazard_module,
                                "data_role": rec.temporal.data_role,
                                "loc_key": rec.location_key,
                                "lat": rec.latitude,
                                "lon": rec.longitude,
                                "obs_t": obs_t,
                                "pub_t": pub_t,
                                "avail_t": avail_t,
                                "rev_t": rev_t,
                                "ret_t": ret_t,
                                "as_of_ok": bool(as_of_ok),
                                "unit": rec.unit,
                                "val": rec.value,
                                "qc": rec.qc_status,
                                "is_late": is_late,
                                "payload": json.dumps(rec.payload, ensure_ascii=False),
                                "now": finished,
                                "run_id": run_id,
                            },
                        ).scalar_one()
                        rev_seq = 1
                        is_ooo = False
                        rec_inserted += 1
                    else:
                        obs_id = int(existing_obs["id"])
                        rev_seq = int(existing_obs["revision_count"]) + 1
                        cur_rev_t = _to_utc(
                            existing_obs["revision_available_at_utc"]
                            or existing_obs["publication_time_utc"]
                        )
                        inc_rev_t = rev_t or pub_t
                        is_ooo = bool(
                            cur_rev_t is not None
                            and inc_rev_t is not None
                            and inc_rev_t < cur_rev_t
                        )
                        if is_ooo:
                            rec_ooo += 1
                            # Keep latest current snapshot, only increment revision_count
                            conn.execute(
                                text(
                                    """
                                    UPDATE live.normalized_observations
                                    SET revision_count = :rev_seq,
                                        last_updated_at_utc = :now
                                    WHERE id = :obs_id
                                    """
                                ),
                                {"rev_seq": rev_seq, "now": finished, "obs_id": obs_id},
                            )
                        else:
                            # Newer revision -> update current view!
                            conn.execute(
                                text(
                                    f"""
                                    UPDATE live.normalized_observations
                                    SET current_revision_id = :rev_id,
                                        revision_count = :rev_seq,
                                        latitude = :lat,
                                        longitude = :lon,
                                        geom = {geom_sql},
                                        observation_time_utc = :obs_t,
                                        publication_time_utc = :pub_t,
                                        available_at_time_utc = :avail_t,
                                        revision_available_at_utc = :rev_t,
                                        retrieval_time_utc = :ret_t,
                                        as_of_eligible = :as_of_ok,
                                        unit = :unit,
                                        value = :val,
                                        qc_status = :qc,
                                        payload_json = CAST(:payload AS jsonb),
                                        last_updated_at_utc = :now,
                                        last_run_id = :run_id
                                    WHERE id = :obs_id
                                    """
                                ),
                                {
                                    "rev_id": rev_id,
                                    "rev_seq": rev_seq,
                                    "lat": rec.latitude,
                                    "lon": rec.longitude,
                                    "obs_t": obs_t,
                                    "pub_t": pub_t,
                                    "avail_t": avail_t,
                                    "rev_t": rev_t,
                                    "ret_t": ret_t,
                                    "as_of_ok": bool(as_of_ok),
                                    "unit": rec.unit,
                                    "val": rec.value,
                                    "qc": rec.qc_status,
                                    "payload": json.dumps(rec.payload, ensure_ascii=False),
                                    "now": finished,
                                    "run_id": run_id,
                                    "obs_id": obs_id,
                                },
                            )
                        rec_revised += 1

                    # Append immutable revision history row
                    conn.execute(
                        text(
                            """
                            INSERT INTO live.observation_revisions (
                                observation_id, source_id, provider_event_id, revision_id,
                                revision_seq, record_type, observation_time_utc,
                                publication_time_utc, revision_available_at_utc,
                                retrieval_time_utc, unit, value, qc_status,
                                is_out_of_order, is_late_arriving, payload_json,
                                run_id, ingested_at_utc
                            ) VALUES (
                                :obs_id, :sid, :ev_id, :rev_id,
                                :rev_seq, :rec_type, :obs_t,
                                :pub_t, :rev_t,
                                :ret_t, :unit, :val, :qc,
                                :is_ooo, :is_late, CAST(:payload AS jsonb),
                                :run_id, :now
                            )
                            """
                        ),
                        {
                            "obs_id": obs_id,
                            "sid": spec.source_id,
                            "ev_id": ev_id,
                            "rev_id": rev_id,
                            "rev_seq": rev_seq,
                            "rec_type": rec.record_type,
                            "obs_t": obs_t,
                            "pub_t": pub_t,
                            "rev_t": rev_t,
                            "ret_t": ret_t,
                            "unit": rec.unit,
                            "val": rec.value,
                            "qc": rec.qc_status,
                            "is_ooo": is_ooo,
                            "is_late": is_late,
                            "payload": json.dumps(rec.payload, ensure_ascii=False),
                            "run_id": run_id,
                            "now": finished,
                        },
                    )

                    # Monotonic scientific timestamp updates (never advance on catalog-only rows!)
                    if rec.record_type != "STATION_CATALOG":
                        if rec.record_type == "OBSERVATION" and rec.value is not None:
                            has_real_measurements = True
                        if obs_t is not None:
                            if latest_watermark is None or obs_t > latest_watermark:
                                latest_watermark = obs_t
                            if last_obs_utc is None or obs_t > last_obs_utc:
                                last_obs_utc = obs_t
                        if pub_t is not None and (last_pub_utc is None or pub_t > last_pub_utc):
                            last_pub_utc = pub_t
                        if rev_t is not None and (last_rev_utc is None or rev_t > last_rev_utc):
                            last_rev_utc = rev_t

            # Persist quarantine records
            for q in quarantined:
                conn.execute(
                    text(
                        """
                        INSERT INTO live.quarantine (
                            run_id, source_id, reason_code, detail, raw_excerpt, quarantined_at_utc
                        ) VALUES (:run_id, :sid, :reason, :detail, :excerpt, :q_at)
                        """
                    ),
                    {
                        "run_id": run_id,
                        "sid": q.source_id,
                        "reason": q.reason_code,
                        "detail": q.detail,
                        "excerpt": q.raw_excerpt,
                        "q_at": finished,
                    },
                )

            records_read = len(records) + len(quarantined)
            if fetch_res.not_modified:
                outcome = "NOT_MODIFIED"
            elif quarantined:
                outcome = "DEGRADED"
            elif rec_inserted == 0 and rec_revised == 0 and rec_dup > 0:
                outcome = "DUPLICATE_ONLY"
            else:
                outcome = "SUCCESS"

            # Insert acquisition_runs audit row
            conn.execute(
                text(
                    """
                    INSERT INTO live.acquisition_runs (
                        run_id, source_id, hazard_module, dataset_revision, endpoint_url,
                        http_status, not_modified, wire_transfer_bytes, failed_or_retried_bytes,
                        payload_sha256, etag, last_modified, watermark_before_utc, watermark_after_utc,
                        records_read, records_inserted, records_revised, records_duplicate_skipped,
                        records_out_of_order, records_late_arriving, records_quarantined,
                        outcome_status, started_at_utc, finished_at_utc, elapsed_seconds
                    ) VALUES (
                        :run_id, :sid, :hz, :drev, :url,
                        :status, :not_mod, :wire_b, :fail_b,
                        :psha, :etag, :lmod, :wm_before, :wm_after,
                        :r_read, :r_ins, :r_rev, :r_dup,
                        :r_ooo, :r_late, :r_q,
                        :outcome, :started, :finished, :elapsed
                    )
                    """
                ),
                {
                    "run_id": run_id,
                    "sid": spec.source_id,
                    "hz": spec.hazard_module,
                    "drev": dataset_revision,
                    "url": fetch_res.url,
                    "status": fetch_res.status_code,
                    "not_mod": fetch_res.not_modified,
                    "wire_b": fetch_res.transfer_bytes,
                    "fail_b": fetch_res.failed_or_retried_bytes,
                    "psha": fetch_res.content_sha256,
                    "etag": fetch_res.etag,
                    "lmod": fetch_res.last_modified,
                    "wm_before": watermark_before,
                    "wm_after": latest_watermark,
                    "r_read": records_read,
                    "r_ins": rec_inserted,
                    "r_rev": rec_revised,
                    "r_dup": rec_dup,
                    "r_ooo": rec_ooo,
                    "r_late": rec_late,
                    "r_q": len(quarantined),
                    "outcome": outcome,
                    "started": started,
                    "finished": finished,
                    "elapsed": fetch_res.elapsed_seconds,
                },
            )

            # Build & persist immutable acquisition manifest
            manifest_obj = AcquisitionManifest(
                run_id=run_id,
                source_id=spec.source_id,
                hazard_module=spec.hazard_module,
                dataset_revision=dataset_revision,
                endpoint_url=fetch_res.url,
                http_status=fetch_res.status_code,
                not_modified=fetch_res.not_modified,
                transfer_bytes=fetch_res.transfer_bytes,
                payload_sha256=fetch_res.content_sha256,
                etag=fetch_res.etag,
                last_modified=fetch_res.last_modified,
                watermark_before=watermark_before.isoformat() if watermark_before else None,
                watermark_after=latest_watermark.isoformat() if latest_watermark else None,
                records_read=records_read,
                records_accepted=rec_inserted,
                records_revised=rec_revised,
                records_duplicate_skipped=rec_dup,
                records_out_of_order=rec_ooo,
                records_late_arriving=rec_late,
                records_quarantined=len(quarantined),
                freshness_seconds=None,
                freshness_status="COMPUTED_ON_READ",
                health_status="DEGRADED" if quarantined else "HEALTHY",
                retrieved_at_utc=finished.isoformat(),
                elapsed_seconds=fetch_res.elapsed_seconds,
                failed_or_retried_bytes=fetch_res.failed_or_retried_bytes,
                provenance={
                    "provider": spec.provider,
                    "license_id": spec.license_id,
                    "access_status": spec.access_status,
                    "data_role": spec.data_role,
                    "attempts": fetch_res.attempts,
                    "redirect_hops": fetch_res.redirect_hops,
                },
            ).to_dict()
            manifest_sha = _canonical_sha256(manifest_obj)

            conn.execute(
                text(
                    """
                    INSERT INTO live.acquisition_manifests (
                        run_id, source_id, hazard_module, dataset_revision, endpoint_url,
                        http_status, not_modified, payload_sha256, manifest_sha256,
                        manifest_json, created_at_utc
                    ) VALUES (
                        :run_id, :sid, :hz, :drev, :url,
                        :status, :not_mod, :psha, :msha,
                        CAST(:mjson AS jsonb), :now
                    )
                    """
                ),
                {
                    "run_id": run_id,
                    "sid": spec.source_id,
                    "hz": spec.hazard_module,
                    "drev": dataset_revision,
                    "url": fetch_res.url,
                    "status": fetch_res.status_code,
                    "not_mod": fetch_res.not_modified,
                    "psha": fetch_res.content_sha256,
                    "msha": manifest_sha,
                    "mjson": json.dumps(manifest_obj, ensure_ascii=False),
                    "now": finished,
                },
            )

            # Advance ETag, Last-Modified, watermark, and health ONLY at transaction commit!
            effective_coverage = data_coverage_status or str(health_row["data_coverage_status"])
            if effective_coverage == "NOT_ACQUIRED":
                effective_coverage = spec.turkey_coverage

            conn.execute(
                text(
                    """
                    UPDATE live.source_health
                    SET etag = COALESCE(:etag, etag),
                        last_modified = COALESCE(:lmod, last_modified),
                        watermark_utc = :wm_after,
                        last_successful_http_retrieval_utc = :now,
                        last_accepted_observation_utc = :last_obs,
                        last_provider_publication_utc = :last_pub,
                        last_data_revision_utc = :last_rev,
                        latest_forecast_valid_time_utc = :last_fv,
                        last_http_status = :status,
                        last_run_was_not_modified = :not_mod,
                        has_real_measurements = :has_meas,
                        data_coverage_status = :cov,
                        total_transfer_bytes = total_transfer_bytes + :wire_b,
                        failed_or_retried_bytes = failed_or_retried_bytes + :fail_b,
                        rate_limit_state_json = COALESCE(CAST(:rl_json AS jsonb), rate_limit_state_json),
                        updated_at_utc = :now
                    WHERE source_id = :sid
                    """
                ),
                {
                    "etag": fetch_res.etag,
                    "lmod": fetch_res.last_modified,
                    "wm_after": latest_watermark,
                    "now": finished,
                    "last_obs": last_obs_utc,
                    "last_pub": last_pub_utc,
                    "last_rev": last_rev_utc,
                    "last_fv": latest_fvalid_utc,
                    "status": fetch_res.status_code,
                    "not_mod": fetch_res.not_modified,
                    "has_meas": has_real_measurements,
                    "cov": effective_coverage,
                    "wire_b": fetch_res.transfer_bytes,
                    "fail_b": fetch_res.failed_or_retried_bytes,
                    "rl_json": json.dumps(rate_budget.to_dict()) if rate_budget else None,
                    "sid": spec.source_id,
                },
            )

        return PersistedBatchSummary(
            run_id=run_id,
            source_id=spec.source_id,
            records_read=records_read,
            records_inserted=rec_inserted,
            records_revised=rec_revised,
            records_duplicate_skipped=rec_dup,
            records_out_of_order=rec_ooo,
            records_late_arriving=rec_late,
            records_quarantined=len(quarantined),
            watermark_before_utc=watermark_before,
            watermark_after_utc=latest_watermark,
            outcome_status=outcome,
            manifest_sha256=manifest_sha,
        )

    def record_failed_run(
        self,
        spec: LiveSourceSpec,
        *,
        run_id: str,
        dataset_revision: str,
        endpoint_url: str,
        error_code: str,
        error_detail: str,
        http_status: int | None = None,
        failed_or_retried_bytes: int = 0,
        rate_budget: PersistentRateLimitBudget | None = None,
        started_at_utc: datetime | None = None,
        finished_at_utc: datetime | None = None,
    ) -> None:
        """Record a failed run WITHOUT advancing ETag, Last-Modified, or watermark."""
        fin = _to_utc(finished_at_utc) or datetime.now(UTC)
        st = _to_utc(started_at_utc) or fin
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO live.acquisition_runs (
                        run_id, source_id, hazard_module, dataset_revision, endpoint_url,
                        http_status, not_modified, wire_transfer_bytes, failed_or_retried_bytes,
                        outcome_status, error_code, error_detail,
                        started_at_utc, finished_at_utc, elapsed_seconds
                    ) VALUES (
                        :run_id, :sid, :hz, :drev, :url,
                        :status, FALSE, 0, :fail_b,
                        :outcome, :ecode, :edetail,
                        :started, :finished, :elapsed
                    )
                    """
                ),
                {
                    "run_id": run_id,
                    "sid": spec.source_id,
                    "hz": spec.hazard_module,
                    "drev": dataset_revision,
                    "url": endpoint_url,
                    "status": http_status,
                    "fail_b": max(0, failed_or_retried_bytes),
                    "outcome": "BLOCKED_BUDGET" if "BUDGET" in error_code else "FAILED",
                    "ecode": error_code,
                    "edetail": error_detail[:500],
                    "started": st,
                    "finished": fin,
                    "elapsed": max(0.0, round((fin - st).total_seconds(), 3)),
                },
            )
            conn.execute(
                text(
                    """
                    UPDATE live.source_health
                    SET last_http_status = COALESCE(:status, last_http_status),
                        failed_or_retried_bytes = failed_or_retried_bytes + :fail_b,
                        rate_limit_state_json = COALESCE(CAST(:rl_json AS jsonb), rate_limit_state_json),
                        updated_at_utc = :now
                    WHERE source_id = :sid
                    """
                ),
                {
                    "status": http_status,
                    "fail_b": max(0, failed_or_retried_bytes),
                    "rl_json": json.dumps(rate_budget.to_dict()) if rate_budget else None,
                    "now": fin,
                    "sid": spec.source_id,
                },
            )

    # ==================== WORKER & PER-SOURCE DB LEASES ====================

    def acquire_lease(
        self,
        lease_key: str,
        *,
        owner_id: str,
        ttl_seconds: int = 300,
        now_utc: datetime | None = None,
    ) -> LeaseHandle:
        """Atomically acquire a DB lease; recovers expired stale leases and rejects active conflicts."""
        now = _to_utc(now_utc) or datetime.now(UTC)
        expires = now + timedelta(seconds=ttl_seconds)
        token = uuid4().hex

        with self.engine.begin() as conn:
            existing = conn.execute(
                text("SELECT * FROM live.worker_leases WHERE lease_key = :k FOR UPDATE"),
                {"k": lease_key},
            ).mappings().first()

            if existing is None:
                conn.execute(
                    text(
                        """
                        INSERT INTO live.worker_leases (
                            lease_key, owner_id, lease_token, is_active,
                            acquired_at_utc, heartbeat_utc, expires_at_utc,
                            released_at_utc, stale_recovery_count
                        ) VALUES (
                            :k, :owner, :tok, TRUE, :now, :now, :exp, NULL, 0
                        )
                        """
                    ),
                    {"k": lease_key, "owner": owner_id, "tok": token, "now": now, "exp": expires},
                )
                return LeaseHandle(
                    lease_key=lease_key,
                    owner_id=owner_id,
                    lease_token=token,
                    acquired_at_utc=now,
                    expires_at_utc=expires,
                    recovered_stale=False,
                )

            existing_active = bool(existing["is_active"])
            existing_exp = _to_utc(existing["expires_at_utc"])
            assert existing_exp is not None

            if existing_active and existing_exp > now:
                raise LeaseConflictError(
                    f"Active lease {lease_key!r} held by owner={existing['owner_id']!r} "
                    f"until {existing_exp.isoformat()}."
                )

            recovered_stale = existing_active and existing_exp <= now
            conn.execute(
                text(
                    """
                    UPDATE live.worker_leases
                    SET owner_id = :owner,
                        lease_token = :tok,
                        is_active = TRUE,
                        acquired_at_utc = :now,
                        heartbeat_utc = :now,
                        expires_at_utc = :exp,
                        released_at_utc = NULL,
                        stale_recovery_count = stale_recovery_count + :inc
                    WHERE lease_key = :k
                    """
                ),
                {
                    "owner": owner_id,
                    "tok": token,
                    "now": now,
                    "exp": expires,
                    "inc": 1 if recovered_stale else 0,
                    "k": lease_key,
                },
            )
            return LeaseHandle(
                lease_key=lease_key,
                owner_id=owner_id,
                lease_token=token,
                acquired_at_utc=now,
                expires_at_utc=expires,
                recovered_stale=recovered_stale,
            )

    def renew_lease(
        self,
        handle: LeaseHandle,
        *,
        ttl_seconds: int = 300,
        now_utc: datetime | None = None,
    ) -> LeaseHandle:
        """Renew an active lease ONLY if owner_id and lease_token still match."""
        now = _to_utc(now_utc) or datetime.now(UTC)
        new_exp = now + timedelta(seconds=ttl_seconds)
        with self.engine.begin() as conn:
            updated = conn.execute(
                text(
                    """
                    UPDATE live.worker_leases
                    SET heartbeat_utc = :now,
                        expires_at_utc = :exp
                    WHERE lease_key = :k
                      AND owner_id = :owner
                      AND lease_token = :tok
                      AND is_active = TRUE
                    """
                ),
                {
                    "now": now,
                    "exp": new_exp,
                    "k": handle.lease_key,
                    "owner": handle.owner_id,
                    "tok": handle.lease_token,
                },
            )
            if (updated.rowcount or 0) != 1:
                raise LeaseOwnershipError(
                    f"Cannot renew lease {handle.lease_key!r}: owner/token mismatch or lease inactive."
                )
        return LeaseHandle(
            lease_key=handle.lease_key,
            owner_id=handle.owner_id,
            lease_token=handle.lease_token,
            acquired_at_utc=handle.acquired_at_utc,
            expires_at_utc=new_exp,
            recovered_stale=handle.recovered_stale,
        )

    def release_lease(
        self,
        handle: LeaseHandle,
        *,
        now_utc: datetime | None = None,
    ) -> None:
        """Release a lease via UPDATE (zero DELETE privilege), validating owner_id and lease_token."""
        now = _to_utc(now_utc) or datetime.now(UTC)
        with self.engine.begin() as conn:
            updated = conn.execute(
                text(
                    """
                    UPDATE live.worker_leases
                    SET is_active = FALSE,
                        released_at_utc = :now
                    WHERE lease_key = :k
                      AND owner_id = :owner
                      AND lease_token = :tok
                      AND is_active = TRUE
                    """
                ),
                {
                    "now": now,
                    "k": handle.lease_key,
                    "owner": handle.owner_id,
                    "tok": handle.lease_token,
                },
            )
            if (updated.rowcount or 0) != 1:
                raise LeaseOwnershipError(
                    f"Cannot release lease {handle.lease_key!r}: owner/token mismatch or already released."
                )

    # ==================== PERSISTENT SCHEDULER JOB STATE ====================

    def get_job_state(self, source_id: str) -> dict[str, Any] | None:
        with self.engine.connect() as conn:
            row = conn.execute(
                text("SELECT * FROM live.scheduler_job_state WHERE source_id = :sid"),
                {"sid": source_id},
            ).mappings().first()
            return dict(row) if row is not None else None

    def upsert_job_state(
        self,
        source_id: str,
        hazard_module: str,
        *,
        scheduler_enabled: bool,
        interval_minutes: int,
        next_run_at_utc: datetime | None,
        last_run_started_utc: datetime | None,
        last_run_finished_utc: datetime | None,
        last_run_id: str | None,
        last_outcome: str | None,
        consecutive_failures: int,
        circuit_state: str,
        circuit_opened_at_utc: datetime | None,
        circuit_cooldown_until_utc: datetime | None,
        backoff_until_utc: datetime | None,
        heartbeat_utc: datetime | None,
        worker_owner_id: str | None,
        now_utc: datetime | None = None,
    ) -> None:
        now = _to_utc(now_utc) or datetime.now(UTC)
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO live.scheduler_job_state (
                        source_id, hazard_module, scheduler_enabled, interval_minutes,
                        next_run_at_utc, last_run_started_utc, last_run_finished_utc,
                        last_run_id, last_outcome, consecutive_failures, circuit_state,
                        circuit_opened_at_utc, circuit_cooldown_until_utc, backoff_until_utc,
                        heartbeat_utc, worker_owner_id, updated_at_utc
                    ) VALUES (
                        :sid, :hz, :enabled, :interval,
                        :next_run, :started, :finished,
                        :run_id, :outcome, :failures, :circuit,
                        :c_open, :c_cool, :backoff,
                        :hb, :owner, :now
                    )
                    ON CONFLICT (source_id) DO UPDATE SET
                        scheduler_enabled = EXCLUDED.scheduler_enabled,
                        interval_minutes = EXCLUDED.interval_minutes,
                        next_run_at_utc = EXCLUDED.next_run_at_utc,
                        last_run_started_utc = EXCLUDED.last_run_started_utc,
                        last_run_finished_utc = EXCLUDED.last_run_finished_utc,
                        last_run_id = EXCLUDED.last_run_id,
                        last_outcome = EXCLUDED.last_outcome,
                        consecutive_failures = EXCLUDED.consecutive_failures,
                        circuit_state = EXCLUDED.circuit_state,
                        circuit_opened_at_utc = EXCLUDED.circuit_opened_at_utc,
                        circuit_cooldown_until_utc = EXCLUDED.circuit_cooldown_until_utc,
                        backoff_until_utc = EXCLUDED.backoff_until_utc,
                        heartbeat_utc = EXCLUDED.heartbeat_utc,
                        worker_owner_id = EXCLUDED.worker_owner_id,
                        updated_at_utc = EXCLUDED.updated_at_utc
                    """
                ),
                {
                    "sid": source_id,
                    "hz": hazard_module,
                    "enabled": scheduler_enabled,
                    "interval": interval_minutes,
                    "next_run": _to_utc(next_run_at_utc),
                    "started": _to_utc(last_run_started_utc),
                    "finished": _to_utc(last_run_finished_utc),
                    "run_id": last_run_id,
                    "outcome": last_outcome,
                    "failures": consecutive_failures,
                    "circuit": circuit_state,
                    "c_open": _to_utc(circuit_opened_at_utc),
                    "c_cool": _to_utc(circuit_cooldown_until_utc),
                    "backoff": _to_utc(backoff_until_utc),
                    "hb": _to_utc(heartbeat_utc),
                    "owner": worker_owner_id,
                    "now": now,
                },
            )

    def fetch_table_counts(self) -> dict[str, int]:
        tables = (
            "source_registry_revisions",
            "acquisition_runs",
            "normalized_observations",
            "observation_revisions",
            "provider_forecasts",
            "source_health",
            "scheduler_job_state",
            "worker_leases",
            "quarantine",
            "acquisition_manifests",
        )
        counts: dict[str, int] = {}
        with self.engine.connect() as conn:
            for t in tables:
                counts[f"live.{t}"] = int(
                    conn.scalar(text(f"SELECT count(*) FROM live.{t}")) or 0
                )
        return counts


def ensure_live_ingestor_login_role(
    conn: Connection, *, login_role: str = "afet360_live_worker", password: str = "afet360_live_local"
) -> None:
    """Create a local isolated login role inheriting `afet360_live_ingestor` (isolated test DBs only)."""
    db_name = str(conn.scalar(text("SELECT current_database()")) or "")
    if not db_name.startswith("afet360_test_"):
        raise RuntimeError(f"Refusing to create local live worker role on non-isolated DB {db_name!r}")
    exists = conn.scalar(text("SELECT 1 FROM pg_roles WHERE rolname = :r"), {"r": login_role})
    if not exists:
        safe_pw = password.replace("'", "")
        conn.execute(
            text(
                f"CREATE ROLE {login_role} LOGIN PASSWORD '{safe_pw}' "
                "NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION IN ROLE afet360_live_ingestor"
            )
        )
