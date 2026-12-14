{{ config(enabled=var('enable_matter_projection', false), materialized='view',
          schema='casa_migration_staging', tags=['matter_projection']) }}
select source_generation,snapshot_key,captured_at,fabric,node_id,payload_sha256,
       payload_text::jsonb as payload
from {{ source('native_iot','matter_snapshots') }}
where source_generation='{{ var("matter_generation", "not_configured") | replace("'", "''") }}'
