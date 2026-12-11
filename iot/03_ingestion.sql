CREATE ROLE casa_iot_runtime NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;

-- This adapter is read-only. Only contributions for registered IoT entities
-- are exposed. Negative IDs are the already archived SQLite panel backfill.
CREATE VIEW iot_raw.recorder_states AS
SELECT s.state_id, m.entity_id, coalesce(to_timestamp(s.last_updated_ts),s.last_updated) AS observed_at,
       jsonb_build_object('origem','postgres','id_registo',s.state_id,'entidade_id',m.entity_id,
           'estado',s.state,'atributos',coalesce(a.shared_attrs,s.attributes::text),'registo',to_jsonb(s)) AS payload
FROM recorder_live.states s
JOIN recorder_live.states_meta m USING (metadata_id)
LEFT JOIN recorder_live.state_attributes a USING (attributes_id)
WHERE s.state_id>0 AND EXISTS (
    SELECT 1 FROM iot.source_addresses addr WHERE addr.source_code='ha-home' AND addr.ha_entity_id=m.entity_id
);

CREATE VIEW iot_raw.recorder_statistics AS
SELECT 'statistics'::text AS kind, s.id, m.statistic_id, to_timestamp(s.start_ts) AS event_at,
       jsonb_build_object('observation',to_jsonb(s),'metadata',to_jsonb(m)) AS payload
FROM recorder_live.statistics s JOIN recorder_live.statistics_meta m ON m.id=s.metadata_id
WHERE EXISTS (SELECT 1 FROM iot.source_addresses a WHERE a.source_code='ha-home' AND a.ha_entity_id=m.statistic_id)
UNION ALL
SELECT 'statistics_short_term',s.id,m.statistic_id,to_timestamp(s.start_ts),
       jsonb_build_object('observation',to_jsonb(s),'metadata',to_jsonb(m))
FROM recorder_live.statistics_short_term s JOIN recorder_live.statistics_meta m ON m.id=s.metadata_id
WHERE EXISTS (SELECT 1 FROM iot.source_addresses a WHERE a.source_code='ha-home' AND a.ha_entity_id=m.statistic_id);

CREATE FUNCTION iot.attributes(raw text) RETURNS jsonb
LANGUAGE sql STABLE SET search_path = pg_catalog, pg_temp AS $$
    SELECT CASE WHEN pg_input_is_valid(raw,'jsonb') THEN raw::jsonb END
$$;

CREATE FUNCTION iot.project_record(
    payload_id bigint, technical_key text, raw_value jsonb, unit text DEFAULT NULL
) RETURNS boolean LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    r iot_raw.records%ROWTYPE;
    mapping record;
    lexeme text;
    n numeric;
    b boolean;
    t text;
    q iot.quality;
    problem text;
    device_clock jsonb;
BEGIN
    SELECT * INTO STRICT r FROM iot_raw.records WHERE id=payload_id;
    SELECT s.id,s.channel_id,s.factor,s.conversion,s.raw_unit,m.code,m.value_kind,m.aggregation,m.minimum,m.maximum
    INTO mapping
    FROM iot.source_addresses a
    JOIN iot.channel_sources s ON s.address_id=a.id
    JOIN iot.channels c ON c.id=s.channel_id
    JOIN iot.metric_types m ON m.code=c.metric_code
    WHERE a.source_code=r.source_code AND a.technical_key=project_record.technical_key
      AND s.valid_during @> r.event_at;
    IF NOT FOUND THEN
        INSERT INTO iot_raw.transformation_errors(record_id,technical_key,reason)
        VALUES (r.id,technical_key,'source mapping missing at observation time') ON CONFLICT DO NOTHING;
        RETURN false;
    END IF;

    q := 'valid';
    IF mapping.conversion='energy' AND jsonb_typeof(raw_value)='object' THEN
        device_clock := raw_value - '0';
        lexeme := raw_value->>'0';
    ELSE
        lexeme := raw_value #>> '{}';
    END IF;
    IF lexeme='unavailable' THEN q := 'unavailable';
    ELSIF lexeme IS NULL OR lexeme='unknown' THEN q := 'unknown';
    ELSIF mapping.value_kind='numeric' THEN
        IF r.source_code='ha-home' AND mapping.raw_unit IS DISTINCT FROM unit THEN
            problem := 'unexpected or missing source unit';
        ELSIF length(lexeme)>64 OR lexeme !~ '^[-+]?[0-9]+([.][0-9]+)?([eE][-+]?[0-9]{1,3})?$'
            OR NOT pg_input_is_valid(lexeme,'numeric') THEN
            problem := 'invalid numeric value';
        ELSE
            n := lexeme::numeric * mapping.factor;
            IF n < mapping.minimum OR n > mapping.maximum THEN problem := 'value outside metric bounds'; END IF;
        END IF;
    ELSIF mapping.value_kind='boolean' THEN
        CASE lexeme WHEN 'true' THEN b := true; WHEN 'on' THEN b := true;
                    WHEN 'false' THEN b := false; WHEN 'off' THEN b := false;
                    ELSE problem := 'invalid boolean value'; END CASE;
    ELSE
        t := lexeme;
        IF mapping.conversion='enum' AND mapping.code='startup_behavior' THEN
            t := CASE lexeme WHEN '0' THEN 'off' WHEN '1' THEN 'on'
                             WHEN '2' THEN 'toggle' WHEN '255' THEN 'previous' END;
            IF t IS NULL THEN problem := 'unknown startup enumeration'; END IF;
        END IF;
    END IF;
    IF problem IS NOT NULL THEN
        q := 'invalid'; n := NULL; b := NULL; t := NULL;
        INSERT INTO iot_raw.transformation_errors(record_id,technical_key,reason)
        VALUES (r.id,technical_key,problem) ON CONFLICT DO NOTHING;
    END IF;

    INSERT INTO iot.observations (
        channel_id,channel_source_id,source_code,metric_code,value_kind,aggregation,
        source_record_id,observed_at,source_event_at,time_basis,value_numeric,value_boolean,value_text,quality,source_clock)
    VALUES (mapping.channel_id,mapping.id,r.source_code,mapping.code,mapping.value_kind,mapping.aggregation,
        r.id,r.event_at,r.source_event_at,CASE WHEN r.kind='snapshot' THEN 'snapshot' ELSE 'source' END,
        n,b,t,q,device_clock)
    ON CONFLICT (source_record_id,channel_source_id) DO NOTHING;
    RETURN q<>'invalid';
END
$$;

CREATE FUNCTION iot.record_property(device bigint, property text, candidate jsonb,
    at_time timestamptz, record_id bigint) RETURNS void
LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    prop bigint;
    current_row iot.device_config_history%ROWTYPE;
    next_start timestamptz;
BEGIN
    IF candidate IS NULL OR candidate='null' OR candidate='""' THEN RETURN; END IF;
    INSERT INTO iot.device_properties(device_id,code) VALUES (device,property) ON CONFLICT DO NOTHING;
    SELECT id INTO STRICT prop FROM iot.device_properties
    WHERE device_id=device AND code=property FOR UPDATE;
    SELECT * INTO current_row FROM iot.device_config_history
    WHERE property_id=prop AND valid_during @> at_time;
    IF FOUND THEN
        IF current_row.value=candidate THEN RETURN; END IF;
        IF at_time=lower(current_row.valid_during) THEN
            IF record_id>current_row.source_record_id THEN
                UPDATE iot.device_config_history SET value=candidate,source_record_id=record_id
                WHERE id=current_row.id;
            END IF;
            RETURN;
        END IF;
        next_start := upper(current_row.valid_during);
        UPDATE iot.device_config_history SET valid_during=tstzrange(lower(valid_during),at_time,'[)')
        WHERE id=current_row.id;
    ELSE
        SELECT min(lower(valid_during)) INTO next_start FROM iot.device_config_history
        WHERE property_id=prop AND lower(valid_during)>at_time;
    END IF;
    INSERT INTO iot.device_config_history(property_id,value,valid_during,source_record_id)
    VALUES (prop,candidate,tstzrange(at_time,next_start,'[)'),record_id);
END
$$;

CREATE FUNCTION iot_raw.project_home_assistant(payload_id bigint) RETURNS boolean
LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    r iot_raw.records%ROWTYPE;
    attrs jsonb;
    device bigint;
    metric text;
    projected boolean;
BEGIN
    SELECT * INTO STRICT r FROM iot_raw.records WHERE id=payload_id;
    attrs := iot.attributes(r.payload->>'atributos');
    projected := iot.project_record(r.id,r.payload->>'entidade_id',r.payload->'estado',attrs->>'unit_of_measurement');
    SELECT c.device_id,c.metric_code INTO device,metric
    FROM iot.observations o JOIN iot.channels c ON c.id=o.channel_id
    WHERE o.source_record_id=r.id;
    IF metric='update_state' THEN
        PERFORM iot.record_property(device,'firmware_version',attrs->'installed_version',r.event_at,r.id);
    ELSIF metric='startup_behavior' AND projected AND r.payload->>'estado' IN ('off','on','toggle','previous') THEN
        PERFORM iot.record_property(device,'startup_behavior',r.payload->'estado',r.event_at,r.id);
    END IF;
    RETURN projected;
END
$$;

CREATE FUNCTION iot_raw.sync_home_assistant(batch_size int DEFAULT 5000) RETURNS integer
LANGUAGE plpgsql SET search_path=pg_catalog,pg_temp AS $$
DECLARE
    run_key bigint;
    inserted_count integer;
    checkpoint iot_raw.checkpoints%ROWTYPE;
    upper_bound bigint;
    possible_gap boolean;
BEGIN
    PERFORM pg_advisory_xact_lock(932507,1);
    SELECT * INTO checkpoint FROM iot_raw.checkpoints WHERE name='home_assistant';
    SELECT max(state_id) INTO upper_bound FROM iot_raw.recorder_states;
    IF checkpoint.high_watermark IS NOT NULL AND (upper_bound IS NULL OR upper_bound<checkpoint.high_watermark) THEN
        UPDATE iot_raw.checkpoints SET gap_possible=true WHERE name='home_assistant';
        INSERT INTO iot_raw.ingestion_runs(source_code,operation,status,finished_at,detail)
        VALUES ('ha-home','poll','failed',clock_timestamp(),'source watermark regressed; review source generation');
        RETURN -1;
    END IF;
    possible_gap := coalesce(checkpoint.gap_possible,false) OR
        (checkpoint.processed_at IS NOT NULL AND clock_timestamp()-checkpoint.processed_at>interval '9 days');
    INSERT INTO iot_raw.ingestion_runs(source_code,operation) VALUES ('ha-home','poll') RETURNING id INTO run_key;
    -- Reconcile the entire retained ID range. Never assume a lower ID had
    -- committed when a higher ID became visible. Unique keys make replay cheap.
    WITH selected AS (
        SELECT v.* FROM iot_raw.recorder_states v
        WHERE v.state_id<=upper_bound AND NOT EXISTS (
            SELECT 1 FROM iot_raw.records r WHERE r.source_code='ha-home' AND r.kind='state'
            AND r.event_key='postgres/'||v.state_id)
        ORDER BY v.state_id LIMIT batch_size
    ), added AS (
        INSERT INTO iot_raw.records(source_code,kind,event_key,event_at,source_event_at,run_id,payload)
        SELECT 'ha-home','state','postgres/'||state_id,observed_at,observed_at,run_key,payload FROM selected
        ON CONFLICT (source_code,kind,event_key) DO NOTHING RETURNING id
    )
    SELECT count(*) INTO inserted_count FROM (SELECT iot_raw.project_home_assistant(id) FROM added) projected;
    INSERT INTO iot_raw.records(source_code,kind,event_key,event_at,source_event_at,run_id,payload)
    SELECT 'ha-home','statistic',k.key,v.event_at,v.event_at,run_key,v.payload
    FROM iot_raw.recorder_statistics v
    CROSS JOIN LATERAL (VALUES ('postgres/'||v.kind||'/'||v.id||'/'||md5(v.payload::text))) k(key)
    WHERE NOT EXISTS (SELECT 1 FROM iot_raw.records r
        WHERE r.source_code='ha-home' AND r.kind='statistic' AND r.event_key=k.key)
    ON CONFLICT (source_code,kind,event_key) DO NOTHING;
    INSERT INTO iot_raw.checkpoints(name,high_watermark,processed_at,gap_possible,run_id)
    VALUES ('home_assistant',upper_bound,clock_timestamp(),possible_gap,run_key)
    ON CONFLICT (name) DO UPDATE SET high_watermark=greatest(iot_raw.checkpoints.high_watermark,excluded.high_watermark),
        processed_at=excluded.processed_at,gap_possible=excluded.gap_possible,run_id=excluded.run_id;
    UPDATE iot_raw.ingestion_runs SET status='ok',finished_at=clock_timestamp(),inserted=inserted_count,
        detail=CASE WHEN possible_gap THEN 'recorder retention or source reset requires reconciliation' END WHERE id=run_key;
    RETURN inserted_count;
END
$$;

CREATE FUNCTION iot_raw.verify_ha_identity(document jsonb) RETURNS void
LANGUAGE plpgsql SET search_path=pg_catalog,pg_temp AS $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM iot.source_addresses a
        JOIN iot.channel_sources s ON s.address_id=a.id AND upper_inf(s.valid_during)
        WHERE a.source_code='ha-home' AND a.ha_unique_id IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM jsonb_array_elements(document->'registry') row
            WHERE row->>'entity'=a.ha_entity_id AND row->>'unique_id'=a.ha_unique_id
        )
    ) THEN
        RAISE EXCEPTION 'Home Assistant registry changed; a reviewed identity mapping is required';
    END IF;
END
$$;

CREATE FUNCTION iot_raw.sync_matter(document jsonb) RETURNS integer
LANGUAGE plpgsql SET search_path=pg_catalog,pg_temp AS $$
DECLARE
    run_key bigint;
    rec bigint;
    node jsonb;
    config jsonb;
    binding record;
    attribute jsonb;
    capability record;
    cap_min numeric;
    cap_max numeric;
    cap_details jsonb;
    inserted_count integer := 0;
    captured timestamptz := (document->>'captured_at')::timestamptz;
    path text;
    serial text;
BEGIN
    PERFORM pg_advisory_xact_lock(932507,2);
    INSERT INTO iot_raw.ingestion_runs(source_code,operation) VALUES ('matter-home','snapshot') RETURNING id INTO run_key;
    FOR node IN SELECT value FROM jsonb_array_elements(document->'nodes') LOOP
        rec := NULL;
        INSERT INTO iot_raw.records(source_code,kind,event_key,event_at,run_id,payload)
        VALUES ('matter-home','snapshot',(node->>'node')||'/'||extract(epoch FROM captured),captured,run_key,node)
        ON CONFLICT (source_code,kind,event_key) DO NOTHING RETURNING id INTO rec;
        IF rec IS NULL THEN
            IF NOT EXISTS (SELECT 1 FROM iot_raw.records WHERE source_code='matter-home' AND kind='snapshot'
                AND event_key=(node->>'node')||'/'||extract(epoch FROM captured) AND payload=node) THEN
                RAISE EXCEPTION 'Matter snapshot identity reused with different content';
            END IF;
            CONTINUE;
        END IF;
        inserted_count := inserted_count + 1;
        FOR binding IN
            SELECT a.technical_key,a.matter_endpoint,a.matter_cluster,a.matter_attribute,m.code,d.id AS device_id,cs.id AS binding_id
            FROM iot.source_addresses a JOIN iot.channel_sources cs ON cs.address_id=a.id
            JOIN iot.channels c ON c.id=cs.channel_id JOIN iot.devices d ON d.id=c.device_id
            JOIN iot.metric_types m ON m.code=c.metric_code
            WHERE a.source_code='matter-home' AND a.matter_node=(node->>'node')::bigint
              AND a.matter_fabric=node->>'fabric' AND cs.valid_during @> captured
        LOOP
            path := concat_ws('/',binding.matter_endpoint,binding.matter_cluster,binding.matter_attribute);
            serial := coalesce(node->'attributes'->>concat_ws('/',binding.matter_endpoint,57,15),
                               node->'attributes'->>'0/40/15');
            IF node->>'available'='true' AND EXISTS (
                SELECT 1 FROM iot.device_identifiers d WHERE d.device_id=binding.device_id AND d.kind='serial'
            ) AND NOT EXISTS (
                SELECT 1 FROM iot.device_identifiers d WHERE d.device_id=binding.device_id AND d.kind='serial'
                AND d.identifier=serial
            ) THEN
                INSERT INTO iot_raw.transformation_errors(record_id,technical_key,reason)
                VALUES (rec,binding.technical_key,'Matter serial changed or absent') ON CONFLICT DO NOTHING;
                CONTINUE;
            END IF;
            attribute := CASE WHEN binding.matter_endpoint IS NULL THEN node->'available' ELSE node->'attributes'->path END;
            IF node->>'available'='false' AND binding.code='reachable' THEN
                attribute := 'false';
            ELSIF node->>'available'='false'
                  OR node->'attributes'->>concat_ws('/',binding.matter_endpoint,57,17)='false' THEN
                attribute := '"unavailable"';
            END IF;
            IF attribute IS NOT NULL THEN PERFORM iot.project_record(rec,binding.technical_key,attribute); END IF;
            IF node->>'available'='true' AND binding.code IN ('firmware_version','startup_behavior') THEN
                SELECT coalesce(to_jsonb(o.value_text),to_jsonb(o.value_numeric)) INTO config
                FROM iot.observations o WHERE o.source_record_id=rec AND o.channel_source_id=binding.binding_id AND o.quality='valid';
                PERFORM iot.record_property(binding.device_id,binding.code,config,captured,rec);
            END IF;
            IF binding.code IN ('temperature','humidity','voltage','current','active_power') THEN
                cap_details := '{}'::jsonb; cap_min := NULL; cap_max := NULL;
                IF binding.code IN ('temperature','humidity') THEN
                    cap_min := (node->'attributes'->>concat_ws('/',binding.matter_endpoint,binding.matter_cluster,1))::numeric/100;
                    cap_max := (node->'attributes'->>concat_ws('/',binding.matter_endpoint,binding.matter_cluster,2))::numeric/100;
                ELSE
                    cap_details := jsonb_build_object('meter_accuracy',
                        node->'attributes'->concat_ws('/',binding.matter_endpoint,144,2));
                END IF;
                SELECT id,valid_during,minimum,maximum,details INTO capability FROM iot.channel_capabilities
                WHERE channel_source_id=binding.binding_id AND upper_inf(valid_during) FOR UPDATE;
                IF NOT FOUND OR (captured>lower(capability.valid_during)
                    AND (capability.minimum,capability.maximum,capability.details)
                       IS DISTINCT FROM (cap_min,cap_max,cap_details)) THEN
                    UPDATE iot.channel_capabilities
                    SET valid_during=tstzrange(lower(valid_during),captured,'[)') WHERE id=capability.id;
                    INSERT INTO iot.channel_capabilities(channel_source_id,valid_during,minimum,maximum,details,source_record_id)
                    VALUES (binding.binding_id,tstzrange(captured,NULL,'[)'),cap_min,cap_max,cap_details,rec);
                END IF;
            END IF;
        END LOOP;
    END LOOP;
    IF NOT EXISTS (SELECT 1 FROM jsonb_array_elements(document->'nodes')) THEN
        RAISE EXCEPTION 'Matter source returned no nodes';
    END IF;
    INSERT INTO iot_raw.checkpoints(name,processed_at,run_id)
    VALUES ('matter',captured,run_key)
    ON CONFLICT (name) DO UPDATE SET processed_at=greatest(iot_raw.checkpoints.processed_at,excluded.processed_at),
        run_id=CASE WHEN excluded.processed_at>=iot_raw.checkpoints.processed_at THEN excluded.run_id ELSE iot_raw.checkpoints.run_id END;
    UPDATE iot_raw.ingestion_runs SET status='ok',finished_at=clock_timestamp(),inserted=inserted_count WHERE id=run_key;
    RETURN inserted_count;
END
$$;

REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA iot, iot_raw FROM PUBLIC;
GRANT USAGE ON SCHEMA iot, iot_raw TO casa_iot_runtime;
GRANT SELECT ON ALL TABLES IN SCHEMA iot, iot_raw TO casa_iot_runtime;
GRANT INSERT ON iot_raw.records,iot_raw.transformation_errors,iot.observations,
    iot.device_properties,iot.device_config_history,iot.channel_capabilities TO casa_iot_runtime;
GRANT INSERT,UPDATE ON iot_raw.ingestion_runs,iot_raw.checkpoints TO casa_iot_runtime;
GRANT UPDATE ON iot.device_properties,iot.device_config_history,iot.channel_capabilities TO casa_iot_runtime;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA iot, iot_raw TO casa_iot_runtime;
GRANT EXECUTE ON FUNCTION iot.attributes(text),iot.project_record(bigint,text,jsonb,text),
    iot.record_property(bigint,text,jsonb,timestamptz,bigint),iot_raw.project_home_assistant(bigint),
    iot_raw.sync_home_assistant(integer),iot_raw.sync_matter(jsonb),iot_raw.verify_ha_identity(jsonb) TO casa_iot_runtime;
