CREATE SCHEMA recorder_stage;

CREATE TABLE recorder_stage.snapshot_rows (
    pif_project text NOT NULL,
    pif_pipeline text NOT NULL,
    pif_target text NOT NULL,
    id text NOT NULL,
    table_name text NOT NULL,
    source_key jsonb NOT NULL,
    payload jsonb NOT NULL,
    PRIMARY KEY (pif_project, pif_pipeline, pif_target, id)
);

CREATE TABLE public.pif_receipts (
    namespace text PRIMARY KEY,
    generation double precision,
    delivery_id text
);

GRANT USAGE ON SCHEMA recorder_stage TO casa_tapo_staging;
GRANT SELECT, INSERT, DELETE ON recorder_stage.snapshot_rows TO casa_tapo_staging;
GRANT SELECT, INSERT, UPDATE ON public.pif_receipts TO casa_tapo_staging;
