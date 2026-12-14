{{ config(schema='casa_migration_staging', enabled=var('enable_live_catalog', false), tags=['live_catalog']) }}
select r."id", r."inventory_key", r."model_id", r."name", r."parent_id", r."hardware_version", r."usage_role", r."installed_at", r."retired_at"
from {{ ref('stg_catalog_current') }} a
cross join lateral jsonb_to_record(a.payload) as r("id" bigint, "inventory_key" text, "model_id" bigint, "name" text, "parent_id" bigint, "hardware_version" text, "usage_role" text, "installed_at" timestamp with time zone, "retired_at" timestamp with time zone)
where a.collection='iot.devices' and a.record_kind='row'
