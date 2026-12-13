{{ config(schema='casa_migration_staging', tags=['migration', 'legacy_iot']) }}
select r."id", r."record"
from {{ ref('stg_legacy_iot_archive') }} a
cross join lateral jsonb_to_record(a.payload) as r("id" text, "record" jsonb)
where a.collection='iot_raw.tapo_history_receipts' and a.record_kind='row'
