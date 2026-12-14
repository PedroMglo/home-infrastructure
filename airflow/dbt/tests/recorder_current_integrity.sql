{{ config(tags=['recorder']) }}
with revisions as (
    select source_generation, 'state'::text as kind, state_id as id, payload_sha256
    from {{ source('recorder', 'recorder_states') }}
    union all
    select source_generation, kind, id, payload_sha256
    from {{ source('recorder', 'recorder_statistics') }}
), current_refs as (
    select source_generation, 'state'::text as kind, state_id as id, payload_sha256
    from {{ source('recorder', 'recorder_state_current') }}
    union all
    select source_generation, kind, id, payload_sha256
    from {{ source('recorder', 'recorder_statistics_current') }}
)
select c.source_generation, c.kind, c.id, 'missing_or_ambiguous_revision' as problem
from current_refs c left join revisions r
  using(source_generation,kind,id,payload_sha256)
group by c.source_generation,c.kind,c.id
having count(r.payload_sha256)<>1 or count(distinct c.payload_sha256)<>1
union all
select r.source_generation,r.kind,r.id,'missing_current_reference' as problem
from revisions r left join current_refs c using(source_generation,kind,id)
where c.id is null
group by r.source_generation,r.kind,r.id
