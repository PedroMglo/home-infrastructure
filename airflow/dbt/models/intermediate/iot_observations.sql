{{ config(enabled=var('enable_iot_composition', false),materialized='incremental',
          schema='casa_migration_intermediate',unique_key='observation_key',incremental_strategy='delete+insert',
          full_refresh=false,on_schema_change='fail',tags=['iot_composition'],
          pre_hook="{{ casa_id_sequence('casa_iot_observations_id_seq','stg_legacy_iot_observations') }}",
          indexes=[{'columns':['id'],'unique':true},{'columns':['observation_key'],'unique':true},
                   {'columns':['channel_source_id','observed_at','id']}]) }}
with candidates as (
 select *,encode(sha256(convert_to(jsonb_build_array(channel_id,channel_source_id,source_code,metric_code,
        value_kind,aggregation,source_record_id,observed_at,measured_at,source_event_at,time_basis,
        value_numeric,value_boolean,value_text,quality,period_start,period_end,source_clock,source_revision_key)::text,'UTF8')),'hex') as row_fingerprint
 from {{ ref('int_iot_observation_candidates') }}
)
select coalesce({% if is_incremental() %}previous.id,{% endif %}c.legacy_id,
                nextval('{{ this.schema }}.casa_iot_observations_id_seq'::regclass)) as id,
       c.observation_key,c.source_revision_key,c.channel_id,c.channel_source_id,c.source_code,c.metric_code,c.value_kind,c.aggregation,
       c.source_record_id,c.observed_at,c.measured_at,c.source_event_at,
       coalesce({% if is_incremental() %}previous.ingested_at,{% endif %}c.historical_ingested_at,clock_timestamp()) as ingested_at,
       c.time_basis,c.value_numeric,c.value_boolean,c.value_text,c.quality,c.period_start,c.period_end,c.source_clock,c.row_fingerprint
from candidates c
{% if is_incremental() %}
left join {{ this }} previous using(observation_key)
where previous.row_fingerprint is distinct from c.row_fingerprint
{% endif %}
