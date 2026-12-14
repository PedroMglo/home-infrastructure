-- PROPOSAL ONLY: source administrator review, freeze and backup precede execution.
-- No credentials, source writes, checkpoint table or PIF identities.
-- Explicit columns prevent future source schema changes from exporting new fields.
-- UTC export session required. One SELECT observes one PostgreSQL MVCC snapshot;
-- census rows explicitly distinguish empty collections from incomplete extraction.
BEGIN;
SET LOCAL lock_timeout='3s';
SET LOCAL statement_timeout='60s';
CREATE ROLE casa_migration_legacy_read NOLOGIN NOINHERIT NOSUPERUSER NOCREATEDB
    NOCREATEROLE NOREPLICATION NOBYPASSRLS;
GRANT CONNECT ON DATABASE casa_tapo TO casa_migration_legacy_read;
CREATE VIEW iot_raw.migration_legacy_iot WITH (security_barrier=true) AS
SELECT 'iot.channel_capabilities'::text AS collection, 'row'::text AS record_kind, json_build_array(t."id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "id", "channel_source_id", "valid_during", "minimum", "maximum", "details", "source_record_id" FROM iot.channel_capabilities) t
UNION ALL
SELECT 'iot.channel_capabilities'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot.channel_capabilities
UNION ALL
SELECT 'iot.channel_sources'::text AS collection, 'row'::text AS record_kind, json_build_array(t."id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "id", "channel_id", "address_id", "source_code", "valid_during", "raw_unit", "factor", "conversion", "canonical" FROM iot.channel_sources) t
UNION ALL
SELECT 'iot.channel_sources'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot.channel_sources
UNION ALL
SELECT 'iot.channels'::text AS collection, 'row'::text AS record_kind, json_build_array(t."id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "id", "device_id", "metric_code", "label" FROM iot.channels) t
UNION ALL
SELECT 'iot.channels'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot.channels
UNION ALL
SELECT 'iot.device_config_history'::text AS collection, 'row'::text AS record_kind, json_build_array(t."id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "id", "property_id", "value", "valid_during", "source_record_id" FROM iot.device_config_history) t
UNION ALL
SELECT 'iot.device_config_history'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot.device_config_history
UNION ALL
SELECT 'iot.device_identifiers'::text AS collection, 'row'::text AS record_kind, json_build_array(t."authority", t."kind", t."identifier")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "device_id", "authority", "kind", "identifier" FROM iot.device_identifiers) t
UNION ALL
SELECT 'iot.device_identifiers'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot.device_identifiers
UNION ALL
SELECT 'iot.device_location_history'::text AS collection, 'row'::text AS record_kind, json_build_array(t."id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "id", "device_id", "location_id", "valid_during" FROM iot.device_location_history) t
UNION ALL
SELECT 'iot.device_location_history'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot.device_location_history
UNION ALL
SELECT 'iot.device_models'::text AS collection, 'row'::text AS record_kind, json_build_array(t."id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "id", "manufacturer", "model", "category" FROM iot.device_models) t
UNION ALL
SELECT 'iot.device_models'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot.device_models
UNION ALL
SELECT 'iot.device_properties'::text AS collection, 'row'::text AS record_kind, json_build_array(t."id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "id", "device_id", "code" FROM iot.device_properties) t
UNION ALL
SELECT 'iot.device_properties'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot.device_properties
UNION ALL
SELECT 'iot.devices'::text AS collection, 'row'::text AS record_kind, json_build_array(t."id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "id", "inventory_key", "model_id", "name", "parent_id", "hardware_version", "usage_role", "installed_at", "retired_at" FROM iot.devices) t
UNION ALL
SELECT 'iot.devices'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot.devices
UNION ALL
SELECT 'iot.locations'::text AS collection, 'row'::text AS record_kind, json_build_array(t."id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "id", "parent_id", "name", "kind" FROM iot.locations) t
UNION ALL
SELECT 'iot.locations'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot.locations
UNION ALL
SELECT 'iot.metric_types'::text AS collection, 'row'::text AS record_kind, json_build_array(t."code")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "code", "description", "value_kind", "unit", "aggregation", "minimum", "maximum" FROM iot.metric_types) t
UNION ALL
SELECT 'iot.metric_types'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot.metric_types
UNION ALL
SELECT 'iot.observation_aggregates'::text AS collection, 'row'::text AS record_kind, json_build_array(t."id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "id", "channel_id", "channel_source_id", "source_code", "source_record_id", "statistic", "period_start", "period_end", "value_numeric", "quality", "ingested_at" FROM iot.observation_aggregates) t
UNION ALL
SELECT 'iot.observation_aggregates'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot.observation_aggregates
UNION ALL
SELECT 'iot.observations'::text AS collection, 'row'::text AS record_kind, json_build_array(t."id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "id", "channel_id", "channel_source_id", "source_code", "metric_code", "value_kind", "aggregation", "source_record_id", "observed_at", "measured_at", "source_event_at", "ingested_at", "time_basis", "value_numeric", "value_boolean", "value_text", "quality", "period_start", "period_end", "source_clock" FROM iot.observations) t
UNION ALL
SELECT 'iot.observations'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot.observations
UNION ALL
SELECT 'iot.source_addresses'::text AS collection, 'row'::text AS record_kind, json_build_array(t."id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "id", "source_code", "technical_key", "ha_entity_id", "ha_unique_id", "matter_fabric", "matter_node", "matter_endpoint", "matter_cluster", "matter_attribute" FROM iot.source_addresses) t
UNION ALL
SELECT 'iot.source_addresses'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot.source_addresses
UNION ALL
SELECT 'iot_raw.ingestion_runs'::text AS collection, 'row'::text AS record_kind, json_build_array(t."id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "id", "source_code", "operation", "started_at", "finished_at", "status", "inserted", "detail" FROM iot_raw.ingestion_runs) t
UNION ALL
SELECT 'iot_raw.ingestion_runs'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot_raw.ingestion_runs
UNION ALL
SELECT 'iot_raw.record_revisions'::text AS collection, 'row'::text AS record_kind, json_build_array(t."record_id", t."provenance")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "record_id", "provenance", "original_payload" FROM iot_raw.record_revisions) t
UNION ALL
SELECT 'iot_raw.record_revisions'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot_raw.record_revisions
UNION ALL
SELECT 'iot_raw.recorder_restart_reviews'::text AS collection, 'row'::text AS record_kind, json_build_array(t."prior_run_id", t."resumed_run_id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "prior_run_id", "resumed_run_id", "confirmed_window", "review_reason", "reviewed_at" FROM iot_raw.recorder_restart_reviews) t
UNION ALL
SELECT 'iot_raw.recorder_restart_reviews'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot_raw.recorder_restart_reviews
UNION ALL
SELECT 'iot_raw.records'::text AS collection, 'row'::text AS record_kind, json_build_array(t."id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "id", "source_code", "kind", "event_key", "event_at", "source_event_at", "ingested_at", "run_id", "payload", "provenance" FROM iot_raw.records) t
UNION ALL
SELECT 'iot_raw.records'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot_raw.records
UNION ALL
SELECT 'iot_raw.sources'::text AS collection, 'row'::text AS record_kind, json_build_array(t."code")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "code", "protocol", "description" FROM iot_raw.sources) t
UNION ALL
SELECT 'iot_raw.sources'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot_raw.sources
UNION ALL
SELECT 'iot_raw.tapo_connectivity_outages'::text AS collection, 'row'::text AS record_kind, json_build_array(t."window_id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "window_id", "device_id", "recorder_run_id", "unavailable_observation_id", "resumed_observation_id", "period_start", "period_end" FROM iot_raw.tapo_connectivity_outages) t
UNION ALL
SELECT 'iot_raw.tapo_connectivity_outages'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot_raw.tapo_connectivity_outages
UNION ALL
SELECT 'iot_raw.tapo_history_receipts'::text AS collection, 'row'::text AS record_kind, json_build_array(t."id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "id", "record" FROM iot_raw.tapo_history_receipts) t
UNION ALL
SELECT 'iot_raw.tapo_history_receipts'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot_raw.tapo_history_receipts
UNION ALL
SELECT 'iot_raw.transformation_errors'::text AS collection, 'row'::text AS record_kind, json_build_array(t."record_id", t."technical_key")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "record_id", "technical_key", "reason", "detected_at" FROM iot_raw.transformation_errors) t
UNION ALL
SELECT 'iot_raw.transformation_errors'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM iot_raw.transformation_errors
UNION ALL
SELECT 'recorder_live.recorder_runs'::text AS collection, 'row'::text AS record_kind, json_build_array(t."run_id")::text AS record_key, row_to_json(t)::text AS payload_text FROM (SELECT "run_id", "start", "end", "closed_incorrect", (to_jsonb(r)->>'created')::timestamptz AS "created" FROM recorder_live.recorder_runs r) t
UNION ALL
SELECT 'recorder_live.recorder_runs'::text, 'census'::text, '[]'::text, json_build_object('count',count(*))::text FROM recorder_live.recorder_runs;
REVOKE ALL ON iot_raw.migration_legacy_iot FROM PUBLIC;
GRANT USAGE ON SCHEMA iot_raw TO casa_migration_legacy_read;
GRANT SELECT ON iot_raw.migration_legacy_iot TO casa_migration_legacy_read;
ALTER ROLE casa_migration_legacy_read IN DATABASE casa_tapo
    SET default_transaction_read_only = on;
-- Do not grant the reader access to base tables, functions, secrets or VM control.
-- The view owner must be an administrator-reviewed identity with access to these
-- exact relations. Native LOGIN/certificates are provisioned only by the manager.
COMMIT;
