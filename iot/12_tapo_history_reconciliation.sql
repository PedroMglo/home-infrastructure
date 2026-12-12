INSERT INTO iot_raw.sources (code, protocol, description)
VALUES ('tapo-history-home', 'tapo', 'Histórico local Tapo recebido através da PIF');

INSERT INTO iot.source_addresses (source_code, technical_key)
SELECT 'tapo-history-home', d.inventory_key || '/' || c.metric_code
FROM iot.channels c JOIN iot.devices d ON d.id = c.device_id
JOIN iot.device_models m ON m.id = d.model_id
WHERE m.manufacturer = 'TP-Link' AND m.model IN ('T310','T315')
  AND c.metric_code IN ('temperature','humidity') AND c.label = 'primary';

INSERT INTO iot.channel_sources (channel_id, address_id, source_code, valid_during, raw_unit, canonical)
SELECT c.id, a.id, a.source_code, tstzrange(NULL,NULL,'[)'),
       CASE c.metric_code WHEN 'temperature' THEN 'celsius' ELSE '%' END, false
FROM iot.source_addresses a
JOIN iot.devices d ON split_part(a.technical_key,'/',1) = d.inventory_key
JOIN iot.channels c ON c.device_id = d.id AND c.metric_code = split_part(a.technical_key,'/',2)
WHERE a.source_code = 'tapo-history-home' AND c.label = 'primary';

CREATE VIEW iot_raw.tapo_history_reconciliation AS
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
             THEN 'outside_confirmed_gap'
           ELSE 'eligible_mean'
       END AS disposition
FROM associated a;

CREATE FUNCTION iot_raw.reconcile_tapo_history_means() RETURNS integer LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog, pg_temp AS $$
DECLARE inserted_count integer;
BEGIN
    PERFORM pg_advisory_xact_lock(932507, 3);
    INSERT INTO iot_raw.records (source_code, kind, event_key, event_at, source_event_at, payload)
    SELECT 'tapo-history-home', 'statistic', c.id, c.period_start, c.period_start, c.record
    FROM iot_raw.tapo_history_reconciliation c WHERE c.disposition = 'eligible_mean'
    ON CONFLICT (source_code,kind,event_key) DO NOTHING;

    INSERT INTO iot.observation_aggregates (channel_id, channel_source_id, source_code, source_record_id,
        statistic, period_start, period_end, value_numeric, quality)
    SELECT c.channel_id, c.channel_source_id, 'tapo-history-home', r.id,
           'mean', c.period_start, c.period_end, c.mean, 'valid'
    FROM iot_raw.tapo_history_reconciliation c
    JOIN iot_raw.records r ON r.source_code = 'tapo-history-home' AND r.kind = 'statistic'
        AND r.event_key = c.id AND r.payload = c.record
    WHERE c.disposition = 'eligible_mean'
    ON CONFLICT (channel_source_id,statistic,period_start,period_end) DO NOTHING;
    GET DIAGNOSTICS inserted_count = ROW_COUNT;
    RETURN inserted_count;
END
$$;
REVOKE ALL ON FUNCTION iot_raw.reconcile_tapo_history_means() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION iot_raw.reconcile_tapo_history_means() TO casa_iot_runtime;

CREATE VIEW iot_analytics.v_tapo_history_gap_means AS
SELECT a.* FROM iot_analytics.v_observation_aggregates a
JOIN iot_raw.records r ON r.id = a.source_record_id AND r.source_code = 'tapo-history-home'
JOIN iot_raw.tapo_history_reconciliation c ON c.id = r.event_key AND c.disposition = 'eligible_mean';
