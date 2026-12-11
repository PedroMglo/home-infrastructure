"""Emit private COPY input for recorder-bronze-v1.sql on a psql pipe."""

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
import sys


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("snapshot", type=Path)
parser.add_argument("sha256")
parser.add_argument("inventory", type=Path)
args = parser.parse_args()

if sys.stdout.isatty():
    raise SystemExit("Pipe this command into PostgreSQL. It emits private records.")

with args.snapshot.open("rb") as stream:
    if hashlib.file_digest(stream, "sha256").hexdigest() != args.sha256:
        raise SystemExit("The SQLite snapshot does not match the reviewed SHA-256.")

entities = {
    entity: device
    for entity, (device, platform) in json.loads(args.inventory.read_text()).items()
    if platform == "matter" and device
}
if not entities:
    raise SystemExit("No physical Matter devices were found in the inventory.")

history = []
with sqlite3.connect(args.snapshot.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as db:
    db.row_factory = sqlite3.Row
    matches = db.execute(
        """
        SELECT m.entity_id AS matched_entity, a.shared_attrs AS matched_attributes, s.*
        FROM states s
        JOIN states_meta m ON m.metadata_id = s.metadata_id
        LEFT JOIN state_attributes a ON a.attributes_id = s.attributes_id
        ORDER BY s.state_id
        """
    )
    for row in matches:
        record = dict(row)
        entity = record.pop("matched_entity")
        attributes = record.pop("matched_attributes")
        device = entities.get(entity)
        if device is None:
            continue
        timestamp = record["last_updated_ts"]
        observed = (
            datetime.fromtimestamp(timestamp, timezone.utc).isoformat()
            if timestamp is not None
            else record["last_updated"]
        )
        raw = {
            "origem": "sqlite",
            "id_registo": record["state_id"],
            "entidade_id": entity,
            "estado": record["state"],
            "atributos": attributes if attributes is not None else record["attributes"],
            "registo": {
                name: "\\x" + value.hex() if isinstance(value, bytes) else value
                for name, value in record.items()
            },
        }
        history.append((device, observed, json.dumps(raw, ensure_ascii=True, allow_nan=False)))

if not history:
    raise SystemExit("No historical states matched the physical device inventory.")

writer = csv.writer(sys.stdout, lineterminator="\n")
print("CREATE TEMP TABLE recorder_bronze_entities (entidade_id text PRIMARY KEY, dispositivo_id text);")
print("COPY recorder_bronze_entities FROM STDIN WITH (FORMAT csv);")
writer.writerows(sorted(entities.items()))
print(r"\.")
print("CREATE TEMP TABLE recorder_bronze_history (dispositivo_id text, observado_em timestamptz, dados jsonb);")
print("COPY recorder_bronze_history FROM STDIN WITH (FORMAT csv);")
writer.writerows(history)
print(r"\.")
