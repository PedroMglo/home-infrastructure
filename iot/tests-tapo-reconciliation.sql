BEGIN;

INSERT INTO recorder_live.recorder_runs (run_id,start,"end",closed_incorrect) VALUES
    (1,'2026-12-12 03:00Z','2026-12-12 04:00Z',false),
    (2,'2026-12-12 05:00Z',NULL,false);

INSERT INTO iot_raw.tapo_history_receipts (id,record)
SELECT f.id, jsonb_build_object('kind','interval','metric','humidity','model','T315',
    'device_key','fixture-env','unit','%','resolution_seconds',900,'value',f.value,
    'observed_at',f.start_at,'end_at',f.end_at)
FROM (VALUES
    ('eligible','2026-12-12T04:00:00Z','2026-12-12T04:15:00Z',0),
    ('covered','2026-12-12T04:15:00Z','2026-12-12T04:30:00Z',61),
    ('outside','2026-12-12T03:45:00Z','2026-12-12T04:00:00Z',61),
    ('invalid','2026-12-12T04:30:00Z','2026-12-12T04:45:00Z',101)
) f(id,start_at,end_at,value);
INSERT INTO iot_raw.tapo_history_receipts VALUES ('coverage','{"kind":"coverage","status":"partial"}');

CREATE FUNCTION pg_temp.add_live(at_time timestamptz, key text) RETURNS void LANGUAGE sql AS $$
    WITH r AS (
        INSERT INTO iot_raw.records (source_code,kind,event_key,event_at,payload)
        VALUES ('ha-home','state',key,at_time,'{}') RETURNING id
    )
    INSERT INTO iot.observations (channel_id,channel_source_id,source_code,metric_code,value_kind,aggregation,
        source_record_id,observed_at,time_basis,value_numeric,quality)
    SELECT c.id,s.id,s.source_code,c.metric_code,'numeric','gauge',r.id,at_time,'source',65,'valid'
    FROM r CROSS JOIN iot.channel_sources s JOIN iot.channels c ON c.id=s.channel_id
    JOIN iot.devices d ON d.id=c.device_id
    WHERE s.source_code='ha-home' AND d.inventory_key='fixture-env' AND c.metric_code='humidity';
$$;

SELECT pg_temp.add_live('2026-12-12 04:22Z','fixture/live-first');

DO $test$
BEGIN
    IF (SELECT count(*) FROM iot_raw.tapo_history_reconciliation) <> 5
       OR (SELECT count(DISTINCT disposition) FROM iot_raw.tapo_history_reconciliation) <> 5
       OR (SELECT disposition FROM iot_raw.tapo_history_reconciliation WHERE id='covered') <> 'live_preferred'
       OR (SELECT disposition FROM iot_raw.tapo_history_reconciliation WHERE id='coverage') <> 'coverage'
       OR (SELECT disposition FROM iot_raw.tapo_history_reconciliation WHERE id='invalid') <> 'invalid_mean' THEN
        RAISE EXCEPTION 'fixture reconciliation gave unexpected classifications';
    END IF;
    IF iot_raw.reconcile_tapo_history_means() <> 1 THEN
        RAISE EXCEPTION 'reconciliation did not import the one eligible mean';
    END IF;
    IF iot_raw.reconcile_tapo_history_means() <> 0 OR NOT EXISTS (
        SELECT FROM iot_analytics.v_tapo_history_gap_means WHERE value_numeric=0 AND resolution_seconds=900
    ) THEN
        RAISE EXCEPTION 'reconciliation duplicated or lost the mean';
    END IF;
    PERFORM pg_temp.add_live('2026-12-12 04:05Z','fixture/live-late');
    IF EXISTS (SELECT FROM iot_analytics.v_tapo_history_gap_means)
       OR (SELECT count(*) FROM iot.observation_aggregates) <> 1 THEN
        RAISE EXCEPTION 'late live value either lost precedence or erased the historical aggregate';
    END IF;
END
$test$;

ROLLBACK;
