{{ config(enabled=var('enable_recorder_projection', false), tags=['recorder_projection']) }}
select event_key from {{ ref('int_recorder_observation_candidates') }}
where mapping_count<>1 or metric_code is null or value_kind is null
