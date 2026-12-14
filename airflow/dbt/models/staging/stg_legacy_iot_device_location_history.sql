{{ config(schema='casa_migration_staging', tags=['migration', 'legacy_iot']) }}
select r."id", r."device_id", r."location_id", r."valid_during"
from {{ ref('stg_legacy_iot_archive') }} a
cross join lateral jsonb_to_record(a.payload) as r("id" bigint, "device_id" bigint, "location_id" bigint, "valid_during" tstzrange)
where a.collection='iot.device_location_history' and a.record_kind='row'
