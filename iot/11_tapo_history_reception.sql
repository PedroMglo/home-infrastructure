-- Apply the PIF append target migration before this migration.
CREATE TABLE iot_raw.tapo_history_receipts (
    id text PRIMARY KEY,
    record jsonb NOT NULL CHECK (jsonb_typeof(record) = 'object')
);

CREATE ROLE casa_tapo_pif_windows NOLOGIN NOINHERIT;
CREATE ROLE casa_tapo_pif_raw NOLOGIN NOINHERIT;

GRANT CONNECT ON DATABASE casa_tapo TO casa_tapo_pif_windows, casa_tapo_pif_raw;
GRANT USAGE ON SCHEMA iot_raw TO casa_tapo_pif_windows, casa_tapo_pif_raw;
GRANT SELECT ON iot_raw.recorder_restart_windows TO casa_tapo_pif_windows;
GRANT USAGE ON SCHEMA public TO casa_tapo_pif_raw;
GRANT SELECT, INSERT ON iot_raw.tapo_history_receipts, public.pif_append_receipts TO casa_tapo_pif_raw;

ALTER ROLE casa_tapo_pif_windows IN DATABASE casa_tapo SET default_transaction_read_only = on;
