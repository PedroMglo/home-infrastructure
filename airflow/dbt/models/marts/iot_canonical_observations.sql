{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/04_analytics.sql iot_analytics.v_canonical_observations
SELECT o.*, d.id AS device_id, d.name AS device_name, m.unit, loc.location_id
FROM {{ ref('stg_iot_observations') }} o JOIN {{ ref('stg_catalog_iot_channel_sources') }} src ON src.id=o.channel_source_id
JOIN {{ ref('stg_catalog_iot_channels') }} c ON c.id=o.channel_id JOIN {{ ref('stg_catalog_iot_devices') }} d ON d.id=c.device_id
JOIN {{ ref('stg_catalog_iot_metric_types') }} m ON m.code=o.metric_code
LEFT JOIN {{ ref('stg_catalog_iot_device_location_history') }} loc ON loc.device_id=d.id AND loc.valid_during @> o.observed_at
WHERE src.canonical AND src.valid_during @> o.observed_at
