{{ config(tags=['recorder']) }}
select source_generation, kind, id, statistic_id, event_at, payload_sha256,
       coalesce(payload_text::jsonb,payload) as payload,
       _dlt_load_id as load_id,
       source_generation || '/postgres/' || kind || '/' || id::text as event_key,
       source_generation || '/postgres/' || kind || '/' || id::text || '/' || payload_sha256 as revision_key
from {{ source('recorder', 'recorder_statistics') }}
