{{ config(tags=['eredes_archive']) }}
select sha256
from {{ ref('stg_eredes_originals') }}
where sha256 <> encode(sha256(file_content), 'hex')
   or byte_count <> octet_length(file_content)
   or byte_count <= 0
