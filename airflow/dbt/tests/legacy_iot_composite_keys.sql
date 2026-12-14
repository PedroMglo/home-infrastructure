{{ config(tags=['legacy_iot']) }}
select 'iot.device_identifiers' as collection from {{ ref('stg_legacy_iot_device_identifiers') }} group by "authority", "kind", "identifier" having count(*)>1
union all
select 'iot_raw.record_revisions' as collection from {{ ref('stg_legacy_iot_raw_record_revisions') }} group by "record_id", "provenance" having count(*)>1
union all
select 'iot_raw.recorder_restart_reviews' as collection from {{ ref('stg_legacy_iot_raw_recorder_restart_reviews') }} group by "prior_run_id", "resumed_run_id" having count(*)>1
union all
select 'iot_raw.transformation_errors' as collection from {{ ref('stg_legacy_iot_raw_transformation_errors') }} group by "record_id", "technical_key" having count(*)>1
