-- Used only during migration, then dropped during cutover.
CREATE FUNCTION iot_raw.backfill_legacy() RETURNS integer
LANGUAGE plpgsql SET search_path=pg_catalog,pg_temp AS $$
DECLARE
    run_key bigint;
    inserted_count integer := 0;
    item bigint;
BEGIN
    PERFORM pg_advisory_xact_lock(932507,1);
    INSERT INTO iot_raw.ingestion_runs(source_code,operation) VALUES ('ha-home','legacy_backfill') RETURNING id INTO run_key;
    FOR item IN
        WITH new_records AS (
            INSERT INTO iot_raw.records (source_code,kind,event_key,event_at,source_event_at,run_id,payload,provenance)
            SELECT 'ha-home','state',(b.dados->>'origem')||'/'||(b.dados->>'id_registo'),
                   b.observado_em,b.observado_em,run_key,b.dados,
                   jsonb_build_object('legacy_id',b.id,'device_id',b.dispositivo_id,'received_at',b.recebido_em)
            FROM bronze.dispositivos_raw b
            ON CONFLICT (source_code,kind,event_key) DO NOTHING RETURNING id,event_at
        ) SELECT id FROM new_records ORDER BY event_at,id
    LOOP
        PERFORM iot_raw.project_home_assistant(item);
        inserted_count := inserted_count + 1;
    END LOOP;

    IF EXISTS (
        SELECT 1 FROM bronze.dispositivos_raw b JOIN iot_raw.records r
            ON r.source_code='ha-home' AND r.kind='state'
            AND r.event_key=(b.dados->>'origem')||'/'||(b.dados->>'id_registo')
        WHERE (r.payload #- '{registo,last_reported_ts}') IS DISTINCT FROM
              (b.dados #- '{registo,last_reported_ts}')
    ) THEN
        RAISE EXCEPTION 'a source revision changes more than the mutable last-reported timestamp';
    END IF;
    INSERT INTO iot_raw.record_revisions (record_id,provenance,original_payload)
    SELECT r.id,'legacy-trigger',b.dados
    FROM bronze.dispositivos_raw b JOIN iot_raw.records r ON r.source_code='ha-home' AND r.kind='state'
      AND r.event_key=(b.dados->>'origem')||'/'||(b.dados->>'id_registo')
    WHERE r.payload IS DISTINCT FROM b.dados
    ON CONFLICT DO NOTHING;
    UPDATE iot_raw.records r SET provenance=r.provenance ||
        jsonb_build_object('legacy_id',b.id,'device_id',b.dispositivo_id,'received_at',b.recebido_em)
    FROM bronze.dispositivos_raw b
    WHERE r.source_code='ha-home' AND r.kind='state'
      AND r.event_key=(b.dados->>'origem')||'/'||(b.dados->>'id_registo')
      AND r.provenance->>'legacy_id' IS DISTINCT FROM b.id::text;
    UPDATE iot_raw.ingestion_runs SET status='ok',finished_at=clock_timestamp(),inserted=inserted_count WHERE id=run_key;
    RETURN inserted_count;
END
$$;
REVOKE ALL ON FUNCTION iot_raw.backfill_legacy() FROM PUBLIC;

CREATE VIEW iot_raw.legacy_reconciliation AS
SELECT b.dados->>'origem' AS origin,b.dados->>'entidade_id' AS entity,
       count(*) AS legacy_count,count(r.id) AS raw_count,count(o.id) AS normalized_count,
       count(*) FILTER(WHERE (r.payload IS DISTINCT FROM b.dados AND revision.original_payload IS DISTINCT FROM b.dados)
           OR o.observed_at IS DISTINCT FROM b.observado_em
           OR (o.quality::text IS DISTINCT FROM CASE b.dados->>'estado'
               WHEN 'unknown' THEN 'unknown' WHEN 'unavailable' THEN 'unavailable' ELSE 'valid' END)
           OR (o.quality='valid' AND CASE o.value_kind
               WHEN 'numeric' THEN o.value_numeric IS DISTINCT FROM
                    CASE WHEN pg_input_is_valid(b.dados->>'estado','numeric') THEN (b.dados->>'estado')::numeric END
               WHEN 'boolean' THEN o.value_boolean IS DISTINCT FROM ((b.dados->>'estado')='on')
               WHEN 'text' THEN o.value_text IS DISTINCT FROM b.dados->>'estado' END)) AS differences,
       min(b.observado_em) AS first_at,max(b.observado_em) AS last_at,
       count(*) FILTER(WHERE o.quality='unavailable') AS unavailable,
       count(*) FILTER(WHERE o.quality='unknown') AS unknown,
       count(revision.record_id) AS preserved_revisions
FROM bronze.dispositivos_raw b
LEFT JOIN iot_raw.records r ON r.source_code='ha-home' AND r.kind='state'
    AND r.event_key=(b.dados->>'origem')||'/'||(b.dados->>'id_registo')
LEFT JOIN iot.observations o ON o.source_record_id=r.id
LEFT JOIN iot_raw.record_revisions revision ON revision.record_id=r.id AND revision.provenance='legacy-trigger'
GROUP BY 1,2;
