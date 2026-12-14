{{ config(enabled=var('enable_live_catalog', false), tags=['live_catalog']) }}
select 'invalid_generation_capture_or_payload' as problem
from {{ ref('stg_catalog_current') }}
where not (source_generation ~ '^[a-z][a-z0-9_]{2,63}$')
   or capture_id !~ '^[0-9a-f]{32}$'
   or encode(sha256(convert_to(payload_text,'UTF8')),'hex')<>payload_sha256
union all
select 'multiple_or_empty_current_captures' as problem
from {{ ref('stg_catalog_current') }}
having count(distinct (source_generation,capture_id))<>1
union all
select 'immutable_capture_identity_collision' as problem
from {{ source('live_catalog','catalog_snapshot_revisions') }}
group by source_generation,capture_id,collection,record_kind,record_key
having count(distinct payload_sha256)>1
