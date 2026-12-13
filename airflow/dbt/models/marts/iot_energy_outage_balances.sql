{{ config(materialized='view', schema='casa_migration_marts', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/15_energy_outage_balances.sql iot_analytics.v_energy_outage_balances
WITH brackets AS (
    SELECT w.prior_run_id,w.resumed_run_id,w.candidate_window,w.start_is_estimated,
           c.device_id,d.name AS device_name,c.id AS channel_id,c.metric_code,
           s.id AS channel_source_id,s.source_code,s.canonical,
           b.observed_at AS previous_at,b.value_numeric AS previous_kwh,
           a.observed_at AS next_at,a.value_numeric AS next_kwh
    FROM {{ ref('int_iot_recorder_restart_windows') }} w
    CROSS JOIN {{ ref('stg_catalog_iot_channels') }} c
    JOIN {{ ref('stg_catalog_iot_devices') }} d ON d.id=c.device_id
    LEFT JOIN {{ ref('stg_catalog_iot_channel_sources') }} s ON s.channel_id=c.id AND s.valid_during && w.candidate_window
    LEFT JOIN LATERAL (
        SELECT o.observed_at,o.value_numeric
        FROM {{ ref('stg_iot_observations') }} o
        WHERE o.channel_source_id=s.id AND o.quality='valid' AND s.valid_during @> o.observed_at
          AND o.observed_at<=lower(w.candidate_window)
        ORDER BY o.observed_at DESC,o.id DESC LIMIT 1
    ) b ON true
    LEFT JOIN LATERAL (
        SELECT o.observed_at,o.value_numeric
        FROM {{ ref('stg_iot_observations') }} o
        WHERE o.channel_source_id=s.id AND o.quality='valid' AND s.valid_during @> o.observed_at
          AND o.observed_at>=upper(w.candidate_window)
        ORDER BY o.observed_at,o.id LIMIT 1
    ) a ON true
    WHERE c.metric_code IN ('energy_imported_total','energy_exported_total')
), assessed AS (
    SELECT b.*,review.readings_inside_window,review.had_unavailable_readings,
           CASE
               WHEN b.previous_at IS NULL OR b.next_at IS NULL THEN 'missing_anchor'
               WHEN review.ambiguous THEN 'ambiguous_timestamps'
               WHEN review.decreased THEN 'counter_decreased'
               ELSE 'observed_difference'
           END AS balance_quality
    FROM brackets b
    CROSS JOIN LATERAL (
        SELECT count(*) FILTER (WHERE b.candidate_window @> r.observed_at AND r.quality='valid')
                   AS readings_inside_window,
               bool_or(r.value_numeric<r.previous_maximum) AS decreased,
               bool_or(r.valid_readings_at_time>1) AS ambiguous,
               coalesce(bool_or(r.quality<>'valid'),false) AS had_unavailable_readings
        FROM (
            SELECT o.observed_at,o.quality,o.value_numeric,
                   max(o.value_numeric) OVER (
                       ORDER BY o.observed_at,o.id ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
                   ) AS previous_maximum,
                   count(*) FILTER (WHERE o.quality='valid') OVER (PARTITION BY o.observed_at)
                       AS valid_readings_at_time
            FROM {{ ref('stg_iot_observations') }} o
            WHERE o.channel_source_id=b.channel_source_id
              AND o.observed_at BETWEEN b.previous_at AND b.next_at
        ) r
    ) review
)
SELECT DISTINCT ON (resumed_run_id,channel_id)
       prior_run_id,resumed_run_id,candidate_window,start_is_estimated,
       device_id,device_name,channel_id,metric_code,channel_source_id,source_code,
       previous_at,next_at,previous_kwh,next_kwh,readings_inside_window,had_unavailable_readings,balance_quality,
       CASE WHEN balance_quality='observed_difference' THEN next_kwh-previous_kwh END AS observed_delta_kwh
FROM assessed
ORDER BY resumed_run_id,channel_id,
         CASE balance_quality WHEN 'observed_difference' THEN 0
              WHEN 'missing_anchor' THEN 2 ELSE 1 END,
         next_at-previous_at NULLS LAST,canonical DESC NULLS LAST,channel_source_id
