from sqlalchemy import (
    Boolean, CheckConstraint, Column, DateTime, Double, ForeignKey, ForeignKeyConstraint, Index, Integer, LargeBinary,
    MetaData, String, Table, UniqueConstraint, Uuid, text,
)
from geoalchemy2 import Geometry
from afet360_api.science.models import ForecastRunRow, ObservationRow, ProvenanceRow, RevisionRow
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
    CheckConstraint(
        "kind IN ('SYNTHETIC_PROBE','OPEN_METEO_FORECAST','NASA_FIRMS_INGESTION','EARTHQUAKE_PILOT','HISTORICAL_PILOT') AND payload_version = 1",
        name="ck_job_type",
    ),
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
        "AND kind IN ('SYNTHETIC_PROBE','OPEN_METEO_FORECAST','NASA_FIRMS_INGESTION') "
        "AND jsonb_typeof(payload)='object' AND octet_length(payload::text)<=4096",
        name="ck_schedule_configuration",
    ),
    CheckConstraint(
        "kind <> 'OPEN_METEO_FORECAST' OR (interval_seconds >= 21600 AND "
        "payload @> '{\"retain_raw\": false}'::jsonb)",
        name="ck_weather_schedule_budget",
    ),
    CheckConstraint(
        "kind <> 'NASA_FIRMS_INGESTION' OR (interval_seconds >= 3600 AND "
        "payload @> '{\"retain_raw\": false}'::jsonb)",
        name="ck_firms_schedule_budget",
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

weather_ingestions = Table(
    "weather_ingestions", metadata,
    Column("job_id", Uuid, ForeignKey(jobs.c.id), primary_key=True),
    Column("forecast_run_id", Uuid, nullable=False),
    Column("source_revision_id", Uuid, nullable=False),
    Column("provenance_id", Uuid, nullable=False),
    Column("location_id", String(32), nullable=False),
    Column("requested_location", Geometry("POINT", srid=4326, spatial_index=False), nullable=False),
    Column("returned_location", Geometry("POINT", srid=4326, spatial_index=False), nullable=False),
    Column("retrieved_at", utc_timestamp, nullable=False),
    Column("first_valid_at", utc_timestamp, nullable=False),
    Column("last_valid_at", utc_timestamp, nullable=False),
    Column("request_url", String(1024), nullable=False),
    Column("request_signature", String(64), nullable=False),
    Column("http_status", Integer, nullable=False),
    Column("response_format", String(24), nullable=False),
    Column("http_attempts", Integer, nullable=False),
    Column("response_bytes", Integer, nullable=False),
    Column("response_sha256", String(64), nullable=False),
    Column("parser_version", String(64), nullable=False),
    Column("documentation_url", String(256), nullable=False),
    Column("documentation_reviewed", String(10), nullable=False),
    Column("record_count", Integer, nullable=False),
    Column("missing_value_count", Integer, nullable=False),
    Column("raw_body", LargeBinary),
    ForeignKeyConstraint(
        ["forecast_run_id", "source_revision_id"], [ForecastRunRow.id, ForecastRunRow.source_revision_id],
        name="fk_weather_ingestion_run",
    ),
    ForeignKeyConstraint(
        ["provenance_id", "source_revision_id"], [ProvenanceRow.id, ProvenanceRow.source_revision_id],
        name="fk_weather_ingestion_provenance",
    ),
    CheckConstraint(
        "location_id IN ('mugla-central','mugla-coast','mugla-inland') "
        "AND first_valid_at <= last_valid_at AND last_valid_at > retrieved_at "
        "AND last_valid_at - first_valid_at <= interval '72 hours' "
        "AND request_signature ~ '^[0-9a-f]{64}$' AND response_sha256 ~ '^[0-9a-f]{64}$' "
        "AND http_status = 200 AND response_format = 'application/json' "
        "AND http_attempts BETWEEN 1 AND 3 AND response_bytes BETWEEN 1 AND 16384 "
        "AND record_count > 0 AND missing_value_count >= 0 "
        "AND record_count + missing_value_count = "
        "6 * (1 + extract(epoch FROM last_valid_at - first_valid_at) / 3600) "
        "AND (raw_body IS NULL OR octet_length(raw_body) = response_bytes)",
        name="ck_weather_receipt",
    ),
    CheckConstraint(
        "NOT ST_IsEmpty(requested_location) AND NOT ST_IsEmpty(returned_location) "
        "AND ST_X(requested_location) BETWEEN -180 AND 180 AND ST_Y(requested_location) BETWEEN -90 AND 90 "
        "AND ST_X(returned_location) BETWEEN -180 AND 180 AND ST_Y(returned_location) BETWEEN -90 AND 90",
        name="ck_weather_receipt_geometry",
    ),
)
Index("ix_weather_receipt_location", weather_ingestions.c.location_id,
      weather_ingestions.c.retrieved_at.desc(), weather_ingestions.c.job_id.desc())
Index("ix_weather_receipt_run", weather_ingestions.c.forecast_run_id, weather_ingestions.c.retrieved_at.desc())

firms_ingestions = Table(
    "firms_ingestions", metadata,
    Column("job_id", Uuid, ForeignKey(jobs.c.id), primary_key=True),
    Column("source_revision_id", Uuid, nullable=False),
    Column("provenance_id", Uuid, nullable=False),
    Column("source_id", String(32), nullable=False),
    Column("product_family", String(16), nullable=False),
    Column("satellite", String(32), nullable=False),
    Column("instrument", String(16), nullable=False),
    Column("bbox_id", String(32), nullable=False),
    Column("bbox_geometry", Geometry("POLYGON", srid=4326, spatial_index=False), nullable=False),
    Column("day_range", Integer, nullable=False),
    Column("requested_date", String(10)),
    Column("retrieved_at", utc_timestamp, nullable=False),
    Column("request_url_redacted", String(512), nullable=False),
    Column("request_signature", String(64), nullable=False),
    Column("http_status", Integer, nullable=False),
    Column("response_format", String(24), nullable=False),
    Column("http_attempts", Integer, nullable=False),
    Column("response_bytes", Integer, nullable=False),
    Column("response_sha256", String(64), nullable=False),
    Column("canonical_sha256", String(64), nullable=False),
    Column("parser_version", String(64), nullable=False),
    Column("documentation_url", String(256), nullable=False),
    Column("documentation_reviewed", String(10), nullable=False),
    Column("accepted_row_count", Integer, nullable=False),
    Column("rejected_row_count", Integer, nullable=False),
    Column("duplicate_row_count", Integer, nullable=False),
    Column("coverage_status", String(24), nullable=False),
    Column("raw_body", LargeBinary),
    ForeignKeyConstraint(
        ["provenance_id", "source_revision_id"], [ProvenanceRow.id, ProvenanceRow.source_revision_id],
        name="fk_firms_ingestion_provenance",
    ),
    CheckConstraint(
        "source_id IN ('VIIRS_SNPP_NRT','VIIRS_SNPP_SP','VIIRS_NOAA20_NRT',"
        "'VIIRS_NOAA20_SP','VIIRS_NOAA21_NRT','VIIRS_NOAA21_SP') "
        "AND product_family IN ('NRT','STANDARD') AND instrument = 'VIIRS' "
        "AND bbox_id = 'mugla-pilot-bbox' AND day_range BETWEEN 1 AND 5 "
        "AND (requested_date IS NULL OR requested_date ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$') "
        "AND request_url_redacted LIKE '%/[REDACTED]/%' "
        "AND request_signature ~ '^[0-9a-f]{64}$' "
        "AND response_sha256 ~ '^[0-9a-f]{64}$' AND canonical_sha256 ~ '^[0-9a-f]{64}$' "
        "AND http_status = 200 AND response_format IN ('text/csv','text/plain') "
        "AND http_attempts BETWEEN 1 AND 3 AND response_bytes BETWEEN 1 AND 2097152 "
        "AND accepted_row_count >= 0 AND rejected_row_count >= 0 AND duplicate_row_count >= 0 "
        "AND coverage_status = 'UNKNOWN' "
        "AND (raw_body IS NULL OR octet_length(raw_body) = response_bytes)",
        name="ck_firms_receipt",
    ),
    CheckConstraint(
        "NOT ST_IsEmpty(bbox_geometry) AND ST_IsValid(bbox_geometry)",
        name="ck_firms_receipt_geometry",
    ),
)
Index("ix_firms_receipt_source", firms_ingestions.c.source_id,
      firms_ingestions.c.retrieved_at.desc(), firms_ingestions.c.job_id.desc())
Index("ix_firms_receipt_revision", firms_ingestions.c.source_revision_id,
      firms_ingestions.c.retrieved_at.desc())

firms_observation_attributes = Table(
    "firms_observation_attributes", metadata,
    Column("observation_id", Uuid, ForeignKey(ObservationRow.id), primary_key=True),
    Column("source_revision_id", Uuid, nullable=False),
    Column("ingestion_job_id", Uuid, ForeignKey(jobs.c.id), nullable=False),
    Column("source_id", String(32), nullable=False),
    Column("product_family", String(16), nullable=False),
    Column("satellite", String(32), nullable=False),
    Column("instrument", String(16), nullable=False),
    Column("product_version", String(32), nullable=False),
    Column("bright_ti4_k", Double, nullable=False),
    Column("bright_ti5_k", Double, nullable=False),
    Column("scan_km", Double, nullable=False),
    Column("track_km", Double, nullable=False),
    Column("raw_confidence", String(16), nullable=False),
    Column("confidence_class", String(16), nullable=False),
    Column("frp_mw", Double, nullable=False),
    Column("daynight", String(1), nullable=False),
    Column("anomaly_type", Integer),
    CheckConstraint(
        "source_id IN ('VIIRS_SNPP_NRT','VIIRS_SNPP_SP','VIIRS_NOAA20_NRT',"
        "'VIIRS_NOAA20_SP','VIIRS_NOAA21_NRT','VIIRS_NOAA21_SP') "
        "AND product_family IN ('NRT','STANDARD') AND instrument = 'VIIRS' "
        "AND confidence_class IN ('LOW','NOMINAL','HIGH') AND daynight IN ('D','N') "
        "AND bright_ti4_k > 0 AND bright_ti5_k > 0 AND scan_km > 0 AND track_km > 0 AND frp_mw >= 0 "
        "AND (anomaly_type IS NULL OR anomaly_type BETWEEN 0 AND 3)",
        name="ck_firms_obs_attributes",
    ),
)
Index("ix_firms_obs_source_conf", firms_observation_attributes.c.source_id,
      firms_observation_attributes.c.confidence_class)


earthquake_revisions = Table(
    "earthquake_revisions", metadata,
    Column("revision_id", Uuid, ForeignKey(RevisionRow.id), primary_key=True),
    Column("observation_id", Uuid, ForeignKey(ObservationRow.id), nullable=False, unique=True),
    Column("event_id", Uuid, nullable=False),
    Column("provider", String(8), nullable=False),
    Column("updated_at", utc_timestamp),
    Column("magnitude", Double, nullable=False),
    Column("magnitude_type", String(32)),
    Column("event_status", String(32)),
    Column("attributes", JSONB, nullable=False),
    CheckConstraint("provider = 'usgs' AND jsonb_typeof(attributes) = 'object'", name="ck_earthquake_rights"),
)
Index("ix_earthquake_event_revision", earthquake_revisions.c.event_id, earthquake_revisions.c.updated_at.desc())

earthquake_ingestions = Table(
    "earthquake_ingestions", metadata,
    Column("job_id", Uuid, ForeignKey(jobs.c.id), primary_key=True),
    Column("retrieved_at", utc_timestamp, nullable=False),
    Column("raw_sha256", String(64), nullable=False),
    Column("request_sha256", String(64), nullable=False),
    Column("revision_ids", JSONB, nullable=False),
    Column("record_count", Integer, nullable=False),
    Column("response_bytes", Integer, nullable=False),
    CheckConstraint(
        "record_count BETWEEN 0 AND 4 AND response_bytes BETWEEN 1 AND 65536 "
        "AND raw_sha256 ~ '^[0-9a-f]{64}$' AND request_sha256 ~ '^[0-9a-f]{64}$' "
        "AND jsonb_typeof(revision_ids)='array' AND jsonb_array_length(revision_ids)=record_count",
        name="ck_earthquake_receipt",
    ),
)


historical_acquisitions = Table(
    "historical_acquisitions", metadata,
    Column("id", Uuid, primary_key=True),
    Column("job_id", Uuid, ForeignKey(jobs.c.id), nullable=False, unique=True),
    Column("plan_id", String(40), nullable=False),
    Column("provider", String(16), nullable=False),
    Column("retrieved_at", utc_timestamp, nullable=False),
    Column("source_revision_id", Uuid),
    Column("provenance_id", Uuid),
    Column("quality_status", String(16), nullable=False),
    Column("manifest", JSONB, nullable=False),
    Column("raw_body", LargeBinary),
    ForeignKeyConstraint(
        ["provenance_id", "source_revision_id"], [ProvenanceRow.id, ProvenanceRow.source_revision_id],
        name="fk_historical_provenance",
    ),
    CheckConstraint(
        "((quality_status = 'QUARANTINED' AND source_revision_id IS NULL AND provenance_id IS NULL) OR "
        "(quality_status IN ('ACCEPTED','PARTIAL','EMPTY_VALID') AND source_revision_id IS NOT NULL "
        "AND provenance_id IS NOT NULL)) AND jsonb_typeof(manifest)='object' "
        "AND provider IN ('nasa_firms','open_meteo') AND "
        "(raw_body IS NULL OR (provider='open_meteo' AND quality_status IN ('ACCEPTED','PARTIAL') "
        "AND octet_length(raw_body) BETWEEN 1 AND 16384))",
        name="ck_historical_acquisition",
    ),
)
Index("ix_historical_plan", historical_acquisitions.c.plan_id, historical_acquisitions.c.retrieved_at.desc())
