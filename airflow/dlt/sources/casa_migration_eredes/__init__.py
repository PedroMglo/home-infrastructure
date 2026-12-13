"""Bounded original-archive source; receives reviewed bytes, never fetches URLs."""

from casa_migration.contracts.eredes import admit_original


def originals_source(items):
    import dlt

    @dlt.source(name="casa_migration_eredes")
    def source():
        reviewed = []
        total = 0
        for manifest, content in items:
            if len(reviewed) >= 512:
                raise ValueError("eredes_archive_file_budget_exceeded")
            total += len(content)
            if total > 128 * 1024 * 1024:
                raise ValueError("eredes_archive_byte_budget_exceeded")
            reviewed.append(admit_original(manifest, content))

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
            columns={"metadata": {"data_type": "json"}},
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
                       "semantic_status": "unvalidated", "metadata": metadata}

        return originals, captures

    return source()
