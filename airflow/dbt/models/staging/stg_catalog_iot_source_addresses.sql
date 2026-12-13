{{ config(schema='casa_migration_staging', enabled=var('enable_live_catalog', false), tags=['live_catalog']) }}
select r."id", r."source_code", r."technical_key", r."ha_entity_id", r."ha_unique_id", r."matter_fabric", r."matter_node", r."matter_endpoint", r."matter_cluster", r."matter_attribute"
from {{ ref('stg_catalog_current') }} a
cross join lateral jsonb_to_record(a.payload) as r("id" bigint, "source_code" text, "technical_key" text, "ha_entity_id" text, "ha_unique_id" text, "matter_fabric" text, "matter_node" bigint, "matter_endpoint" integer, "matter_cluster" bigint, "matter_attribute" bigint)
where a.collection='iot.source_addresses' and a.record_kind='row'
