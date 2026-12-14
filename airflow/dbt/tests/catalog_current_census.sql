{{ config(enabled=var('enable_live_catalog', false), tags=['live_catalog']) }}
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
('iot.source_addresses'),
('iot_raw.recorder_restart_reviews'),
('iot_raw.sources'),
('recorder_live.recorder_runs')), actual as (
 select collection,count(*) filter(where record_kind='row') as rows,
        count(*) filter(where record_kind='census') as censuses,
        max((payload->>'count')::bigint) filter(where record_kind='census') as declared
 from {{ ref('stg_catalog_current') }} group by collection
)
select e.collection from expected e full join actual a using(collection)
where e.collection is null or a.censuses<>1 or a.declared is null or a.rows<>a.declared
