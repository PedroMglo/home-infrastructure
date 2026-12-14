{{ config(enabled=var('enable_iot_composition', false), materialized='view',
          schema='casa_migration_intermediate', tags=['iot_composition']) }}
with historical as (
 select r.*,case
  when source_code='ha-home' and kind='state' and event_key ~ '^postgres/[1-9][0-9]*$'
    then '{{ var("legacy_recorder_generation", "unreviewed") | replace("'", "''") }}'||'/'||event_key
  when source_code='ha-home' and kind='statistic' and event_key ~ '^postgres/statistics(_short_term)?/[1-9][0-9]*/[0-9a-f]{32}$'
    then '{{ var("legacy_recorder_generation", "unreviewed") | replace("'", "''") }}'||'/'||event_key
  when source_code='matter-home' and kind='snapshot' and payload->>'fabric' is not null
    then '{{ var("legacy_matter_generation", "unreviewed") | replace("'", "''") }}'||'/matter/'||
         (payload->>'fabric')||'/'||(payload->>'node')||'/'||extract(epoch from event_at)::text
  when source_code='tapo-history-home' and kind='statistic'
    then '{{ var("legacy_tapo_generation", "unreviewed") | replace("'", "''") }}'||'/tapo/'||event_key
  else 'legacy/'||id::text end as record_key
 from {{ ref('stg_legacy_iot_raw_records') }} r
), statistics as (
 select distinct on (source_generation,kind,id,md5(payload::text)) *
 from {{ ref('stg_recorder_statistics_revisions') }}
 order by source_generation,kind,id,md5(payload::text),load_id::numeric desc,payload_sha256
), live as (
 select source_generation||'/postgres/'||state_id::text as record_key,
        'ha-home'::text as source_code,'state'::text as kind,'postgres/'||state_id::text as event_key,
        observed_at as event_at,observed_at as source_event_at,payload,
        jsonb_build_object('source_generation',source_generation,'revision_key',revision_key) as provenance
 from {{ ref('stg_recorder_events') }}
 union all
 select source_generation||'/postgres/'||kind||'/'||id::text||'/'||md5(payload::text),
        'ha-home','statistic','postgres/'||kind||'/'||id::text||'/'||md5(payload::text),
        event_at,event_at,payload,jsonb_build_object('source_generation',source_generation,'revision_key',revision_key)
 from statistics
 union all
 select source_generation||'/matter/'||fabric||'/'||node_id::text||'/'||extract(epoch from captured_at)::text,
        'matter-home','snapshot',node_id::text||'/'||extract(epoch from captured_at)::text,
        captured_at,null::timestamptz,payload,
        jsonb_build_object('source_generation',source_generation,'snapshot_key',snapshot_key,'payload_sha256',payload_sha256)
 from {{ ref('stg_matter_snapshots') }}
 union all
 select source_generation||'/tapo/'||id,'tapo-history-home','statistic',id,
        (record->>'observed_at')::timestamptz,(record->>'observed_at')::timestamptz,record,
        jsonb_build_object('source_generation',source_generation,'revision',revision)
 from {{ ref('stg_tapo_history_current') }} where record->>'kind' in ('interval','event')
)
select coalesce(l.record_key,h.record_key) as record_key,h.id as legacy_id,
       coalesce(l.source_code,h.source_code) as source_code,coalesce(l.kind,h.kind) as kind,
       coalesce(h.event_key,l.event_key) as event_key,coalesce(h.event_at,l.event_at) as event_at,
       case when h.id is not null then h.source_event_at else l.source_event_at end as source_event_at,
       h.ingested_at as historical_ingested_at,h.run_id,
       coalesce(h.payload,l.payload) as payload,case when h.id is not null then h.provenance else l.provenance end as provenance
from historical h full join live l using(record_key)
