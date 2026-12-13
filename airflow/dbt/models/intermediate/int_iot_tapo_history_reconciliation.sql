{{ config(materialized='view', schema='casa_migration_intermediate', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/16_tapo_connectivity_windows.sql iot_raw.tapo_history_reconciliation
WITH typed AS (
    SELECT r.id, r.record, r.record->>'kind' AS kind, r.record->>'metric' AS metric,
           CASE WHEN (r.record->>'observed_at') ~ 'Z$'
                     AND pg_input_is_valid(r.record->>'observed_at','timestamptz')
                THEN (r.record->>'observed_at')::timestamptz END AS period_start,
           CASE WHEN (r.record->>'end_at') ~ 'Z$'
                     AND pg_input_is_valid(r.record->>'end_at','timestamptz')
                THEN (r.record->>'end_at')::timestamptz END AS period_end,
           CASE WHEN jsonb_typeof(r.record->'value') = 'number' THEN (r.record->>'value')::numeric END AS mean
    FROM {{ ref('stg_iot_tapo_history_receipts') }} r
), associated AS (
    SELECT t.*, s.id AS channel_source_id, c.id AS channel_id,
           c.device_id, s.raw_unit, mt.minimum, mt.maximum
    FROM typed t
    LEFT JOIN {{ ref('stg_catalog_iot_source_addresses') }} a ON a.source_code = 'tapo-history-home'
         AND a.technical_key = (t.record->>'device_key') || '/' || t.metric
    LEFT JOIN {{ ref('stg_catalog_iot_channel_sources') }} s ON s.address_id = a.id
         AND s.valid_during @> CASE WHEN t.period_start < t.period_end
                                    THEN tstzrange(t.period_start,t.period_end,'[)') END
    LEFT JOIN {{ ref('stg_catalog_iot_channels') }} c ON c.id = s.channel_id
    LEFT JOIN {{ ref('stg_catalog_iot_devices') }} d ON d.id = c.device_id
    LEFT JOIN {{ ref('stg_catalog_iot_device_models') }} dm ON dm.id = d.model_id AND dm.model = t.record->>'model'
    LEFT JOIN {{ ref('stg_catalog_iot_metric_types') }} mt ON mt.code = c.metric_code AND dm.id IS NOT NULL
)
SELECT a.id, a.record, a.kind, a.metric, a.period_start, a.period_end, a.mean, a.channel_source_id, a.channel_id,
       CASE
           WHEN a.kind = 'coverage' THEN 'coverage'
           WHEN a.channel_id IS NULL THEN 'raw_only'
           WHEN a.kind IS DISTINCT FROM 'interval' OR a.minimum IS NULL
             OR a.period_start IS NULL OR a.period_end IS NULL
             OR a.period_end <> a.period_start + interval '15 minutes'
             OR a.record->'resolution_seconds' IS DISTINCT FROM '900'::jsonb
             OR a.record->>'unit' IS DISTINCT FROM a.raw_unit
             OR a.mean IS NULL OR a.mean < a.minimum OR a.mean > a.maximum THEN 'invalid_mean'
           WHEN EXISTS (SELECT 1 FROM {{ ref('iot_canonical_observations') }} live
                        WHERE live.channel_id = a.channel_id AND live.quality = 'valid'
                          AND live.observed_at >= a.period_start AND live.observed_at < a.period_end)
             THEN 'live_preferred'
           WHEN NOT EXISTS (SELECT 1 FROM {{ ref('int_iot_recorder_restart_windows') }} w
                            WHERE NOT w.start_is_estimated
                              AND w.candidate_window @> tstzrange(a.period_start,a.period_end,'[)'))
               AND NOT EXISTS (SELECT 1 FROM {{ ref('iot_connectivity_outages') }} gap
                               WHERE gap.device_id=a.device_id
                                 AND gap.period_start<=a.period_start
                                 AND gap.period_end>=a.period_end)
             THEN 'outside_confirmed_gap'
           ELSE 'eligible_mean'
       END AS disposition
FROM associated a
