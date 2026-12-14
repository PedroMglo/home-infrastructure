{{ config(enabled=var('enable_recorder_projection', false), tags=['recorder_projection']) }}
with catalog as (
    select count(distinct source_generation) as generations, min(source_generation) as generation
    from {{ ref('stg_catalog_current' if var('enable_live_catalog', false) else 'stg_legacy_iot_archive') }}
)
select 'explicit_source_generation_and_catalog_required' as failure from catalog
where not ('{{ var("recorder_generation", "") | replace("'", "''") }}' ~ '^[a-z][a-z0-9_]{2,63}$')
   or not ('{{ var("catalog_generation" if var("enable_live_catalog", false) else "legacy_freeze_id", "") | replace("'", "''") }}' ~ '^[a-z][a-z0-9_]{2,63}$')
   or generations<>1
   or generation is distinct from '{{ var("catalog_generation" if var("enable_live_catalog", false) else "legacy_freeze_id", "") | replace("'", "''") }}'
