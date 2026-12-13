-- Grain: one source capture per manifest_id. Historical flags remain in metadata.
select manifest_id, sha256, captured_at, file_type, source_contract,
       semantic_status, metadata
from {{ source('eredes_archive', 'captures') }}
