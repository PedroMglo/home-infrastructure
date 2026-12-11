-- Apply only after the frozen legacy dump has been restored in isolation.
BEGIN;
SET LOCAL lock_timeout='3s';
SELECT pg_advisory_xact_lock(932507,1);
LOCK TABLE bronze.dispositivos_raw IN ACCESS EXCLUSIVE MODE;

DO $check$
DECLARE
    cutoff timestamptz;
    old_table record;
    rows_exist boolean;
BEGIN
    SELECT max(finished_at) INTO cutoff FROM iot_raw.ingestion_runs WHERE operation='cutover' AND status='ok';
    IF cutoff IS NULL OR NOT EXISTS (
        SELECT 1 FROM iot_raw.ingestion_runs WHERE operation='poll' AND status='ok' AND inserted>0 AND started_at>cutoff
    ) OR EXISTS (SELECT 1 FROM pg_trigger WHERE tgrelid='recorder_live.states'::regclass
                AND tgname='copiar_estado_para_bronze')
      OR EXISTS (SELECT 1 FROM iot_raw.legacy_reconciliation
                 WHERE differences<>0 OR raw_count<>legacy_count OR normalized_count<>legacy_count)
      OR EXISTS (SELECT 1 FROM iot_raw.transformation_errors)
      OR EXISTS (SELECT 1 FROM pg_stat_activity WHERE usename IN ('casa_tapo_bronze_writer','casa_tapo_staging'))
    THEN
        RAISE EXCEPTION 'legacy cannot be retired until the post-cutover checks pass';
    END IF;
    FOR old_table IN SELECT tablename FROM pg_tables WHERE schemaname='gold'
    LOOP
        EXECUTE format('SELECT EXISTS(SELECT 1 FROM gold.%I)',old_table.tablename) INTO rows_exist;
        IF rows_exist THEN RAISE EXCEPTION 'legacy analytical table has data'; END IF;
    END LOOP;
END
$check$;

DROP VIEW iot_raw.legacy_reconciliation RESTRICT;
DROP FUNCTION iot_raw.backfill_legacy() RESTRICT;
DROP FUNCTION recorder_device_bridge.copiar_estado() RESTRICT;
DROP FUNCTION recorder_device_bridge.inserir_estado(recorder_live.states) RESTRICT;
DROP TABLE recorder_device_bridge.entidades RESTRICT;
DROP SCHEMA recorder_device_bridge RESTRICT;
DROP TABLE gold.h110,gold.p110,gold.p410m,gold.t300_1,gold.t300_2,gold.t300_3,
    gold.t310_1,gold.t310_2,gold.t310_3,gold.t310_4,gold.t315 RESTRICT;
DROP SCHEMA gold RESTRICT;
DROP TABLE bronze.dispositivos_raw RESTRICT;
DROP SCHEMA bronze RESTRICT;
REVOKE SELECT ON recorder_live.states_meta,recorder_live.state_attributes FROM casa_tapo_bronze_writer;
REVOKE USAGE ON SCHEMA recorder_live FROM casa_tapo_bronze_writer;
DROP ROLE casa_tapo_bronze_writer;
DROP ROLE casa_tapo_staging;
INSERT INTO iot_raw.ingestion_runs(source_code,operation,status,finished_at,detail)
VALUES ('ha-home','retire_legacy','ok',clock_timestamp(),'retired after positive post-cutover ingestion and zero differences');
COMMIT;
