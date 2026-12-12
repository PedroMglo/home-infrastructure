CREATE TABLE iot_raw.tapo_connectivity_outages (
    window_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    device_id bigint NOT NULL REFERENCES iot.devices,
    recorder_run_id bigint NOT NULL,
    unavailable_observation_id bigint NOT NULL REFERENCES iot.observations,
    resumed_observation_id bigint NOT NULL UNIQUE REFERENCES iot.observations,
    period_start timestamptz NOT NULL,
    period_end timestamptz NOT NULL,
    CHECK (period_start < period_end)
);

CREATE INDEX iot_raw_records_ha_poll ON iot_raw.records(run_id)
    WHERE source_code='ha-home' AND kind='state';

CREATE VIEW iot_raw.tapo_connectivity_windows AS
SELECT outage.window_id,device.inventory_key AS device_key,outage.period_start,outage.period_end
FROM iot_raw.tapo_connectivity_outages outage
JOIN iot.devices device ON device.id=outage.device_id;

CREATE FUNCTION iot_raw.capture_tapo_connectivity_windows() RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE
    count_new integer;
BEGIN
    WITH monitored AS (
        SELECT ch.device_id,source.id AS channel_source_id
        FROM iot.channels ch
        JOIN iot.devices device ON device.id=ch.device_id
        JOIN iot.device_models model ON model.id=device.model_id AND model.manufacturer='TP-Link'
        JOIN iot.channel_sources source ON source.channel_id=ch.id
        WHERE source.source_code='ha-home' AND source.canonical
          AND ch.metric_code=CASE
                WHEN model.model IN ('T310','T315') THEN 'humidity'
                WHEN model.model='T300' THEN 'water_leak'
                WHEN model.model='P110' THEN 'active_power'
              END
    ), changed AS (
        SELECT o.*
        FROM iot_raw.checkpoints w
        JOIN iot_raw.records raw ON raw.run_id=w.run_id AND raw.source_code='ha-home' AND raw.kind='state'
        JOIN iot.observations o ON o.source_record_id=raw.id
        JOIN monitored stream ON stream.channel_source_id=o.channel_source_id
        WHERE w.name='home_assistant'
    ), candidates AS (
        SELECT id FROM changed WHERE quality='valid'
        UNION
        -- An older unavailable event can reach PostgreSQL after the valid event that closes its window.
        SELECT following.id
        FROM changed sample
        CROSS JOIN LATERAL (
            SELECT o.id,o.quality
            FROM iot.observations o
            WHERE o.channel_source_id=sample.channel_source_id AND o.quality<>'unavailable'
              AND (o.observed_at,o.id)>(sample.observed_at,sample.id)
            ORDER BY o.observed_at,o.id LIMIT 1
        ) following
        WHERE sample.quality='unavailable' AND following.quality='valid'
    )
    INSERT INTO iot_raw.tapo_connectivity_outages
        (device_id,recorder_run_id,unavailable_observation_id,resumed_observation_id,period_start,period_end)
    SELECT stream.device_id,session.run_id,opening.id,resumed.id,opening.observed_at,resumed.observed_at
    FROM candidates
    JOIN iot.observations resumed USING (id)
    JOIN monitored stream ON stream.channel_source_id=resumed.channel_source_id
    CROSS JOIN LATERAL (
        SELECT run_id,start,"end"
        FROM recorder_live.recorder_runs
        WHERE start<=resumed.observed_at
        ORDER BY start DESC,run_id DESC LIMIT 1
    ) session
    CROSS JOIN LATERAL (
        SELECT o.id,o.observed_at,o.quality
        FROM iot.observations o
        WHERE o.channel_source_id=resumed.channel_source_id AND o.observed_at>=session.start
          AND (o.observed_at,o.id)<(resumed.observed_at,resumed.id)
        ORDER BY o.observed_at DESC,o.id DESC LIMIT 1
    ) previous
    CROSS JOIN LATERAL (
        SELECT o.observed_at,o.id,o.quality
        FROM iot.observations o
        WHERE o.channel_source_id=resumed.channel_source_id AND o.observed_at>=session.start
          AND (o.observed_at,o.id)<(previous.observed_at,previous.id) AND o.quality<>'unavailable'
        ORDER BY o.observed_at DESC,o.id DESC LIMIT 1
    ) healthy
    CROSS JOIN LATERAL (
        SELECT o.id,o.observed_at
        FROM iot.observations o
        WHERE o.channel_source_id=resumed.channel_source_id AND o.quality='unavailable'
          AND (o.observed_at,o.id)>(healthy.observed_at,healthy.id) AND o.observed_at<resumed.observed_at
        ORDER BY o.observed_at,o.id LIMIT 1
    ) opening
    WHERE previous.quality='unavailable' AND healthy.quality='valid'
      AND (session."end" IS NULL OR resumed.observed_at<session."end")
    ON CONFLICT (resumed_observation_id) DO NOTHING;
    GET DIAGNOSTICS count_new=ROW_COUNT;
    RETURN count_new;
END
$$;

REVOKE ALL ON FUNCTION iot_raw.capture_tapo_connectivity_windows() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION iot_raw.capture_tapo_connectivity_windows() TO casa_iot_runtime;

CREATE OR REPLACE VIEW iot_raw.tapo_history_reconciliation AS
WITH typed AS (
    SELECT r.id, r.record, r.record->>'kind' AS kind, r.record->>'metric' AS metric,
           CASE WHEN (r.record->>'observed_at') ~ 'Z$'
                     AND pg_input_is_valid(r.record->>'observed_at','timestamptz')
                THEN (r.record->>'observed_at')::timestamptz END AS period_start,
           CASE WHEN (r.record->>'end_at') ~ 'Z$'
                     AND pg_input_is_valid(r.record->>'end_at','timestamptz')
                THEN (r.record->>'end_at')::timestamptz END AS period_end,
           CASE WHEN jsonb_typeof(r.record->'value') = 'number' THEN (r.record->>'value')::numeric END AS mean
    FROM iot_raw.tapo_history_receipts r
), associated AS (
    SELECT t.*, s.id AS channel_source_id, c.id AS channel_id,
           c.device_id, s.raw_unit, mt.minimum, mt.maximum
    FROM typed t
    LEFT JOIN iot.source_addresses a ON a.source_code = 'tapo-history-home'
         AND a.technical_key = (t.record->>'device_key') || '/' || t.metric
    LEFT JOIN iot.channel_sources s ON s.address_id = a.id
         AND s.valid_during @> CASE WHEN t.period_start < t.period_end
                                    THEN tstzrange(t.period_start,t.period_end,'[)') END
    LEFT JOIN iot.channels c ON c.id = s.channel_id
    LEFT JOIN iot.devices d ON d.id = c.device_id
    LEFT JOIN iot.device_models dm ON dm.id = d.model_id AND dm.model = t.record->>'model'
    LEFT JOIN iot.metric_types mt ON mt.code = c.metric_code AND dm.id IS NOT NULL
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
           WHEN EXISTS (SELECT 1 FROM iot_analytics.v_canonical_observations live
                        WHERE live.channel_id = a.channel_id AND live.quality = 'valid'
                          AND live.observed_at >= a.period_start AND live.observed_at < a.period_end)
             THEN 'live_preferred'
           WHEN NOT EXISTS (SELECT 1 FROM iot_raw.recorder_restart_windows w
                            WHERE NOT w.start_is_estimated
                              AND w.candidate_window @> tstzrange(a.period_start,a.period_end,'[)'))
               AND NOT EXISTS (SELECT 1 FROM iot_raw.tapo_connectivity_outages gap
                               WHERE gap.device_id=a.device_id
                                 AND gap.period_start<=a.period_start
                                 AND gap.period_end>=a.period_end)
             THEN 'outside_confirmed_gap'
           ELSE 'eligible_mean'
       END AS disposition
FROM associated a;
