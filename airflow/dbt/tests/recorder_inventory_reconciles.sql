{{ config(tags=['recorder']) }}
select 'event_count_mismatch' as failure
where (select count(*) from {{ ref('stg_recorder_events') }})
   <> (select coalesce(sum(events), 0) from {{ ref('recorder_archive_inventory') }})
