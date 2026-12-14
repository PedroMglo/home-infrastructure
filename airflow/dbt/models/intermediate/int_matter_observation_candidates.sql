{{ config(enabled=var('enable_matter_projection', false), materialized='view',
          schema='casa_migration_intermediate', tags=['matter_projection']) }}
with associated as (
 select n.*,a.technical_key,a.matter_endpoint,a.matter_cluster,a.matter_attribute,
        s.id as channel_source_id,s.channel_id,c.device_id,c.metric_code,
        m.value_kind,m.aggregation,m.unit,m.minimum,m.maximum,s.factor,s.conversion,s.canonical,
        count(s.id) over(partition by n.snapshot_key,a.technical_key) as mapping_count,
        case when n.payload->>'available'='true' and exists (
          select 1 from {{ ref('stg_catalog_iot_device_identifiers' if var('enable_live_catalog', false) else 'stg_legacy_iot_device_identifiers') }} i
          where i.device_id=c.device_id and i.kind='serial'
        ) and not exists (
          select 1 from {{ ref('stg_catalog_iot_device_identifiers' if var('enable_live_catalog', false) else 'stg_legacy_iot_device_identifiers') }} i
          where i.device_id=c.device_id and i.kind='serial'
            and i.identifier=coalesce(n.payload->'attributes'->>concat_ws('/',a.matter_endpoint,57,15),
                                     n.payload#>>'{attributes,0/40/15}')
        ) then 'Matter serial changed or absent' end as identity_problem
 from {{ ref('stg_matter_snapshots') }} n
 left join {{ ref('stg_catalog_iot_source_addresses' if var('enable_live_catalog', false) else 'stg_legacy_iot_source_addresses') }} a
   on a.source_code='matter-home' and a.matter_fabric=n.fabric and a.matter_node=n.node_id
 left join {{ ref('stg_catalog_iot_channel_sources' if var('enable_live_catalog', false) else 'stg_legacy_iot_channel_sources') }} s
   on s.address_id=a.id and s.source_code=a.source_code and s.valid_during @> n.captured_at
 left join {{ ref('stg_catalog_iot_channels' if var('enable_live_catalog', false) else 'stg_legacy_iot_channels') }} c on c.id=s.channel_id
 left join {{ ref('stg_catalog_iot_metric_types' if var('enable_live_catalog', false) else 'stg_legacy_iot_metric_types') }} m on m.code=c.metric_code
), raw_values as (
 select *,case when payload->>'available'='false' and metric_code='reachable' then 'false'::jsonb
               when payload->>'available'='false'
                 or payload->'attributes'->>concat_ws('/',matter_endpoint,57,17)='false' then '"unavailable"'::jsonb
               when matter_endpoint is null then payload->'available'
               else payload->'attributes'->concat_ws('/',matter_endpoint,matter_cluster,matter_attribute) end as raw_value
 from associated
), lexical as (
 select *,case when conversion='energy' and jsonb_typeof(raw_value)='object'
                  then raw_value->>'0' else raw_value#>>'{}' end as lexeme,
          case when conversion='energy' and jsonb_typeof(raw_value)='object'
                  then raw_value-'0' end as source_clock
 from raw_values
), parsed as (
 select *,case when value_kind='numeric' and length(lexeme)<=64
                  and lexeme ~ '^[-+]?[0-9]+([.][0-9]+)?([eE][-+]?[0-9]{1,3})?$'
                  and pg_input_is_valid(lexeme,'numeric') then lexeme::numeric*factor end as numeric_candidate,
          case when conversion='enum' and metric_code='startup_behavior' then
             case lexeme when '0' then 'off' when '1' then 'on' when '2' then 'toggle' when '255' then 'previous' end
               else lexeme end as text_candidate
 from lexical
), diagnosed as (
 select *,case when mapping_count<>1 then 'source mapping missing or ambiguous'
               when value_kind is null then 'catalog relationship missing'
               when identity_problem is not null then identity_problem
               when lexeme is null or lexeme in ('unknown','unavailable') then null
               when value_kind='numeric' and numeric_candidate is null then 'invalid numeric value'
               when value_kind='numeric' and (numeric_candidate<minimum or numeric_candidate>maximum) then 'value outside metric bounds'
               when value_kind='boolean' and lexeme not in ('true','on','false','off') then 'invalid boolean value'
               when value_kind='text' and conversion='enum' and metric_code='startup_behavior'
                 and text_candidate is null then 'unknown startup enumeration' end as problem
 from parsed
), assessed as (
 select *,case when problem is not null then 'invalid' when lexeme='unavailable' then 'unavailable'
               when lexeme is null or lexeme='unknown' then 'unknown' else 'valid' end as quality
 from diagnosed
)
select source_generation,snapshot_key,snapshot_key as event_key,
       snapshot_key||'/'||payload_sha256 as revision_key,captured_at as observed_at,
       technical_key as entity_id,channel_source_id,channel_id,device_id,metric_code,value_kind,
       aggregation,unit,canonical,mapping_count,identity_problem,raw_value is not null as attribute_present,
       quality,problem,source_clock,
       case when quality='valid' and value_kind='numeric' then numeric_candidate end as value_numeric,
       case when quality='valid' and value_kind='boolean' then lexeme in ('true','on') end as value_boolean,
       case when quality='valid' and value_kind='text' then text_candidate end as value_text
from assessed
