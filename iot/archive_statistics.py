"""Reconcile and retain the IoT aggregates from the verified SQLite snapshot."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3

from run import copy_json, postgres


def archive_rows(snapshot, digest, entities):
    with snapshot.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError("unexpected SQLite backup SHA-256")
    with sqlite3.connect(snapshot.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        db.row_factory = sqlite3.Row
        metadata = {row["id"]: dict(row) for row in db.execute("SELECT * FROM statistics_meta")
                    if row["statistic_id"] in entities}
        for kind in ("statistics", "statistics_short_term"):
            for row in db.execute(f"SELECT * FROM {kind} ORDER BY id"):
                if row["metadata_id"] not in metadata:
                    continue
                stamp = datetime.fromtimestamp(row["start_ts"], timezone.utc) if row["start_ts"] is not None else None
                yield {
                    "key": f"sqlite/{kind}/{row['id']}",
                    "event_at": stamp.isoformat() if stamp else None,
                    "payload": {"observation": dict(row), "metadata": metadata[row["metadata_id"]]},
                }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("inventory", type=Path)
    args = parser.parse_args()
    entities = {b["entity"] for b in json.loads(args.inventory.read_text())["bindings"] if b["source"] == "ha-home"}
    rows = list(archive_rows(args.snapshot, args.sha256, entities))
    count = postgres(
        "BEGIN; CREATE TEMP TABLE old_stats (record jsonb);\n"
        + copy_json("old_stats", rows)
        + r"""
WITH run AS (
  INSERT INTO iot_raw.ingestion_runs(source_code,operation)
  VALUES ('ha-home','sqlite_statistics') RETURNING id
), added AS (
  INSERT INTO iot_raw.records(source_code,kind,event_key,event_at,source_event_at,run_id,payload)
  SELECT 'ha-home','statistic',record->>'key',(record->>'event_at')::timestamptz,
         (record->>'event_at')::timestamptz,run.id,record->'payload'
  FROM old_stats CROSS JOIN run
  ON CONFLICT (source_code,kind,event_key) DO NOTHING RETURNING id
)
SELECT id,(SELECT count(*) FROM added) FROM run \gset
UPDATE iot_raw.ingestion_runs SET status='ok',finished_at=clock_timestamp(),inserted=:count WHERE id=:id;
SELECT json_build_object('source',(SELECT count(*) FROM old_stats),'inserted',:count,
  'missing',(SELECT count(*) FROM old_stats s WHERE NOT EXISTS (
    SELECT 1 FROM iot_raw.records r WHERE r.source_code='ha-home' AND r.kind='statistic'
       AND r.event_key=s.record->>'key' AND r.payload=s.record->'payload')));
COMMIT;"""
    )
    print(count)


if __name__ == "__main__":
    main()
