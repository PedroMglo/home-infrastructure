CREATE ROLE casa_tapo_recorder
    NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;

CREATE SCHEMA recorder_live;
GRANT USAGE, CREATE ON SCHEMA recorder_live TO casa_tapo_recorder;
ALTER ROLE casa_tapo_recorder IN DATABASE casa_tapo SET search_path = recorder_live;
