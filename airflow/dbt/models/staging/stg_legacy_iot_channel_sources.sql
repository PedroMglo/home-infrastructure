{{ config(schema='casa_migration_staging', tags=['migration', 'legacy_iot']) }}
select r."id", r."channel_id", r."address_id", r."source_code", r."valid_during", r."raw_unit", r."factor", r."conversion", r."canonical"
from {{ ref('stg_legacy_iot_archive') }} a
cross join lateral jsonb_to_record(a.payload) as r("id" bigint, "channel_id" bigint, "address_id" bigint, "source_code" text, "valid_during" tstzrange, "raw_unit" text, "factor" numeric, "conversion" text, "canonical" boolean)
where a.collection='iot.channel_sources' and a.record_kind='row'
