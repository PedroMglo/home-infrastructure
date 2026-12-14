{{ config(enabled=var('enable_eredes_rows', false),tags=['eredes_archive']) }}
select sha256,sheet_name,row_number from {{ ref('stg_eredes_original_rows') }}
group by sha256,sheet_name,row_number having count(*)<>1
union all
select r.sha256,r.sheet_name,r.row_number from {{ ref('stg_eredes_original_rows') }} r
join {{ ref('stg_eredes_originals') }} o using(sha256)
where row_number<=0 or o.file_format<>'xlsx' or jsonb_typeof(raw_values)<>'array'
   or exists(select 1 from jsonb_array_elements(raw_values) c where jsonb_typeof(c) not in ('null','string'))
