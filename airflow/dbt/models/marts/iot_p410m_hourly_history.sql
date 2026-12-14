{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/17_p410m_hourly_history.sql iot_analytics.v_p410m_hourly_history
WITH typed AS (
    SELECT r.id AS receipt_id,r.record,
           CASE r.record->>'metric' WHEN 'energy_import' THEN 'energy_imported_period'
                                    WHEN 'energy_export' THEN 'energy_exported_period' END AS metric_code,
           CASE WHEN (r.record->>'observed_at') ~ 'Z$'
                     AND pg_input_is_valid(r.record->>'observed_at','timestamptz')
                THEN (r.record->>'observed_at')::timestamptz END AS period_start,
           CASE WHEN (r.record->>'end_at') ~ 'Z$'
                     AND pg_input_is_valid(r.record->>'end_at','timestamptz')
                THEN (r.record->>'end_at')::timestamptz END AS period_end,
           CASE WHEN jsonb_typeof(r.record->'value')='number'
                THEN (r.record->>'value')::numeric END AS energy_wh
    FROM {{ ref('stg_iot_tapo_history_receipts') }} r
    WHERE r.record->>'model'='P410M' AND r.record->>'kind'='interval'
      AND r.record->>'unit'='Wh' AND r.record->'resolution_seconds'='3600'::jsonb
      AND r.record->'value' = r.record#>'{source_payload,native_value}'
      AND r.record#>>'{source_payload,field}' = CASE r.record->>'metric'
            WHEN 'energy_import' THEN 'data' WHEN 'energy_export' THEN 'charge_data' END
)
SELECT t.receipt_id,d.id AS device_id,c.id AS channel_id,t.metric_code,
       t.period_start,t.period_end,3600 AS resolution_seconds,
       t.energy_wh,t.energy_wh/1000 AS energy_kwh,
       CASE WHEN t.energy_wh IS NULL THEN 'missing' ELSE 'reported' END AS source_quality
FROM typed t
JOIN {{ ref('stg_catalog_iot_devices') }} d ON d.inventory_key=t.record->>'device_key'
JOIN {{ ref('stg_catalog_iot_device_models') }} m ON m.id=d.model_id AND (m.manufacturer,m.model)=('TP-Link','P410M')
JOIN {{ ref('stg_catalog_iot_channels') }} c ON c.device_id=d.id AND c.metric_code=t.metric_code AND c.label='primary'
WHERE t.period_start=date_trunc('hour',t.period_start,'UTC')
  AND t.period_end=t.period_start+interval '1 hour'
  AND (t.record->'value'='null'::jsonb OR (t.energy_wh>=0 AND t.energy_wh=trunc(t.energy_wh)))
