{{ config(schema='casa_migration_staging', tags=['migration', 'legacy_iot']) }}
select r."id", r."source_code", r."operation", r."started_at", r."finished_at", r."status", r."inserted", r."detail"
from {{ ref('stg_legacy_iot_archive') }} a
cross join lateral jsonb_to_record(a.payload) as r("id" bigint, "source_code" text, "operation" text, "started_at" timestamp with time zone, "finished_at" timestamp with time zone, "status" text, "inserted" integer, "detail" text)
where a.collection='iot_raw.ingestion_runs' and a.record_kind='row'
