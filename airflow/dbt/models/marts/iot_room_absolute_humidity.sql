{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/04_analytics.sql iot_analytics.v_room_absolute_humidity
SELECT device_id,location_id,observed_at,temperature_celsius,humidity_pct,humidity_at,
       216.7*6.1094*exp(gamma)/(273.15+temperature_celsius) AS grams_per_cubic_metre
FROM {{ ref('iot_environment_pairs') }}
