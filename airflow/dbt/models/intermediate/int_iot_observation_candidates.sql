{{ config(enabled=var('enable_iot_composition', false), materialized='view',
          schema='casa_migration_intermediate', tags=['iot_composition']) }}
with live as (
 select r.record_key,n.revision_key,n.channel_id,n.channel_source_id,n.source_code,n.metric_code,n.value_kind,n.aggregation,
        r.id as source_record_id,n.observed_at,n.measured_at,n.source_event_at,n.time_basis,
        n.value_numeric,n.value_boolean,n.value_text,n.quality,n.period_start,n.period_end,n.source_clock
 from {{ ref('recorder_observations') }} n
 join {{ ref('iot_records') }} r on r.record_key=n.event_key
 union all
 select r.record_key,n.revision_key,n.channel_id,n.channel_source_id,n.source_code,n.metric_code,n.value_kind,n.aggregation,
        r.id,n.observed_at,n.measured_at,n.source_event_at,n.time_basis,
        n.value_numeric,n.value_boolean,n.value_text,n.quality,n.period_start,n.period_end,n.source_clock
 from {{ ref('matter_observations') }} n
 join {{ ref('stg_matter_snapshots') }} s on s.snapshot_key=n.event_key
 join {{ ref('iot_records') }} r on r.record_key=s.source_generation||'/matter/'||s.fabric||'/'||s.node_id::text||'/'||extract(epoch from s.captured_at)::text
), historical as (
 select o.*,c.record_key from {{ ref('stg_legacy_iot_observations') }} o
 join {{ ref('int_iot_record_candidates') }} c on c.legacy_id=o.source_record_id
)
select coalesce(h.record_key,l.record_key)||'/binding/'||coalesce(h.channel_source_id,l.channel_source_id)::text as observation_key,
       h.id as legacy_id,coalesce(l.revision_key,'{{ var("legacy_freeze_id", "unreviewed") | replace("'", "''") }}'||'/iot_raw.records/'||h.source_record_id::text) as source_revision_key,
       coalesce(l.channel_id,h.channel_id) as channel_id,
       coalesce(l.channel_source_id,h.channel_source_id) as channel_source_id,
       coalesce(l.source_code,h.source_code) as source_code,coalesce(l.metric_code,h.metric_code) as metric_code,
       coalesce(l.value_kind,h.value_kind) as value_kind,coalesce(l.aggregation,h.aggregation) as aggregation,
       coalesce(l.source_record_id,h.source_record_id) as source_record_id,
       coalesce(l.observed_at,h.observed_at) as observed_at,
       case when l.record_key is not null then l.measured_at else h.measured_at end as measured_at,
       case when l.record_key is not null then l.source_event_at else h.source_event_at end as source_event_at,
       coalesce(l.time_basis,h.time_basis) as time_basis,
       case when l.record_key is not null then l.value_numeric else h.value_numeric end as value_numeric,
       case when l.record_key is not null then l.value_boolean else h.value_boolean end as value_boolean,
       case when l.record_key is not null then l.value_text else h.value_text end as value_text,
       coalesce(l.quality,h.quality) as quality,
       case when l.record_key is not null then l.period_start else h.period_start end as period_start,
       case when l.record_key is not null then l.period_end else h.period_end end as period_end,
       case when l.record_key is not null then l.source_clock else h.source_clock end as source_clock,
       h.ingested_at as historical_ingested_at
from historical h full join live l using(record_key,channel_source_id)
