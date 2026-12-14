{{ config(enabled=var('enable_recorder_projection', false), materialized='view',
          schema='casa_migration_marts', tags=['recorder_projection']) }}
select md5(event_key||'/'||channel_source_id::text) as observation_key,
       source_generation, state_id, event_key, revision_key, channel_id,
       channel_source_id, device_id, 'ha-home'::text as source_code,
       metric_code, value_kind, aggregation, unit, canonical, observed_at,
       observed_at as source_event_at, null::timestamptz as measured_at,
       'source'::text as time_basis, value_numeric, value_boolean, value_text,
       quality, null::timestamptz as period_start, null::timestamptz as period_end, source_clock
from {{ ref('int_recorder_observation_candidates') }}
where mapping_count=1 and metric_code is not null and value_kind is not null
