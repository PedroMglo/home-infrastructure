"""Official SQL source for an explicitly frozen, least-privilege legacy export."""


def legacy_iot_source(credentials, *, freeze_id):
    import dlt
    from dlt.sources.sql_database import sql_table

    from casa_migration.contracts.legacy_iot import admit_row, generation

    generation(freeze_id)

    @dlt.source(name='casa_inteligente_legacy_iot')
    def source():
        rows = sql_table(
            credentials=credentials, schema='iot_raw', table='migration_legacy_iot',
            included_columns=['collection', 'record_kind', 'record_key', 'payload_text'],
            chunk_size=5000, defer_table_reflect=True,
            write_disposition={'disposition': 'merge', 'strategy': 'insert-only'},
            primary_key=['source_generation', 'collection', 'record_kind', 'record_key', 'payload_sha256'],
        )
        rows.add_map(lambda row: admit_row(row, freeze_id))
        rows.apply_hints(table_name='legacy_iot_archive',
                         schema_contract={'columns': 'freeze', 'data_type': 'freeze'}, columns={
            name: {'data_type': 'text', 'nullable': False}
            for name in ('collection', 'record_kind', 'record_key', 'payload_text',
                         'source_generation', 'payload_sha256')
        })
        return rows

    return source()
