{{ config(materialized='view', schema='casa_migration_intermediate', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/16_tapo_connectivity_windows.sql iot_raw.tapo_connectivity_windows
SELECT outage.window_id,device.inventory_key AS device_key,outage.period_start,outage.period_end
FROM {{ ref('iot_connectivity_outages') }} outage
JOIN {{ ref('stg_catalog_iot_devices') }} device ON device.id=outage.device_id
