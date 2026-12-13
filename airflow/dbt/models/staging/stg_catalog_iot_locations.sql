{{ config(schema='casa_migration_staging', enabled=var('enable_live_catalog', false), tags=['live_catalog']) }}
select r."id", r."parent_id", r."name", r."kind"
from {{ ref('stg_catalog_current') }} a
cross join lateral jsonb_to_record(a.payload) as r("id" bigint, "parent_id" bigint, "name" text, "kind" text)
where a.collection='iot.locations' and a.record_kind='row'
