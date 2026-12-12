-- PROPOSAL ONLY. Operator supplies an already reviewed dedicated LOGIN role:
-- psql ... -v eredes_runtime_role=APPROVED_ROLE -f grants.proposed.sql
-- No role/password creation, PUBLIC grants, UPDATE, DELETE, CREATE or curated access.
\set ON_ERROR_STOP on
\if :{?eredes_runtime_role}
\else
\echo 'Provide the approved eredes_runtime_role; no grants applied'
\quit 3
\endif

BEGIN;
DO $$ BEGIN
    IF current_database() <> 'acounting' THEN
        RAISE EXCEPTION 'eredes_originals_wrong_database';
    END IF;
END $$;

GRANT CONNECT ON DATABASE acounting TO :"eredes_runtime_role";
GRANT USAGE ON SCHEMA eredes_raw TO :"eredes_runtime_role";
GRANT SELECT ON eredes_raw.import_files, eredes_raw.import_rows,
    eredes_raw.json_originals, eredes_raw.json_originals_rows,
    eredes_raw.originals_xlsx_receipts, eredes_raw.originals_json_receipts
    TO :"eredes_runtime_role";

GRANT INSERT (file_name, file_type, file_content, captured_at, metadata)
    ON eredes_raw.import_files TO :"eredes_runtime_role";
GRANT INSERT (file_name, file_type, file_content, captured_at, metadata)
    ON eredes_raw.json_originals TO :"eredes_runtime_role";
GRANT INSERT (file_id, sheet_name, row_number, raw_values)
    ON eredes_raw.import_rows TO :"eredes_runtime_role";
GRANT INSERT (file_id, sheet_name, row_number, raw_values)
    ON eredes_raw.json_originals_rows TO :"eredes_runtime_role";
GRANT INSERT (namespace, delivery_id, generation, payload_sha256)
    ON eredes_raw.originals_xlsx_receipts TO :"eredes_runtime_role";
GRANT INSERT (namespace, delivery_id, generation, payload_sha256)
    ON eredes_raw.originals_json_receipts TO :"eredes_runtime_role";

GRANT USAGE ON SEQUENCE eredes_raw.import_files_file_id_seq,
    eredes_raw.json_originals_file_id_seq TO :"eredes_runtime_role";
COMMIT;
