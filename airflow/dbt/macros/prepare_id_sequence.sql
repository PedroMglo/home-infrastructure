{% macro casa_id_sequence(name, legacy_model, id_column='id') -%}
create sequence if not exists {{ adapter.quote(this.schema) }}.{{ adapter.quote(name) }};
select setval('{{ adapter.quote(this.schema) }}.{{ adapter.quote(name) }}'::regclass,
    greatest((select coalesce(max({{ adapter.quote(id_column) }}),0) from {{ ref(legacy_model) }}),
             (select last_value from {{ adapter.quote(this.schema) }}.{{ adapter.quote(name) }})),true)
{%- endmacro %}
