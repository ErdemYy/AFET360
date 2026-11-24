-- Frozen Phase 1B DDL.

CREATE SCHEMA science;

CREATE TABLE science.data_sources (
	key VARCHAR NOT NULL,
	name VARCHAR NOT NULL,
	provider VARCHAR NOT NULL,
	documentation_url VARCHAR NOT NULL,
	retrieval_method VARCHAR NOT NULL,
	status VARCHAR(11) NOT NULL,
	verification VARCHAR(10) NOT NULL,
	last_verified_at TIMESTAMP WITH TIME ZONE,
	id UUID NOT NULL,
	CONSTRAINT pk_data_sources PRIMARY KEY (id),
	UNIQUE (key),
	CONSTRAINT ck_data_sources_dataavailability CHECK (status IN ('AVAILABLE', 'UNAVAILABLE', 'UNKNOWN', 'STALE', 'PARTIAL')),
	CONSTRAINT ck_data_sources_verificationstatus CHECK (verification IN ('VERIFIED', 'UNVERIFIED', 'REJECTED'))
);

CREATE TABLE science.source_datasets (
	source_id UUID NOT NULL,
	identifier VARCHAR NOT NULL,
	version VARCHAR NOT NULL,
	product_type VARCHAR NOT NULL,
	license_ref VARCHAR,
	attribution VARCHAR,
	native_spatial_resolution DOUBLE PRECISION,
	spatial_unit VARCHAR,
	native_temporal_seconds INTEGER,
	id UUID NOT NULL,
	CONSTRAINT pk_source_datasets PRIMARY KEY (id),
	CONSTRAINT uq_dataset_source_version UNIQUE (source_id, identifier, version),
	CONSTRAINT ck_source_datasets_resolution CHECK (((native_spatial_resolution IS NULL AND spatial_unit IS NULL) OR (native_spatial_resolution > 0 AND native_spatial_resolution < 'Infinity'::float8 AND spatial_unit IS NOT NULL AND native_spatial_resolution IS NOT NULL)) AND (native_temporal_seconds IS NULL OR native_temporal_seconds > 0)),
	CONSTRAINT fk_source_datasets_source_id FOREIGN KEY(source_id) REFERENCES science.data_sources (id)
);

CREATE TABLE science.source_revisions (
	dataset_id UUID NOT NULL,
	external_id VARCHAR NOT NULL,
	revision INTEGER NOT NULL,
	origin VARCHAR(10) NOT NULL,
	checksum VARCHAR NOT NULL,
	artifact_ref VARCHAR,
	published_at TIMESTAMP WITH TIME ZONE,
	available_at TIMESTAMP WITH TIME ZONE,
	ingested_at TIMESTAMP WITH TIME ZONE,
	availability VARCHAR(11) NOT NULL,
	evidence VARCHAR(26) NOT NULL,
	evidence_ref VARCHAR,
	id UUID NOT NULL,
	CONSTRAINT pk_source_revisions PRIMARY KEY (id),
	CONSTRAINT uq_source_natural_revision UNIQUE (dataset_id, external_id, revision),
	CONSTRAINT uq_revision_origin UNIQUE (id, origin),
	CONSTRAINT ck_source_revisions_revision_digest CHECK (revision >= 1 AND checksum ~ '^[0-9a-f]{64}$'),
	CONSTRAINT ck_source_revisions_verified_availability_proof CHECK (evidence NOT IN ('VERIFIED_SOURCE_METADATA','VERIFIED_ARCHIVE_METADATA') OR (available_at IS NOT NULL AND evidence_ref IS NOT NULL AND length(trim(evidence_ref)) > 0)),
	CONSTRAINT fk_source_revisions_dataset_id FOREIGN KEY(dataset_id) REFERENCES science.source_datasets (id),
	CONSTRAINT ck_source_revisions_dataorigin CHECK (origin IN ('OBSERVED', 'FORECAST', 'REANALYSIS', 'DERIVED', 'SIMULATED', 'SYNTHETIC')),
	CONSTRAINT ck_source_revisions_dataavailability CHECK (availability IN ('AVAILABLE', 'UNAVAILABLE', 'UNKNOWN', 'STALE', 'PARTIAL')),
	CONSTRAINT ck_source_revisions_availabilityevidence CHECK (evidence IN ('VERIFIED_SOURCE_METADATA', 'VERIFIED_ARCHIVE_METADATA', 'DOCUMENTED_PROVIDER_POLICY', 'ESTIMATED', 'UNKNOWN'))
);

CREATE INDEX ix_revision_asof ON science.source_revisions (dataset_id, external_id, available_at);

CREATE TABLE science.forecast_runs (
	source_revision_id UUID NOT NULL,
	origin VARCHAR(10) NOT NULL,
	provider VARCHAR NOT NULL,
	model VARCHAR NOT NULL,
	forecast_initialized_at TIMESTAMP WITH TIME ZONE NOT NULL,
	forecast_issued_at TIMESTAMP WITH TIME ZONE,
	spatial_resolution DOUBLE PRECISION NOT NULL,
	spatial_unit VARCHAR NOT NULL,
	temporal_resolution_seconds INTEGER NOT NULL,
	id UUID NOT NULL,
	valid_from TIMESTAMP WITH TIME ZONE NOT NULL,
	valid_to TIMESTAMP WITH TIME ZONE NOT NULL,
	CONSTRAINT pk_forecast_runs PRIMARY KEY (id),
	CONSTRAINT fk_forecast_revision_origin FOREIGN KEY(source_revision_id, origin) REFERENCES science.source_revisions (id, origin),
	CONSTRAINT uq_forecast_run UNIQUE (source_revision_id, model, forecast_initialized_at),
	CONSTRAINT ck_forecast_runs_forecast_times_origin CHECK (origin IN ('FORECAST','REANALYSIS','SYNTHETIC') AND valid_from < valid_to AND (forecast_issued_at IS NULL OR forecast_issued_at >= forecast_initialized_at)),
	CONSTRAINT ck_forecast_runs_resolution CHECK (spatial_resolution > 0 AND spatial_resolution < 'Infinity'::float8 AND temporal_resolution_seconds > 0),
	CONSTRAINT ck_forecast_runs_dataorigin CHECK (origin IN ('OBSERVED', 'FORECAST', 'REANALYSIS', 'DERIVED', 'SIMULATED', 'SYNTHETIC'))
);

CREATE INDEX ix_forecast_model_init ON science.forecast_runs (model, forecast_initialized_at);

CREATE TABLE science.provenance_records (
	source_revision_id UUID NOT NULL,
	processing_step VARCHAR NOT NULL,
	software_version VARCHAR NOT NULL,
	config_hash VARCHAR NOT NULL,
	input_checksum VARCHAR NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	parent_ids UUID[] NOT NULL,
	id UUID NOT NULL,
	CONSTRAINT pk_provenance_records PRIMARY KEY (id),
	CONSTRAINT uq_provenance_revision UNIQUE (id, source_revision_id),
	CONSTRAINT ck_provenance_records_provenance_manifest CHECK (config_hash ~ '^[0-9a-f]{64}$' AND input_checksum ~ '^[0-9a-f]{64}$' AND cardinality(parent_ids) <= 32),
	CONSTRAINT fk_provenance_records_source_revision_id FOREIGN KEY(source_revision_id) REFERENCES science.source_revisions (id)
);

CREATE INDEX ix_provenance_source_revision ON science.provenance_records (source_revision_id);

CREATE TABLE science.spatial_regions (
	key VARCHAR NOT NULL,
	version VARCHAR NOT NULL,
	name VARCHAR NOT NULL,
	boundary_revision_id UUID NOT NULL,
	geometry geometry(MULTIPOLYGON,4326) NOT NULL,
	id UUID NOT NULL,
	CONSTRAINT pk_spatial_regions PRIMARY KEY (id),
	CONSTRAINT uq_region_version UNIQUE (key, version),
	CONSTRAINT ck_spatial_regions_geometry CHECK (NOT ST_IsEmpty(geometry) AND ST_IsValid(geometry) AND ST_NPoints(geometry) <= 20000 AND ST_XMin(geometry) >= -180 AND ST_XMax(geometry) <= 180 AND ST_YMin(geometry) >= -90 AND ST_YMax(geometry) <= 90),
	CONSTRAINT fk_spatial_regions_boundary_revision_id FOREIGN KEY(boundary_revision_id) REFERENCES science.source_revisions (id)
);

CREATE INDEX ix_region_geometry ON science.spatial_regions USING gist (geometry);

CREATE TABLE science.grid_definitions (
	region_id UUID NOT NULL,
	version VARCHAR NOT NULL,
	projected_srid INTEGER NOT NULL,
	cell_size_m INTEGER NOT NULL,
	origin_x_m DOUBLE PRECISION NOT NULL,
	origin_y_m DOUBLE PRECISION NOT NULL,
	clipping VARCHAR NOT NULL,
	algorithm VARCHAR NOT NULL,
	id UUID NOT NULL,
	CONSTRAINT pk_grid_definitions PRIMARY KEY (id),
	CONSTRAINT uq_region_grid_version_size UNIQUE (region_id, version, cell_size_m),
	CONSTRAINT ck_grid_definitions_grid_resolution CHECK (projected_srid = 32635 AND cell_size_m IN (5000,10000)),
	CONSTRAINT ck_grid_definitions_grid_finite_origin CHECK (origin_x_m > '-Infinity'::float8 AND origin_x_m < 'Infinity'::float8 AND origin_y_m > '-Infinity'::float8 AND origin_y_m < 'Infinity'::float8),
	CONSTRAINT ck_grid_definitions_grid_policy CHECK (clipping IN ('FULL_CELL','CLIP_TO_REGION') AND algorithm = 'PROJECTED_SQUARE_V1'),
	CONSTRAINT fk_grid_definitions_region_id FOREIGN KEY(region_id) REFERENCES science.spatial_regions (id)
);

CREATE TABLE science.observations (
	source_revision_id UUID NOT NULL,
	origin VARCHAR(10) NOT NULL,
	provenance_id UUID NOT NULL,
	external_id VARCHAR NOT NULL,
	observed_at TIMESTAMP WITH TIME ZONE NOT NULL,
	kind VARCHAR NOT NULL,
	location geometry(POINT,4326) NOT NULL,
	quality JSONB NOT NULL,
	fire JSONB,
	id UUID NOT NULL,
	CONSTRAINT pk_observations PRIMARY KEY (id),
	CONSTRAINT fk_observation_revision_origin FOREIGN KEY(source_revision_id, origin) REFERENCES science.source_revisions (id, origin),
	CONSTRAINT fk_observation_provenance_revision FOREIGN KEY(provenance_id, source_revision_id) REFERENCES science.provenance_records (id, source_revision_id),
	CONSTRAINT uq_observation_external UNIQUE (source_revision_id, external_id),
	CONSTRAINT ck_observations_observation_origin CHECK (origin IN ('OBSERVED','SYNTHETIC')),
	CONSTRAINT ck_observations_fire_metadata CHECK ((kind = 'ACTIVE_FIRE' AND fire IS NOT NULL AND jsonb_typeof(fire) = 'object') OR (kind = 'GENERIC' AND fire IS NULL)),
	CONSTRAINT ck_observations_location CHECK (NOT ST_IsEmpty(location) AND ST_IsValid(location) AND ST_NPoints(location) <= 20000 AND ST_XMin(location) >= -180 AND ST_XMax(location) <= 180 AND ST_YMin(location) >= -90 AND ST_YMax(location) <= 90),
	CONSTRAINT ck_observations_dataorigin CHECK (origin IN ('OBSERVED', 'FORECAST', 'REANALYSIS', 'DERIVED', 'SIMULATED', 'SYNTHETIC'))
);

CREATE INDEX ix_observation_location ON science.observations USING gist (location);

CREATE INDEX ix_observation_time ON science.observations (observed_at);

CREATE TABLE science.dataset_versions (
	dataset_key VARCHAR NOT NULL,
	version VARCHAR NOT NULL,
	target VARCHAR NOT NULL,
	grid_id UUID NOT NULL,
	feature_registry_version VARCHAR NOT NULL,
	labeling_protocol_version VARCHAR NOT NULL,
	split_manifest_ref VARCHAR NOT NULL,
	source_revision_ids UUID[] NOT NULL,
	checksum VARCHAR NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	id UUID NOT NULL,
	valid_from TIMESTAMP WITH TIME ZONE NOT NULL,
	valid_to TIMESTAMP WITH TIME ZONE NOT NULL,
	CONSTRAINT pk_dataset_versions PRIMARY KEY (id),
	CONSTRAINT uq_research_dataset_version UNIQUE (dataset_key, version),
	CONSTRAINT ck_dataset_versions_dataset_manifest CHECK (valid_from < valid_to AND cardinality(source_revision_ids) BETWEEN 1 AND 512 AND checksum ~ '^[0-9a-f]{64}$'),
	CONSTRAINT fk_dataset_versions_grid_id FOREIGN KEY(grid_id) REFERENCES science.grid_definitions (id)
);

CREATE TABLE science.hazard_events (
	hazard_type VARCHAR(12) NOT NULL,
	source_revision_id UUID NOT NULL,
	verification VARCHAR(10) NOT NULL,
	observation_id UUID,
	occurred_at TIMESTAMP WITH TIME ZONE,
	first_observed_at TIMESTAMP WITH TIME ZONE,
	footprint geometry(MULTIPOLYGON,4326) NOT NULL,
	id UUID NOT NULL,
	CONSTRAINT pk_hazard_events PRIMARY KEY (id),
	CONSTRAINT ck_hazard_events_footprint CHECK (footprint IS NULL OR (NOT ST_IsEmpty(footprint) AND ST_IsValid(footprint) AND ST_NPoints(footprint) <= 20000 AND ST_XMin(footprint) >= -180 AND ST_XMax(footprint) <= 180 AND ST_YMin(footprint) >= -90 AND ST_YMax(footprint) <= 90)),
	CONSTRAINT ck_hazard_events_hazardtype CHECK (hazard_type IN ('WILDFIRE', 'EARTHQUAKE', 'FLOOD', 'LANDSLIDE', 'WEATHER', 'DROUGHT', 'STORM', 'EXTREME_HEAT', 'FROST', 'AVALANCHE', 'TSUNAMI')),
	CONSTRAINT fk_hazard_events_source_revision_id FOREIGN KEY(source_revision_id) REFERENCES science.source_revisions (id),
	CONSTRAINT ck_hazard_events_verificationstatus CHECK (verification IN ('VERIFIED', 'UNVERIFIED', 'REJECTED')),
	CONSTRAINT fk_hazard_events_observation_id FOREIGN KEY(observation_id) REFERENCES science.observations (id)
);

CREATE INDEX ix_event_occurrence ON science.hazard_events (hazard_type, occurred_at);

CREATE TABLE science.spatial_cells (
	grid_id UUID NOT NULL,
	row INTEGER NOT NULL,
	"column" INTEGER NOT NULL,
	geometry geometry(MULTIPOLYGON,4326) NOT NULL,
	id UUID NOT NULL,
	CONSTRAINT pk_spatial_cells PRIMARY KEY (id),
	CONSTRAINT uq_cell_coordinates UNIQUE (grid_id, row, "column"),
	CONSTRAINT ck_spatial_cells_geometry CHECK (NOT ST_IsEmpty(geometry) AND ST_IsValid(geometry) AND ST_NPoints(geometry) <= 20000 AND ST_XMin(geometry) >= -180 AND ST_XMax(geometry) <= 180 AND ST_YMin(geometry) >= -90 AND ST_YMax(geometry) <= 90),
	CONSTRAINT fk_spatial_cells_grid_id FOREIGN KEY(grid_id) REFERENCES science.grid_definitions (id)
);

CREATE INDEX ix_cell_geometry ON science.spatial_cells USING gist (geometry);

CREATE TABLE science.model_versions (
	model_key VARCHAR NOT NULL,
	version VARCHAR NOT NULL,
	dataset_version_id UUID NOT NULL,
	algorithm VARCHAR NOT NULL,
	artifact_hash VARCHAR,
	artifact_format VARCHAR,
	artifact_ref VARCHAR,
	training_config_hash VARCHAR NOT NULL,
	feature_schema_version VARCHAR NOT NULL,
	target VARCHAR NOT NULL,
	training_environment VARCHAR,
	trained_at TIMESTAMP WITH TIME ZONE,
	evaluation_status VARCHAR NOT NULL,
	calibration_status VARCHAR(14) NOT NULL,
	compatibility JSONB NOT NULL,
	id UUID NOT NULL,
	CONSTRAINT pk_model_versions PRIMARY KEY (id),
	CONSTRAINT uq_research_model_version UNIQUE (model_key, version),
	CONSTRAINT ck_model_versions_model_artifact_training CHECK ((artifact_hash IS NULL AND artifact_format IS NULL AND artifact_ref IS NULL OR artifact_hash IS NOT NULL AND artifact_hash ~ '^[0-9a-f]{64}$' AND artifact_format IS NOT NULL AND artifact_format IN ('ONNX','XGBOOST_JSON','XGBOOST_UBJ','OTHER') AND artifact_ref IS NOT NULL AND trained_at IS NOT NULL AND training_environment IS NOT NULL) AND training_config_hash ~ '^[0-9a-f]{64}$' AND evaluation_status IN ('NOT_EVALUATED','EVALUATED','REJECTED') AND (evaluation_status <> 'EVALUATED' OR artifact_hash IS NOT NULL)),
	CONSTRAINT fk_model_versions_dataset_version_id FOREIGN KEY(dataset_version_id) REFERENCES science.dataset_versions (id),
	CONSTRAINT ck_model_versions_calibrationstatus CHECK (calibration_status IN ('UNCALIBRATED', 'CALIBRATED', 'NOT_APPLICABLE', 'UNKNOWN'))
);

CREATE TABLE science.observation_coverage (
	source_revision_id UUID NOT NULL,
	provenance_id UUID NOT NULL,
	spatial_cell_id UUID NOT NULL,
	status VARCHAR(14) NOT NULL,
	label VARCHAR(28) NOT NULL,
	labeling_protocol_version VARCHAR NOT NULL,
	evidence_ref VARCHAR,
	valid_fraction DOUBLE PRECISION,
	cloud_fraction DOUBLE PRECISION,
	detection_count INTEGER,
	satellite VARCHAR,
	sensor VARCHAR,
	geometry geometry(MULTIPOLYGON,4326) NOT NULL,
	id UUID NOT NULL,
	valid_from TIMESTAMP WITH TIME ZONE NOT NULL,
	valid_to TIMESTAMP WITH TIME ZONE NOT NULL,
	CONSTRAINT pk_observation_coverage PRIMARY KEY (id),
	CONSTRAINT fk_coverage_provenance_revision FOREIGN KEY(provenance_id, source_revision_id) REFERENCES science.provenance_records (id, source_revision_id),
	CONSTRAINT ck_observation_coverage_ordered_window CHECK (valid_from < valid_to),
	CONSTRAINT ck_observation_coverage_coverage_values CHECK ((valid_fraction IS NULL OR valid_fraction BETWEEN 0 AND 1) AND (cloud_fraction IS NULL OR cloud_fraction BETWEEN 0 AND 1) AND (detection_count IS NULL OR detection_count >= 0)),
	CONSTRAINT ck_observation_coverage_coverage_label CHECK ((status NOT IN ('UNKNOWN','NO_OPPORTUNITY') OR (valid_fraction IS NULL AND detection_count IS NULL)) AND (status <> 'SUFFICIENT' OR (evidence_ref IS NOT NULL AND length(trim(evidence_ref)) > 0)) AND (label <> 'OBSERVED_NEGATIVE' OR (status = 'SUFFICIENT' AND valid_fraction > 0 AND valid_fraction IS NOT NULL AND detection_count = 0 AND detection_count IS NOT NULL)) AND (label <> 'POSITIVE' OR (evidence_ref IS NOT NULL AND length(trim(evidence_ref)) > 0 AND detection_count > 0 AND detection_count IS NOT NULL)) AND (label <> 'EXCLUDED_NON_WILDFIRE_SOURCE' OR (evidence_ref IS NOT NULL AND length(trim(evidence_ref)) > 0))),
	CONSTRAINT ck_observation_coverage_geometry CHECK (geometry IS NULL OR (NOT ST_IsEmpty(geometry) AND ST_IsValid(geometry) AND ST_NPoints(geometry) <= 20000 AND ST_XMin(geometry) >= -180 AND ST_XMax(geometry) <= 180 AND ST_YMin(geometry) >= -90 AND ST_YMax(geometry) <= 90)),
	CONSTRAINT fk_observation_coverage_spatial_cell_id FOREIGN KEY(spatial_cell_id) REFERENCES science.spatial_cells (id),
	CONSTRAINT ck_observation_coverage_coveragestatus CHECK (status IN ('SUFFICIENT', 'UNKNOWN', 'NO_OPPORTUNITY', 'INSUFFICIENT')),
	CONSTRAINT ck_observation_coverage_observationlabel CHECK (label IN ('POSITIVE', 'OBSERVED_NEGATIVE', 'UNKNOWN', 'INSUFFICIENT_OBSERVATION', 'EXCLUDED_NON_WILDFIRE_SOURCE'))
);

CREATE INDEX ix_coverage_cell_time ON science.observation_coverage (spatial_cell_id, valid_from);

CREATE TABLE science.weather_forecasts (
	forecast_run_id UUID NOT NULL,
	variable VARCHAR NOT NULL,
	unit VARCHAR NOT NULL,
	spatial_cell_id UUID,
	location geometry(POINT,4326) NOT NULL,
	value DOUBLE PRECISION NOT NULL,
	id UUID NOT NULL,
	valid_from TIMESTAMP WITH TIME ZONE NOT NULL,
	valid_to TIMESTAMP WITH TIME ZONE NOT NULL,
	CONSTRAINT pk_weather_forecasts PRIMARY KEY (id),
	CONSTRAINT ck_weather_forecasts_ordered_window CHECK (valid_from < valid_to),
	CONSTRAINT ck_weather_forecasts_one_support CHECK ((location IS NULL) <> (spatial_cell_id IS NULL)),
	CONSTRAINT ck_weather_forecasts_location CHECK (location IS NULL OR (NOT ST_IsEmpty(location) AND ST_IsValid(location) AND ST_NPoints(location) <= 20000 AND ST_XMin(location) >= -180 AND ST_XMax(location) <= 180 AND ST_YMin(location) >= -90 AND ST_YMax(location) <= 90)),
	CONSTRAINT ck_weather_forecasts_finite_value CHECK (value > '-Infinity'::float8 AND value < 'Infinity'::float8),
	CONSTRAINT fk_weather_forecasts_forecast_run_id FOREIGN KEY(forecast_run_id) REFERENCES science.forecast_runs (id),
	CONSTRAINT fk_weather_forecasts_spatial_cell_id FOREIGN KEY(spatial_cell_id) REFERENCES science.spatial_cells (id)
);

CREATE INDEX ix_weather_run_variable_time ON science.weather_forecasts (forecast_run_id, variable, valid_from);

CREATE TABLE science.prediction_runs (
	model_version_id UUID NOT NULL,
	experiment_id VARCHAR NOT NULL,
	mode VARCHAR(13) NOT NULL,
	prediction_issued_at TIMESTAMP WITH TIME ZONE NOT NULL,
	inferred_at TIMESTAMP WITH TIME ZONE,
	id UUID NOT NULL,
	CONSTRAINT pk_prediction_runs PRIMARY KEY (id),
	CONSTRAINT fk_prediction_runs_model_version_id FOREIGN KEY(model_version_id) REFERENCES science.model_versions (id),
	CONSTRAINT ck_prediction_runs_evaluationmode CHECK (mode IN ('FORECAST_TIME', 'RETROSPECTIVE', 'SYNTHETIC'))
);

CREATE TABLE science.research_predictions (
	prediction_run_id UUID NOT NULL,
	spatial_cell_id UUID NOT NULL,
	prediction_issued_at TIMESTAMP WITH TIME ZONE NOT NULL,
	horizon INTEGER NOT NULL,
	target VARCHAR NOT NULL,
	score_kind VARCHAR(17) NOT NULL,
	predicted_value DOUBLE PRECISION,
	uncertainty JSONB,
	calibration_status VARCHAR(14) NOT NULL,
	status VARCHAR(17) NOT NULL,
	quality JSONB NOT NULL,
	reason VARCHAR,
	input_revision_ids UUID[] NOT NULL,
	record_hash VARCHAR NOT NULL,
	id UUID NOT NULL,
	valid_from TIMESTAMP WITH TIME ZONE NOT NULL,
	valid_to TIMESTAMP WITH TIME ZONE NOT NULL,
	CONSTRAINT pk_research_predictions PRIMARY KEY (id),
	CONSTRAINT uq_prediction_run_cell UNIQUE (prediction_run_id, spatial_cell_id, horizon, target),
	CONSTRAINT ck_research_predictions_prediction_window CHECK (horizon IN (24,48,72) AND valid_from = prediction_issued_at AND valid_to = valid_from + make_interval(hours => horizon)),
	CONSTRAINT ck_research_predictions_prediction_digest CHECK (cardinality(input_revision_ids) <= 512 AND record_hash ~ '^[0-9a-f]{64}$'),
	CONSTRAINT ck_research_predictions_prediction_value CHECK ((status = 'PRODUCED' AND predicted_value IS NOT NULL AND reason IS NULL AND cardinality(input_revision_ids) > 0 AND ((score_kind = 'EVENT_PROBABILITY' AND predicted_value BETWEEN 0 AND 1 AND calibration_status = 'CALIBRATED' AND uncertainty IS NOT NULL AND jsonb_typeof(uncertainty) = 'object' AND COALESCE(length(trim(uncertainty->>'calibration_ref')),0) > 0) OR (score_kind = 'RISK_INDEX' AND predicted_value BETWEEN 0 AND 100))) OR (status <> 'PRODUCED' AND predicted_value IS NULL AND uncertainty IS NULL AND reason IS NOT NULL AND length(trim(reason)) > 0)),
	CONSTRAINT fk_research_predictions_prediction_run_id FOREIGN KEY(prediction_run_id) REFERENCES science.prediction_runs (id),
	CONSTRAINT fk_research_predictions_spatial_cell_id FOREIGN KEY(spatial_cell_id) REFERENCES science.spatial_cells (id),
	CONSTRAINT ck_research_predictions_scorekind CHECK (score_kind IN ('EVENT_PROBABILITY', 'RISK_INDEX')),
	CONSTRAINT ck_research_predictions_calibrationstatus CHECK (calibration_status IN ('UNCALIBRATED', 'CALIBRATED', 'NOT_APPLICABLE', 'UNKNOWN')),
	CONSTRAINT ck_research_predictions_predictionstatus CHECK (status IN ('PRODUCED', 'ABSTAINED', 'INSUFFICIENT_DATA', 'NOT_AVAILABLE', 'FAILED'))
);

CREATE INDEX ix_prediction_cell_issue ON science.research_predictions (spatial_cell_id, prediction_issued_at);

CREATE TABLE science.prediction_corrections (
	prediction_id UUID NOT NULL,
	replacement_id UUID,
	reason VARCHAR NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	id UUID NOT NULL,
	CONSTRAINT pk_prediction_corrections PRIMARY KEY (id),
	CONSTRAINT ck_prediction_corrections_not_self_replacement CHECK (prediction_id <> replacement_id),
	CONSTRAINT fk_prediction_corrections_prediction_id FOREIGN KEY(prediction_id) REFERENCES science.research_predictions (id),
	CONSTRAINT fk_prediction_corrections_replacement_id FOREIGN KEY(replacement_id) REFERENCES science.research_predictions (id)
);

CREATE INDEX ix_correction_prediction ON science.prediction_corrections (prediction_id);

CREATE TABLE science.prediction_outcomes (
	prediction_id UUID NOT NULL,
	coverage_id UUID NOT NULL,
	observation_id UUID,
	label VARCHAR(28) NOT NULL,
	evaluated_at TIMESTAMP WITH TIME ZONE NOT NULL,
	id UUID NOT NULL,
	CONSTRAINT pk_prediction_outcomes PRIMARY KEY (id),
	CONSTRAINT uq_outcome_coverage UNIQUE (prediction_id, coverage_id),
	CONSTRAINT ck_prediction_outcomes_outcome_observation CHECK ((label = 'POSITIVE') = (observation_id IS NOT NULL)),
	CONSTRAINT fk_prediction_outcomes_prediction_id FOREIGN KEY(prediction_id) REFERENCES science.research_predictions (id),
	CONSTRAINT fk_prediction_outcomes_coverage_id FOREIGN KEY(coverage_id) REFERENCES science.observation_coverage (id),
	CONSTRAINT fk_prediction_outcomes_observation_id FOREIGN KEY(observation_id) REFERENCES science.observations (id),
	CONSTRAINT ck_prediction_outcomes_observationlabel CHECK (label IN ('POSITIVE', 'OBSERVED_NEGATIVE', 'UNKNOWN', 'INSUFFICIENT_OBSERVATION', 'EXCLUDED_NON_WILDFIRE_SOURCE'))
);
