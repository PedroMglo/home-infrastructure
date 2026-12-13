{{ config(tags=['legacy_iot']) }}
select collection, record_kind, record_key from {{ ref('stg_legacy_iot_archive') }}
where payload_sha256<>encode(sha256(convert_to(payload_text,'UTF8')),'hex')
