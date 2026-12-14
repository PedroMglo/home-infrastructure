"""Recorder's existing authorized projection, using dlt's official SQL source."""

import hashlib
import json
import re
from decimal import Decimal


def recorder_source(credentials, *, generation, reconcile=False):
    """Reconcile retained rows periodically; an ID cursor alone misses late commits."""
    import dlt
    from dlt.sources.sql_database import sql_table
    from sqlalchemy import Text, func, select

    if not isinstance(generation, str) or not re.fullmatch(r"[a-z][a-z0-9_]{2,63}", generation):
        raise ValueError("recorder_source_generation_required")

    @dlt.source(name="casa_migration_recorder")
    def source():
        cursor = None if reconcile else dlt.sources.incremental("state_id", initial_value=0)

        def exact_payload(query, table, incremental=None, engine=None):
            # SQLAlchemy's JSON decoder uses binary floats. Select PostgreSQL's
            # JSON text instead; validation must never round-trip those numbers.
            return query.with_only_columns(*[
                c.cast(Text).label('payload_text') if c.name == 'payload' else c
                for c in query.selected_columns
            ])

        def guard_generation(query, table, incremental, engine):
            if incremental is not None and incremental.start_value:
                with engine.connect() as connection:
                    maximum = connection.scalar(select(func.max(table.c.state_id)))
                if maximum is None or maximum < incremental.start_value:
                    raise ValueError("recorder_watermark_regressed_review_generation")
            return exact_payload(query, table)

        rows = sql_table(
            credentials=credentials, schema="iot_raw", table="recorder_states",
            incremental=cursor, chunk_size=5000, defer_table_reflect=True,
            included_columns=["state_id", "entity_id", "observed_at", "payload"],
            query_adapter_callback=guard_generation,
            write_disposition={"disposition": "merge", "strategy": "insert-only"},
            primary_key=["source_generation", "state_id", "payload_sha256"],
        )

        def identify(row):
            # Immutable distinct revisions and a native merge projection share this read.
            payload_text = row['payload_text']
            def reject_constant(_value):
                raise ValueError('nonfinite_recorder_json')
            payload = json.loads(payload_text, parse_float=Decimal, parse_constant=reject_constant)
            identifier = row.get("state_id", row.get("id"))
            if not isinstance(payload, dict) or type(identifier) is not int or identifier <= 0:
                raise ValueError("invalid_recorder_projection")
            row["source_generation"] = generation
            row["payload_sha256"] = hashlib.sha256(payload_text.encode()).hexdigest()
            return row

        rows.add_map(identify)
        rows.apply_hints(columns={"payload": {"data_type": "json", "nullable": True},
                                  "payload_text": {"data_type": "text", "nullable": True},
                                  "source_generation": {"data_type": "text", "nullable": False},
                                  "payload_sha256": {"data_type": "text", "nullable": False}})

        # Recorder aggregates can be revised without a monotonic update cursor.
        # Match the existing retained-range reconciliation and keep every payload revision.
        statistics = sql_table(
            credentials=credentials, schema="iot_raw", table="recorder_statistics",
            chunk_size=5000, defer_table_reflect=True,
            included_columns=["kind", "id", "statistic_id", "event_at", "payload"],
            query_adapter_callback=exact_payload,
            write_disposition={"disposition": "merge", "strategy": "insert-only"},
            primary_key=["source_generation", "kind", "id", "payload_sha256"],
        )
        statistics.add_map(identify)
        statistics.apply_hints(columns={"payload": {"data_type": "json", "nullable": True},
                                        "payload_text": {"data_type": "text", "nullable": True},
                                        "source_generation": {"data_type": "text", "nullable": False},
                                        "payload_sha256": {"data_type": "text", "nullable": False}})

        # A source can return to an earlier payload hash. Insert-only history/load IDs
        # cannot represent that change: retain the latest observed reference separately.
        # These are data projections, not checkpoints; dlt owns merge/state/recovery.
        current_columns = {"source_generation": {"data_type": "text", "nullable": False},
                           "payload_sha256": {"data_type": "text", "nullable": False}}

        @dlt.transformer(data_from=rows, name="recorder_state_current",
                         primary_key=["source_generation", "state_id"], write_disposition="merge",
                         columns={**current_columns, "state_id": {"data_type": "bigint", "nullable": False}})
        def state_current(item):
            for row in item if isinstance(item, list) else [item]:
                yield {key: row[key] for key in ("source_generation", "state_id", "payload_sha256")}

        @dlt.transformer(data_from=statistics, name="recorder_statistics_current",
                         primary_key=["source_generation", "kind", "id"], write_disposition="merge",
                         columns={**current_columns, "kind": {"data_type": "text", "nullable": False},
                                  "id": {"data_type": "bigint", "nullable": False}})
        def statistics_current(item):
            for row in item if isinstance(item, list) else [item]:
                yield {key: row[key] for key in ("source_generation", "kind", "id", "payload_sha256")}

        return rows, statistics, state_current, statistics_current

    return source()
