{{ config(tags=['legacy_iot']) }}
select collection, record_kind, record_key
from {{ source('legacy_iot', 'legacy_iot_archive') }}
where source_generation='{{ var("legacy_freeze_id", "not_approved") | replace("'", "''") }}'
group by collection, record_kind, record_key having count(distinct payload_sha256)>1
