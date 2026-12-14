{{ config(enabled=var('enable_recorder_projection', false), materialized='view',
          schema='casa_migration_intermediate', tags=['recorder_projection']) }}
-- Preserve project_record semantics without a procedural transformation runner.
with associated as (
    select e.*, s.id as channel_source_id, s.channel_id, c.device_id,
           c.metric_code, m.value_kind, m.aggregation, m.unit,
           s.canonical, s.raw_unit, s.factor, s.conversion, m.minimum, m.maximum,
           e.attributes ->> 'unit_of_measurement' as received_unit,
           count(s.id) over (partition by e.event_key) as mapping_count
    from {{ ref('int_recorder_events') }} e
    left join {{ ref('stg_catalog_iot_source_addresses' if var('enable_live_catalog', false) else 'stg_legacy_iot_source_addresses') }} a
        on a.source_code='ha-home' and a.technical_key=e.entity_id
    left join {{ ref('stg_catalog_iot_channel_sources' if var('enable_live_catalog', false) else 'stg_legacy_iot_channel_sources') }} s
        on s.address_id=a.id and s.source_code=a.source_code and s.valid_during @> e.observed_at
    left join {{ ref('stg_catalog_iot_channels' if var('enable_live_catalog', false) else 'stg_legacy_iot_channels') }} c on c.id=s.channel_id
    left join {{ ref('stg_catalog_iot_metric_types' if var('enable_live_catalog', false) else 'stg_legacy_iot_metric_types') }} m on m.code=c.metric_code
    where e.source_generation='{{ var("recorder_generation", "not_configured") | replace("'", "''") }}'
), lexical as (
    select *,
        case when conversion='energy' and jsonb_typeof(payload->'estado')='object'
             then payload#>>'{estado,0}' else raw_state end as lexeme,
        case when conversion='energy' and jsonb_typeof(payload->'estado')='object'
             then (payload->'estado')-'0' end as source_clock
    from associated
), parsed as (
    select *, case when mapping_count=1 and value_kind='numeric'
        and raw_unit is not distinct from received_unit
        and length(lexeme)<=64 and lexeme ~ '^[-+]?[0-9]+([.][0-9]+)?([eE][-+]?[0-9]{1,3})?$'
        and pg_input_is_valid(lexeme,'numeric') then lexeme::numeric*factor end as numeric_candidate,
        case when conversion='enum' and metric_code='startup_behavior' then
            case lexeme when '0' then 'off' when '1' then 'on'
                        when '2' then 'toggle' when '255' then 'previous' end
             else lexeme end as text_candidate
    from lexical
), diagnosed as (
    select *, case
        when mapping_count=0 then 'source mapping missing at observation time'
        when mapping_count>1 then 'ambiguous source mapping at observation time'
        when metric_code is null or value_kind is null then 'catalog relationship missing'
        when lexeme is null or lexeme in ('unknown','unavailable') then null
        when value_kind='numeric' and raw_unit is distinct from received_unit
            then 'unexpected or missing source unit'
        when value_kind='numeric' and numeric_candidate is null then 'invalid numeric value'
        when value_kind='numeric' and (numeric_candidate<minimum or numeric_candidate>maximum)
            then 'value outside metric bounds'
        when value_kind='boolean' and lexeme not in ('true','on','false','off') then 'invalid boolean value'
        when value_kind='text' and conversion='enum' and metric_code='startup_behavior'
             and text_candidate is null then 'unknown startup enumeration'
    end as problem
    from parsed
), assessed as (
    select *, case when mapping_count<>1 or metric_code is null or value_kind is null then null
                   when problem is not null then 'invalid'
                   when lexeme='unavailable' then 'unavailable'
                   when lexeme is null or lexeme='unknown' then 'unknown'
                   else 'valid' end as quality
    from diagnosed
)
select source_generation, state_id, event_key, revision_key, observed_at, entity_id,
       channel_source_id, channel_id, device_id, metric_code, value_kind, aggregation,
       unit, canonical, mapping_count, quality, problem, source_clock,
       case when quality='valid' and value_kind='numeric' then numeric_candidate end as value_numeric,
       case when quality='valid' and value_kind='boolean' then lexeme in ('true','on') end as value_boolean,
       case when quality='valid' and value_kind='text' then text_candidate end as value_text
from assessed
