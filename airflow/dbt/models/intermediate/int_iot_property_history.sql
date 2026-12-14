{{ config(enabled=var('enable_iot_composition', false),materialized='view',schema='casa_migration_intermediate',tags=['iot_composition']) }}
with events as (
 select p.device_id::text||'/'||p.code as entity_key,lower(h.valid_during) as observed_at,
        h.value,h.source_record_id,1 as priority
 from {{ ref('stg_catalog_iot_device_config_history') }} h
 join {{ ref('stg_catalog_iot_device_properties') }} p on p.id=h.property_id
 union all
 select p.device_id::text||'/'||p.code,upper(h.valid_during),null::jsonb,h.source_record_id,0
 from {{ ref('stg_catalog_iot_device_config_history') }} h
 join {{ ref('stg_catalog_iot_device_properties') }} p on p.id=h.property_id
 where not upper_inf(h.valid_during)
 union all
 select entity_key,observed_at,value,source_record_id,2 from {{ ref('int_iot_property_events') }}
), segments as (
 {{ casa_event_history('events') }}
)
select md5(s.entity_key||'/'||lower(s.valid_during)::text) as property_revision_key,
       split_part(s.entity_key,'/',1)::bigint as device_id,split_part(s.entity_key,'/',2) as code,
       p.id as legacy_property_id,h.id as legacy_history_id,s.valid_during,s.value,s.source_record_id
from segments s left join {{ ref('stg_catalog_iot_device_properties') }} p
 on p.device_id=split_part(s.entity_key,'/',1)::bigint and p.code=split_part(s.entity_key,'/',2)
left join {{ ref('stg_catalog_iot_device_config_history') }} h
 on h.property_id=p.id and lower(h.valid_during)=lower(s.valid_during)
