{{ config(tags=['eredes_archive']) }}
select 1
where (select count(*) from {{ ref('int_eredes_archive') }})
   <> (select coalesce(sum(capture_count), 0) from {{ ref('eredes_archive_inventory') }})
