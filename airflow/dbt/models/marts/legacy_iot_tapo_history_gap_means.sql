{{ config(materialized='view', schema='casa_migration_marts', tags=['migration', 'legacy_iot']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/12_tapo_history_reconciliation.sql iot_analytics.v_tapo_history_gap_means
SELECT a.* FROM {{ ref('legacy_iot_observation_aggregates') }} a
JOIN {{ ref('stg_legacy_iot_raw_records') }} r ON r.id = a.source_record_id AND r.source_code = 'tapo-history-home'
JOIN {{ ref('int_legacy_tapo_history_reconciliation') }} c ON c.id = r.event_key AND c.disposition = 'eligible_mean'
