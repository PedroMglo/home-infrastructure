CREATE SCHEMA iot_raw;
CREATE SCHEMA iot;
CREATE SCHEMA iot_analytics;
REVOKE ALL ON SCHEMA iot_raw, iot, iot_analytics FROM PUBLIC;

CREATE TYPE iot.value_kind AS ENUM ('numeric', 'boolean', 'text');
CREATE TYPE iot.quality AS ENUM ('valid', 'unavailable', 'unknown', 'invalid');
CREATE TYPE iot.aggregation AS ENUM ('gauge', 'state', 'counter', 'interval');

CREATE TABLE iot_raw.sources (
    code text PRIMARY KEY,
    protocol text NOT NULL,
    description text NOT NULL
);
CREATE TABLE iot_raw.ingestion_runs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_code text REFERENCES iot_raw.sources,
    operation text NOT NULL,
    started_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    finished_at timestamptz,
    status text NOT NULL DEFAULT 'running' CHECK (status IN ('running','ok','failed')),
    inserted integer NOT NULL DEFAULT 0 CHECK (inserted >= 0),
    detail text,
    CHECK ((status = 'running') = (finished_at IS NULL))
);
CREATE TABLE iot_raw.records (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_code text NOT NULL REFERENCES iot_raw.sources,
    kind text NOT NULL CHECK (kind IN ('state','statistic','snapshot','config')),
    event_key text NOT NULL,
    event_at timestamptz,
    source_event_at timestamptz,
    ingested_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    run_id bigint REFERENCES iot_raw.ingestion_runs,
    payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
    provenance jsonb NOT NULL DEFAULT '{}' CHECK (jsonb_typeof(provenance) = 'object'),
    UNIQUE (source_code, kind, event_key),
    UNIQUE (id, source_code)
);
CREATE INDEX iot_raw_records_time ON iot_raw.records (source_code, kind, event_at);
CREATE TABLE iot_raw.record_revisions (
    record_id bigint NOT NULL REFERENCES iot_raw.records,
    provenance text NOT NULL,
    original_payload jsonb NOT NULL CHECK (jsonb_typeof(original_payload)='object'),
    PRIMARY KEY (record_id, provenance)
);
CREATE TABLE iot_raw.checkpoints (
    name text PRIMARY KEY,
    high_watermark bigint,
    processed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    gap_possible boolean NOT NULL DEFAULT false,
    run_id bigint REFERENCES iot_raw.ingestion_runs
);
CREATE TABLE iot_raw.transformation_errors (
    record_id bigint NOT NULL REFERENCES iot_raw.records,
    technical_key text NOT NULL,
    reason text NOT NULL,
    detected_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (record_id, technical_key)
);
CREATE VIEW iot_raw.matter_snapshots AS
SELECT * FROM iot_raw.records WHERE kind = 'snapshot';
CREATE VIEW iot_raw.home_assistant_events AS
SELECT * FROM iot_raw.records WHERE kind = 'state';

CREATE TABLE iot.locations (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    parent_id bigint REFERENCES iot.locations,
    name text NOT NULL,
    kind text NOT NULL CHECK (kind IN ('home','floor','room','zone')),
    UNIQUE NULLS NOT DISTINCT (parent_id, name)
);
CREATE FUNCTION iot.enforce_location_tree() RETURNS trigger LANGUAGE plpgsql
SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    -- Serializes hierarchy edits, including concurrent edits to different nodes.
    LOCK TABLE iot.locations IN SHARE ROW EXCLUSIVE MODE;
    IF NEW.parent_id IS NOT NULL AND EXISTS (
        WITH RECURSIVE ancestors(id, parent_id) AS (
            SELECT l.id,l.parent_id FROM iot.locations l WHERE l.id=NEW.parent_id
            UNION
            SELECT l.id,l.parent_id FROM iot.locations l JOIN ancestors a ON a.parent_id=l.id
        ) SELECT 1 FROM ancestors WHERE id=NEW.id
    ) THEN
        RAISE EXCEPTION 'location cycle' USING ERRCODE='23514';
    END IF;
    RETURN NEW;
END
$$;
CREATE TRIGGER enforce_location_tree BEFORE INSERT OR UPDATE OF parent_id ON iot.locations
FOR EACH ROW EXECUTE FUNCTION iot.enforce_location_tree();

CREATE TABLE iot.device_models (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    manufacturer text NOT NULL,
    model text NOT NULL,
    category text NOT NULL,
    UNIQUE (manufacturer, model)
);
CREATE TABLE iot.devices (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    inventory_key text NOT NULL UNIQUE,
    model_id bigint NOT NULL REFERENCES iot.device_models,
    name text NOT NULL,
    parent_id bigint REFERENCES iot.devices,
    hardware_version text,
    usage_role text,
    installed_at timestamptz,
    retired_at timestamptz,
    CHECK (parent_id IS DISTINCT FROM id),
    CHECK (retired_at IS NULL OR installed_at IS NULL OR retired_at >= installed_at)
);
CREATE TABLE iot.device_identifiers (
    device_id bigint NOT NULL REFERENCES iot.devices,
    authority text NOT NULL,
    kind text NOT NULL,
    identifier text NOT NULL,
    PRIMARY KEY (authority, kind, identifier)
);
CREATE TABLE iot.device_location_history (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    device_id bigint NOT NULL REFERENCES iot.devices,
    location_id bigint NOT NULL REFERENCES iot.locations,
    valid_during tstzrange NOT NULL CHECK (NOT isempty(valid_during)),
    EXCLUDE USING gist (int8range(device_id, device_id, '[]') WITH =, valid_during WITH &&)
);
CREATE TABLE iot.device_properties (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    device_id bigint NOT NULL REFERENCES iot.devices,
    code text NOT NULL,
    UNIQUE (device_id, code)
);
CREATE TABLE iot.device_config_history (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    property_id bigint NOT NULL REFERENCES iot.device_properties,
    value jsonb NOT NULL CHECK (value <> 'null'),
    valid_during tstzrange NOT NULL CHECK (NOT isempty(valid_during)),
    source_record_id bigint NOT NULL REFERENCES iot_raw.records,
    EXCLUDE USING gist (int8range(property_id, property_id, '[]') WITH =, valid_during WITH &&)
);
CREATE TABLE iot.metric_types (
    code text PRIMARY KEY,
    description text NOT NULL,
    value_kind iot.value_kind NOT NULL,
    unit text,
    aggregation iot.aggregation NOT NULL,
    minimum numeric,
    maximum numeric,
    UNIQUE (code, value_kind, aggregation),
    CHECK (minimum IS NULL OR maximum IS NULL OR minimum <= maximum)
);
CREATE TABLE iot.channels (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    device_id bigint NOT NULL REFERENCES iot.devices,
    metric_code text NOT NULL REFERENCES iot.metric_types,
    label text NOT NULL DEFAULT 'primary',
    UNIQUE (device_id, metric_code, label),
    UNIQUE (id, metric_code)
);
CREATE TABLE iot.source_addresses (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_code text NOT NULL REFERENCES iot_raw.sources,
    technical_key text NOT NULL,
    ha_entity_id text,
    ha_unique_id text,
    matter_fabric text,
    matter_node bigint,
    matter_endpoint integer,
    matter_cluster bigint,
    matter_attribute bigint,
    UNIQUE (source_code, technical_key),
    UNIQUE (id, source_code),
    CHECK (num_nonnulls(matter_fabric,matter_node)=0 AND num_nonnulls(matter_endpoint,matter_cluster,matter_attribute)=0
        OR num_nonnulls(matter_fabric,matter_node)=2 AND num_nonnulls(matter_endpoint,matter_cluster,matter_attribute) IN (0,3))
);
CREATE TABLE iot.channel_sources (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    channel_id bigint NOT NULL REFERENCES iot.channels,
    address_id bigint NOT NULL,
    source_code text NOT NULL,
    valid_during tstzrange NOT NULL CHECK (NOT isempty(valid_during)),
    raw_unit text,
    factor numeric NOT NULL DEFAULT 1 CHECK (factor > 0),
    conversion text NOT NULL DEFAULT 'identity'
        CHECK (conversion IN ('identity','scaled','energy','enum','literal')),
    canonical boolean NOT NULL DEFAULT true,
    FOREIGN KEY (address_id, source_code) REFERENCES iot.source_addresses (id, source_code),
    UNIQUE (id, channel_id, source_code),
    EXCLUDE USING gist (int8range(address_id, address_id, '[]') WITH =, valid_during WITH &&),
    EXCLUDE USING gist (int8range(channel_id, channel_id, '[]') WITH =, valid_during WITH &&)
        WHERE (canonical)
);
CREATE TABLE iot.channel_capabilities (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    channel_source_id bigint NOT NULL REFERENCES iot.channel_sources,
    valid_during tstzrange NOT NULL CHECK (NOT isempty(valid_during)),
    minimum numeric,
    maximum numeric,
    details jsonb NOT NULL DEFAULT '{}',
    source_record_id bigint NOT NULL REFERENCES iot_raw.records,
    CHECK (minimum IS NULL OR maximum IS NULL OR minimum <= maximum),
    EXCLUDE USING gist (int8range(channel_source_id, channel_source_id, '[]') WITH =, valid_during WITH &&)
);
CREATE TABLE iot.observations (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    channel_id bigint NOT NULL,
    channel_source_id bigint NOT NULL,
    source_code text NOT NULL,
    metric_code text NOT NULL,
    value_kind iot.value_kind NOT NULL,
    aggregation iot.aggregation NOT NULL,
    source_record_id bigint NOT NULL,
    observed_at timestamptz NOT NULL,
    measured_at timestamptz,
    source_event_at timestamptz,
    ingested_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    time_basis text NOT NULL CHECK (time_basis IN ('source','snapshot')),
    value_numeric numeric CHECK (value_numeric NOT IN ('NaN','Infinity','-Infinity')),
    value_boolean boolean,
    value_text text,
    quality iot.quality NOT NULL,
    period_start timestamptz,
    period_end timestamptz,
    source_clock jsonb,
    UNIQUE (source_record_id, channel_source_id),
    FOREIGN KEY (channel_id, metric_code) REFERENCES iot.channels (id, metric_code),
    FOREIGN KEY (metric_code, value_kind, aggregation) REFERENCES iot.metric_types (code, value_kind, aggregation),
    FOREIGN KEY (channel_source_id, channel_id, source_code) REFERENCES iot.channel_sources (id, channel_id, source_code),
    FOREIGN KEY (source_record_id, source_code) REFERENCES iot_raw.records (id, source_code),
    CHECK (CASE WHEN quality = 'valid' THEN
        num_nonnulls(value_numeric, value_boolean, value_text) = 1
        AND CASE value_kind WHEN 'numeric' THEN value_numeric IS NOT NULL
                            WHEN 'boolean' THEN value_boolean IS NOT NULL
                            WHEN 'text' THEN value_text IS NOT NULL END
        ELSE num_nonnulls(value_numeric, value_boolean, value_text) = 0 END),
    CHECK (num_nonnulls(period_start,period_end) = 0 OR
          (aggregation = 'interval' AND num_nonnulls(period_start,period_end) = 2 AND period_end > period_start))
);
CREATE INDEX observations_channel_time ON iot.observations (channel_id, observed_at DESC, id DESC);
CREATE INDEX observations_channel_valid_time ON iot.observations (channel_id, observed_at DESC, id DESC)
    WHERE quality = 'valid';
CREATE INDEX observations_channel_source_time ON iot.observations (channel_source_id, observed_at, id);

CREATE FUNCTION iot.validate_observation() RETURNS trigger LANGUAGE plpgsql
SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM iot.channel_sources s WHERE s.id=NEW.channel_source_id
        AND s.valid_during @> NEW.observed_at)
       OR EXISTS (SELECT 1 FROM iot.metric_types m WHERE m.code=NEW.metric_code
        AND (NEW.value_numeric < m.minimum OR NEW.value_numeric > m.maximum)) THEN
        RAISE EXCEPTION 'observation outside mapping or metric bounds' USING ERRCODE='23514';
    END IF;
    RETURN NEW;
END
$$;
CREATE TRIGGER validate_observation BEFORE INSERT OR UPDATE ON iot.observations
FOR EACH ROW EXECUTE FUNCTION iot.validate_observation();

CREATE FUNCTION iot.protect_used_channel_source() RETURNS trigger LANGUAGE plpgsql
SET search_path=pg_catalog,pg_temp AS $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM iot.observations o WHERE o.channel_source_id=OLD.id
        AND (NOT NEW.valid_during @> o.observed_at OR
             (NEW.address_id,NEW.channel_id,NEW.source_code,NEW.raw_unit,NEW.factor,NEW.conversion,NEW.canonical)
             IS DISTINCT FROM
             (OLD.address_id,OLD.channel_id,OLD.source_code,OLD.raw_unit,OLD.factor,OLD.conversion,OLD.canonical))
    ) THEN
        RAISE EXCEPTION 'a mapping already used by observations requires a new validity version' USING ERRCODE='23514';
    END IF;
    RETURN NEW;
END
$$;
CREATE TRIGGER protect_used_channel_source BEFORE UPDATE ON iot.channel_sources
FOR EACH ROW EXECUTE FUNCTION iot.protect_used_channel_source();
