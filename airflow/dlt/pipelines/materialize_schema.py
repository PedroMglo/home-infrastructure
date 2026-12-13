"""Declare empty resources through dlt's public schema API, without dummy rows."""


def materialize_declared_schema(pipeline, source):
    schema = pipeline.default_schema
    for resource in source.selected_resources.values():
        table = resource.compute_table_schema()
        for field in ('_dlt_load_id', '_dlt_id'):
            table['columns'].setdefault(field, {'name': field, 'data_type': 'text', 'nullable': False})
        schema.update_table(table)
    pipeline.sync_schema(force=True)
