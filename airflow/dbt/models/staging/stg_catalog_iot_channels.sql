{{ config(schema='casa_migration_staging', enabled=var('enable_live_catalog', false), tags=['live_catalog']) }}
select r."id", r."device_id", r."metric_code", r."label"
from {{ ref('stg_catalog_current') }} a
cross join lateral jsonb_to_record(a.payload) as r("id" bigint, "device_id" bigint, "metric_code" text, "label" text)
where a.collection='iot.channels' and a.record_kind='row'
