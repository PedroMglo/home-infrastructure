BEGIN;

DO $test$
DECLARE
    fixture_source constant text := 'test-aggregate-history';
    start_at constant timestamptz := '2026-01-03T08:00:00Z';
    end_at constant timestamptz := start_at + interval '15 minutes';
    channel bigint;
    address bigint;
    binding bigint;
    raw_id bigint;
    aggregate_id bigint;
BEGIN
    INSERT INTO iot_raw.sources (code, protocol, description)
    VALUES (fixture_source, 'home_assistant', 'Synthetic aggregate fixture');
    INSERT INTO iot.device_models (manufacturer, model, category)
    VALUES ('Fixture', 'Aggregate sensor', 'environment_sensor');
    INSERT INTO iot.devices (inventory_key, model_id, name)
    SELECT fixture_source, id, 'Fixture sensor' FROM iot.device_models
    WHERE manufacturer = 'Fixture' AND model = 'Aggregate sensor';
    INSERT INTO iot.channels (device_id, metric_code)
    SELECT id, 'humidity' FROM iot.devices WHERE inventory_key = fixture_source RETURNING id INTO channel;
    INSERT INTO iot.source_addresses (source_code, technical_key)
    VALUES (fixture_source, fixture_source) RETURNING id INTO address;
    INSERT INTO iot.channel_sources (channel_id, address_id, source_code, valid_during, raw_unit, canonical)
    VALUES (channel, address, fixture_source, tstzrange(start_at, NULL, '[)'), '%', false) RETURNING id INTO binding;
    INSERT INTO iot_raw.records (source_code, kind, event_key, event_at, payload)
    VALUES (fixture_source, 'statistic', 'fixture/0800/900', start_at, '{"humidity":0}') RETURNING id INTO raw_id;

    INSERT INTO iot.observation_aggregates
        (channel_id, channel_source_id, source_code, source_record_id, statistic, period_start, period_end, value_numeric, quality)
    VALUES (channel, binding, fixture_source, raw_id, 'mean', start_at, end_at, 0, 'valid') RETURNING id INTO aggregate_id;

    INSERT INTO iot.observation_aggregates
        (channel_id, channel_source_id, source_code, source_record_id, statistic, period_start, period_end, value_numeric, quality)
    VALUES (channel, binding, fixture_source, raw_id, 'mean', start_at, end_at, 0, 'valid')
    ON CONFLICT DO NOTHING;
    IF FOUND OR NOT EXISTS (
        SELECT 1 FROM iot_analytics.v_observation_aggregates
        WHERE id = aggregate_id AND resolution_seconds = 900 AND statistic = 'mean'
          AND value_numeric = 0 AND unit = '%' AND quality = 'valid'
    ) OR EXISTS (
        SELECT 1 FROM iot_analytics.v_canonical_observations WHERE source_record_id = raw_id
    ) THEN
        RAISE EXCEPTION 'aggregate replay, resolution, quality or live isolation failed';
    END IF;

    BEGIN
        UPDATE iot.observation_aggregates SET value_numeric = 101 WHERE id = aggregate_id;
        RAISE EXCEPTION 'out-of-range humidity accepted';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
    BEGIN
        UPDATE iot.channel_sources SET valid_during = tstzrange(start_at, end_at - interval '1 minute', '[)')
        WHERE id = binding;
        RAISE EXCEPTION 'mapping update invalidated part of an aggregate';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
END
$test$;

ROLLBACK;
