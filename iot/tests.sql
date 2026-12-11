-- Roll back every fixture, including the deliberate input failures.
BEGIN;
SET LOCAL TIME ZONE 'UTC';
SELECT iot.seed_inventory('{
 "devices":[
   {"key":"iot-test-a","manufacturer":"Test","model":"X","category":"sensor","name":"Same name","location":"IoT test A","location_observed_from":"2026-01-01T00:00:00Z"},
   {"key":"iot-test-b","manufacturer":"Test","model":"X","category":"sensor","name":"Same name"}],
 "bindings":[
   {"device":"iot-test-a","source":"ha-home","key":"iot-test-temperature","entity":"iot-test-temperature","unique_id":"known-fixture-id","metric":"temperature","raw_unit":"°C"},
   {"device":"iot-test-a","source":"matter-home","key":"iot-test-humidity","metric":"humidity","factor":0.01,"conversion":"scaled"},
   {"device":"iot-test-a","source":"matter-home","key":"iot-test-energy","metric":"energy_imported_period","factor":0.000001,"conversion":"energy"},
   {"device":"iot-test-a","source":"ha-home","key":"iot-test-leak","metric":"water_leak"},
   {"device":"iot-test-a","source":"ha-home","key":"iot-test-power","metric":"active_power","raw_unit":"W"},
   {"device":"iot-test-a","source":"ha-home","key":"iot-test-counter","metric":"energy_imported_total","raw_unit":"kWh"}]
}');

CREATE FUNCTION pg_temp.add_sample(src text, technical text, event text,
    at_time timestamptz, value jsonb, unit text DEFAULT NULL) RETURNS bigint LANGUAGE plpgsql AS $$
DECLARE
    r bigint;
BEGIN
    INSERT INTO iot_raw.records(source_code,kind,event_key,event_at,source_event_at,payload)
    VALUES (src,'state',event,at_time,at_time,jsonb_build_object('value',value))
    ON CONFLICT (source_code,kind,event_key) DO NOTHING;
    SELECT id INTO STRICT r FROM iot_raw.records WHERE (source_code,kind,event_key)=(src,'state',event);
    PERFORM iot.project_record(r,technical,value,unit);
    RETURN r;
END
$$;

DO $test$
DECLARE
    r bigint;
    device bigint;
    channel bigint;
    address bigint;
    binding bigint;
    room_a bigint;
    room_b bigint;
    before bigint;
    sync_result integer;
BEGIN
    IF (SELECT count(*) FROM iot.devices WHERE inventory_key LIKE 'iot-test-%' AND name='Same name')<>2 THEN
        RAISE EXCEPTION 'duplicate device names were merged';
    END IF;
    SELECT id INTO STRICT device FROM iot.devices WHERE inventory_key='iot-test-a';
    r := pg_temp.add_sample('ha-home','iot-test-temperature','iot-test-temp','2026-01-02T00:00Z','"16.2"','°C');
    IF NOT EXISTS (SELECT 1 FROM iot.observations WHERE source_record_id=r AND value_numeric=16.2) THEN
        RAISE EXCEPTION 'HA reading was rescaled';
    END IF;
    r := pg_temp.add_sample('matter-home','iot-test-humidity','iot-test-humidity','2026-01-02T00:00Z','6100');
    IF NOT EXISTS (SELECT 1 FROM iot.observations WHERE source_record_id=r AND value_numeric=61) THEN
        RAISE EXCEPTION 'Matter centi-unit conversion failed';
    END IF;
    r := pg_temp.add_sample('matter-home','iot-test-energy','iot-test-period','2026-01-02T00:00Z','{"0":2791000,"3":123,"4":456}');
    IF NOT EXISTS (SELECT 1 FROM iot.observations WHERE source_record_id=r AND value_numeric=2.791
                   AND period_start IS NULL AND period_end IS NULL AND source_clock->>'3'='123') THEN
        RAISE EXCEPTION 'Matter energy conversion or device clock failed';
    END IF;
    r := pg_temp.add_sample('ha-home','iot-test-leak','iot-test-dry','2026-01-02T00:00Z','"off"');
    PERFORM pg_temp.add_sample('ha-home','iot-test-leak','iot-test-dry','2026-01-02T00:00Z','"off"');
    IF (SELECT count(*) FROM iot.observations WHERE source_record_id=r AND value_boolean=false AND quality='valid')<>1 THEN
        RAISE EXCEPTION 'false or replay semantics failed';
    END IF;
    r := pg_temp.add_sample('ha-home','iot-test-power','iot-test-negative','2026-01-02T00:00Z','"-0.110"','W');
    IF NOT EXISTS (SELECT 1 FROM iot.observations WHERE source_record_id=r AND value_numeric=-0.110) THEN
        RAISE EXCEPTION 'negative power discarded';
    END IF;
    r := pg_temp.add_sample('ha-home','iot-test-power','iot-test-zero','2026-01-02T00:01Z','"0.0"','W');
    IF NOT EXISTS (SELECT 1 FROM iot.observations WHERE source_record_id=r AND value_numeric=0 AND quality='valid') THEN
        RAISE EXCEPTION 'zero treated as null';
    END IF;
    PERFORM pg_temp.add_sample('ha-home','iot-test-power','iot-test-invalid','2026-01-02T00:02Z','"2x"','W');
    PERFORM pg_temp.add_sample('ha-home','iot-test-power','iot-test-unknown','2026-01-02T00:03Z','"unknown"');
    PERFORM pg_temp.add_sample('ha-home','iot-test-power','iot-test-unavailable','2026-01-02T00:04Z','"unavailable"');
    IF (SELECT count(*) FROM iot.observations o JOIN iot_raw.records q ON q.id=o.source_record_id
        WHERE (q.event_key,o.quality::text) IN (('iot-test-invalid','invalid'),
          ('iot-test-unknown','unknown'),('iot-test-unavailable','unavailable')) AND o.value_numeric IS NULL)<>3
       OR NOT EXISTS (SELECT 1 FROM iot_analytics.v_device_current_state s WHERE s.device_id=device
                      AND s.metric_code='active_power' AND s.quality='unavailable' AND last_valid_numeric=0) THEN
        RAISE EXCEPTION 'quality or last valid semantics failed';
    END IF;
    BEGIN
        UPDATE iot.observations SET value_numeric=NULL,value_boolean=true WHERE source_record_id=r;
        RAISE EXCEPTION 'incorrect type was accepted';
    EXCEPTION WHEN check_violation OR foreign_key_violation THEN NULL;
    END;
    BEGIN
        UPDATE iot.observations SET channel_source_id=-1 WHERE source_record_id=r;
        RAISE EXCEPTION 'orphan source was accepted';
    EXCEPTION WHEN check_violation OR foreign_key_violation THEN NULL;
    END;

    PERFORM pg_temp.add_sample('ha-home','iot-test-counter','iot-test-counter3','2026-01-02T00:03Z','"2"','kWh');
    PERFORM pg_temp.add_sample('ha-home','iot-test-counter','iot-test-counter1','2026-01-02T00:01Z','"10"','kWh');
    PERFORM pg_temp.add_sample('ha-home','iot-test-counter','iot-test-counter2','2026-01-02T00:02Z','"11"','kWh');
    PERFORM pg_temp.add_sample('ha-home','iot-test-counter','iot-test-counter4','2026-01-02T00:04Z','"2"','kWh');
    IF (SELECT count(*) FROM iot_analytics.v_energy_counter_deltas
         WHERE device_id=device AND ((delta_quality='counter_reset' AND delta_kwh IS NULL)
              OR (delta_quality='valid' AND delta_kwh IN (0,1))))<>3 THEN
        RAISE EXCEPTION 'counter reset or out-of-order semantics failed';
    END IF;
    PERFORM pg_temp.add_sample('ha-home','iot-test-counter','iot-test-counter3-revision','2026-01-02T00:03Z','"3"','kWh');
    IF (SELECT count(*) FROM iot_analytics.v_energy_counter_deltas WHERE device_id=device
        AND delta_quality='same_timestamp' AND delta_kwh IS NULL)<>3 THEN
        RAISE EXCEPTION 'ambiguous correction was counted as energy';
    END IF;

    PERFORM iot.record_property(device,'firmware_version','"v3"','2026-01-05T00:00Z',r);
    PERFORM iot.record_property(device,'firmware_version','"v1"','2026-01-02T00:00Z',r);
    PERFORM iot.record_property(device,'firmware_version','"v2"','2026-01-03T00:00Z',r);
    IF (SELECT count(*) FROM iot.device_config_history h JOIN iot.device_properties p ON p.id=h.property_id
        WHERE p.device_id=device AND p.code='firmware_version')<>3 THEN
        RAISE EXCEPTION 'firmware history out-of-order split failed';
    END IF;
    SELECT id INTO STRICT room_a FROM iot.locations WHERE name='IoT test A';
    INSERT INTO iot.locations(parent_id,name,kind) SELECT id,'IoT test B','room'
    FROM iot.locations WHERE name='Casa' AND parent_id IS NULL RETURNING id INTO room_b;
    UPDATE iot.device_location_history SET valid_during=tstzrange(lower(valid_during),'2026-01-03T00:00Z','[)')
        WHERE device_id=device;
    INSERT INTO iot.device_location_history(device_id,location_id,valid_during)
    VALUES (device,room_b,tstzrange('2026-01-03T00:00Z',NULL,'[)'));
    IF (SELECT location_id FROM iot_analytics.v_room_environment WHERE device_id=device AND metric_code='temperature')<>room_a THEN
        RAISE EXCEPTION 'location history rewrote an older observation';
    END IF;
    BEGIN
        INSERT INTO iot.device_location_history(device_id,location_id,valid_during)
        VALUES (device,room_a,tstzrange('2026-01-04T00:00Z',NULL,'[)'));
        RAISE EXCEPTION 'location overlap accepted';
    EXCEPTION WHEN exclusion_violation THEN NULL;
    END;

    SELECT s.id,s.channel_id INTO STRICT binding,channel FROM iot.channel_sources s
    JOIN iot.source_addresses a ON a.id=s.address_id WHERE a.technical_key='iot-test-temperature';
    INSERT INTO iot.source_addresses(source_code,technical_key) VALUES ('ha-home','iot-test-renamed') RETURNING id INTO address;
    BEGIN
        INSERT INTO iot.channel_sources(channel_id,address_id,source_code,valid_during,raw_unit)
        VALUES (channel,address,'ha-home',tstzrange('2026-01-03T00:00Z',NULL,'[)'),'°C');
        RAISE EXCEPTION 'overlapping canonical addresses accepted';
    EXCEPTION WHEN exclusion_violation THEN NULL;
    END;
    UPDATE iot.channel_sources SET valid_during=tstzrange(NULL,'2026-01-03T00:00Z','[)') WHERE id=binding;
    INSERT INTO iot.channel_sources(channel_id,address_id,source_code,valid_during,raw_unit)
    VALUES (channel,address,'ha-home',tstzrange('2026-01-03T00:00Z',NULL,'[)'),'°C');
    r := pg_temp.add_sample('ha-home','iot-test-renamed','iot-test-renamed','2026-01-04T00:00Z','"18"','°C');
    IF NOT EXISTS (SELECT 1 FROM iot.observations WHERE source_record_id=r AND channel_id=channel) THEN
        RAISE EXCEPTION 'renamed source lost its logical channel';
    END IF;

    SELECT count(*) INTO before FROM iot_raw.ingestion_runs;
    BEGIN
        PERFORM iot_raw.sync_matter('{"captured_at":"2026-01-05T00:00:00Z","nodes":[]}');
        RAISE EXCEPTION 'empty snapshot accepted';
    EXCEPTION WHEN raise_exception THEN
        IF SQLERRM<>'Matter source returned no nodes' THEN RAISE; END IF;
    END;
    IF (SELECT count(*) FROM iot_raw.ingestion_runs)<>before THEN
        RAISE EXCEPTION 'source failure did not roll back its work';
    END IF;
    BEGIN
        PERFORM iot_raw.verify_ha_identity('{"registry":[]}');
        RAISE EXCEPTION 'identity mismatch was accepted';
    EXCEPTION WHEN raise_exception THEN
        IF SQLERRM<>'Home Assistant registry changed; a reviewed identity mapping is required' THEN RAISE; END IF;
    END;
    INSERT INTO iot_raw.checkpoints(name,high_watermark)
    VALUES ('home_assistant',9223372036854775807)
    ON CONFLICT (name) DO UPDATE SET high_watermark=excluded.high_watermark;
    sync_result := iot_raw.sync_home_assistant();
    IF sync_result<>-1 OR NOT (SELECT gap_possible FROM iot_raw.checkpoints WHERE name='home_assistant') THEN
        RAISE EXCEPTION 'source generation regression was not detected';
    END IF;
END
$test$;
ROLLBACK;
