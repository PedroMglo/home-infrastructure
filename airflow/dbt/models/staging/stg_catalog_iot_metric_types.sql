{{ config(schema='casa_migration_staging', enabled=var('enable_live_catalog', false), tags=['live_catalog']) }}
select r."code", r."description", r."value_kind", r."unit", r."aggregation", r."minimum", r."maximum"
from {{ ref('stg_catalog_current') }} a
cross join lateral jsonb_to_record(a.payload) as r("code" text, "description" text, "value_kind" text, "unit" text, "aggregation" text, "minimum" numeric, "maximum" numeric)
where a.collection='iot.metric_types' and a.record_kind='row'
