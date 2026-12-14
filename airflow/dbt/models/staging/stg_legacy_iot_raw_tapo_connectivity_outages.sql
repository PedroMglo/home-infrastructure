{{ config(schema='casa_migration_staging', tags=['migration', 'legacy_iot']) }}
select r."window_id", r."device_id", r."recorder_run_id", r."unavailable_observation_id", r."resumed_observation_id", r."period_start", r."period_end"
from {{ ref('stg_legacy_iot_archive') }} a
cross join lateral jsonb_to_record(a.payload) as r("window_id" bigint, "device_id" bigint, "recorder_run_id" bigint, "unavailable_observation_id" bigint, "resumed_observation_id" bigint, "period_start" timestamp with time zone, "period_end" timestamp with time zone)
where a.collection='iot_raw.tapo_connectivity_outages' and a.record_kind='row'
