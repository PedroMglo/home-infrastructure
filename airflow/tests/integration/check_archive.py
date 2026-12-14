"""Archive integration acceptance; refuses any non-fixture database."""
import argparse
import copy
import hashlib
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
browser_fixture = importlib.import_module("test_eredes_contract").browser_fixture
workbook = importlib.import_module("test_xlsx_archive").workbook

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
    "username": settings["user"], "password": settings.get("password"),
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
    with psycopg2.connect(credentials) as connection, connection.cursor() as cursor:
        cursor.execute(f"select count(*) from {dataset}.original_rows")
        assert cursor.fetchone()[0] == 0, 'JSON archive invented XLSX positional rows'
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
manifest, content = fixture(workbook())
manifest.update(original_name='readings.xlsx',
                source='https://balcaodigital.e-redes.pt/readings/history',
                contract_version='eredes.portal.readings-xlsx/observed-2026-12-12')
manifest['remote_path'] = manifest['remote_path'].replace('.json', '.xlsx')
for _ in range(2):
    with tempfile.TemporaryDirectory(prefix='casa-xlsx-recovered-') as recovered:
        run([(manifest, content)], recovered)
    assert counts() == (3, 4), 'XLSX replay changed content identity'
    with psycopg2.connect(credentials) as connection, connection.cursor() as cursor:
        cursor.execute(f"select sheet_name,row_number,raw_values from {dataset}.original_rows")
        assert cursor.fetchall() == [('Synthetic', 2, ['Header', None, '0.123456789012345678901234567890', '0', '2'])]
        cursor.execute(f"select encode(sha256(file_content),'hex')=sha256 from {dataset}.originals where file_format='xlsx'")
        assert cursor.fetchone()[0] is True

# The first real browser envelope and its later canonical publication share
# original bytes but preserve two different metadata documents and source paths.
legacy, content = browser_fixture(content)
canonical = copy.deepcopy(legacy)
del canonical['transport']
clean = {k: canonical[k] for k in ('source', 'file_type', 'extracted_at', 'reference_period',
                                 'sha256', 'original_name', 'contract_version')}
digest = hashlib.sha256((json.dumps(clean, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()).hexdigest()
legacy_path = 'manifests/2026/12/' + legacy['sha256'] + '-november.json'
canonical_path = 'manifests/2026/12/' + digest + '.json'
for _ in range(2):
    with tempfile.TemporaryDirectory(prefix='casa-browser-recovered-') as recovered:
        run([(legacy, content, legacy_path), (canonical, content, canonical_path)], recovered)
    assert counts() == (3, 6), 'Browser/canonical replay duplicated bytes or lost a provenance'
with psycopg2.connect(credentials) as connection, connection.cursor() as cursor:
    cursor.execute(f"select source_manifest_path,metadata from {dataset}.captures where source_manifest_path is not null")
    rows = dict(cursor.fetchall())
    assert rows == {legacy_path: legacy, canonical_path: canonical}, 'Source paths or metadata were rewritten'

# A metadata-identical alias cannot silently overwrite the recorded source path.
with tempfile.TemporaryDirectory(prefix='casa-ambiguous-alias-') as recovered:
    try:
        run([(legacy, content, legacy_path), (legacy, content, canonical_path)], recovered)
    except ValueError:
        pass
    else:
        raise AssertionError('Ambiguous physical capture path accepted')
assert counts() == (3, 6), 'Ambiguous alias reached destination'

print(json.dumps({"status": "PASS", "originals": 3, "captures": 6,
                  "checks": ["load", "replay", "new_capture", "binary_revision",
                             "invalid_snapshot_atomicity", "file_budget", "state_recovery",
                             "legacy_metadata", "bytea_sha256", "empty_row_schema", "xlsx_precision_positions_replay",
                             "browser_canonical_provenances", "physical_paths", "alias_conflict_atomicity"]}))
