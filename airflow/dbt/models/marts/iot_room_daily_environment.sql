{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/04_analytics.sql iot_analytics.v_room_daily_environment
SELECT s.location_id,l.name AS room,s.metric_code,s.unit,(s.bucket_start AT TIME ZONE 'Europe/Lisbon')::date AS local_day,
       sum(s.value_numeric*s.seconds)/nullif(sum(s.seconds),0) AS time_weighted_mean,
       sum(s.seconds) AS sensor_seconds,min(s.value_numeric) AS minimum,max(s.value_numeric) AS maximum
FROM {{ ref('iot_environment_hour_segments') }} s JOIN {{ ref('stg_catalog_iot_locations') }} l ON l.id=s.location_id
GROUP BY s.location_id,l.name,s.metric_code,s.unit,(s.bucket_start AT TIME ZONE 'Europe/Lisbon')::date
