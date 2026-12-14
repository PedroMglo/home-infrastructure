{{ config(schema='casa_migration_staging', tags=['migration', 'legacy_iot']) }}
select r."code", r."protocol", r."description"
from {{ ref('stg_legacy_iot_archive') }} a
cross join lateral jsonb_to_record(a.payload) as r("code" text, "protocol" text, "description" text)
where a.collection='iot_raw.sources' and a.record_kind='row'
