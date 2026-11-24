from sqlalchemy import (
    Boolean, CheckConstraint, Column, DateTime, ForeignKey, Index, Integer, MetaData,
    String, Table, UniqueConstraint, Uuid, text,
)
from sqlalchemy.dialects.postgresql import JSONB


SCHEMA = "operational"
metadata = MetaData(schema=SCHEMA)
utc_timestamp = DateTime(timezone=True)
clock = text("statement_timestamp()")

workers = Table(
    "workers", metadata,
    Column("id", Uuid, primary_key=True),
    Column("kind", String(12), nullable=False),
    Column("started_at", utc_timestamp, nullable=False, server_default=clock),
    Column("heartbeat_at", utc_timestamp, nullable=False, server_default=clock),
    Column("stopped_at", utc_timestamp),
    CheckConstraint("kind IN ('WORKER', 'SCHEDULER')", name="ck_worker_kind"),
)
Index("ix_workers_health", workers.c.kind, workers.c.heartbeat_at.desc())

jobs = Table(
    "jobs", metadata,
    Column("id", Uuid, primary_key=True),
    Column("kind", String(32), nullable=False),
    Column("payload", JSONB, nullable=False),
    Column("payload_version", Integer, nullable=False),
    Column("request_digest", String(64), nullable=False),
    Column("state", String(12), nullable=False),
    Column("created_at", utc_timestamp, nullable=False, server_default=clock),
    Column("available_at", utc_timestamp, nullable=False, server_default=clock),
    Column("started_at", utc_timestamp),
    Column("finished_at", utc_timestamp),
    Column("priority", Integer, nullable=False),
    Column("attempt_count", Integer, nullable=False, server_default="0"),
    Column("max_attempts", Integer, nullable=False),
    Column("timeout_seconds", Integer, nullable=False),
    Column("idempotency_key", String(96), nullable=False),
    Column("correlation_id", Uuid, nullable=False),
    Column("worker_id", Uuid, ForeignKey(workers.c.id)),
    Column("lease_token", Uuid),
    Column("lease_expires_at", utc_timestamp),
    Column("cancel_requested_at", utc_timestamp),
    Column("error_class", String(20)),
    Column("error_summary", String(64)),
    Column("result", JSONB(none_as_null=True)),
    UniqueConstraint("idempotency_key", name="uq_job_idempotency"),
    CheckConstraint("kind = 'SYNTHETIC_PROBE' AND payload_version = 1", name="ck_job_type"),
    CheckConstraint("jsonb_typeof(payload) = 'object' AND octet_length(payload::text) <= 4096",
                    name="ck_job_payload"),
    CheckConstraint(
        "priority BETWEEN -20 AND 20 AND timeout_seconds BETWEEN 1 AND 120 "
        "AND max_attempts BETWEEN 1 AND 8 AND attempt_count BETWEEN 0 AND max_attempts",
        name="ck_job_budget",
    ),
    CheckConstraint("state IN ('PENDING','RUNNING','RETRY_WAIT','SUCCEEDED','FAILED','CANCELLED')",
                    name="ck_job_state"),
    CheckConstraint(
        "(state = 'RUNNING' AND worker_id IS NOT NULL AND lease_token IS NOT NULL "
        "AND lease_expires_at IS NOT NULL AND started_at IS NOT NULL) OR "
        "(state <> 'RUNNING' AND worker_id IS NULL AND lease_token IS NULL AND lease_expires_at IS NULL)",
        name="ck_job_lease",
    ),
    CheckConstraint("(state IN ('SUCCEEDED','FAILED','CANCELLED')) = (finished_at IS NOT NULL)",
                    name="ck_job_terminal"),
    CheckConstraint("(state = 'SUCCEEDED') = (result IS NOT NULL)", name="ck_job_result"),
)
Index("ix_jobs_claim", jobs.c.priority.desc(), jobs.c.available_at, jobs.c.id,
      postgresql_where=text("state IN ('PENDING','RETRY_WAIT')"))
Index("ix_jobs_recovery", jobs.c.lease_expires_at, jobs.c.id,
      postgresql_where=text("state = 'RUNNING'"))
Index("ix_jobs_history", jobs.c.created_at.desc(), jobs.c.id.desc())

attempts = Table(
    "job_attempts", metadata,
    Column("job_id", Uuid, ForeignKey(jobs.c.id), primary_key=True),
    Column("number", Integer, primary_key=True),
    Column("worker_id", Uuid, ForeignKey(workers.c.id), nullable=False),
    Column("lease_token", Uuid, nullable=False),
    Column("started_at", utc_timestamp, nullable=False),
    Column("finished_at", utc_timestamp),
    Column("outcome", String(16), nullable=False),
    Column("error_class", String(20)),
    CheckConstraint(
        "outcome IN ('RUNNING','SUCCEEDED','RETRY_WAIT','FAILED','CANCELLED','LEASE_EXPIRED','INTERRUPTED') "
        "AND (outcome = 'RUNNING') = (finished_at IS NULL)",
        name="ck_attempt_outcome",
    ),
)

schedules = Table(
    "job_schedules", metadata,
    Column("id", Uuid, primary_key=True),
    Column("kind", String(32), nullable=False),
    Column("payload", JSONB, nullable=False),
    Column("interval_seconds", Integer, nullable=False),
    Column("enabled", Boolean, nullable=False, server_default=text("true")),
    Column("misfire_policy", String(12), nullable=False, server_default="COALESCE"),
    Column("last_scheduled_at", utc_timestamp),
    Column("next_run_at", utc_timestamp, nullable=False, server_default=clock),
    Column("created_at", utc_timestamp, nullable=False, server_default=clock),
    Column("updated_at", utc_timestamp, nullable=False, server_default=clock),
    CheckConstraint(
        "interval_seconds BETWEEN 5 AND 86400 AND misfire_policy = 'COALESCE' "
        "AND kind = 'SYNTHETIC_PROBE' AND jsonb_typeof(payload)='object' "
        "AND octet_length(payload::text)<=4096",
        name="ck_schedule_configuration",
    ),
)
Index("ix_schedules_due", schedules.c.next_run_at, schedules.c.id, postgresql_where=text("enabled"))

providers = Table(
    "providers", metadata,
    Column("id", String(32), primary_key=True),
    Column("kind", String(12), nullable=False),
    Column("adapter_version", String(12)),
    Column("status", String(20), nullable=False),
    Column("health", String(14), nullable=False),
    Column("checked_at", utc_timestamp),
    Column("error_class", String(20)),
    Column("readiness_probe", JSONB(none_as_null=True)),
    Column("last_access_success_at", utc_timestamp),
    CheckConstraint(
        "readiness_probe IS NULL OR (jsonb_typeof(readiness_probe)='object' "
        "AND readiness_probe->>'source_id'=id AND readiness_probe->>'schema_version'='1' "
        "AND kind='EXTERNAL' AND octet_length(readiness_probe::text)<=2048) IS TRUE",
        name="ck_provider_probe_evidence",
    ),
    CheckConstraint(
        "kind IN ('SYNTHETIC','EXTERNAL') "
        "AND status IN ('DISABLED','NOT_IMPLEMENTED','NOT_CONFIGURED','DEVELOPMENT_ONLY') "
        "AND health IN ('NOT_CHECKED','AVAILABLE','UNAVAILABLE') "
        "AND (kind='SYNTHETIC' OR health <> 'AVAILABLE')",
        name="ck_provider_status",
    ),
)
