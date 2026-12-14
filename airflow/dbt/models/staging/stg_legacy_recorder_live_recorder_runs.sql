{{ config(schema='casa_migration_staging', tags=['migration', 'legacy_iot']) }}
select r."run_id", r."start", r."end", r."closed_incorrect", r."created"
from {{ ref('stg_legacy_iot_archive') }} a
cross join lateral jsonb_to_record(a.payload) as r("run_id" bigint, "start" timestamp with time zone, "end" timestamp with time zone, "closed_incorrect" boolean, "created" timestamp with time zone)
where a.collection='recorder_live.recorder_runs' and a.record_kind='row'
