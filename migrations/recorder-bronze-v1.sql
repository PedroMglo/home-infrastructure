-- Apply with a single transaction after loading the two temporary input tables
-- emitted by tools/recorder-bronze-input.py.
SET LOCAL lock_timeout = '2s';
SET LOCAL statement_timeout = '25s';

CREATE SCHEMA recorder_device_bridge;
CREATE TABLE recorder_device_bridge.entidades (
    entidade_id text PRIMARY KEY,
    dispositivo_id text NOT NULL
);
INSERT INTO recorder_device_bridge.entidades
SELECT entidade_id, dispositivo_id FROM recorder_bronze_entities;

CREATE UNIQUE INDEX dispositivos_raw_recorder_record_uidx
    ON bronze.dispositivos_raw ((dados->>'origem'), (dados->>'id_registo'));

INSERT INTO bronze.dispositivos_raw (dispositivo_id, observado_em, dados)
SELECT dispositivo_id, observado_em, dados
FROM recorder_bronze_history
ORDER BY observado_em, (dados->>'id_registo')::bigint
ON CONFLICT ((dados->>'origem'), (dados->>'id_registo')) DO NOTHING;

CREATE ROLE casa_tapo_bronze_writer
    NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
GRANT USAGE ON SCHEMA bronze, recorder_device_bridge, recorder_live TO casa_tapo_bronze_writer;
GRANT SELECT ON recorder_device_bridge.entidades, recorder_live.states_meta,
    recorder_live.state_attributes TO casa_tapo_bronze_writer;
GRANT INSERT (dispositivo_id, observado_em, dados), SELECT (dados)
    ON bronze.dispositivos_raw TO casa_tapo_bronze_writer;
GRANT USAGE ON SEQUENCE bronze.dispositivos_raw_id_seq TO casa_tapo_bronze_writer;

CREATE FUNCTION recorder_device_bridge.inserir_estado(
    estado recorder_live.states
) RETURNS void
LANGUAGE sql
SET search_path = pg_catalog, pg_temp
AS $function$
    INSERT INTO bronze.dispositivos_raw (dispositivo_id, observado_em, dados)
    SELECT d.dispositivo_id,
           coalesce(to_timestamp((estado).last_updated_ts), (estado).last_updated),
           jsonb_build_object(
               'origem', 'postgres',
               'id_registo', (estado).state_id,
               'entidade_id', m.entity_id,
               'estado', (estado).state,
               'atributos', coalesce(a.shared_attrs, (estado).attributes::text),
               'registo', to_jsonb(estado)
           )
    FROM recorder_live.states_meta m
    JOIN recorder_device_bridge.entidades d ON d.entidade_id = m.entity_id
    LEFT JOIN recorder_live.state_attributes a ON a.attributes_id = (estado).attributes_id
    WHERE m.metadata_id = (estado).metadata_id
    ON CONFLICT ((dados->>'origem'), (dados->>'id_registo')) DO NOTHING;
$function$;
ALTER FUNCTION recorder_device_bridge.inserir_estado(recorder_live.states)
    OWNER TO casa_tapo_bronze_writer;
REVOKE ALL ON FUNCTION recorder_device_bridge.inserir_estado(recorder_live.states) FROM PUBLIC;

CREATE FUNCTION recorder_device_bridge.copiar_estado()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, pg_temp
AS $function$
BEGIN
    IF TG_RELID <> 'recorder_live.states'::regclass THEN
        RAISE EXCEPTION 'Unexpected Recorder source table';
    END IF;
    PERFORM recorder_device_bridge.inserir_estado(NEW);
    RETURN NEW;
END;
$function$;
ALTER FUNCTION recorder_device_bridge.copiar_estado() OWNER TO casa_tapo_bronze_writer;
REVOKE ALL ON FUNCTION recorder_device_bridge.copiar_estado() FROM PUBLIC;

-- Serialize the short catch-up with the recorder's concurrent inserts.
LOCK TABLE recorder_live.states IN SHARE ROW EXCLUSIVE MODE;
CREATE TRIGGER copiar_estado_para_bronze
    AFTER INSERT ON recorder_live.states
    FOR EACH ROW EXECUTE FUNCTION recorder_device_bridge.copiar_estado();

SELECT count(*) AS estados_nativos_processados
FROM (
    SELECT recorder_device_bridge.inserir_estado(s)
    FROM recorder_live.states s
    JOIN recorder_live.states_meta m USING (metadata_id)
    JOIN recorder_device_bridge.entidades d ON d.entidade_id = m.entity_id
) AS processed;
