"""Recorder's existing authorized projection, using dlt's official SQL source."""

import hashlib
import json
import re


def recorder_source(credentials, *, generation, reconcile=False):
    """Reconcile retained rows periodically; an ID cursor alone misses late commits."""
    import dlt
    from dlt.sources.sql_database import sql_table
    from sqlalchemy import func, select

    if not isinstance(generation, str) or not re.fullmatch(r"[a-z][a-z0-9_]{2,63}", generation):
        raise ValueError("recorder_source_generation_required")

    @dlt.source(name="casa_migration_recorder")
    def source():
        cursor = None if reconcile else dlt.sources.incremental("state_id", initial_value=0)

        def guard_generation(query, table, incremental, engine):
            if incremental is not None and incremental.start_value:
                with engine.connect() as connection:
                    maximum = connection.scalar(select(func.max(table.c.state_id)))
                if maximum is None or maximum < incremental.start_value:
                    raise ValueError("recorder_watermark_regressed_review_generation")
            return query

        rows = sql_table(
            credentials=credentials, schema="iot_raw", table="recorder_states",
            incremental=cursor, chunk_size=5000, defer_table_reflect=True,
            included_columns=["state_id", "entity_id", "observed_at", "payload"],
            query_adapter_callback=guard_generation,
            write_disposition={"disposition": "merge", "strategy": "insert-only"},
            primary_key=["source_generation", "state_id", "payload_sha256"],
        )

        def identify(row):
            # Keep immutable source revisions; SQL/dbt chooses the current revision.
            payload = row["payload"]
            identifier = row.get("state_id", row.get("id"))
            if not isinstance(payload, dict) or type(identifier) is not int or identifier <= 0:
                raise ValueError("invalid_recorder_projection")
            raw = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode()
            row["source_generation"] = generation
            row["payload_sha256"] = hashlib.sha256(raw).hexdigest()
            return row

        rows.add_map(identify)
        rows.apply_hints(columns={"payload": {"data_type": "json"},
                                  "source_generation": {"data_type": "text", "nullable": False},
                                  "payload_sha256": {"data_type": "text", "nullable": False}})
        # Recorder aggregates can be revised without a monotonic update cursor.
        # Match the existing retained-range reconciliation and keep every payload revision.
        statistics = sql_table(
            credentials=credentials, schema="iot_raw", table="recorder_statistics",
            chunk_size=5000, defer_table_reflect=True,
            included_columns=["kind", "id", "statistic_id", "event_at", "payload"],
            write_disposition={"disposition": "merge", "strategy": "insert-only"},
            primary_key=["source_generation", "kind", "id", "payload_sha256"],
        )
        statistics.add_map(identify)
        statistics.apply_hints(columns={"payload": {"data_type": "json"}})
        return rows, statistics

    return source()
