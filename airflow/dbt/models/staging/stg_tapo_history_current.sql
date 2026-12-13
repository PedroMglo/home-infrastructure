{{ config(enabled=var('enable_tapo_projection', false), materialized='view',
          schema='casa_migration_staging', tags=['tapo_projection']) }}
select r.source_generation,r.id,r.revision,r.record
from {{ source('native_iot','tapo_history_revisions') }} r
join {{ source('native_iot','tapo_history_current') }} c using(source_generation,id,revision)
where r.source_generation='{{ var("tapo_generation", "not_configured") | replace("'", "''") }}'
