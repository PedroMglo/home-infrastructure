{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/04_analytics.sql iot_analytics.v_energy_consumption_hourly
SELECT device_id,metric_code,date_trunc('hour',start_at,'UTC') AS bucket_start,
       date_trunc('hour',start_at,'UTC') AT TIME ZONE 'Europe/Lisbon' AS local_hour,
       sum(delta_kwh) FILTER(WHERE end_at<=date_trunc('hour',start_at,'UTC')+interval '1 hour') AS energy_kwh,
       sum(delta_kwh) FILTER(WHERE end_at>date_trunc('hour',start_at,'UTC')+interval '1 hour') AS unallocated_kwh,
       count(*) FILTER(WHERE delta_quality<>'valid') AS discontinuities
FROM {{ ref('iot_energy_counter_deltas') }} WHERE start_at IS NOT NULL
GROUP BY device_id,metric_code,date_trunc('hour',start_at,'UTC')
