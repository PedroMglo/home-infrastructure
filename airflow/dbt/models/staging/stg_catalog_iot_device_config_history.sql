{{ config(schema='casa_migration_staging', enabled=var('enable_live_catalog', false), tags=['live_catalog']) }}
select r."id", r."property_id", r."value", r."valid_during", r."source_record_id"
from {{ ref('stg_catalog_current') }} a
cross join lateral jsonb_to_record(a.payload) as r("id" bigint, "property_id" bigint, "value" jsonb, "valid_during" tstzrange, "source_record_id" bigint)
where a.collection='iot.device_config_history' and a.record_kind='row'
