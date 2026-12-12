-- Credentials and LOGIN are issued separately in the private operator handoff.
CREATE ROLE casa_tapo_pif_windows_prod NOLOGIN NOINHERIT;
CREATE ROLE casa_tapo_pif_raw_prod NOLOGIN NOINHERIT;

GRANT CONNECT ON DATABASE casa_tapo TO casa_tapo_pif_windows_prod, casa_tapo_pif_raw_prod;
GRANT USAGE ON SCHEMA iot_raw TO casa_tapo_pif_windows_prod, casa_tapo_pif_raw_prod;
GRANT SELECT ON iot_raw.recorder_restart_windows TO casa_tapo_pif_windows_prod;
GRANT USAGE ON SCHEMA public TO casa_tapo_pif_raw_prod;
GRANT SELECT, INSERT ON iot_raw.tapo_history_receipts, public.pif_append_receipts TO casa_tapo_pif_raw_prod;

ALTER ROLE casa_tapo_pif_windows_prod IN DATABASE casa_tapo SET default_transaction_read_only = on;
