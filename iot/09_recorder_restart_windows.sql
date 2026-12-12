CREATE OR REPLACE VIEW iot_raw.recorder_restart_windows AS
WITH runs AS (
    SELECT run_id AS resumed_run_id, start AS resumed_at,
           lag(run_id) OVER timeline AS prior_run_id,
           lag(start) OVER timeline AS prior_started_at,
           lag("end") OVER timeline AS prior_ended_at,
           lag(closed_incorrect) OVER timeline AS prior_closed_incorrect
    FROM recorder_live.recorder_runs
    WINDOW timeline AS (ORDER BY start, run_id)
)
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
    FROM iot_raw.records r
    WHERE runs.prior_closed_incorrect AND r.source_code = 'ha-home' AND r.kind = 'state'
      AND r.event_key LIKE 'postgres/%'
      AND r.event_at >= runs.prior_started_at AND r.event_at < runs.resumed_at
) last_state ON true
WHERE prior_run_id IS NOT NULL AND prior_started_at < resumed_at
  AND (prior_closed_incorrect OR prior_ended_at < resumed_at);
