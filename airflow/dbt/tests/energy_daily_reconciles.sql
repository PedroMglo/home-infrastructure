{{ config(tags=['conformance']) }}
with raw_totals as (
  select count(*) as n, sum(energy_kwh::numeric(12,3)) as kwh
  from {{ source('synthetic_energy', 'energy_readings') }}
), mart_totals as (
  select sum(reading_count) as n, sum(energy_kwh) as kwh from {{ ref('energy_daily') }}
)
select raw_totals.* from raw_totals cross join mart_totals
where raw_totals.n <> mart_totals.n or raw_totals.kwh <> mart_totals.kwh
