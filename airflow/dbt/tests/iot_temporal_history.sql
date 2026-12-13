{{ config(enabled=var('enable_iot_composition', false),tags=['iot_composition']) }}
with periods as (
 select 'property/'||device_id::text||'/'||code as entity_key,valid_during
 from {{ ref('int_iot_property_history') }}
 union all
 select 'capability/'||channel_source_id::text,valid_during from {{ ref('int_iot_capability_history') }}
), ordered as (
 select *,lag(upper(valid_during)) over(partition by entity_key order by lower(valid_during)) as previous_end
 from periods
)
select entity_key from ordered where isempty(valid_during) or lower_inf(valid_during)
 or previous_end>lower(valid_during)
