{{ config(enabled=var('enable_iot_composition', false),materialized='view',schema='casa_migration_intermediate',tags=['iot_composition']) }}
select c.channel_source_id::text as entity_key,c.channel_source_id,c.observed_at,r.id as source_record_id,
       case when c.metric_code in ('temperature','humidity') then jsonb_build_object(
          'minimum',(n.payload->'attributes'->>concat_ws('/',a.matter_endpoint,a.matter_cluster,1))::numeric/100,
          'maximum',(n.payload->'attributes'->>concat_ws('/',a.matter_endpoint,a.matter_cluster,2))::numeric/100,
          'details','{}'::jsonb)
          else jsonb_build_object('minimum',null,'maximum',null,
               'details',jsonb_build_object('meter_accuracy',n.payload->'attributes'->concat_ws('/',a.matter_endpoint,144,2)))
       end as value
from {{ ref('int_matter_observation_candidates') }} c
join {{ ref('stg_matter_snapshots') }} n on n.snapshot_key=c.event_key
join {{ ref('stg_catalog_iot_channel_sources') }} s on s.id=c.channel_source_id
join {{ ref('stg_catalog_iot_source_addresses') }} a on a.id=s.address_id
join {{ ref('iot_records') }} r on r.record_key=n.source_generation||'/matter/'||n.fabric||'/'||n.node_id::text||'/'||extract(epoch from n.captured_at)::text
where c.mapping_count=1 and c.identity_problem is null
 and c.metric_code in ('temperature','humidity','voltage','current','active_power')
