{{ config(enabled=var('enable_iot_composition', false),materialized='incremental',
          schema='casa_migration_intermediate',unique_key='resumed_observation_id',incremental_strategy='delete+insert',
          full_refresh=false,on_schema_change='fail',tags=['iot_composition'],
          pre_hook="{{ casa_id_sequence('casa_iot_outages_id_seq','stg_legacy_iot_raw_tapo_connectivity_outages','window_id') }}",
          indexes=[{'columns':['window_id'],'unique':true},{'columns':['resumed_observation_id'],'unique':true}]) }}
with combined as (
 select c.*,h.window_id as legacy_id from {{ ref('int_iot_connectivity_candidates') }} c
 left join {{ ref('stg_legacy_iot_raw_tapo_connectivity_outages') }} h using(resumed_observation_id)
 union all
 select device_id,recorder_run_id,unavailable_observation_id,resumed_observation_id,period_start,period_end,window_id
 from {{ ref('stg_legacy_iot_raw_tapo_connectivity_outages') }} h
 where not exists(select 1 from {{ ref('int_iot_connectivity_candidates') }} c where c.resumed_observation_id=h.resumed_observation_id)
)
select coalesce({% if is_incremental() %}previous.window_id,{% endif %}c.legacy_id,
                nextval('{{ this.schema }}.casa_iot_outages_id_seq'::regclass)) as window_id,
       c.device_id,c.recorder_run_id,c.unavailable_observation_id,c.resumed_observation_id,c.period_start,c.period_end
from combined c
{% if is_incremental() %}
left join {{ this }} previous using(resumed_observation_id)
where previous.resumed_observation_id is null or
      (previous.device_id,previous.recorder_run_id,previous.unavailable_observation_id,previous.period_start,previous.period_end)
        is distinct from (c.device_id,c.recorder_run_id,c.unavailable_observation_id,c.period_start,c.period_end)
{% endif %}
