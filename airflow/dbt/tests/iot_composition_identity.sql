{{ config(enabled=var('enable_iot_composition', false),tags=['iot_composition']) }}
select 'reviewed_source_generations_required' as problem
where '{{ var("legacy_recorder_generation", "") | replace("'", "''") }}' !~ '^[a-z][a-z0-9_]{2,63}$'
   or '{{ var("legacy_matter_generation", "") | replace("'", "''") }}' !~ '^[a-z][a-z0-9_]{2,63}$'
   or '{{ var("legacy_tapo_generation", "") | replace("'", "''") }}' !~ '^[a-z][a-z0-9_]{2,63}$'
union all
select 'historical_record_id_changed' as problem
from {{ ref('iot_records') }} r join {{ ref('int_iot_record_candidates') }} c using(record_key)
where c.legacy_id is not null and r.id<>c.legacy_id
union all
select 'historical_observation_id_changed' as problem
from {{ ref('iot_observations') }} o join {{ ref('int_iot_observation_candidates') }} c using(observation_key)
where c.legacy_id is not null and o.id<>c.legacy_id
union all
select 'orphan_observation' as problem
from {{ ref('iot_observations') }} o left join {{ ref('iot_records') }} r on r.id=o.source_record_id
where r.id is null or r.source_code<>o.source_code
