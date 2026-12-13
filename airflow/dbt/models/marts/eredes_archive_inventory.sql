-- Grain: file type, source contract and format. Not an energy consumption fact.
select file_type, source_contract, file_format,
       count(*) as capture_count, count(distinct sha256) as original_count,
       min(captured_at) as first_capture_at, max(captured_at) as latest_capture_at
from {{ ref('int_eredes_archive') }}
group by file_type, source_contract, file_format
