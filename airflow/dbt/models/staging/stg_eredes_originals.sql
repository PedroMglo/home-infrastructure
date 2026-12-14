-- Grain: one immutable source binary per sha256. No measurement parsing.
select sha256, file_format, bytes as byte_count, file_content
from {{ source('eredes_archive', 'originals') }}
