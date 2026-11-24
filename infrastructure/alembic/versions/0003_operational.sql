CREATE SCHEMA operational;

CREATE TABLE operational.job_schedules (
	id UUID NOT NULL,
	kind VARCHAR(32) NOT NULL,
	payload JSONB NOT NULL,
	interval_seconds INTEGER NOT NULL,
	enabled BOOLEAN DEFAULT true NOT NULL,
	misfire_policy VARCHAR(12) DEFAULT 'COALESCE' NOT NULL,
	last_scheduled_at TIMESTAMP WITH TIME ZONE,
	next_run_at TIMESTAMP WITH TIME ZONE DEFAULT statement_timestamp() NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT statement_timestamp() NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT statement_timestamp() NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT ck_schedule_configuration CHECK (interval_seconds BETWEEN 5 AND 86400 AND misfire_policy = 'COALESCE' AND kind = 'SYNTHETIC_PROBE' AND jsonb_typeof(payload)='object' AND octet_length(payload::text)<=4096)
);
CREATE INDEX ix_schedules_due ON operational.job_schedules (next_run_at, id) WHERE enabled;
CREATE TABLE operational.providers (
	id VARCHAR(32) NOT NULL,
	kind VARCHAR(12) NOT NULL,
	adapter_version VARCHAR(12),
	status VARCHAR(20) NOT NULL,
	health VARCHAR(14) NOT NULL,
	checked_at TIMESTAMP WITH TIME ZONE,
	error_class VARCHAR(20),
	PRIMARY KEY (id),
	CONSTRAINT ck_provider_status CHECK (kind IN ('SYNTHETIC','EXTERNAL') AND status IN ('DISABLED','NOT_IMPLEMENTED','NOT_CONFIGURED','DEVELOPMENT_ONLY') AND health IN ('NOT_CHECKED','AVAILABLE','UNAVAILABLE') AND (kind='SYNTHETIC' OR health <> 'AVAILABLE'))
);
CREATE TABLE operational.workers (
	id UUID NOT NULL,
	kind VARCHAR(12) NOT NULL,
	started_at TIMESTAMP WITH TIME ZONE DEFAULT statement_timestamp() NOT NULL,
	heartbeat_at TIMESTAMP WITH TIME ZONE DEFAULT statement_timestamp() NOT NULL,
	stopped_at TIMESTAMP WITH TIME ZONE,
	PRIMARY KEY (id),
	CONSTRAINT ck_worker_kind CHECK (kind IN ('WORKER', 'SCHEDULER'))
);
CREATE INDEX ix_workers_health ON operational.workers (kind, heartbeat_at DESC);
CREATE TABLE operational.jobs (
	id UUID NOT NULL,
	kind VARCHAR(32) NOT NULL,
	payload JSONB NOT NULL,
	payload_version INTEGER NOT NULL,
	request_digest VARCHAR(64) NOT NULL,
	state VARCHAR(12) NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT statement_timestamp() NOT NULL,
	available_at TIMESTAMP WITH TIME ZONE DEFAULT statement_timestamp() NOT NULL,
	started_at TIMESTAMP WITH TIME ZONE,
	finished_at TIMESTAMP WITH TIME ZONE,
	priority INTEGER NOT NULL,
	attempt_count INTEGER DEFAULT '0' NOT NULL,
	max_attempts INTEGER NOT NULL,
	timeout_seconds INTEGER NOT NULL,
	idempotency_key VARCHAR(96) NOT NULL,
	correlation_id UUID NOT NULL,
	worker_id UUID,
	lease_token UUID,
	lease_expires_at TIMESTAMP WITH TIME ZONE,
	cancel_requested_at TIMESTAMP WITH TIME ZONE,
	error_class VARCHAR(20),
	error_summary VARCHAR(64),
	result JSONB,
	PRIMARY KEY (id),
	CONSTRAINT uq_job_idempotency UNIQUE (idempotency_key),
	CONSTRAINT ck_job_type CHECK (kind = 'SYNTHETIC_PROBE' AND payload_version = 1),
	CONSTRAINT ck_job_payload CHECK (jsonb_typeof(payload) = 'object' AND octet_length(payload::text) <= 4096),
	CONSTRAINT ck_job_budget CHECK (priority BETWEEN -20 AND 20 AND timeout_seconds BETWEEN 1 AND 120 AND max_attempts BETWEEN 1 AND 8 AND attempt_count BETWEEN 0 AND max_attempts),
	CONSTRAINT ck_job_state CHECK (state IN ('PENDING','RUNNING','RETRY_WAIT','SUCCEEDED','FAILED','CANCELLED')),
	CONSTRAINT ck_job_lease CHECK ((state = 'RUNNING' AND worker_id IS NOT NULL AND lease_token IS NOT NULL AND lease_expires_at IS NOT NULL AND started_at IS NOT NULL) OR (state <> 'RUNNING' AND worker_id IS NULL AND lease_token IS NULL AND lease_expires_at IS NULL)),
	CONSTRAINT ck_job_terminal CHECK ((state IN ('SUCCEEDED','FAILED','CANCELLED')) = (finished_at IS NOT NULL)),
	CONSTRAINT ck_job_result CHECK ((state = 'SUCCEEDED') = (result IS NOT NULL)),
	FOREIGN KEY(worker_id) REFERENCES operational.workers (id)
);
CREATE INDEX ix_jobs_claim ON operational.jobs (priority DESC, available_at, id) WHERE state IN ('PENDING','RETRY_WAIT');
CREATE INDEX ix_jobs_history ON operational.jobs (created_at DESC, id DESC);
CREATE INDEX ix_jobs_recovery ON operational.jobs (lease_expires_at, id) WHERE state = 'RUNNING';
CREATE TABLE operational.job_attempts (
	job_id UUID NOT NULL,
	number INTEGER NOT NULL,
	worker_id UUID NOT NULL,
	lease_token UUID NOT NULL,
	started_at TIMESTAMP WITH TIME ZONE NOT NULL,
	finished_at TIMESTAMP WITH TIME ZONE,
	outcome VARCHAR(16) NOT NULL,
	error_class VARCHAR(20),
	PRIMARY KEY (job_id, number),
	CONSTRAINT ck_attempt_outcome CHECK (outcome IN ('RUNNING','SUCCEEDED','RETRY_WAIT','FAILED','CANCELLED','LEASE_EXPIRED','INTERRUPTED') AND (outcome = 'RUNNING') = (finished_at IS NULL)),
	FOREIGN KEY(job_id) REFERENCES operational.jobs (id),
	FOREIGN KEY(worker_id) REFERENCES operational.workers (id)
);


DO $roles$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_ops_worker') THEN
        CREATE ROLE afet360_ops_worker NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
            NOREPLICATION NOBYPASSRLS NOINHERIT;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'afet360_ops_worker'
               AND (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls OR rolinherit)) THEN
        RAISE EXCEPTION 'Operational worker role must be unprivileged';
    END IF;
    EXECUTE format('GRANT CONNECT ON DATABASE %I TO afet360_ops_worker', current_database());
END
$roles$;

CREATE FUNCTION operational.guard_job_transition() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        IF NEW.state = 'PENDING' AND NEW.attempt_count = 0 THEN
            RETURN NEW;
        END IF;
    ELSIF OLD.state IN ('PENDING','RETRY_WAIT') AND NEW.state = 'RUNNING'
        AND NEW.attempt_count = OLD.attempt_count + 1 THEN
        RETURN NEW;
    ELSIF OLD.state = 'RUNNING' AND NEW.state = 'RUNNING'
        AND (NEW.worker_id, NEW.lease_token, NEW.attempt_count) =
            (OLD.worker_id, OLD.lease_token, OLD.attempt_count) THEN
        RETURN NEW;
    ELSIF OLD.state = 'RUNNING' AND NEW.state IN ('SUCCEEDED','RETRY_WAIT','FAILED','CANCELLED')
        AND NEW.attempt_count = OLD.attempt_count THEN
        RETURN NEW;
    ELSIF OLD.state IN ('PENDING','RETRY_WAIT') AND NEW.state = 'CANCELLED'
        AND NEW.attempt_count = OLD.attempt_count THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'Invalid operational job transition' USING ERRCODE = '23514';
END
$$;

CREATE TRIGGER guard_job_transition BEFORE INSERT OR UPDATE ON operational.jobs
FOR EACH ROW EXECUTE FUNCTION operational.guard_job_transition();

CREATE FUNCTION operational.guard_attempt_transition() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        IF NEW.outcome = 'RUNNING' THEN
            RETURN NEW;
        END IF;
    ELSIF OLD.outcome = 'RUNNING' AND NEW.outcome <> 'RUNNING'
        AND (NEW.job_id, NEW.number, NEW.worker_id, NEW.lease_token, NEW.started_at) =
            (OLD.job_id, OLD.number, OLD.worker_id, OLD.lease_token, OLD.started_at) THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'Invalid operational attempt transition' USING ERRCODE = '23514';
END
$$;

CREATE TRIGGER guard_attempt_transition BEFORE INSERT OR UPDATE ON operational.job_attempts
FOR EACH ROW EXECUTE FUNCTION operational.guard_attempt_transition();

CREATE VIEW operational.job_status AS
SELECT id, kind, state, created_at, available_at, started_at, finished_at, priority,
       attempt_count, max_attempts, timeout_seconds, correlation_id,
       cancel_requested_at, error_class
FROM operational.jobs;

CREATE VIEW operational.attempt_status AS
SELECT job_id, number, started_at, finished_at, outcome, error_class
FROM operational.job_attempts;

CREATE VIEW operational.worker_status AS
SELECT id, kind, started_at, heartbeat_at, stopped_at
FROM operational.workers;

CREATE VIEW operational.provider_status AS
SELECT id, kind, adapter_version, status, health, checked_at, error_class
FROM operational.providers;

INSERT INTO operational.providers(id, kind, adapter_version, status, health)
VALUES ('nasa_firms','EXTERNAL',NULL,'NOT_IMPLEMENTED','NOT_CHECKED'),
       ('open_meteo','EXTERNAL',NULL,'NOT_IMPLEMENTED','NOT_CHECKED'),
       ('afad','EXTERNAL',NULL,'NOT_IMPLEMENTED','NOT_CHECKED'),
       ('usgs','EXTERNAL',NULL,'NOT_IMPLEMENTED','NOT_CHECKED'),
       ('copernicus_effis','EXTERNAL',NULL,'NOT_IMPLEMENTED','NOT_CHECKED'),
       ('copernicus_glofas','EXTERNAL',NULL,'NOT_IMPLEMENTED','NOT_CHECKED'),
       ('synthetic_probe','SYNTHETIC','1','DISABLED','NOT_CHECKED');

REVOKE ALL ON SCHEMA operational FROM PUBLIC;
GRANT USAGE ON SCHEMA operational TO afet360_app, afet360_ops_worker;
GRANT SELECT ON operational.job_status, operational.attempt_status, operational.worker_status,
    operational.provider_status TO afet360_app;
GRANT SELECT, INSERT ON operational.jobs, operational.job_attempts,
    operational.workers, operational.job_schedules TO afet360_ops_worker;
GRANT UPDATE (state, available_at, started_at, finished_at, attempt_count, worker_id, lease_token,
    lease_expires_at, cancel_requested_at, error_class, error_summary, result)
    ON operational.jobs TO afet360_ops_worker;
GRANT UPDATE (finished_at, outcome, error_class) ON operational.job_attempts TO afet360_ops_worker;
GRANT UPDATE (heartbeat_at, stopped_at) ON operational.workers TO afet360_ops_worker;
GRANT UPDATE (last_scheduled_at, next_run_at, updated_at, enabled)
    ON operational.job_schedules TO afet360_ops_worker;
GRANT SELECT ON operational.providers TO afet360_ops_worker;
GRANT UPDATE (status, health, checked_at, error_class)
    ON operational.providers TO afet360_ops_worker;
