{{ config(tags=['recorder']) }}
with ordered as (
    select *, row_number() over (
        partition by source_generation, kind, id
        order by load_id::numeric desc, payload_sha256 desc
    ) as revision_rank
    from {{ ref('stg_recorder_statistics_revisions') }}
)
select source_generation, kind, id, statistic_id, event_at, event_key, revision_key, payload
from ordered where revision_rank = 1
