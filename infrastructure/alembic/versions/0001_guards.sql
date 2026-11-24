CREATE FUNCTION science.reject_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, public AS $guard$
BEGIN
    RAISE EXCEPTION 'Scientific history is append-only' USING ERRCODE = '55000';
END
$guard$;

CREATE FUNCTION science.revision_eligible(input science.source_revisions, cutoff timestamptz)
RETURNS boolean LANGUAGE sql STABLE SET search_path = pg_catalog, public AS $guard$
    SELECT COALESCE(
        input.origin IN ('OBSERVED','FORECAST')
        AND input.availability = 'AVAILABLE'
        AND input.evidence IN ('VERIFIED_SOURCE_METADATA','VERIFIED_ARCHIVE_METADATA')
        AND input.evidence_ref IS NOT NULL
        AND input.available_at <= cutoff
        AND (input.published_at IS NULL OR input.published_at <= cutoff),
        false
    );
$guard$;

CREATE FUNCTION science.check_provenance() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, public AS $guard$
DECLARE synthetic boolean;
BEGIN
    SELECT origin = 'SYNTHETIC' INTO synthetic
        FROM science.source_revisions WHERE id = NEW.source_revision_id;
    IF NOT FOUND OR EXISTS (
        SELECT 1 FROM unnest(NEW.parent_ids) AS p(id)
        LEFT JOIN science.provenance_records AS v ON v.id = p.id AND v.id <> NEW.id
        LEFT JOIN science.source_revisions AS r ON r.id = v.source_revision_id
        WHERE v.id IS NULL OR (r.origin = 'SYNTHETIC') <> synthetic
    ) OR cardinality(NEW.parent_ids) <> (SELECT count(DISTINCT p) FROM unnest(NEW.parent_ids) AS p) THEN
        RAISE EXCEPTION 'Invalid provenance parent manifest' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END
$guard$;
CREATE TRIGGER verify_provenance BEFORE INSERT ON science.provenance_records
    FOR EACH ROW EXECUTE FUNCTION science.check_provenance();

CREATE FUNCTION science.check_forecast_time() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, public AS $guard$
BEGIN
    IF NEW.origin = 'FORECAST' AND EXISTS (
        SELECT 1 FROM science.source_revisions AS r WHERE r.id = NEW.source_revision_id AND (
            r.available_at < GREATEST(NEW.forecast_initialized_at, NEW.forecast_issued_at)
            OR r.published_at < GREATEST(NEW.forecast_initialized_at, NEW.forecast_issued_at)
        )
    ) THEN
        RAISE EXCEPTION 'Forecast metadata conflicts with source publication or availability'
            USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END
$guard$;
CREATE TRIGGER verify_forecast_time BEFORE INSERT ON science.forecast_runs
    FOR EACH ROW EXECUTE FUNCTION science.check_forecast_time();

CREATE FUNCTION science.check_weather_window() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, public AS $guard$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM science.forecast_runs AS r
        WHERE r.id = NEW.forecast_run_id AND NEW.valid_from >= r.valid_from AND NEW.valid_to <= r.valid_to) THEN
        RAISE EXCEPTION 'Weather value lies outside its forecast run' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END
$guard$;
CREATE TRIGGER verify_weather_window BEFORE INSERT ON science.weather_forecasts
    FOR EACH ROW EXECUTE FUNCTION science.check_weather_window();

CREATE FUNCTION science.check_hazard_event() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, public AS $guard$
DECLARE synthetic boolean;
BEGIN
    SELECT origin = 'SYNTHETIC' INTO synthetic FROM science.source_revisions WHERE id = NEW.source_revision_id;
    IF (synthetic AND NEW.verification = 'VERIFIED') OR (
        NEW.observation_id IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM science.observations AS o WHERE o.id = NEW.observation_id
            AND (o.origin = 'SYNTHETIC') = synthetic
        )
    ) THEN
        RAISE EXCEPTION 'Hazard event has incompatible observation evidence' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END
$guard$;
CREATE TRIGGER verify_hazard_event BEFORE INSERT ON science.hazard_events
    FOR EACH ROW EXECUTE FUNCTION science.check_hazard_event();

CREATE FUNCTION science.check_dataset_lineage() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, public AS $guard$
DECLARE seen bigint; synthetic bigint;
BEGIN
    SELECT count(*), count(*) FILTER (WHERE origin = 'SYNTHETIC') INTO seen, synthetic
      FROM science.source_revisions WHERE id = ANY(NEW.source_revision_ids);
    IF seen <> cardinality(NEW.source_revision_ids) OR synthetic NOT IN (0,seen) THEN
        RAISE EXCEPTION 'Dataset lineage must be unique, complete and origin-consistent' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END
$guard$;
CREATE TRIGGER verify_dataset_lineage BEFORE INSERT ON science.dataset_versions
    FOR EACH ROW EXECUTE FUNCTION science.check_dataset_lineage();

CREATE FUNCTION science.check_model_target() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, public AS $guard$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM science.dataset_versions AS d
       WHERE d.id = NEW.dataset_version_id AND d.target = NEW.target
       AND d.feature_registry_version = NEW.feature_schema_version) THEN
        RAISE EXCEPTION 'Model target or feature registry does not match its dataset' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END
$guard$;
CREATE TRIGGER verify_model_target BEFORE INSERT ON science.model_versions
    FOR EACH ROW EXECUTE FUNCTION science.check_model_target();

CREATE FUNCTION science.check_prediction() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, public AS $guard$
DECLARE chosen_mode text; allowed_grid uuid; model_target text; trained timestamptz;
        trained_until timestamptz; artifact_hash text; model_calibration text;
        dataset_inputs uuid[]; issue timestamptz;
BEGIN
    SELECT r.mode, d.grid_id, m.target, m.trained_at, d.valid_to, m.artifact_hash,
           m.calibration_status, d.source_revision_ids, r.prediction_issued_at
      INTO chosen_mode, allowed_grid, model_target, trained, trained_until, artifact_hash,
           model_calibration, dataset_inputs, issue
      FROM science.prediction_runs r
      JOIN science.model_versions m ON m.id=r.model_version_id
      JOIN science.dataset_versions d ON d.id=m.dataset_version_id
      WHERE r.id=NEW.prediction_run_id;
    IF NOT FOUND OR NEW.prediction_issued_at <> issue OR NEW.target <> model_target
       OR NOT EXISTS (SELECT 1 FROM science.spatial_cells c
                      WHERE c.id=NEW.spatial_cell_id AND c.grid_id=allowed_grid) THEN
        RAISE EXCEPTION 'Prediction does not match run, target or grid' USING ERRCODE = '23514';
    END IF;
    IF EXISTS (SELECT 1 FROM science.source_revisions r WHERE r.id=ANY(dataset_inputs)
               AND (r.origin='SYNTHETIC') <> (chosen_mode='SYNTHETIC')) THEN
        RAISE EXCEPTION 'Synthetic and real research datasets must stay separate' USING ERRCODE = '23514';
    END IF;
    IF NEW.status='PRODUCED' AND (
        artifact_hash IS NULL OR (NEW.score_kind='EVENT_PROBABILITY' AND model_calibration<>'CALIBRATED')
        OR (chosen_mode='FORECAST_TIME' AND (trained>issue OR trained_until>issue))
    ) THEN
        RAISE EXCEPTION 'Produced prediction lacks eligible model or training evidence' USING ERRCODE = '23514';
    END IF;
    IF cardinality(NEW.input_revision_ids) <>
       (SELECT count(*) FROM science.source_revisions WHERE id=ANY(NEW.input_revision_ids)) OR EXISTS (
           SELECT 1 FROM science.source_revisions r WHERE r.id=ANY(NEW.input_revision_ids)
           AND ((r.origin='SYNTHETIC') <> (chosen_mode='SYNTHETIC') OR
                (chosen_mode='FORECAST_TIME' AND NOT science.revision_eligible(r,issue)))
       ) THEN
        RAISE EXCEPTION 'Prediction input manifest is invalid or ineligible at issue' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END
$guard$;
CREATE TRIGGER verify_prediction BEFORE INSERT ON science.research_predictions
    FOR EACH ROW EXECUTE FUNCTION science.check_prediction();

CREATE FUNCTION science.check_outcome() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, public AS $guard$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM science.research_predictions AS p
        JOIN science.prediction_runs AS run ON run.id=p.prediction_run_id
        JOIN science.observation_coverage AS c ON c.id=NEW.coverage_id
        JOIN science.source_revisions AS r ON r.id=c.source_revision_id
        JOIN science.spatial_cells AS cell ON cell.id=p.spatial_cell_id
        WHERE p.id=NEW.prediction_id AND c.spatial_cell_id=p.spatial_cell_id
        AND c.valid_from<=p.valid_from AND c.valid_to>=p.valid_to
        AND c.label=NEW.label AND NEW.evaluated_at>=p.valid_to
        AND (r.origin='SYNTHETIC')=(run.mode='SYNTHETIC')
        AND (NEW.observation_id IS NULL OR EXISTS (
            SELECT 1 FROM science.observations AS o WHERE o.id=NEW.observation_id
            AND (o.origin='SYNTHETIC')=(run.mode='SYNTHETIC')
            AND o.observed_at>=p.valid_from AND o.observed_at<p.valid_to
            AND ST_Covers(cell.geometry,o.location)
        ))
    ) THEN
        RAISE EXCEPTION 'Outcome does not match observation state, support or evaluation time'
            USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END
$guard$;
CREATE TRIGGER verify_outcome BEFORE INSERT ON science.prediction_outcomes
    FOR EACH ROW EXECUTE FUNCTION science.check_outcome();

CREATE VIEW science.prediction_input_revisions AS
    SELECT p.id AS prediction_id, r.id AS source_revision_id
    FROM science.research_predictions AS p
    JOIN science.source_revisions AS r ON r.id=ANY(p.input_revision_ids);

-- Deny mutation by the runtime role. Triggers also catch accidental owner DML/TRUNCATE.
DO $acl$
DECLARE table_name text;
BEGIN
    FOR table_name IN SELECT tablename FROM pg_tables WHERE schemaname='science' LOOP
        EXECUTE format(
            'CREATE TRIGGER immutable_rows BEFORE UPDATE OR DELETE ON science.%I '
            'FOR EACH ROW EXECUTE FUNCTION science.reject_mutation()', table_name
        );
        EXECUTE format(
            'CREATE TRIGGER immutable_table BEFORE TRUNCATE ON science.%I '
            'FOR EACH STATEMENT EXECUTE FUNCTION science.reject_mutation()', table_name
        );
    END LOOP;
END
$acl$;
REVOKE ALL ON SCHEMA science FROM PUBLIC;
GRANT USAGE ON SCHEMA science TO afet360_app;
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA science TO afet360_app;
REVOKE INSERT ON science.prediction_input_revisions FROM afet360_app;
