{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/12_tapo_history_reconciliation.sql iot_analytics.v_tapo_history_gap_means
SELECT a.* FROM {{ ref('iot_observation_aggregates') }} a
JOIN {{ ref('stg_iot_records') }} r ON r.id = a.source_record_id AND r.source_code = 'tapo-history-home'
JOIN {{ ref('int_iot_tapo_history_reconciliation') }} c ON c.id = r.event_key AND c.disposition = 'eligible_mean'
