{{ config(enabled=var('enable_tapo_projection', false), tags=['tapo_projection']) }}
with grouped as (
 select c.source_generation,c.id,count(r.id) as revisions
 from {{ source('native_iot','tapo_history_current') }} c
 left join {{ source('native_iot','tapo_history_revisions') }} r using(source_generation,id,revision)
 group by c.source_generation,c.id
)
select id as problem from grouped where revisions<>1
union all
select 'explicit_generation_required' as problem
where not ('{{ var("tapo_generation", "") | replace("'", "''") }}' ~ '^[a-z][a-z0-9_]{2,63}$')
