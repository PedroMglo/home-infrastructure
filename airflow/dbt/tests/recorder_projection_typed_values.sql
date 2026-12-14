{{ config(enabled=var('enable_recorder_projection', false), tags=['recorder_projection']) }}
select observation_key from {{ ref('recorder_observations') }}
where case when quality='valid' then
    num_nonnulls(value_numeric,value_boolean,value_text)<>1
    or case value_kind when 'numeric' then value_numeric is null
                       when 'boolean' then value_boolean is null
                       when 'text' then value_text is null else true end
    else num_nonnulls(value_numeric,value_boolean,value_text)<>0 end
   or value_numeric in ('NaN'::numeric,'Infinity'::numeric,'-Infinity'::numeric)
   or measured_at is not null or period_start is not null or period_end is not null
