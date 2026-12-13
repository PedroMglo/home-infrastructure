{{ config(enabled=var('enable_iot_composition', false), materialized='incremental',
          schema='casa_migration_intermediate', unique_key='record_key', incremental_strategy='delete+insert',
          full_refresh=false,on_schema_change='fail',tags=['iot_composition'],
          pre_hook="{{ casa_id_sequence('casa_iot_records_id_seq','stg_legacy_iot_raw_records') }}",
          indexes=[{'columns':['id'],'unique':true},{'columns':['record_key'],'unique':true}]) }}
with candidates as (
 select *,encode(sha256(convert_to(jsonb_build_array(source_code,kind,event_key,event_at,
                    source_event_at,payload,provenance)::text,'UTF8')),'hex') as row_fingerprint
 from {{ ref('int_iot_record_candidates') }}
)
select coalesce({% if is_incremental() %}previous.id,{% endif %}c.legacy_id,
                nextval('{{ this.schema }}.casa_iot_records_id_seq'::regclass)) as id,
       c.record_key,c.source_code,c.kind,c.event_key,c.event_at,c.source_event_at,
       coalesce({% if is_incremental() %}previous.ingested_at,{% endif %}c.historical_ingested_at,clock_timestamp()) as ingested_at,
       c.run_id,c.payload,c.provenance,c.row_fingerprint
from candidates c
{% if is_incremental() %}
left join {{ this }} previous using(record_key)
where previous.id is null
{% endif %}

order by c.event_at,c.source_code,c.record_key
