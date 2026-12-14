{{ config(schema='casa_migration_staging', enabled=var('enable_live_catalog', false), tags=['live_catalog']) }}
select r."run_id", r."start", r."end", r."closed_incorrect"
from {{ ref('stg_catalog_current') }} a
cross join lateral jsonb_to_record(a.payload) as r("run_id" bigint, "start" timestamp with time zone, "end" timestamp with time zone, "closed_incorrect" boolean)
where a.collection='recorder_live.recorder_runs' and a.record_kind='row'
