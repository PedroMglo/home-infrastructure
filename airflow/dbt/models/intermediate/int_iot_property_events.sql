{{ config(enabled=var('enable_iot_composition', false),materialized='view',schema='casa_migration_intermediate',tags=['iot_composition']) }}
with projected as (
 select c.device_id,o.metric_code as code,o.observed_at,
        coalesce(to_jsonb(o.value_text),to_jsonb(o.value_numeric)) as value,o.source_record_id
 from {{ ref('iot_observations') }} o join {{ ref('stg_catalog_iot_channels') }} c on c.id=o.channel_id
 join {{ ref('iot_records') }} r on r.id=o.source_record_id
 where o.quality='valid' and o.metric_code in ('firmware_version','startup_behavior')
   and (o.source_code='matter-home' and r.kind='snapshot' and r.payload->>'fabric' is not null
        or o.source_code='ha-home' and o.metric_code='startup_behavior'
           and r.payload->>'estado' in ('off','on','toggle','previous'))
 union all
 select c.device_id,'firmware_version',o.observed_at,
        case when pg_input_is_valid(r.payload->>'atributos','jsonb')
             then (r.payload->>'atributos')::jsonb->'installed_version' end,o.source_record_id
 from {{ ref('iot_observations') }} o join {{ ref('stg_catalog_iot_channels') }} c on c.id=o.channel_id
 join {{ ref('iot_records') }} r on r.id=o.source_record_id
 where o.source_code='ha-home' and o.metric_code='update_state'
)
select device_id::text||'/'||code as entity_key,device_id,code,observed_at,value,source_record_id
from projected where value is not null and value not in ('null'::jsonb,'""'::jsonb)
