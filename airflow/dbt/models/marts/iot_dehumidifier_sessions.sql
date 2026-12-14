{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/04_analytics.sql iot_analytics.v_dehumidifier_sessions
WITH series AS (
    SELECT o.*,lag(value_boolean) OVER w AS previous_state,lag(quality) OVER w AS previous_quality
    FROM {{ ref('iot_canonical_observations') }} o JOIN {{ ref('stg_catalog_iot_devices') }} d ON d.id=o.device_id
    WHERE d.usage_role='dehumidifier_control' AND o.metric_code='switch_state'
    WINDOW w AS (PARTITION BY channel_id ORDER BY observed_at,o.id)
), transitions AS (
    SELECT series.*,lead(observed_at) OVER w AS end_at,lead(quality) OVER w AS end_quality
    FROM series WHERE (quality,value_boolean) IS DISTINCT FROM (previous_quality,previous_state)
    WINDOW w AS (PARTITION BY channel_id ORDER BY observed_at,id)
)
SELECT t.device_id,t.observed_at AS relay_on_at,t.end_at,t.end_quality,
       p.power_samples,p.samples_above_2_w,p.maximum_w
FROM transitions t
LEFT JOIN LATERAL (
    SELECT count(*) AS power_samples,count(*) FILTER (WHERE value_numeric>2) AS samples_above_2_w,
           max(value_numeric) AS maximum_w
    FROM {{ ref('iot_canonical_observations') }} m WHERE m.device_id=t.device_id AND m.metric_code='active_power'
       AND m.quality='valid' AND m.observed_at>=t.observed_at AND (t.end_at IS NULL OR m.observed_at<t.end_at)
) p ON true
WHERE t.quality='valid' AND t.value_boolean
