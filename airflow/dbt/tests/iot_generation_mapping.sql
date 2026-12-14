{{ config(enabled=var('enable_iot_composition', false),tags=['iot_composition']) }}
-- Root dependency: refuse an unreviewed cross-generation composition before IDs
-- or facts are materialized. A reset requires a new reviewed baseline/mapping.
select 'reviewed_same_generation_baseline_required' as problem
from (select count(*) from {{ ref('int_iot_record_candidates') }}) dependency
where '{{ var("legacy_recorder_generation", "") | replace("'", "''") }}' !~ '^[a-z][a-z0-9_]{2,63}$'
   or '{{ var("legacy_matter_generation", "") | replace("'", "''") }}' !~ '^[a-z][a-z0-9_]{2,63}$'
   or '{{ var("legacy_tapo_generation", "") | replace("'", "''") }}' !~ '^[a-z][a-z0-9_]{2,63}$'
   or '{{ var("legacy_recorder_generation", "") | replace("'", "''") }}'<>'{{ var("recorder_generation", "missing") | replace("'", "''") }}'
   or '{{ var("legacy_recorder_generation", "") | replace("'", "''") }}'<>'{{ var("catalog_generation", "missing") | replace("'", "''") }}'
   or '{{ var("legacy_matter_generation", "") | replace("'", "''") }}'<>'{{ var("matter_generation", "missing") | replace("'", "''") }}'
   or '{{ var("legacy_tapo_generation", "") | replace("'", "''") }}'<>'{{ var("tapo_generation", "missing") | replace("'", "''") }}'
