-- ADMINISTRATIVE PROPOSAL ONLY: casa_tapo. Not executed by a DAG or consumer.
-- Manager approval/credential issuance is separate. Never embed passwords.
BEGIN;
SET LOCAL lock_timeout='3s';
CREATE ROLE casa_migration_recorder_read NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
CREATE ROLE casa_migration_raw NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
CREATE ROLE casa_migration_dbt NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
GRANT CONNECT ON DATABASE casa_tapo TO casa_migration_recorder_read,casa_migration_raw,casa_migration_dbt;
GRANT USAGE ON SCHEMA iot_raw TO casa_migration_recorder_read;
GRANT SELECT ON iot_raw.recorder_states,iot_raw.recorder_statistics TO casa_migration_recorder_read;
CREATE SCHEMA casa_migration_raw AUTHORIZATION casa_migration_raw;
CREATE SCHEMA casa_migration_raw_staging AUTHORIZATION casa_migration_raw;
CREATE SCHEMA casa_migration_staging AUTHORIZATION casa_migration_dbt;
CREATE SCHEMA casa_migration_intermediate AUTHORIZATION casa_migration_dbt;
CREATE SCHEMA casa_migration_marts AUTHORIZATION casa_migration_dbt;
REVOKE ALL ON SCHEMA casa_migration_raw,casa_migration_raw_staging,
    casa_migration_staging,casa_migration_intermediate,casa_migration_marts FROM PUBLIC;
GRANT USAGE ON SCHEMA casa_migration_raw TO casa_migration_dbt;
-- After initial approved dlt load, the administrator grants SELECT only on:
-- casa_migration_raw.recorder_states, casa_migration_raw.recorder_statistics,
-- casa_migration_raw.recorder_state_current, casa_migration_raw.recorder_statistics_current,
-- casa_migration_raw.originals, casa_migration_raw.captures,
-- casa_migration_raw.legacy_iot_archive (when present and approved).
-- Do not grant dbt access to dlt state metadata or raw-staging.
-- Consumers retain their existing rights until tested cutover, then receive
-- SELECT on approved marts only; do not grant rights to PUBLIC or a superuser.
COMMIT;
