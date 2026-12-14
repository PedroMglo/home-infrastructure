{{ config(schema='casa_migration_staging', enabled=var('enable_live_catalog', false), tags=['live_catalog']) }}
select r."device_id", r."authority", r."kind", r."identifier"
from {{ ref('stg_catalog_current') }} a
cross join lateral jsonb_to_record(a.payload) as r("device_id" bigint, "authority" text, "kind" text, "identifier" text)
where a.collection='iot.device_identifiers' and a.record_kind='row'
