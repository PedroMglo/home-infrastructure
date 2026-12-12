BEGIN;

INSERT INTO recorder_live.recorder_runs(run_id,start,"end",closed_incorrect) VALUES
    (1,'2026-12-12 02:00Z','2026-12-12 04:00Z',false),
    (2,'2026-12-12 05:00Z',NULL,false);

CREATE FUNCTION pg_temp.add_sample(at_time timestamptz, sample_quality iot.quality)
RETURNS void LANGUAGE sql AS $$
    WITH r AS (
        INSERT INTO iot_raw.records (source_code,kind,event_key,event_at,run_id,payload)
        SELECT 'ha-home','state',at_time::text,at_time,w.run_id,'{}'
        FROM iot_raw.checkpoints w WHERE w.name='home_assistant' RETURNING id
    )
    INSERT INTO iot.observations (channel_id,channel_source_id,source_code,metric_code,value_kind,aggregation,
        source_record_id,observed_at,time_basis,value_numeric,quality)
    SELECT c.id,s.id,s.source_code,c.metric_code,'numeric','gauge',r.id,at_time,'source',
           CASE WHEN sample_quality='valid' THEN 65 END,sample_quality
    FROM r CROSS JOIN iot.channel_sources s JOIN iot.channels c ON c.id=s.channel_id
    JOIN iot.devices d ON d.id=c.device_id
    WHERE s.source_code='ha-home' AND d.inventory_key='fixture-env' AND c.metric_code='humidity';
$$;

CREATE FUNCTION pg_temp.next_poll() RETURNS void LANGUAGE sql AS $$
    WITH new_run AS (
        INSERT INTO iot_raw.ingestion_runs(source_code,operation) VALUES ('ha-home','poll') RETURNING id
    )
    INSERT INTO iot_raw.checkpoints(name,run_id) SELECT 'home_assistant',id FROM new_run
    ON CONFLICT(name) DO UPDATE SET run_id=excluded.run_id;
$$;

SELECT pg_temp.next_poll();
SELECT pg_temp.add_sample('2026-12-12 03:00Z','valid');
SELECT pg_temp.add_sample('2026-12-12 03:30Z','unavailable');
SELECT pg_temp.add_sample('2026-12-12 05:01Z','valid');
SELECT pg_temp.add_sample('2026-12-12 05:30Z','valid');
SELECT pg_temp.add_sample('2026-12-12 05:35Z','unknown');
SELECT pg_temp.add_sample('2026-12-12 05:40Z','unavailable');
SELECT pg_temp.add_sample('2026-12-12 05:45Z','valid');
SELECT pg_temp.add_sample('2026-12-12 06:00Z','unavailable');
SELECT pg_temp.add_sample('2026-12-12 06:03Z','unavailable');

DO $test$
BEGIN
    IF iot_raw.capture_tapo_connectivity_windows() <> 0 THEN
        RAISE EXCEPTION 'a restart, unknown state, quiet period or open outage created a replay window';
    END IF;
END
$test$;

SELECT pg_temp.next_poll();
SELECT pg_temp.add_sample('2026-12-12 06:30Z','valid');
SELECT pg_temp.add_sample('2026-12-12 07:30Z','valid');

DO $test$
BEGIN
    IF iot_raw.capture_tapo_connectivity_windows() <> 1 THEN
        RAISE EXCEPTION 'the same-session outage did not close';
    END IF;
    IF iot_raw.capture_tapo_connectivity_windows() <> 0 OR NOT EXISTS (
        SELECT FROM iot_raw.tapo_connectivity_windows WHERE device_key='fixture-env'
        AND period_start='2026-12-12 06:00Z' AND period_end='2026-12-12 06:30Z'
    ) THEN
        RAISE EXCEPTION 'outage bounds changed or replay produced a duplicate';
    END IF;
END
$test$;

SELECT pg_temp.next_poll();
SELECT pg_temp.add_sample('2026-12-12 07:00Z','unavailable');

DO $test$
BEGIN
    IF iot_raw.capture_tapo_connectivity_windows() <> 1 THEN
        RAISE EXCEPTION 'the late outage sample was not reconciled';
    END IF;
END
$test$;

INSERT INTO iot_raw.tapo_history_receipts (id,record)
SELECT f.id, jsonb_build_object('kind','interval','metric','humidity','model','T315',
    'device_key',f.device_key,'unit','%','resolution_seconds',900,'value',0,
    'observed_at',f.start_at,'end_at',f.end_at)
FROM (VALUES
    ('during','fixture-env','2026-12-12T06:00:00Z','2026-12-12T06:15:00Z'),
    ('after','fixture-env','2026-12-12T06:30:00Z','2026-12-12T06:45:00Z'),
    ('overlap','fixture-env','2026-12-12T06:25:00Z','2026-12-12T06:40:00Z'),
    ('other','fixture-quiet','2026-12-12T06:00:00Z','2026-12-12T06:15:00Z')
) f(id,device_key,start_at,end_at);

DO $test$
BEGIN
    IF (SELECT disposition FROM iot_raw.tapo_history_reconciliation WHERE id='during') <> 'eligible_mean'
       OR (SELECT disposition FROM iot_raw.tapo_history_reconciliation WHERE id='other') <> 'outside_confirmed_gap'
       OR (SELECT disposition FROM iot_raw.tapo_history_reconciliation WHERE id='after') <> 'live_preferred'
       OR iot_raw.reconcile_tapo_history_means() <> 1 THEN
        RAISE EXCEPTION 'connectivity replay did not use only the affected device and respect the direct data';
    END IF;
    IF iot_raw.reconcile_tapo_history_means() <> 0 THEN
        RAISE EXCEPTION 'connectivity replay duplicated the canonical mean';
    END IF;
    PERFORM pg_temp.add_sample('2026-12-12 06:07Z','valid');
    IF EXISTS (SELECT FROM iot_analytics.v_tapo_history_gap_means) THEN
        RAISE EXCEPTION 'a late direct sample lost precedence';
    END IF;
END
$test$;

ROLLBACK;
