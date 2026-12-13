{{ config(tags=['legacy_iot']) }}
select 'iot_raw.ingestion_runs.source_code' as relation_name from {{ ref('stg_legacy_iot_raw_ingestion_runs') }} a where a."source_code" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_raw_sources') }} b where a."source_code"=b."code")
union all
select 'iot_raw.transformation_errors.record_id' as relation_name from {{ ref('stg_legacy_iot_raw_transformation_errors') }} a where a."record_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_raw_records') }} b where a."record_id"=b."id")
union all
select 'iot_raw.records.source_code' as relation_name from {{ ref('stg_legacy_iot_raw_records') }} a where a."source_code" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_raw_sources') }} b where a."source_code"=b."code")
union all
select 'iot_raw.records.run_id' as relation_name from {{ ref('stg_legacy_iot_raw_records') }} a where a."run_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_raw_ingestion_runs') }} b where a."run_id"=b."id")
union all
select 'iot_raw.record_revisions.record_id' as relation_name from {{ ref('stg_legacy_iot_raw_record_revisions') }} a where a."record_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_raw_records') }} b where a."record_id"=b."id")
union all
select 'iot.locations.parent_id' as relation_name from {{ ref('stg_legacy_iot_locations') }} a where a."parent_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_locations') }} b where a."parent_id"=b."id")
union all
select 'iot.devices.model_id' as relation_name from {{ ref('stg_legacy_iot_devices') }} a where a."model_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_device_models') }} b where a."model_id"=b."id")
union all
select 'iot.devices.parent_id' as relation_name from {{ ref('stg_legacy_iot_devices') }} a where a."parent_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_devices') }} b where a."parent_id"=b."id")
union all
select 'iot.device_identifiers.device_id' as relation_name from {{ ref('stg_legacy_iot_device_identifiers') }} a where a."device_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_devices') }} b where a."device_id"=b."id")
union all
select 'iot.device_location_history.device_id' as relation_name from {{ ref('stg_legacy_iot_device_location_history') }} a where a."device_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_devices') }} b where a."device_id"=b."id")
union all
select 'iot.device_location_history.location_id' as relation_name from {{ ref('stg_legacy_iot_device_location_history') }} a where a."location_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_locations') }} b where a."location_id"=b."id")
union all
select 'iot.device_properties.device_id' as relation_name from {{ ref('stg_legacy_iot_device_properties') }} a where a."device_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_devices') }} b where a."device_id"=b."id")
union all
select 'iot.device_config_history.property_id' as relation_name from {{ ref('stg_legacy_iot_device_config_history') }} a where a."property_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_device_properties') }} b where a."property_id"=b."id")
union all
select 'iot.device_config_history.source_record_id' as relation_name from {{ ref('stg_legacy_iot_device_config_history') }} a where a."source_record_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_raw_records') }} b where a."source_record_id"=b."id")
union all
select 'iot.channels.device_id' as relation_name from {{ ref('stg_legacy_iot_channels') }} a where a."device_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_devices') }} b where a."device_id"=b."id")
union all
select 'iot.channels.metric_code' as relation_name from {{ ref('stg_legacy_iot_channels') }} a where a."metric_code" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_metric_types') }} b where a."metric_code"=b."code")
union all
select 'iot.source_addresses.source_code' as relation_name from {{ ref('stg_legacy_iot_source_addresses') }} a where a."source_code" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_raw_sources') }} b where a."source_code"=b."code")
union all
select 'iot.channel_sources.channel_id' as relation_name from {{ ref('stg_legacy_iot_channel_sources') }} a where a."channel_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_channels') }} b where a."channel_id"=b."id")
union all
select 'iot.channel_sources.address_id,source_code' as relation_name from {{ ref('stg_legacy_iot_channel_sources') }} a where a."address_id" is not null and a."source_code" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_source_addresses') }} b where a."address_id"=b."id" and a."source_code"=b."source_code")
union all
select 'iot.channel_capabilities.channel_source_id' as relation_name from {{ ref('stg_legacy_iot_channel_capabilities') }} a where a."channel_source_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_channel_sources') }} b where a."channel_source_id"=b."id")
union all
select 'iot.channel_capabilities.source_record_id' as relation_name from {{ ref('stg_legacy_iot_channel_capabilities') }} a where a."source_record_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_raw_records') }} b where a."source_record_id"=b."id")
union all
select 'iot.observations.channel_id,metric_code' as relation_name from {{ ref('stg_legacy_iot_observations') }} a where a."channel_id" is not null and a."metric_code" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_channels') }} b where a."channel_id"=b."id" and a."metric_code"=b."metric_code")
union all
select 'iot.observations.metric_code,value_kind,aggregation' as relation_name from {{ ref('stg_legacy_iot_observations') }} a where a."metric_code" is not null and a."value_kind" is not null and a."aggregation" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_metric_types') }} b where a."metric_code"=b."code" and a."value_kind"=b."value_kind" and a."aggregation"=b."aggregation")
union all
select 'iot.observations.channel_source_id,channel_id,source_code' as relation_name from {{ ref('stg_legacy_iot_observations') }} a where a."channel_source_id" is not null and a."channel_id" is not null and a."source_code" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_channel_sources') }} b where a."channel_source_id"=b."id" and a."channel_id"=b."channel_id" and a."source_code"=b."source_code")
union all
select 'iot.observations.source_record_id,source_code' as relation_name from {{ ref('stg_legacy_iot_observations') }} a where a."source_record_id" is not null and a."source_code" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_raw_records') }} b where a."source_record_id"=b."id" and a."source_code"=b."source_code")
union all
select 'iot.observation_aggregates.channel_source_id,channel_id,source_code' as relation_name from {{ ref('stg_legacy_iot_observation_aggregates') }} a where a."channel_source_id" is not null and a."channel_id" is not null and a."source_code" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_channel_sources') }} b where a."channel_source_id"=b."id" and a."channel_id"=b."channel_id" and a."source_code"=b."source_code")
union all
select 'iot.observation_aggregates.source_record_id,source_code' as relation_name from {{ ref('stg_legacy_iot_observation_aggregates') }} a where a."source_record_id" is not null and a."source_code" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_raw_records') }} b where a."source_record_id"=b."id" and a."source_code"=b."source_code")
union all
select 'iot_raw.tapo_connectivity_outages.device_id' as relation_name from {{ ref('stg_legacy_iot_raw_tapo_connectivity_outages') }} a where a."device_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_devices') }} b where a."device_id"=b."id")
union all
select 'iot_raw.tapo_connectivity_outages.unavailable_observation_id' as relation_name from {{ ref('stg_legacy_iot_raw_tapo_connectivity_outages') }} a where a."unavailable_observation_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_observations') }} b where a."unavailable_observation_id"=b."id")
union all
select 'iot_raw.tapo_connectivity_outages.resumed_observation_id' as relation_name from {{ ref('stg_legacy_iot_raw_tapo_connectivity_outages') }} a where a."resumed_observation_id" is not null and not exists(select 1 from {{ ref('stg_legacy_iot_observations') }} b where a."resumed_observation_id"=b."id")
