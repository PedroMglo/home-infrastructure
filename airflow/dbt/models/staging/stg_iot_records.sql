{{ config(enabled=var('enable_iot_composition', false),materialized='view',schema='casa_migration_staging',tags=['iot_composition']) }}
select id,source_code,kind,event_key,event_at,source_event_at,ingested_at,run_id,payload,provenance from {{ ref('iot_records') }}
