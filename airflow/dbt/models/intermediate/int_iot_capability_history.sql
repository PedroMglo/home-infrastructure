{{ config(enabled=var('enable_iot_composition', false),materialized='view',schema='casa_migration_intermediate',tags=['iot_composition']) }}
with events as (
 select channel_source_id::text as entity_key,lower(valid_during) as observed_at,
        jsonb_build_object('minimum',minimum,'maximum',maximum,'details',details) as value,
        source_record_id,1 as priority
 from {{ ref('stg_catalog_iot_channel_capabilities') }}
 union all
 select channel_source_id::text,upper(valid_during),null::jsonb,source_record_id,0
 from {{ ref('stg_catalog_iot_channel_capabilities') }} where not upper_inf(valid_during)
 union all
 select entity_key,observed_at,value,source_record_id,2 from {{ ref('int_iot_capability_events') }}
), segments as (
 {{ casa_event_history('events') }}
)
select md5(s.entity_key||'/'||lower(s.valid_during)::text) as capability_revision_key,
       s.entity_key::bigint as channel_source_id,h.id as legacy_history_id,s.valid_during,
       (s.value->>'minimum')::numeric as minimum,(s.value->>'maximum')::numeric as maximum,
       s.value->'details' as details,s.source_record_id
from segments s left join {{ ref('stg_catalog_iot_channel_capabilities') }} h
 on h.channel_source_id=s.entity_key::bigint and lower(h.valid_during)=lower(s.valid_during)
