{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/04_analytics.sql iot_analytics.v_energy_consumption_daily
SELECT device_id,metric_code,(start_at AT TIME ZONE 'Europe/Lisbon')::date AS local_day,
       sum(delta_kwh) FILTER(WHERE end_at<=((start_at AT TIME ZONE 'Europe/Lisbon')::date+1)::timestamp
                               AT TIME ZONE 'Europe/Lisbon') AS energy_kwh,
       sum(delta_kwh) FILTER(WHERE end_at>((start_at AT TIME ZONE 'Europe/Lisbon')::date+1)::timestamp
                               AT TIME ZONE 'Europe/Lisbon') AS unallocated_kwh,
       count(*) FILTER(WHERE delta_quality<>'valid') AS discontinuities
FROM {{ ref('iot_energy_counter_deltas') }} WHERE start_at IS NOT NULL
GROUP BY device_id,metric_code,(start_at AT TIME ZONE 'Europe/Lisbon')::date
