{{ config(schema='casa_migration_staging', enabled=var('enable_live_catalog', false), tags=['live_catalog']) }}
select r."code", r."protocol", r."description"
from {{ ref('stg_catalog_current') }} a
cross join lateral jsonb_to_record(a.payload) as r("code" text, "protocol" text, "description" text)
where a.collection='iot_raw.sources' and a.record_kind='row'
