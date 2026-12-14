{{ config(schema='casa_migration_staging', enabled=var('enable_live_catalog', false), tags=['live_catalog']) }}
select r."prior_run_id", r."resumed_run_id", r."confirmed_window", r."review_reason", r."reviewed_at"
from {{ ref('stg_catalog_current') }} a
cross join lateral jsonb_to_record(a.payload) as r("prior_run_id" bigint, "resumed_run_id" bigint, "confirmed_window" tstzrange, "review_reason" text, "reviewed_at" timestamp with time zone)
where a.collection='iot_raw.recorder_restart_reviews' and a.record_kind='row'
