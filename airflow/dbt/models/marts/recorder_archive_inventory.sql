{{ config(tags=['recorder']) }}
select source_generation, entity_id, count(*) as events,
       min(observed_at) as first_event_at, max(observed_at) as last_event_at,
       count(*) filter (where source_state_quality = 'unavailable') as unavailable_events,
       count(*) filter (where source_state_quality = 'unknown') as unknown_events,
       count(*) filter (where source_state_quality = 'invalid') as invalid_events
from {{ ref('int_recorder_events') }}
group by source_generation, entity_id
