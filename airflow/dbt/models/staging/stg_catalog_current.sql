{{ config(enabled=var('enable_live_catalog', false), materialized='view',
          schema='casa_migration_staging', tags=['live_catalog']) }}
select collection,record_kind,record_key,payload_text,payload_text::jsonb as payload,
       payload_sha256,source_generation,capture_id
from {{ source('live_catalog', 'catalog_current') }}
where source_generation='{{ var("catalog_generation", "not_configured") | replace("'", "''") }}'
