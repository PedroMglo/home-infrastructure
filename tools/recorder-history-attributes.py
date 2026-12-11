"""Emit private SQLite attribute input for recorder-panel-history-v1.sql."""

import argparse
import csv
import hashlib
from pathlib import Path
import sqlite3
import sys


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("snapshot", type=Path)
parser.add_argument("sha256")
args = parser.parse_args()

if sys.stdout.isatty():
    raise SystemExit("Pipe this command into PostgreSQL. It emits private records.")

with args.snapshot.open("rb") as stream:
    if hashlib.file_digest(stream, "sha256").hexdigest() != args.sha256:
        raise SystemExit("The SQLite snapshot does not match the reviewed SHA-256.")

with sqlite3.connect(args.snapshot.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as db:
    attributes = db.execute(
        "SELECT attributes_id, hash, shared_attrs FROM state_attributes ORDER BY attributes_id"
    ).fetchall()

print("CREATE TEMP TABLE recorder_history_attributes "
      "(source_id bigint PRIMARY KEY, hash bigint, shared_attrs text) ON COMMIT DROP;")
print("COPY recorder_history_attributes FROM STDIN WITH (FORMAT csv);")
csv.writer(sys.stdout, lineterminator="\n").writerows(attributes)
print(r"\.")
