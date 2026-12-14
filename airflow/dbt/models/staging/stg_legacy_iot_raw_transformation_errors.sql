{{ config(schema='casa_migration_staging', tags=['migration', 'legacy_iot']) }}
select r."record_id", r."technical_key", r."reason", r."detected_at"
from {{ ref('stg_legacy_iot_archive') }} a
cross join lateral jsonb_to_record(a.payload) as r("record_id" bigint, "technical_key" text, "reason" text, "detected_at" timestamp with time zone)
where a.collection='iot_raw.transformation_errors' and a.record_kind='row'
