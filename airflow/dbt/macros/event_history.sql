{% macro casa_event_history(events) -%}
with ordered as (
 select *,row_number() over(partition by entity_key,observed_at
          order by priority desc,source_record_id desc nulls last) as choice
 from {{ events }}
), chosen as (
 select *,lead(observed_at) over(partition by entity_key order by observed_at) as next_at,
          lag(value) over(partition by entity_key order by observed_at) as previous_value,
          row_number() over(partition by entity_key order by observed_at) as position
 from ordered where choice=1
), grouped as (
 select *,sum(case when position=1 or value is distinct from previous_value then 1 else 0 end)
          over(partition by entity_key order by observed_at) as segment
 from chosen
)
select entity_key,tstzrange(min(observed_at),
       case when bool_or(next_at is null) then null else max(next_at) end,'[)') as valid_during,
       value,(array_agg(source_record_id order by observed_at))[1] as source_record_id
from grouped where value is not null
group by entity_key,segment,value
{%- endmacro %}
