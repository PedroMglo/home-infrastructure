"""Archive integration acceptance; refuses any non-fixture database."""
import argparse
import copy
import importlib
import json
from pathlib import Path
import sys
import tempfile

import psycopg2
from psycopg2.extensions import parse_dsn

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "dlt/sources"),
               str(ROOT / "dlt/pipelines"), str(ROOT / "tests/unit")]
load_reviewed_originals = importlib.import_module("eredes_originals").load_reviewed_originals
fixture = importlib.import_module("test_eredes_contract").fixture

parser = argparse.ArgumentParser()
parser.add_argument("--dsn-file", type=Path, required=True)
args = parser.parse_args()
credentials = args.dsn_file.read_text().strip()
settings = parse_dsn(credentials)
if (not settings.get("dbname", "").startswith("casa_migration_fixture_")
        or not settings.get("host", "").startswith("/")):
    raise SystemExit("fixture_database_and_local_socket_required")
dataset = "casa_migration_fixture_raw"
destination_credentials = {
    "host": "localhost", "query": {"host": settings["host"]}, "database": settings["dbname"],
    "username": settings["user"], "password": "discardable-fixture-only",
}


def counts():
    with psycopg2.connect(credentials) as connection:
        with connection.cursor() as cursor:
            cursor.execute(f"select (select count(*) from {dataset}.originals), "
                           f"(select count(*) from {dataset}.captures)")
            return cursor.fetchone()


def run(items, state):
    return load_reviewed_originals(items, credentials=destination_credentials,
                                  dataset_name=dataset, state_dir=state)


with tempfile.TemporaryDirectory(prefix="casa-archive-state-") as state:
    original = fixture()
    run([original, original], state)
    assert counts() == (1, 1)
    run([original], state)
    assert counts() == (1, 1), "Replay duplicated an original or capture"
    second = copy.deepcopy(original)
    second[0]["extracted_at"] = "2026-12-13T10:00:00Z"
    run([second], state)
    assert counts() == (1, 2), "New capture lost provenance or duplicated bytes"
    revised = fixture(b'{"Body":{"Success":true,"Result":[1]}}')
    run([revised], state)
    assert counts() == (2, 3), "A binary revision overwrote its predecessor"
    invalid = copy.deepcopy(original)
    invalid[0]["sha256"] = "0" * 64
    try:
        run([original, invalid], state)
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid archive was accepted")
    assert counts() == (2, 3), "Invalid snapshot reached a destination"
    try:
        run([original] * 513, state)
    except ValueError:
        pass
    else:
        raise AssertionError("File budget was not enforced")
    assert counts() == (2, 3)
    with tempfile.TemporaryDirectory(prefix="casa-archive-recovered-") as recovered:
        run([original, second, revised], recovered)
        assert counts() == (2, 3), "Official state recovery duplicated content"

with psycopg2.connect(credentials) as connection:
    with connection.cursor() as cursor:
        cursor.execute(f"select count(*) from {dataset}.captures "
                       "where metadata->>'semantic_validation'='PENDING_PIF' "
                       "and semantic_status='unvalidated'")
        assert cursor.fetchone()[0] == 3, "Legacy metadata was rewritten"
        cursor.execute(f"select count(*) from {dataset}.originals "
                       "where encode(sha256(file_content),'hex')=sha256")
        assert cursor.fetchone()[0] == 2, "Stored original bytes changed"
print(json.dumps({"status": "PASS", "originals": 2, "captures": 3,
                  "checks": ["load", "replay", "new_capture", "binary_revision",
                             "invalid_snapshot_atomicity", "file_budget", "state_recovery",
                             "legacy_metadata", "bytea_sha256"]}))
