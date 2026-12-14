{{ config(enabled=var('enable_iot_composition', false),materialized='view',schema='casa_migration_staging',tags=['iot_composition']) }}
with captured as (
 select payload_text::jsonb as payload,row_number() over(partition by record_key
   order by _dlt_load_id::numeric desc,capture_id desc,payload_sha256 desc) as revision_rank
 from {{ source('live_catalog','catalog_snapshot_revisions') }}
 where collection='recorder_live.recorder_runs' and record_kind='row'
   and source_generation='{{ var("catalog_generation", "not_configured") | replace("'", "''") }}'
), retained as (
 select r.* from captured c cross join lateral jsonb_to_record(c.payload)
   as r(run_id bigint,start timestamptz,"end" timestamptz,closed_incorrect boolean)
 where c.revision_rank=1
)
select * from retained
union all
select h.* from {{ ref('stg_legacy_recorder_live_recorder_runs') }} h
where not exists(select 1 from retained c where c.run_id=h.run_id)
