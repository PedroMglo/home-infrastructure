{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/04_analytics.sql iot_analytics.v_device_availability
SELECT d.id AS device_id,d.name,s.observed_at,s.quality,s.value_boolean AS reachable,
       s.last_valid_boolean AS last_known_reachable,s.last_valid_at
FROM {{ ref('stg_catalog_iot_devices') }} d LEFT JOIN {{ ref('iot_device_current_state') }} s
  ON s.device_id=d.id AND s.metric_code='reachable'
