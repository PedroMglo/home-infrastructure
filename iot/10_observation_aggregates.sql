CREATE TABLE iot.observation_aggregates (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    channel_id bigint NOT NULL,
    channel_source_id bigint NOT NULL,
    source_code text NOT NULL,
    source_record_id bigint NOT NULL,
    statistic text NOT NULL CHECK (statistic = 'mean'),
    period_start timestamptz NOT NULL,
    period_end timestamptz NOT NULL,
    value_numeric numeric,
    quality iot.quality NOT NULL,
    ingested_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    CHECK (isfinite(period_start) AND isfinite(period_end) AND period_start < period_end),
    CHECK ((quality = 'valid') = (value_numeric IS NOT NULL)),
    CHECK (value_numeric NOT IN ('NaN'::numeric, 'Infinity'::numeric, '-Infinity'::numeric)),
    FOREIGN KEY (channel_source_id, channel_id, source_code)
        REFERENCES iot.channel_sources (id, channel_id, source_code),
    FOREIGN KEY (source_record_id, source_code) REFERENCES iot_raw.records (id, source_code),
    UNIQUE (channel_source_id, statistic, period_start, period_end),
    UNIQUE (source_record_id, channel_source_id, statistic)
);

CREATE INDEX observation_aggregates_channel_time
    ON iot.observation_aggregates (channel_id, period_start, period_end);

CREATE FUNCTION iot.validate_observation_aggregate() RETURNS trigger LANGUAGE plpgsql
SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM iot.channel_sources s
        JOIN iot.channels c ON c.id = s.channel_id
        JOIN iot.metric_types m ON m.code = c.metric_code
        JOIN iot_raw.records r ON r.id = NEW.source_record_id AND r.source_code = s.source_code
        WHERE (s.id, s.channel_id, s.source_code) = (NEW.channel_source_id, NEW.channel_id, NEW.source_code)
          AND NOT s.canonical AND r.kind = 'statistic'
          AND s.valid_during @> tstzrange(NEW.period_start, NEW.period_end, '[)')
          AND m.value_kind = 'numeric' AND m.aggregation = 'gauge'
          AND (m.minimum IS NULL OR NEW.value_numeric IS NULL OR NEW.value_numeric >= m.minimum)
          AND (m.maximum IS NULL OR NEW.value_numeric IS NULL OR NEW.value_numeric <= m.maximum)
        FOR SHARE OF s
    ) THEN
        RAISE EXCEPTION 'aggregate outside history mapping or metric bounds' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END
$$;

CREATE TRIGGER validate_observation_aggregate BEFORE INSERT OR UPDATE ON iot.observation_aggregates
FOR EACH ROW EXECUTE FUNCTION iot.validate_observation_aggregate();

CREATE FUNCTION iot.protect_used_aggregate_source() RETURNS trigger LANGUAGE plpgsql
SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM iot.observation_aggregates a
        WHERE a.channel_source_id = OLD.id
          AND (NOT NEW.valid_during @> tstzrange(a.period_start, a.period_end, '[)') OR
               (NEW.address_id, NEW.channel_id, NEW.source_code, NEW.raw_unit, NEW.factor, NEW.conversion, NEW.canonical)
               IS DISTINCT FROM
               (OLD.address_id, OLD.channel_id, OLD.source_code, OLD.raw_unit, OLD.factor, OLD.conversion, OLD.canonical))
    ) THEN
        RAISE EXCEPTION 'a mapping already used by aggregates requires a new validity version' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END
$$;

CREATE TRIGGER protect_used_aggregate_source BEFORE UPDATE ON iot.channel_sources
FOR EACH ROW EXECUTE FUNCTION iot.protect_used_aggregate_source();

CREATE VIEW iot_analytics.v_observation_aggregates AS
SELECT a.id, d.id AS device_id, d.name AS device_name, a.channel_id, c.metric_code, m.unit,
       a.statistic, a.period_start, a.period_end,
       extract(epoch FROM a.period_end - a.period_start) AS resolution_seconds,
       a.value_numeric, a.quality, a.source_code, a.channel_source_id, a.source_record_id, a.ingested_at
FROM iot.observation_aggregates a
JOIN iot.channels c ON c.id = a.channel_id
JOIN iot.devices d ON d.id = c.device_id
JOIN iot.metric_types m ON m.code = c.metric_code;
