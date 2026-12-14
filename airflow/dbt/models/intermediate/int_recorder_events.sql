{{ config(tags=['recorder']) }}
select source_generation, state_id, entity_id, observed_at, event_key, revision_key,
       payload, payload ->> 'estado' as raw_state,
       case
           when payload ->> 'estado' = 'unknown' then 'unknown'
           when payload ->> 'estado' = 'unavailable' then 'unavailable'
           when payload ->> 'estado' is null then 'invalid'
           else 'available'
       end as source_state_quality,
       case
           when pg_input_is_valid(payload ->> 'atributos', 'jsonb')
               then (payload ->> 'atributos')::jsonb
       end as attributes
from {{ ref('stg_recorder_events') }}
