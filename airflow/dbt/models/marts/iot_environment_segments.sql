{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/04_analytics.sql iot_analytics.v_environment_segments
WITH ordered AS (
    SELECT s.*, lead(s.observed_at) OVER (PARTITION BY s.channel_id ORDER BY s.observed_at,s.id) AS next_at,
           upper(src.valid_during) AS source_until
    FROM {{ ref('iot_canonical_observations') }} s JOIN {{ ref('stg_catalog_iot_channel_sources') }} src ON src.id=s.channel_source_id
    WHERE s.metric_code IN ('temperature','humidity')
), bounded AS (
    SELECT s.device_id,s.metric_code,s.unit,s.value_numeric,l.location_id,
           greatest(s.observed_at,lower(l.valid_during)) AS start_at,
           least(s.next_at,s.observed_at+interval '2 hours',upper(l.valid_during),s.source_until) AS end_at
    FROM ordered s JOIN {{ ref('stg_catalog_iot_device_location_history') }} l ON l.device_id=s.device_id
       AND l.valid_during && tstzrange(s.observed_at,least(s.next_at,s.observed_at+interval '2 hours'),'[)')
    WHERE s.quality='valid' AND s.next_at IS NOT NULL AND s.next_at>s.observed_at
)
SELECT * FROM bounded WHERE end_at>start_at
