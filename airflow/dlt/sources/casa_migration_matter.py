"""Native dlt load of admitted snapshots; no privileged capture or VM client."""

from casa_migration.contracts.matter import admit_snapshot
import hashlib
import json


def matter_source(document, *, generation, expected_nodes):
    import dlt

    @dlt.source(name='casa_migration_matter')
    def source():
        rows = admit_snapshot(document, generation=generation, expected_nodes=expected_nodes)

        @dlt.resource(name='matter_snapshot_documents', primary_key=['source_generation', 'captured_at', 'payload_sha256'],
                      write_disposition={'disposition': 'merge', 'strategy': 'insert-only'})
        def documents():
            payload = json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
            yield {'source_generation': generation, 'captured_at': rows[0]['captured_at'],
                   'payload_text': payload, 'payload_sha256': hashlib.sha256(payload.encode()).hexdigest()}

        @dlt.transformer(data_from=documents, name='matter_snapshots',
                         primary_key=['snapshot_key', 'payload_sha256'],
                         write_disposition={'disposition': 'merge', 'strategy': 'insert-only'})
        def snapshots(_document):
            yield from rows
        return documents, snapshots
    return source()
