{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/10_observation_aggregates.sql iot_analytics.v_observation_aggregates
SELECT a.id, d.id AS device_id, d.name AS device_name, a.channel_id, c.metric_code, m.unit,
       a.statistic, a.period_start, a.period_end,
       extract(epoch FROM a.period_end - a.period_start) AS resolution_seconds,
       a.value_numeric, a.quality, a.source_code, a.channel_source_id, a.source_record_id, a.ingested_at
FROM {{ ref('stg_iot_observation_aggregates') }} a
JOIN {{ ref('stg_catalog_iot_channels') }} c ON c.id = a.channel_id
JOIN {{ ref('stg_catalog_iot_devices') }} d ON d.id = c.device_id
JOIN {{ ref('stg_catalog_iot_metric_types') }} m ON m.code = c.metric_code
