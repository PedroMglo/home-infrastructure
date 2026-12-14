{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/04_analytics.sql iot_analytics.v_room_dew_point
SELECT device_id,location_id,observed_at,temperature_celsius,humidity_pct,humidity_at,
       243.04*gamma/(17.625-gamma) AS dew_point_celsius
FROM {{ ref('iot_environment_pairs') }}
