{{ config(enabled=var('enable_matter_projection', false), materialized='view',
          schema='casa_migration_marts', tags=['matter_projection']) }}
select md5(event_key||'/'||channel_source_id::text) as observation_key,
       source_generation,event_key,revision_key,channel_id,channel_source_id,device_id,
       'matter-home'::text as source_code,metric_code,value_kind,aggregation,unit,canonical,
       observed_at,null::timestamptz as source_event_at,null::timestamptz as measured_at,
       'snapshot'::text as time_basis,value_numeric,value_boolean,value_text,quality,
       null::timestamptz as period_start,null::timestamptz as period_end,source_clock
from {{ ref('int_matter_observation_candidates') }}
where mapping_count=1 and value_kind is not null and identity_problem is null and attribute_present
