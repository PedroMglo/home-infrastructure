{{ config(materialized='view', schema='casa_migration_intermediate', enabled=var('enable_iot_composition', false), tags=['iot_composition']) }}
-- Parity source: dev d3839d0e4df3f7f56886d393c89bb02f0973969b, iot/14_recorder_reviewed_windows.sql iot_raw.recorder_restart_windows
WITH runs AS (
    SELECT run_id AS resumed_run_id, start AS resumed_at,
           lag(run_id) OVER timeline AS prior_run_id,
           lag(start) OVER timeline AS prior_started_at,
           lag("end") OVER timeline AS prior_ended_at,
           lag(closed_incorrect) OVER timeline AS prior_closed_incorrect
    FROM {{ ref('stg_iot_recorder_runs') }}
    WINDOW timeline AS (ORDER BY start, run_id)
), candidates AS (
    SELECT prior_run_id, resumed_run_id,
           tstzrange(
               CASE WHEN prior_closed_incorrect THEN COALESCE(last_state.event_at, prior_started_at)
                    ELSE prior_ended_at END,
               resumed_at, '[)'
           ) AS candidate_window,
           prior_closed_incorrect AS start_is_estimated
    FROM runs
    LEFT JOIN LATERAL (
        SELECT max(r.event_at) AS event_at
        FROM {{ ref('stg_iot_records') }} r
        WHERE runs.prior_closed_incorrect AND r.source_code = 'ha-home' AND r.kind = 'state'
          AND r.event_key LIKE 'postgres/%'
          AND r.event_at >= runs.prior_started_at AND r.event_at < runs.resumed_at
    ) last_state ON true
    WHERE prior_run_id IS NOT NULL AND prior_started_at < resumed_at
      AND (prior_closed_incorrect OR prior_ended_at < resumed_at)
)
SELECT c.prior_run_id, c.resumed_run_id, COALESCE(review.confirmed_window, c.candidate_window) AS candidate_window,
       c.start_is_estimated AND review.confirmed_window IS NULL AS start_is_estimated
FROM candidates c
LEFT JOIN {{ ref('stg_catalog_iot_raw_recorder_restart_reviews') }} review ON c.start_is_estimated
    AND review.prior_run_id = c.prior_run_id AND review.resumed_run_id = c.resumed_run_id
    AND review.confirmed_window <@ c.candidate_window
