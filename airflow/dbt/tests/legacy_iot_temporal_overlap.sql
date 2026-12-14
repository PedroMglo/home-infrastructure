{{ config(tags=['legacy_iot']) }}
select 'device_location_history.device_id' as relation_name from {{ ref('stg_legacy_iot_device_location_history') }} a join {{ ref('stg_legacy_iot_device_location_history') }} b on a.id<b.id and a.device_id=b.device_id and a.valid_during && b.valid_during where true
union all
select 'device_config_history.property_id' as relation_name from {{ ref('stg_legacy_iot_device_config_history') }} a join {{ ref('stg_legacy_iot_device_config_history') }} b on a.id<b.id and a.property_id=b.property_id and a.valid_during && b.valid_during where true
union all
select 'channel_capabilities.channel_source_id' as relation_name from {{ ref('stg_legacy_iot_channel_capabilities') }} a join {{ ref('stg_legacy_iot_channel_capabilities') }} b on a.id<b.id and a.channel_source_id=b.channel_source_id and a.valid_during && b.valid_during where true
union all
select 'channel_sources.address_id' as relation_name from {{ ref('stg_legacy_iot_channel_sources') }} a join {{ ref('stg_legacy_iot_channel_sources') }} b on a.id<b.id and a.address_id=b.address_id and a.valid_during && b.valid_during where true
union all
select 'channel_sources.channel_id' as relation_name from {{ ref('stg_legacy_iot_channel_sources') }} a join {{ ref('stg_legacy_iot_channel_sources') }} b on a.id<b.id and a.channel_id=b.channel_id and a.valid_during && b.valid_during where a.canonical and b.canonical
