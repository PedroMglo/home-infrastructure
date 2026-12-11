INSERT INTO iot_raw.sources (code, protocol, description) VALUES
('ha-home','home_assistant','Recorder de produção, incluindo o arquivo SQLite do mesmo Home Assistant'),
('matter-home','matter','Atributos autorizados do Matter Server local');

INSERT INTO iot.metric_types (code, description, value_kind, unit, aggregation, minimum, maximum) VALUES
('temperature','Temperatura do ar','numeric','°C','gauge',-273.15,NULL),
('humidity','Humidade relativa','numeric','%','gauge',0,100),
('water_leak','Deteção de fuga','boolean',NULL,'state',NULL,NULL),
('switch_state','Estado do relé','boolean',NULL,'state',NULL,NULL),
('voltage','Tensão eficaz','numeric','V','gauge',0,NULL),
('current','Corrente eficaz','numeric','A','gauge',0,NULL),
('active_power','Potência ativa com sinal','numeric','W','gauge',NULL,NULL),
('energy_imported_total','Energia importada acumulada','numeric','kWh','counter',0,NULL),
('energy_exported_total','Energia exportada acumulada','numeric','kWh','counter',0,NULL),
('energy_imported_period','Energia importada no intervalo da fonte','numeric','kWh','interval',0,NULL),
('energy_exported_period','Energia exportada no intervalo da fonte','numeric','kWh','interval',0,NULL),
('reachable','Disponibilidade explícita reportada pela fonte','boolean',NULL,'state',NULL,NULL),
('reboot_count','Contador de reinícios','numeric',NULL,'counter',0,NULL),
('uptime','Tempo de funcionamento','numeric','s','gauge',0,NULL),
('battery_level','Carga da bateria','numeric','%','gauge',0,100),
('signal_strength','Intensidade do sinal','numeric','dBm','gauge',NULL,NULL),
('firmware_version','Versão de firmware','text',NULL,'state',NULL,NULL),
('update_state','Estado de atualização de firmware','text',NULL,'state',NULL,NULL),
('startup_behavior','Comportamento no regresso da alimentação','text',NULL,'state',NULL,NULL),
('identify_state','Estado técnico de identificação','text',NULL,'state',NULL,NULL);

CREATE FUNCTION iot.seed_inventory(document jsonb) RETURNS void
LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    home bigint;
BEGIN
    INSERT INTO iot.locations (name,kind) VALUES ('Casa','home')
    ON CONFLICT (parent_id,name) DO NOTHING;
    SELECT id INTO STRICT home FROM iot.locations WHERE parent_id IS NULL AND name='Casa';
    INSERT INTO iot.locations (parent_id,name,kind)
    SELECT DISTINCT home, item->>'location', 'room'
    FROM jsonb_array_elements(document->'devices') item WHERE item->>'location' IS NOT NULL
    ON CONFLICT (parent_id,name) DO NOTHING;

    INSERT INTO iot.device_models (manufacturer,model,category)
    SELECT DISTINCT item->>'manufacturer',item->>'model',item->>'category'
    FROM jsonb_array_elements(document->'devices') item
    ON CONFLICT (manufacturer,model) DO NOTHING;

    INSERT INTO iot.devices (inventory_key,model_id,name,hardware_version,usage_role)
    SELECT item->>'key',m.id,item->>'name',item->>'hardware',item->>'usage_role'
    FROM jsonb_array_elements(document->'devices') item
    JOIN iot.device_models m ON (m.manufacturer,m.model)=(item->>'manufacturer',item->>'model')
    ON CONFLICT (inventory_key) DO NOTHING;

    UPDATE iot.devices d SET parent_id=p.id
    FROM jsonb_array_elements(document->'devices') item
    JOIN iot.devices p ON p.inventory_key=item->>'parent'
    WHERE d.inventory_key=item->>'key' AND d.parent_id IS DISTINCT FROM p.id;

    INSERT INTO iot.device_location_history (device_id,location_id,valid_during)
    SELECT d.id,l.id,tstzrange((item->>'location_observed_from')::timestamptz,NULL,'[)')
    FROM jsonb_array_elements(document->'devices') item
    JOIN iot.devices d ON d.inventory_key=item->>'key'
    JOIN iot.locations l ON l.name=item->>'location' AND l.parent_id=home
    WHERE item->>'location_observed_from' IS NOT NULL
      AND NOT EXISTS (SELECT 1 FROM iot.device_location_history h WHERE h.device_id=d.id);

    INSERT INTO iot.device_identifiers (device_id,authority,kind,identifier)
    SELECT d.id,k->>'authority',k->>'kind',k->>'value'
    FROM jsonb_array_elements(document->'devices') item
    JOIN iot.devices d ON d.inventory_key=item->>'key'
    CROSS JOIN LATERAL jsonb_array_elements(coalesce(item->'identifiers','[]')) k
    ON CONFLICT DO NOTHING;

    INSERT INTO iot.channels (device_id,metric_code)
    SELECT DISTINCT d.id,b->>'metric'
    FROM jsonb_array_elements(document->'bindings') b
    JOIN iot.devices d ON d.inventory_key=b->>'device'
    ON CONFLICT (device_id,metric_code,label) DO NOTHING;

    INSERT INTO iot.source_addresses (
        source_code,technical_key,ha_entity_id,ha_unique_id,
        matter_fabric,matter_node,matter_endpoint,matter_cluster,matter_attribute)
    SELECT b->>'source',b->>'key',b->>'entity',b->>'unique_id',
           b->>'fabric',(b->>'node')::bigint,(b->>'endpoint')::int,
           (b->>'cluster')::bigint,(b->>'attribute')::bigint
    FROM jsonb_array_elements(document->'bindings') b
    ON CONFLICT (source_code,technical_key) DO NOTHING;

    INSERT INTO iot.channel_sources (
        channel_id,address_id,source_code,valid_during,raw_unit,factor,conversion,canonical)
    SELECT c.id,a.id,a.source_code,tstzrange((b->>'from')::timestamptz,NULL,'[)'),
           b->>'raw_unit',coalesce((b->>'factor')::numeric,1),
           coalesce(b->>'conversion','identity'),coalesce((b->>'canonical')::boolean,true)
    FROM jsonb_array_elements(document->'bindings') b
    JOIN iot.devices d ON d.inventory_key=b->>'device'
    JOIN iot.channels c ON c.device_id=d.id AND c.metric_code=b->>'metric'
    JOIN iot.source_addresses a ON a.source_code=b->>'source' AND a.technical_key=b->>'key'
    WHERE NOT EXISTS (SELECT 1 FROM iot.channel_sources s WHERE s.address_id=a.id);

    IF EXISTS (
        SELECT 1 FROM jsonb_array_elements(document->'bindings') b
        JOIN iot.source_addresses a ON a.source_code=b->>'source' AND a.technical_key=b->>'key'
        JOIN iot.channel_sources s ON s.address_id=a.id AND upper_inf(s.valid_during)
        JOIN iot.channels c ON c.id=s.channel_id JOIN iot.devices d ON d.id=c.device_id
        WHERE (d.inventory_key,c.metric_code)<>(b->>'device',b->>'metric')
    ) THEN
        RAISE EXCEPTION 'Existing source address belongs to another device or metric';
    END IF;
END
$$;
REVOKE ALL ON FUNCTION iot.seed_inventory(jsonb) FROM PUBLIC;
