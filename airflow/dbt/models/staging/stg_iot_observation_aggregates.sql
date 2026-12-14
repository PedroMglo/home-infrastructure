{{ config(enabled=var('enable_iot_composition', false),materialized='view',schema='casa_migration_staging',tags=['iot_composition']) }}
select * from {{ ref('int_iot_observation_aggregate_fact') }}
