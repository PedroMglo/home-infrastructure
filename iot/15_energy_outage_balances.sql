CREATE VIEW iot_analytics.v_energy_outage_balances AS
WITH brackets AS (
    SELECT w.prior_run_id,w.resumed_run_id,w.candidate_window,w.start_is_estimated,
           c.device_id,d.name AS device_name,c.id AS channel_id,c.metric_code,
           s.id AS channel_source_id,s.source_code,s.canonical,
           b.observed_at AS previous_at,b.value_numeric AS previous_kwh,
           a.observed_at AS next_at,a.value_numeric AS next_kwh
    FROM iot_raw.recorder_restart_windows w
    CROSS JOIN iot.channels c
    JOIN iot.devices d ON d.id=c.device_id
    LEFT JOIN iot.channel_sources s ON s.channel_id=c.id AND s.valid_during && w.candidate_window
    LEFT JOIN LATERAL (
        SELECT o.observed_at,o.value_numeric
        FROM iot.observations o
        WHERE o.channel_source_id=s.id AND s.valid_during @> o.observed_at
          AND o.observed_at<=lower(w.candidate_window)
        ORDER BY o.observed_at DESC,o.id DESC LIMIT 1
    ) b ON true
    LEFT JOIN LATERAL (
        SELECT o.observed_at,o.value_numeric
        FROM iot.observations o
        WHERE o.channel_source_id=s.id AND s.valid_during @> o.observed_at
          AND o.observed_at>=upper(w.candidate_window)
        ORDER BY o.observed_at,o.id LIMIT 1
    ) a ON true
    WHERE c.metric_code IN ('energy_imported_total','energy_exported_total')
), assessed AS (
    SELECT b.*,review.readings_inside_window,
           CASE
               WHEN b.previous_at IS NULL OR b.next_at IS NULL THEN 'missing_anchor'
               WHEN review.decreased THEN 'counter_decreased'
               WHEN review.interrupted THEN 'unavailable_or_ambiguous'
               ELSE 'observed_difference'
           END AS balance_quality
    FROM brackets b
    CROSS JOIN LATERAL (
        SELECT count(*) FILTER (WHERE b.candidate_window @> r.observed_at) AS readings_inside_window,
               bool_or(r.value_numeric<r.previous_value) AS decreased,
               bool_or(r.quality<>'valid' OR r.readings_at_time>1) AS interrupted
        FROM (
            SELECT o.observed_at,o.quality,o.value_numeric,
                   lag(o.value_numeric) OVER (ORDER BY o.observed_at,o.id) AS previous_value,
                   count(*) OVER (PARTITION BY o.observed_at) AS readings_at_time
            FROM iot.observations o
            WHERE o.channel_source_id=b.channel_source_id
              AND o.observed_at BETWEEN b.previous_at AND b.next_at
        ) r
    ) review
)
SELECT DISTINCT ON (resumed_run_id,channel_id)
       prior_run_id,resumed_run_id,candidate_window,start_is_estimated,
       device_id,device_name,channel_id,metric_code,channel_source_id,source_code,
       previous_at,next_at,previous_kwh,next_kwh,readings_inside_window,balance_quality,
       CASE WHEN balance_quality='observed_difference' THEN next_kwh-previous_kwh END AS observed_delta_kwh
FROM assessed
ORDER BY resumed_run_id,channel_id,
         CASE balance_quality WHEN 'observed_difference' THEN 0
              WHEN 'missing_anchor' THEN 2 ELSE 1 END,
         next_at-previous_at NULLS LAST,canonical DESC NULLS LAST,channel_source_id;

COMMENT ON VIEW iot_analytics.v_energy_outage_balances IS
'Observed counter differences between actual same-source readings bracketing a Recorder interruption. Bounds can exceed the outage. Hidden resets cannot be ruled out. Never sum these potentially overlapping balances into hourly or daily consumption.';
