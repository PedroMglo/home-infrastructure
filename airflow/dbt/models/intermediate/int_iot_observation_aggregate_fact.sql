{{ config(enabled=var('enable_iot_composition', false),materialized='incremental',
          schema='casa_migration_intermediate',unique_key=['channel_source_id','statistic','period_start','period_end'],
          incremental_strategy='delete+insert',full_refresh=false,on_schema_change='fail',tags=['iot_composition'],
          pre_hook="{{ casa_id_sequence('casa_iot_aggregates_id_seq','stg_legacy_iot_observation_aggregates') }}",
          indexes=[{'columns':['id'],'unique':true},{'columns':['channel_source_id','statistic','period_start','period_end'],'unique':true}]) }}
with live as (
 select c.channel_id,c.channel_source_id,'tapo-history-home'::text as source_code,r.id as source_record_id,
        'mean'::text as statistic,c.period_start,c.period_end,c.mean as value_numeric,'valid'::text as quality
 from {{ ref('int_iot_tapo_history_reconciliation') }} c
 join {{ ref('iot_records') }} r on r.source_code='tapo-history-home' and r.event_key=c.id
 where c.disposition='eligible_mean'
), combined as (
 select coalesce(l.channel_id,h.channel_id) as channel_id,
        coalesce(l.channel_source_id,h.channel_source_id) as channel_source_id,
        coalesce(l.source_code,h.source_code) as source_code,
        coalesce(l.source_record_id,h.source_record_id) as source_record_id,
        coalesce(l.statistic,h.statistic) as statistic,coalesce(l.period_start,h.period_start) as period_start,
        coalesce(l.period_end,h.period_end) as period_end,coalesce(l.value_numeric,h.value_numeric) as value_numeric,
        coalesce(l.quality,h.quality) as quality,h.id as legacy_id,h.ingested_at as historical_ingested_at
 from {{ ref('stg_legacy_iot_observation_aggregates') }} h
 full join live l using(channel_source_id,statistic,period_start,period_end)
)
select coalesce({% if is_incremental() %}previous.id,{% endif %}c.legacy_id,
                nextval('{{ this.schema }}.casa_iot_aggregates_id_seq'::regclass)) as id,
       c.channel_id,c.channel_source_id,c.source_code,c.source_record_id,c.statistic,c.period_start,c.period_end,c.value_numeric,c.quality,
       coalesce({% if is_incremental() %}previous.ingested_at,{% endif %}c.historical_ingested_at,clock_timestamp()) as ingested_at
from combined c
{% if is_incremental() %}
left join {{ this }} previous using(channel_source_id,statistic,period_start,period_end)
where previous.id is null or
 (previous.channel_id,previous.source_record_id,previous.value_numeric,previous.quality)
    is distinct from(c.channel_id,c.source_record_id,c.value_numeric,c.quality)
{% endif %}
