{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/04_analytics.sql iot_analytics.v_device_current_state
SELECT d.id AS device_id,d.name AS device_name,c.id AS channel_id,m.code AS metric_code,m.unit,
       latest.observed_at,latest.quality,latest.value_numeric,latest.value_boolean,latest.value_text,
       good.observed_at AS last_valid_at,good.value_numeric AS last_valid_numeric,
       good.value_boolean AS last_valid_boolean,good.value_text AS last_valid_text
FROM {{ ref('stg_catalog_iot_channels') }} c JOIN {{ ref('stg_catalog_iot_devices') }} d ON d.id=c.device_id JOIN {{ ref('stg_catalog_iot_metric_types') }} m ON m.code=c.metric_code
LEFT JOIN LATERAL (
    SELECT o.* FROM {{ ref('stg_iot_observations') }} o JOIN {{ ref('stg_catalog_iot_channel_sources') }} s ON s.id=o.channel_source_id
    WHERE o.channel_id=c.id AND s.canonical AND s.valid_during @> o.observed_at
    ORDER BY observed_at DESC,o.id DESC LIMIT 1
) latest ON true
LEFT JOIN LATERAL (
    SELECT o.* FROM {{ ref('stg_iot_observations') }} o JOIN {{ ref('stg_catalog_iot_channel_sources') }} s ON s.id=o.channel_source_id
    WHERE o.channel_id=c.id AND o.quality='valid' AND s.canonical AND s.valid_during @> o.observed_at
    ORDER BY observed_at DESC,o.id DESC LIMIT 1
) good ON true
