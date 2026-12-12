BEGIN;

SELECT iot.seed_inventory('{
 "devices":[
   {"key":"fixture-counters","manufacturer":"Test","model":"X","category":"plug","name":"Fixture counters"},
   {"key":"fixture-reset","manufacturer":"Test","model":"X","category":"plug","name":"Fixture reset"},
   {"key":"fixture-source-switch","manufacturer":"Test","model":"X","category":"plug","name":"Fixture source switch"},
   {"key":"fixture-interrupted","manufacturer":"Test","model":"X","category":"plug","name":"Fixture interrupted"},
   {"key":"fixture-ambiguous","manufacturer":"Test","model":"X","category":"plug","name":"Fixture ambiguous"}],
 "bindings":[
   {"device":"fixture-counters","source":"ha-home","key":"fixture-import-ha","metric":"energy_imported_total","raw_unit":"kWh"},
   {"device":"fixture-counters","source":"matter-home","key":"fixture-import-matter","metric":"energy_imported_total","canonical":false},
   {"device":"fixture-counters","source":"matter-home","key":"fixture-export","metric":"energy_exported_total"},
   {"device":"fixture-reset","source":"matter-home","key":"fixture-reset","metric":"energy_imported_total"},
   {"device":"fixture-source-switch","source":"ha-home","key":"fixture-switch-ha","metric":"energy_imported_total","raw_unit":"kWh"},
   {"device":"fixture-source-switch","source":"matter-home","key":"fixture-switch-matter","metric":"energy_imported_total","canonical":false},
   {"device":"fixture-interrupted","source":"matter-home","key":"fixture-interrupted","metric":"energy_imported_total"},
   {"device":"fixture-ambiguous","source":"matter-home","key":"fixture-ambiguous","metric":"energy_imported_total"}]
}');

INSERT INTO recorder_live.recorder_runs (run_id,start,"end",closed_incorrect) VALUES
    (1,'2026-01-01 06:00Z','2026-01-01 09:00Z',false),
    (2,'2026-01-01 15:00Z',NULL,false);

WITH samples(technical_key,observed_at,raw_value) AS (
    VALUES ('fixture-import-ha','2026-01-01 08:00Z','100'),
           ('fixture-import-ha','2026-01-01 15:05Z','102'),
           ('fixture-import-matter','2026-01-01 08:58Z','10'),
           ('fixture-import-matter','2026-01-01 15:01Z','12'),
           ('fixture-export','2026-01-01 09:00Z','0'),
           ('fixture-export','2026-01-01 15:00Z','0'),
           ('fixture-reset','2026-01-01 08:50Z','2'),
           ('fixture-reset','2026-01-01 11:00Z','0'),
           ('fixture-reset','2026-01-01 15:20Z','3'),
           ('fixture-switch-ha','2026-01-01 08:40Z','65'),
           ('fixture-switch-matter','2026-01-01 15:22Z','66'),
           ('fixture-interrupted','2026-01-01 08:40Z','52'),
           ('fixture-interrupted','2026-01-01 11:00Z','unavailable'),
           ('fixture-interrupted','2026-01-01 15:20Z','55'),
           ('fixture-ambiguous','2026-01-01 08:40Z','52'),
           ('fixture-ambiguous','2026-01-01 08:40Z','53'),
           ('fixture-ambiguous','2026-01-01 15:20Z','55')
), inserted AS (
    INSERT INTO iot_raw.records (source_code,kind,event_key,event_at,payload)
    SELECT a.source_code,'state',samples.technical_key || '/' || samples.observed_at || '/' || samples.raw_value,
           samples.observed_at::timestamptz,
           jsonb_build_object('key',samples.technical_key,'value',samples.raw_value)
    FROM samples JOIN iot.source_addresses a USING (technical_key)
    RETURNING id,payload
)
SELECT iot.project_record(id,payload->>'key',payload->'value','kWh') FROM inserted;

DO $test$
BEGIN
    IF NOT EXISTS (
        SELECT FROM iot_analytics.v_energy_outage_balances
        WHERE device_name='Fixture counters' AND metric_code='energy_imported_total'
          AND source_code='matter-home' AND observed_delta_kwh=2
          AND balance_quality='observed_difference' AND NOT start_is_estimated
          AND previous_at='2026-01-01 08:58Z' AND next_at='2026-01-01 15:01Z'
          AND readings_inside_window=0
    ) THEN RAISE EXCEPTION 'tightest sound source bracket was not returned'; END IF;
    IF NOT EXISTS (
        SELECT FROM iot_analytics.v_energy_outage_balances
        WHERE device_name='Fixture counters' AND metric_code='energy_exported_total' AND observed_delta_kwh=0
    ) THEN RAISE EXCEPTION 'valid zero export difference was lost'; END IF;
    IF NOT EXISTS (
        SELECT FROM iot_analytics.v_energy_outage_balances
        WHERE device_name='Fixture reset' AND balance_quality='counter_decreased' AND observed_delta_kwh IS NULL
          AND readings_inside_window=1
    ) THEN RAISE EXCEPTION 'a decrease was hidden by a positive endpoint difference'; END IF;
    IF NOT EXISTS (
        SELECT FROM iot_analytics.v_energy_outage_balances
        WHERE device_name='Fixture source switch' AND balance_quality='missing_anchor' AND observed_delta_kwh IS NULL
    ) THEN RAISE EXCEPTION 'readings from different sources were combined'; END IF;
    IF NOT EXISTS (
        SELECT FROM iot_analytics.v_energy_outage_balances
        WHERE device_name='Fixture interrupted' AND balance_quality='observed_difference'
          AND observed_delta_kwh=3 AND had_unavailable_readings AND readings_inside_window=0
    ) THEN RAISE EXCEPTION 'the observed difference lost its quality interruption'; END IF;
    IF NOT EXISTS (
        SELECT FROM iot_analytics.v_energy_outage_balances
        WHERE device_name='Fixture ambiguous' AND balance_quality='ambiguous_timestamps'
          AND observed_delta_kwh IS NULL
    ) THEN RAISE EXCEPTION 'an ambiguous boundary was used as an anchor'; END IF;
    IF (SELECT count(*) FROM iot_analytics.v_energy_outage_balances)<>6 THEN
        RAISE EXCEPTION 'a source was counted twice';
    END IF;
END
$test$;

ROLLBACK;
