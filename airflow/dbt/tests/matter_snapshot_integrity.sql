{{ config(enabled=var('enable_matter_projection', false), tags=['matter_projection']) }}
select snapshot_key as problem from {{ source('native_iot','matter_snapshots') }}
group by snapshot_key having count(distinct payload_sha256)>1
union all
select 'invalid_generation_or_payload' as problem from {{ source('native_iot','matter_snapshots') }}
where not (source_generation ~ '^[a-z][a-z0-9_]{2,63}$')
   or encode(sha256(convert_to(payload_text,'UTF8')),'hex')<>payload_sha256
union all
select 'explicit_generation_required' as problem
where not ('{{ var("matter_generation", "") | replace("'", "''") }}' ~ '^[a-z][a-z0-9_]{2,63}$')
