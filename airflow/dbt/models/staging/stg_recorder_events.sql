{{ config(tags=['recorder']) }}
select r.source_generation, r.state_id, r.entity_id, r.observed_at, r.event_key,
       r.revision_key, r.payload_sha256, r.payload, r.load_id
from {{ ref('stg_recorder_revisions') }} r
join {{ source('recorder', 'recorder_state_current') }} c
  on c.source_generation=r.source_generation and c.state_id=r.state_id
 and c.payload_sha256=r.payload_sha256
