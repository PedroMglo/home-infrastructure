{{ config(schema='casa_migration_staging', tags=['migration', 'legacy_iot']) }}
select r."record_id", r."provenance", r."original_payload"
from {{ ref('stg_legacy_iot_archive') }} a
cross join lateral jsonb_to_record(a.payload) as r("record_id" bigint, "provenance" text, "original_payload" jsonb)
where a.collection='iot_raw.record_revisions' and a.record_kind='row'
