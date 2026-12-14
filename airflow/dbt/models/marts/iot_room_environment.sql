{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/04_analytics.sql iot_analytics.v_room_environment
SELECT s.location_id,l.name AS room,s.device_id,s.device_name,s.channel_id,
       s.metric_code,s.unit,s.observed_at,s.value_numeric,s.quality,s.source_record_id
FROM {{ ref('iot_canonical_observations') }} s
JOIN {{ ref('stg_catalog_iot_locations') }} l ON l.id=s.location_id
WHERE s.metric_code IN ('temperature','humidity')
