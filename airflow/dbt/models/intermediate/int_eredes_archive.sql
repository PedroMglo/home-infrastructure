-- Grain: one capture with its independently deduplicated binary.
select c.manifest_id, c.sha256, c.captured_at, c.file_type, c.source_contract,
       c.semantic_status, c.metadata, c.source_manifest_path, o.file_format, o.byte_count
from {{ ref('stg_eredes_captures') }} c
join {{ ref('stg_eredes_originals') }} o using (sha256)
