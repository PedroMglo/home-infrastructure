-- Runs only after the new timer has completed a real poll. No native
-- Recorder data is written. Its old project-owned trigger is detached.
BEGIN;
SET LOCAL lock_timeout='3s';
SET LOCAL statement_timeout='55s';
SELECT pg_advisory_xact_lock(932507,1);
LOCK TABLE recorder_live.states IN SHARE ROW EXCLUSIVE MODE;
SELECT iot_raw.backfill_legacy();
SELECT iot_raw.sync_home_assistant();

DO $check$
BEGIN
    IF EXISTS (SELECT 1 FROM iot_raw.legacy_reconciliation
              WHERE differences<>0 OR raw_count<>legacy_count OR normalized_count<>legacy_count)
       OR EXISTS (SELECT 1 FROM iot_raw.transformation_errors)
       OR NOT EXISTS (SELECT 1 FROM iot_raw.ingestion_runs
                      WHERE operation='sqlite_statistics' AND status='ok')
       OR NOT EXISTS (SELECT 1 FROM iot_raw.ingestion_runs
                      WHERE source_code='matter-home' AND operation='snapshot' AND status='ok' AND inserted>0)
       OR EXISTS (SELECT 1 FROM iot_raw.checkpoints WHERE gap_possible) THEN
        RAISE EXCEPTION 'cutover checks did not pass';
    END IF;
END
$check$;

DROP TRIGGER copiar_estado_para_bronze ON recorder_live.states RESTRICT;
INSERT INTO iot_raw.ingestion_runs(source_code,operation,status,finished_at,detail)
VALUES ('ha-home','cutover','ok',clock_timestamp(),'legacy trigger detached after final catch-up');
COMMIT;
