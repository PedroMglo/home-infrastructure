select sensor_id, observed_date, count(*)::bigint as reading_count,
       sum(energy_kwh)::numeric(14,3) as energy_kwh
from {{ ref('int_energy_intervals') }}
group by sensor_id, observed_date
