{{ config(schema='casa_migration_staging', tags=['migration', 'legacy_iot']) }}
-- Source freeze is explicit. Never infer a generation from runtime clocks.
with ranked as (
    select *, row_number() over (
        partition by collection, record_kind, record_key
        order by _dlt_load_id::numeric desc, payload_sha256 desc
    ) as revision_rank
    from {{ source('legacy_iot', 'legacy_iot_archive') }}
    where source_generation = '{{ var("legacy_freeze_id", "not_approved") | replace("'", "''") }}'
)
select collection, record_kind, record_key, payload_text, payload_text::jsonb as payload,
       payload_sha256, source_generation, _dlt_load_id
from ranked where revision_rank=1
