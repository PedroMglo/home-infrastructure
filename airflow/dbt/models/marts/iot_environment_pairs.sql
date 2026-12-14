{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/04_analytics.sql iot_analytics.v_environment_pairs
SELECT t.device_id,t.location_id,t.observed_at,t.value_numeric AS temperature_celsius,
       r.value_numeric AS humidity_pct,r.observed_at AS humidity_at,
       ln(r.value_numeric/100)+17.625*t.value_numeric/(243.04+t.value_numeric) AS gamma
FROM {{ ref('iot_canonical_observations') }} t
CROSS JOIN LATERAL (
    SELECT h.quality,h.value_numeric,h.observed_at
    FROM {{ ref('iot_canonical_observations') }} h
    WHERE h.device_id=t.device_id AND h.location_id=t.location_id AND h.metric_code='humidity'
      AND h.observed_at BETWEEN t.observed_at-interval '10 minutes' AND t.observed_at
    ORDER BY h.observed_at DESC,h.id DESC LIMIT 1
) r
WHERE t.metric_code='temperature' AND t.quality='valid' AND t.value_numeric BETWEEN -40 AND 50
  AND r.quality='valid' AND r.value_numeric>0
