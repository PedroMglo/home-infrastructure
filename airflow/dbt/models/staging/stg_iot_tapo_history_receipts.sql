{{ config(enabled=var('enable_iot_composition', false),materialized='view',schema='casa_migration_staging',tags=['iot_composition']) }}
with current_receipts as (
 select id,record from {{ ref('stg_tapo_history_current') }}
)
select c.id,c.record from current_receipts c
union all
select h.id,h.record from {{ ref('stg_legacy_iot_raw_tapo_history_receipts') }} h
where not exists(select 1 from current_receipts c where c.id=h.id)
