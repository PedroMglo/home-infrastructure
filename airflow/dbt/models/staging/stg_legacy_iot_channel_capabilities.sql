{{ config(schema='casa_migration_staging', tags=['migration', 'legacy_iot']) }}
select r."id", r."channel_source_id", r."valid_during", r."minimum", r."maximum", r."details", r."source_record_id"
from {{ ref('stg_legacy_iot_archive') }} a
cross join lateral jsonb_to_record(a.payload) as r("id" bigint, "channel_source_id" bigint, "valid_during" tstzrange, "minimum" numeric, "maximum" numeric, "details" jsonb, "source_record_id" bigint)
where a.collection='iot.channel_capabilities' and a.record_kind='row'
