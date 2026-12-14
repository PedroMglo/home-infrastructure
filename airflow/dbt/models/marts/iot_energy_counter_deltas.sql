{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/04_analytics.sql iot_analytics.v_energy_counter_deltas
WITH reading AS (
    SELECT s.*,count(*) OVER (PARTITION BY channel_id,observed_at) AS time_count
    FROM {{ ref('iot_canonical_observations') }} s
    WHERE s.metric_code IN ('energy_imported_total','energy_exported_total')
), series AS (
    SELECT reading.*,lag(observed_at) OVER w AS start_at,lag(value_numeric) OVER w AS previous_value,
           lag(channel_source_id) OVER w AS previous_source,lag(quality) OVER w AS previous_quality,
           lag(time_count) OVER w AS previous_time_count
    FROM reading
    WINDOW w AS (PARTITION BY channel_id ORDER BY observed_at,id)
), quality AS (
    SELECT series.*,
           CASE WHEN start_at IS NULL THEN 'initial'
                WHEN quality<>'valid' OR previous_quality<>'valid' THEN 'unavailable'
                WHEN previous_source<>channel_source_id THEN 'source_change'
                WHEN observed_at<=start_at OR time_count>1 OR previous_time_count>1 THEN 'same_timestamp'
                WHEN value_numeric<previous_value THEN 'counter_reset'
                WHEN observed_at-start_at>interval '1 hour' THEN 'gap'
                ELSE 'valid' END AS delta_quality
    FROM series
)
SELECT id,channel_id,device_id,metric_code,start_at,observed_at AS end_at,delta_quality,
       CASE WHEN delta_quality='valid' THEN value_numeric-previous_value END AS delta_kwh
FROM quality
