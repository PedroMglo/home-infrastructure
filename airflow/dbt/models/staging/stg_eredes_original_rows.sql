{{ config(enabled=var('enable_eredes_rows', false),materialized='view',schema='casa_migration_staging',tags=['eredes_archive']) }}
select sha256,sheet_name,row_number,raw_values
from {{ source('eredes_archive','original_rows') }}
