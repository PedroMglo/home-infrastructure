"""dlt-native immutable Tapo revisions and current references; no job ledger."""

import re

from casa_migration_tapo import digest


def receipts_source(receipts, *, generation):
    import dlt

    if not isinstance(generation, str) or not re.fullmatch(r'[a-z][a-z0-9_]{2,63}', generation):
        raise ValueError('tapo_source_generation_required')

    @dlt.source(name='casa_migration_tapo')
    def source():
        @dlt.resource(name='tapo_history_revisions',
                      primary_key=['source_generation', 'id', 'revision'],
                      write_disposition={'disposition': 'merge', 'strategy': 'insert-only'},
                      columns={'record': {'data_type': 'json'}})
        def revisions():
            for item in receipts:
                if (set(item) != {'id', 'revision', 'record'}
                        or not re.fullmatch(r'[0-9a-f]{64}', item['id'])
                        or item['record'].get('id') != item['id']
                        or item['revision'] != digest(item['record'])):
                    raise ValueError('tapo_receipt_integrity_failed')
                yield {'source_generation': generation, **item}

        @dlt.transformer(data_from=revisions, name='tapo_history_current',
                         primary_key=['source_generation', 'id'], write_disposition='merge')
        def current(item):
            yield {k: item[k] for k in ('source_generation', 'id', 'revision')}

        return revisions, current

    return source()
