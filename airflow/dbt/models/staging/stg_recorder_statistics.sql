{{ config(tags=['recorder']) }}
select r.source_generation, r.kind, r.id, r.statistic_id, r.event_at, r.event_key,
       r.revision_key, r.payload
from {{ ref('stg_recorder_statistics_revisions') }} r
join {{ source('recorder', 'recorder_statistics_current') }} c
  on c.source_generation=r.source_generation and c.kind=r.kind and c.id=r.id
 and c.payload_sha256=r.payload_sha256
