"""One official SQL read: immutable catalog captures and native full replacement."""

import re

from casa_migration.contracts.legacy_iot import admit_row, generation

COLLECTIONS = frozenset({
    'iot.locations', 'iot.device_models', 'iot.devices', 'iot.device_identifiers',
    'iot.device_location_history', 'iot.device_properties', 'iot.device_config_history',
    'iot.metric_types', 'iot.channels', 'iot.source_addresses', 'iot.channel_sources',
    'iot.channel_capabilities', 'iot_raw.sources', 'iot_raw.recorder_restart_reviews',
    'recorder_live.recorder_runs',
})


def catalog_source(credentials, *, source_generation, capture_id):
    import dlt
    from dlt.sources.sql_database import sql_table

    generation(source_generation)
    if not isinstance(capture_id, str) or not re.fullmatch(r'[0-9a-f]{32}', capture_id):
        raise ValueError('catalog_capture_identity_required')

    @dlt.source(name='casa_migration_catalog')
    def source():
        def restrict(query, table, _incremental, _engine):
            return query.where(table.c.collection.in_(sorted(COLLECTIONS)))

        rows = sql_table(credentials=credentials, schema='iot_raw', table='migration_legacy_iot',
                         included_columns=['collection', 'record_kind', 'record_key', 'payload_text'],
                         query_adapter_callback=restrict, chunk_size=5000, defer_table_reflect=True,
                         write_disposition={'disposition': 'merge', 'strategy': 'insert-only'},
                         primary_key=['source_generation', 'capture_id', 'collection', 'record_kind',
                                      'record_key', 'payload_sha256'])
        rows.add_map(lambda row: {**admit_row(row, source_generation), 'capture_id': capture_id})
        rows.apply_hints(table_name='catalog_snapshot_revisions',
                         schema_contract={'columns': 'freeze', 'data_type': 'freeze'},
                         columns={key: {'data_type': 'text', 'nullable': False} for key in (
                             'collection', 'record_kind', 'record_key', 'payload_text',
                             'source_generation', 'payload_sha256', 'capture_id')})

        @dlt.transformer(data_from=rows, name='catalog_current', write_disposition='replace',
                         columns={key: {'data_type': 'text', 'nullable': False} for key in (
                             'collection', 'record_kind', 'record_key', 'payload_text',
                             'source_generation', 'payload_sha256', 'capture_id')})
        def current(item):
            yield item
        return rows, current
    return source()
