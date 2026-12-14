{{ config(enabled=var('enable_iot_composition', false),tags=['iot_composition']) }}
-- Deliberately unordered arrivals: repeated value, an explicit gap, a correction
-- at an existing timestamp and a return to a formerly observed value.
with events(entity_key,observed_at,value,source_record_id,priority) as (
 values ('fixture','2026-01-05Z'::timestamptz,'"A"'::jsonb,5::bigint,2),
        ('fixture','2026-01-01Z'::timestamptz,'"A"'::jsonb,1::bigint,1),
        ('fixture','2026-01-02Z'::timestamptz,'"A"'::jsonb,2::bigint,2),
        ('fixture','2026-01-03Z'::timestamptz,null::jsonb,3::bigint,0),
        ('fixture','2026-01-04Z'::timestamptz,'"wrong"'::jsonb,4::bigint,1),
        ('fixture','2026-01-04Z'::timestamptz,'"B"'::jsonb,6::bigint,2)
), actual as ({{ casa_event_history('events') }}), expected(entity_key,valid_during,value,source_record_id) as (
 values ('fixture',tstzrange('2026-01-01Z','2026-01-03Z','[)'),'"A"'::jsonb,1::bigint),
        ('fixture',tstzrange('2026-01-04Z','2026-01-05Z','[)'),'"B"'::jsonb,6::bigint),
        ('fixture',tstzrange('2026-01-05Z',null,'[)'),'"A"'::jsonb,5::bigint)
)
(select * from actual except all select * from expected)
union all
(select * from expected except all select * from actual)
