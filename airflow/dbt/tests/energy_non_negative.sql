{{ config(tags=['conformance']) }}
select reading_id from {{ ref('stg_energy_readings') }} where energy_kwh < 0
