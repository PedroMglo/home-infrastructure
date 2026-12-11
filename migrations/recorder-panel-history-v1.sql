-- Run in one transaction. recorder_history_attributes is loaded from the
-- final verified SQLite snapshot before this migration.
SET LOCAL lock_timeout = '2s';
SET LOCAL statement_timeout = '25s';
SET LOCAL TIME ZONE 'UTC';

-- Reserve negative IDs in original order. This keeps the imported states
-- older than the Recorder's positive IDs, which it still allocates itself.
CREATE TEMP TABLE recorder_history_states ON COMMIT DROP AS
WITH archive AS (
    SELECT (b.dados->>'id_registo')::bigint AS source_id,
           b.dados->>'entidade_id' AS entity_id,
           b.dados->>'atributos' AS shared_attrs,
           jsonb_populate_record(NULL::recorder_live.states, b.dados->'registo') AS original
    FROM bronze.dispositivos_raw b
    WHERE b.dados->>'origem' = 'sqlite'
)
SELECT a.source_id, a.entity_id, a.shared_attrs, a.original, m.metadata_id,
       a.source_id - (max(a.source_id) OVER () + 1) AS state_id
FROM archive a
LEFT JOIN recorder_live.states_meta m USING (entity_id);

LOCK TABLE recorder_live.state_attributes, recorder_live.states IN SHARE ROW EXCLUSIVE MODE;

DO $preflight$
BEGIN
    IF (SELECT max(schema_version) FROM recorder_live.schema_changes) IS DISTINCT FROM 53
       OR NOT EXISTS (
           SELECT 1 FROM pg_trigger WHERE tgrelid = 'recorder_live.states'::regclass
           AND tgname = 'copiar_estado_para_bronze' AND tgenabled = 'O'
       )
       OR EXISTS (SELECT 1 FROM recorder_live.states WHERE state_id <= 0)
       OR (SELECT count(*) FROM recorder_history_states) <> 721
       OR EXISTS (
           SELECT 1 FROM recorder_history_states h
           LEFT JOIN recorder_history_states previous ON previous.source_id = (h.original).old_state_id
           LEFT JOIN recorder_history_attributes a ON a.source_id = (h.original).attributes_id
           WHERE h.metadata_id IS NULL OR h.source_id <= 0
              OR (h.original).state_id IS DISTINCT FROM h.source_id
              OR (h.original).event_id IS NOT NULL OR (h.original).last_updated_ts IS NULL
              OR ((h.original).old_state_id IS NOT NULL
                  AND (previous.source_id IS NULL OR previous.entity_id <> h.entity_id))
              OR ((h.original).attributes_id IS NOT NULL
                  AND (a.source_id IS NULL OR a.shared_attrs IS DISTINCT FROM h.shared_attrs))
              OR (h.original).last_updated_ts >= (
                  SELECT min(last_updated_ts) FROM recorder_live.states
              )
       ) THEN
        RAISE EXCEPTION 'Recorder schema or historical archive does not match the reviewed input';
    END IF;
END
$preflight$;

INSERT INTO recorder_live.state_attributes (hash, shared_attrs)
SELECT DISTINCT a.hash, a.shared_attrs
FROM recorder_history_attributes a
JOIN recorder_history_states h ON (h.original).attributes_id = a.source_id
WHERE NOT EXISTS (
    SELECT 1 FROM recorder_live.state_attributes existing
    WHERE existing.hash IS NOT DISTINCT FROM a.hash
      AND existing.shared_attrs IS NOT DISTINCT FROM a.shared_attrs
);

CREATE TEMP TABLE recorder_history_attribute_ids ON COMMIT DROP AS
SELECT a.source_id, min(existing.attributes_id) AS attributes_id
FROM recorder_history_attributes a
JOIN recorder_live.state_attributes existing
  ON existing.hash IS NOT DISTINCT FROM a.hash
 AND existing.shared_attrs IS NOT DISTINCT FROM a.shared_attrs
GROUP BY a.source_id;

-- These rows are already in bronze under their SQLite identity. The lock
-- keeps live writers out until this transaction restores the bronze trigger.
ALTER TABLE recorder_live.states DISABLE TRIGGER copiar_estado_para_bronze;

INSERT INTO recorder_live.states (
    state_id, entity_id, state, attributes, event_id,
    last_changed, last_changed_ts, last_reported_ts, last_updated, last_updated_ts,
    old_state_id, attributes_id, context_id, context_user_id, context_parent_id, origin_idx,
    context_id_bin, context_user_id_bin, context_parent_id_bin, metadata_id
)
SELECT h.state_id, (h.original).entity_id, (h.original).state, (h.original).attributes, NULL,
       (h.original).last_changed, (h.original).last_changed_ts, (h.original).last_reported_ts,
       (h.original).last_updated, (h.original).last_updated_ts, previous.state_id,
       a.attributes_id, (h.original).context_id, (h.original).context_user_id,
       (h.original).context_parent_id, (h.original).origin_idx,
       (h.original).context_id_bin, (h.original).context_user_id_bin,
       (h.original).context_parent_id_bin, h.metadata_id
FROM recorder_history_states h
LEFT JOIN recorder_history_states previous ON previous.source_id = (h.original).old_state_id
LEFT JOIN recorder_history_attribute_ids a ON a.source_id = (h.original).attributes_id
ORDER BY h.state_id;

ALTER TABLE recorder_live.states ENABLE TRIGGER copiar_estado_para_bronze;

DO $verify$
BEGIN
    IF (SELECT count(*) FROM recorder_live.states
         WHERE state_id < 0) <> (SELECT count(*) FROM recorder_history_states)
       OR EXISTS (
           SELECT 1 FROM recorder_history_states h
           LEFT JOIN recorder_live.states s USING (state_id)
           LEFT JOIN recorder_live.state_attributes a USING (attributes_id)
           WHERE s.metadata_id IS DISTINCT FROM h.metadata_id
              OR s.state IS DISTINCT FROM (h.original).state
              OR s.last_updated_ts IS DISTINCT FROM (h.original).last_updated_ts
              OR ((h.original).attributes_id IS NOT NULL
                  AND (s.attributes_id IS NULL OR a.shared_attrs IS DISTINCT FROM h.shared_attrs))
       )
       OR EXISTS (SELECT 1 FROM bronze.dispositivos_raw WHERE dados->>'origem'='postgres'
                  AND (dados->>'id_registo')::bigint < 0) THEN
        RAISE EXCEPTION 'Imported Recorder history does not match bronze';
    END IF;
END
$verify$;
