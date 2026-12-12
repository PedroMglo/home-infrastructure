-- PROPOSAL ONLY. Not executed by the collector, PIF worker or this task.
-- DBA review, rollback checkpoint and explicit DDL authorization are required.
-- Existing import_files/import_rows and all curated/Tapo objects are preserved.
BEGIN;

DO $$
BEGIN
    IF current_database() <> 'acounting' THEN
        RAISE EXCEPTION 'eredes_originals_wrong_database';
    END IF;
    IF current_setting('server_version_num')::integer < 180000 THEN
        RAISE EXCEPTION 'eredes_originals_requires_postgresql_18';
    END IF;
    IF (SELECT format_type(a.atttypid, a.atttypmod)
        FROM pg_attribute a
        WHERE a.attrelid = to_regclass('eredes_raw.import_rows')
          AND a.attname = 'raw_values' AND NOT a.attisdropped) IS DISTINCT FROM 'jsonb' THEN
        RAISE EXCEPTION 'eredes_originals_existing_rows_contract_changed';
    END IF;
    IF (SELECT format_type(a.atttypid, a.atttypmod)
        FROM pg_attribute a
        WHERE a.attrelid = to_regclass('eredes_raw.import_files')
          AND a.attname = 'file_content' AND NOT a.attisdropped) IS DISTINCT FROM 'bytea' THEN
        RAISE EXCEPTION 'eredes_originals_existing_files_contract_changed';
    END IF;
END $$;

-- Separate JSON originals: metadata must not be relabelled to fit the XLSX CHECK.
CREATE TABLE eredes_raw.json_originals (
    file_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    file_name text NOT NULL,
    file_type text NOT NULL CHECK (file_type IN ('readings', 'load_profile', 'monthly_power', 'metadata')),
    file_content bytea NOT NULL CHECK (octet_length(file_content) > 0),
    sha256 text GENERATED ALWAYS AS (pg_catalog.encode(pg_catalog.sha256(file_content), 'hex')) STORED UNIQUE,
    captured_at timestamptz NOT NULL,
    ingested_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(metadata) = 'object')
);

-- Required by the generic store binding; the current JSON parser emits no rows.
CREATE TABLE eredes_raw.json_originals_rows (
    file_id bigint NOT NULL REFERENCES eredes_raw.json_originals(file_id),
    sheet_name text NOT NULL,
    row_number integer NOT NULL CHECK (row_number > 0),
    raw_values jsonb NOT NULL CHECK (jsonb_typeof(raw_values) = 'array'),
    PRIMARY KEY (file_id, sheet_name, row_number)
);

CREATE TABLE eredes_raw.originals_xlsx_receipts (
    namespace text NOT NULL,
    delivery_id text NOT NULL,
    generation bigint NOT NULL CHECK (generation > 0),
    payload_sha256 text NOT NULL CHECK (payload_sha256 ~ '^[a-f0-9]{64}$'),
    PRIMARY KEY (namespace, delivery_id)
);

CREATE TABLE eredes_raw.originals_json_receipts (
    namespace text NOT NULL,
    delivery_id text NOT NULL,
    generation bigint NOT NULL CHECK (generation > 0),
    payload_sha256 text NOT NULL CHECK (payload_sha256 ~ '^[a-f0-9]{64}$'),
    PRIMARY KEY (namespace, delivery_id)
);

COMMENT ON TABLE eredes_raw.json_originals IS
    'Immutable source JSON bytes and first import provenance. No energy normalization.';
COMMIT;
