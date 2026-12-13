{{ config(tags=['recorder']) }}
select
    source_generation,
    state_id,
    entity_id,
    observed_at,
    payload_sha256,
    coalesce(payload_text::jsonb,payload) as payload,
    _dlt_load_id as load_id,
    source_generation || '/postgres/' || state_id::text as event_key,
    source_generation || '/postgres/' || state_id::text || '/' || payload_sha256 as revision_key
from {{ source('recorder', 'recorder_states') }}
