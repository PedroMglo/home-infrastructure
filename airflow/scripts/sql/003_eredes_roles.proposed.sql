-- ADMINISTRATIVE PROPOSAL ONLY: run after backup/review, in database acounting.
-- No credentials, execution from DAGs or implicit authority. The administrator
-- issues LOGIN/certificates separately; these owner roles cannot log in as-is.
BEGIN;
SET LOCAL lock_timeout='3s';
CREATE ROLE casa_migration_eredes_raw NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
CREATE ROLE casa_migration_eredes_dbt NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
GRANT CONNECT ON DATABASE acounting TO casa_migration_eredes_raw,casa_migration_eredes_dbt;
CREATE SCHEMA casa_migration_eredes_raw AUTHORIZATION casa_migration_eredes_raw;
CREATE SCHEMA casa_migration_eredes_raw_staging AUTHORIZATION casa_migration_eredes_raw;
CREATE SCHEMA casa_migration_staging AUTHORIZATION casa_migration_eredes_dbt;
CREATE SCHEMA casa_migration_intermediate AUTHORIZATION casa_migration_eredes_dbt;
CREATE SCHEMA casa_migration_marts AUTHORIZATION casa_migration_eredes_dbt;
REVOKE ALL ON SCHEMA casa_migration_eredes_raw,casa_migration_eredes_raw_staging,
    casa_migration_staging,casa_migration_intermediate,casa_migration_marts FROM PUBLIC;
GRANT USAGE ON SCHEMA casa_migration_eredes_raw TO casa_migration_eredes_dbt;
-- AFTER the first approved native dlt load, grant SELECT ONLY on originals,
-- captures and original_rows to dbt. No dlt state metadata/staging privileges.
-- No grants on existing raw/curated objects or on casa_tapo. Audit inherited
-- roles and PUBLIC database/schema rights before issuing workload credentials.
-- Consumers keep existing rights until tested cutover, then receive explicit
-- SELECT on approved marts. Do not grant broad default rights or superusers.
COMMIT;
