CREATE FUNCTION science.check_coverage_source() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, public AS $guard$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM science.source_revisions
        WHERE id=NEW.source_revision_id AND origin IN ('OBSERVED','DERIVED','SYNTHETIC')) THEN
        RAISE EXCEPTION 'Coverage requires observation, derived observation mask or synthetic evidence'
            USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END
$guard$;
CREATE TRIGGER verify_coverage_source BEFORE INSERT ON science.observation_coverage
    FOR EACH ROW EXECUTE FUNCTION science.check_coverage_source();

CREATE FUNCTION science.check_training_cutoff() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, public AS $guard$
BEGIN
    IF NEW.status='PRODUCED' AND EXISTS (
        SELECT 1 FROM science.prediction_runs run
        JOIN science.model_versions m ON m.id=run.model_version_id
        JOIN science.dataset_versions d ON d.id=m.dataset_version_id
        JOIN science.source_revisions r ON r.id=ANY(d.source_revision_ids)
        WHERE run.id=NEW.prediction_run_id AND run.mode='FORECAST_TIME'
        AND (r.published_at>m.trained_at OR r.available_at>m.trained_at)
    ) THEN
        RAISE EXCEPTION 'Model training manifest contains a revision dated after training'
            USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END
$guard$;
CREATE TRIGGER verify_training_cutoff BEFORE INSERT ON science.research_predictions
    FOR EACH ROW EXECUTE FUNCTION science.check_training_cutoff();

CREATE FUNCTION science.check_outcome_protocol() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, public AS $guard$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM science.research_predictions p
        JOIN science.prediction_runs run ON run.id=p.prediction_run_id
        JOIN science.model_versions m ON m.id=run.model_version_id
        JOIN science.dataset_versions d ON d.id=m.dataset_version_id
        JOIN science.observation_coverage c ON c.id=NEW.coverage_id
        LEFT JOIN science.observations o ON o.id=NEW.observation_id
        WHERE p.id=NEW.prediction_id AND c.labeling_protocol_version=d.labeling_protocol_version
        AND (p.target<>'NEW_OBSERVED_HOTSPOT_CLUSTER' OR NEW.label<>'POSITIVE'
             OR o.kind='ACTIVE_FIRE')
    ) THEN
        RAISE EXCEPTION 'Outcome labeling protocol or observed target does not match the prediction'
            USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END
$guard$;
CREATE TRIGGER verify_outcome_protocol BEFORE INSERT ON science.prediction_outcomes
    FOR EACH ROW EXECUTE FUNCTION science.check_outcome_protocol();

CREATE FUNCTION science.check_correction_domain() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, public AS $guard$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM science.research_predictions p
        JOIN science.prediction_runs r ON r.id=p.prediction_run_id
        LEFT JOIN science.research_predictions q ON q.id=NEW.replacement_id
        LEFT JOIN science.prediction_runs s ON s.id=q.prediction_run_id
        WHERE p.id=NEW.prediction_id AND NEW.created_at>=p.prediction_issued_at
        AND (NEW.replacement_id IS NULL OR (
            q.id<>p.id AND s.mode=r.mode AND q.spatial_cell_id=p.spatial_cell_id
            AND q.target=p.target AND q.horizon=p.horizon
            AND q.prediction_issued_at=p.prediction_issued_at
        ))
    ) THEN
        RAISE EXCEPTION 'Correction does not match the original prediction and evaluation mode'
            USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END
$guard$;
CREATE TRIGGER verify_correction_domain BEFORE INSERT ON science.prediction_corrections
    FOR EACH ROW EXECUTE FUNCTION science.check_correction_domain();
