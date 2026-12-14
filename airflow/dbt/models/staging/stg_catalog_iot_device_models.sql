{{ config(schema='casa_migration_staging', enabled=var('enable_live_catalog', false), tags=['live_catalog']) }}
select r."id", r."manufacturer", r."model", r."category"
from {{ ref('stg_catalog_current') }} a
cross join lateral jsonb_to_record(a.payload) as r("id" bigint, "manufacturer" text, "model" text, "category" text)
where a.collection='iot.device_models' and a.record_kind='row'
