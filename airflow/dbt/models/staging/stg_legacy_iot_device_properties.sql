{{ config(schema='casa_migration_staging', tags=['migration', 'legacy_iot']) }}
select r."id", r."device_id", r."code"
from {{ ref('stg_legacy_iot_archive') }} a
cross join lateral jsonb_to_record(a.payload) as r("id" bigint, "device_id" bigint, "code" text)
where a.collection='iot.device_properties' and a.record_kind='row'
