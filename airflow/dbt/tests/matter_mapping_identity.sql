{{ config(enabled=var('enable_matter_projection', false), tags=['matter_projection']) }}
select event_key from {{ ref('int_matter_observation_candidates') }}
where mapping_count<>1 or value_kind is null or identity_problem is not null
