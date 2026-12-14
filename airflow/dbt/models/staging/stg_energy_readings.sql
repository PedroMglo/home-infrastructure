select reading_id, sensor_id::text as sensor_id, observed_at::timestamptz as observed_at,
       revision, energy_kwh::numeric(12,3) as energy_kwh
from {{ source('synthetic_energy', 'energy_readings') }}
