{{ config(schema='casa_migration_staging', tags=['migration', 'legacy_iot']) }}
select r."id", r."channel_id", r."channel_source_id", r."source_code", r."source_record_id", r."statistic", r."period_start", r."period_end", r."value_numeric", r."quality", r."ingested_at"
from {{ ref('stg_legacy_iot_archive') }} a
cross join lateral jsonb_to_record(a.payload) as r("id" bigint, "channel_id" bigint, "channel_source_id" bigint, "source_code" text, "source_record_id" bigint, "statistic" text, "period_start" timestamp with time zone, "period_end" timestamp with time zone, "value_numeric" numeric, "quality" text, "ingested_at" timestamp with time zone)
where a.collection='iot.observation_aggregates' and a.record_kind='row'
