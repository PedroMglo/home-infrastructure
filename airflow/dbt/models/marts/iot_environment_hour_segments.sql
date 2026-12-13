{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/04_analytics.sql iot_analytics.v_environment_hour_segments
SELECT s.location_id,s.device_id,s.metric_code,s.unit,g.bucket_start,s.value_numeric,
       extract(epoch FROM least(s.end_at,g.bucket_start+interval '1 hour')-greatest(s.start_at,g.bucket_start)) AS seconds
FROM {{ ref('iot_environment_segments') }} s
CROSS JOIN LATERAL generate_series(date_trunc('hour',s.start_at,'UTC'),date_trunc('hour',s.end_at,'UTC'),
    interval '1 hour','UTC') g(bucket_start)
WHERE s.end_at>g.bucket_start
