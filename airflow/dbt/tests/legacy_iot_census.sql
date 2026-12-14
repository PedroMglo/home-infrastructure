{{ config(tags=['legacy_iot']) }}
with expected(collection) as (values
('iot.channel_capabilities'),
('iot.channel_sources'),
('iot.channels'),
('iot.device_config_history'),
('iot.device_identifiers'),
('iot.device_location_history'),
('iot.device_models'),
('iot.device_properties'),
('iot.devices'),
('iot.locations'),
('iot.metric_types'),
('iot.observation_aggregates'),
('iot.observations'),
('iot.source_addresses'),
('iot_raw.ingestion_runs'),
('iot_raw.record_revisions'),
('iot_raw.recorder_restart_reviews'),
('iot_raw.records'),
('iot_raw.sources'),
('iot_raw.tapo_connectivity_outages'),
('iot_raw.tapo_history_receipts'),
('iot_raw.transformation_errors'),
('recorder_live.recorder_runs')), actual as (
 select collection, count(*) filter(where record_kind='row') as rows,
        max((payload->>'count')::bigint) filter(where record_kind='census') as declared
 from {{ ref('stg_legacy_iot_archive') }} group by collection
)
select e.collection from expected e left join actual a using(collection)
where a.declared is null or a.rows<>a.declared
