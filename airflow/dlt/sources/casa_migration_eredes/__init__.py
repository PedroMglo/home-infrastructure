"""Bounded original-archive source; receives reviewed bytes, never fetches URLs."""

from casa_migration.contracts.eredes import admit_original


def originals_source(items):
    import dlt

    @dlt.source(name="casa_migration_eredes")
    def source():
        reviewed = []
        total = 0
        paths = {}
        for item in items:
            if not isinstance(item, (tuple, list)) or len(item) not in (2, 3):
                raise ValueError('eredes_archive_original_tuple_required')
            manifest, content = item[:2]
            if len(reviewed) >= 512:
                raise ValueError("eredes_archive_file_budget_exceeded")
            total += len(content)
            if total > 128 * 1024 * 1024:
                raise ValueError("eredes_archive_byte_budget_exceeded")
            record = admit_original(manifest, content, source_manifest_path=item[2] if len(item) == 3 else None)
            if record.manifest_id in paths and paths[record.manifest_id] != record.source_manifest_path:
                raise ValueError('eredes_archive_capture_path_conflict')
            paths[record.manifest_id] = record.source_manifest_path
            reviewed.append(record)

        @dlt.resource(
            name="originals", primary_key="sha256",
            write_disposition={"disposition": "merge", "strategy": "insert-only"},
            columns={"file_content": {"data_type": "binary"}},
        )
        def originals():
            seen = set()
            for record in reviewed:
                if record.sha256 in seen:
                    continue
                seen.add(record.sha256)
                yield {"sha256": record.sha256, "file_format": record.file_format,
                       "file_content": record.content, "bytes": len(record.content)}

        @dlt.resource(
            name="captures", primary_key="manifest_id",
            write_disposition={"disposition": "merge", "strategy": "insert-only"},
            columns={"metadata": {"data_type": "json"},
                     "source_manifest_path": {"data_type": "text", "nullable": True}},
        )
        def captures():
            import json

            seen = set()
            for record in reviewed:
                if record.manifest_id in seen:
                    continue
                seen.add(record.manifest_id)
                metadata = json.loads(record.metadata_json)
                yield {"manifest_id": record.manifest_id, "sha256": record.sha256,
                       "captured_at": record.captured_at, "file_type": metadata["file_type"],
                       "source_contract": metadata["contract_version"],
                       "source_manifest_path": record.source_manifest_path,
                       "semantic_status": "unvalidated", "metadata": metadata}

        @dlt.resource(name='original_rows', primary_key=['sha256', 'sheet_name', 'row_number'],
                      write_disposition={'disposition': 'merge', 'strategy': 'insert-only'},
                      columns={'sha256': {'data_type': 'text', 'nullable': False},
                               'sheet_name': {'data_type': 'text', 'nullable': False},
                               'row_number': {'data_type': 'bigint', 'nullable': False},
                               'raw_values': {'data_type': 'json', 'nullable': False}})
        def original_rows():
            from casa_migration_xlsx import LIMITS, canonical, xlsx_rows

            seen, count, size = set(), 0, 0
            for record in reviewed:
                if record.sha256 in seen or record.file_format != 'xlsx':
                    continue
                seen.add(record.sha256)
                for row in xlsx_rows(record.content):
                    count += 1
                    size += len(canonical(row).encode())
                    if count > LIMITS['max_records'] or size > LIMITS['max_output_bytes']:
                        raise ValueError('eredes_positional_rows_budget_exceeded')
                    yield {'sha256': record.sha256, **row}

        return originals, captures, original_rows

    return source()
