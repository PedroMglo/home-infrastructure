{{ config(tags=['recorder']) }}
with ordered as (
    select *, row_number() over (
        partition by source_generation, state_id
        order by load_id::numeric desc, payload_sha256 desc
    ) as revision_rank
    from {{ ref('stg_recorder_revisions') }}
)
select source_generation, state_id, entity_id, observed_at, event_key,
       revision_key, payload_sha256, payload, load_id
from ordered where revision_rank = 1
