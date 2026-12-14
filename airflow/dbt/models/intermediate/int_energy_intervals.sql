select reading_id, sensor_id, observed_at, revision, energy_kwh,
       (observed_at at time zone 'UTC')::date as observed_date
from {{ ref('stg_energy_readings') }}
