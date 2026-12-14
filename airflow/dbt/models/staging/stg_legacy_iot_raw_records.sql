{{ config(schema='casa_migration_staging', tags=['migration', 'legacy_iot']) }}
select r."id", r."source_code", r."kind", r."event_key", r."event_at", r."source_event_at", r."ingested_at", r."run_id", r."payload", r."provenance"
from {{ ref('stg_legacy_iot_archive') }} a
cross join lateral jsonb_to_record(a.payload) as r("id" bigint, "source_code" text, "kind" text, "event_key" text, "event_at" timestamp with time zone, "source_event_at" timestamp with time zone, "ingested_at" timestamp with time zone, "run_id" bigint, "payload" jsonb, "provenance" jsonb)
where a.collection='iot_raw.records' and a.record_kind='row'
