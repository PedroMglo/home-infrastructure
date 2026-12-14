{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/04_analytics.sql iot_analytics.v_water_leak_events
WITH series AS (
    SELECT o.*,lag(value_boolean) OVER w AS previous_state,lag(quality) OVER w AS previous_quality
    FROM {{ ref('iot_canonical_observations') }} o WHERE metric_code='water_leak'
    WINDOW w AS (PARTITION BY channel_id ORDER BY observed_at,id)
)
SELECT device_id,device_name,location_id,observed_at,previous_state,previous_quality,source_record_id
FROM series WHERE quality='valid' AND value_boolean AND previous_state IS DISTINCT FROM true
