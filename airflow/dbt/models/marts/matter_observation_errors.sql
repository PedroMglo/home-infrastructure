{{ config(enabled=var('enable_matter_projection', false), materialized='view',
          schema='casa_migration_marts', tags=['matter_projection']) }}
select md5(event_key||'/'||coalesce(channel_source_id::text,'unmapped')||'/'||problem) as error_key,
       source_generation,event_key,revision_key,entity_id,observed_at,channel_source_id,metric_code,problem as reason
from {{ ref('int_matter_observation_candidates') }} where problem is not null
