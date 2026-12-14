"""Synthetic PostgreSQL acceptance for catalog, Matter and Tapo native dlt state."""

import argparse
import json
from pathlib import Path
import sys
import tempfile

import psycopg2
from psycopg2 import sql
from sqlalchemy import URL, create_engine

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'dlt/sources'), str(ROOT / 'dlt/pipelines')]
from catalog import load_catalog  # noqa: E402
from matter import load_matter  # noqa: E402
from tapo_history import load_history  # noqa: E402
from casa_migration_tapo import History, digest  # noqa: E402
from casa_migration_catalog import COLLECTIONS  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixture-file', type=Path, required=True)
    args = parser.parse_args()
    f = json.loads(args.fixture_file.read_text())
    if f.get('fixture') is not True or not f['database'].startswith('casa_migration_fixture_'):
        raise ValueError('synthetic_fixture_required')
    for key in ('loader_role', 'source_role'):
        if not f[key].startswith('casa_fixture_'):
            raise ValueError('synthetic_roles_required')
    engine = create_engine(URL.create('postgresql+psycopg2', username=f['source_role'], password=f['password'],
                                      database=f['database'], query={'host': f['socket']}),
                            connect_args={'options': '-c default_transaction_read_only=on -c TimeZone=UTC'})
    credentials = {'host': 'localhost', 'query': {'host': f['socket']}, 'database': f['database'],
                   'username': f['loader_role'], 'password': f['password']}
    cfg = {'device_key': 'synthetic-sensor', 'model': 'T315', 'metrics': ['humidity']}
    request = {'start': '2026-01-01T00:00:00Z', 'end': '2026-01-01T00:15:00Z',
               'metrics': ['humidity'], 'max_records': 10, 'max_bytes': 100000,
               'timeout_seconds': 1, 'page_size': 5, 'max_pages': 2}
    batch = History(cfg, request)
    batch.observation('humidity', request['start'], 900, 0, '%', {'native': 0})
    batch.interval_coverage('humidity', 900)
    receipts = [{'id': row['id'], 'revision': digest(row), 'record': row} for row in batch.rows]
    document = {'captured_at': '2026-01-02T00:00:00Z', 'registry': [],
                'nodes': [{'node': 1, 'fabric': 'synthetic-fabric', 'available': True,
                           'attributes': {'0/40/15': 'SYNTHETIC-SERIAL', '1/1026/0': 0}}],
                'attribute_names': {'0/40/15': 'BasicInformation.SerialNumber',
                                    '1/1026/0': 'TemperatureMeasurement.MeasuredValue'}}
    for _ in range(3):
        # Fresh disposable working directories prove native destination-state recovery.
        with tempfile.TemporaryDirectory() as state:
            load_catalog(source_credentials=engine, destination_credentials=credentials,
                         source_generation='fixture_v1', capture_id='a' * 32,
                         dataset_name=f['raw_schema'], state_dir=state)
            load_history(receipts, credentials=credentials, generation='fixture_v1',
                         dataset_name=f['raw_schema'], state_dir=state)
            load_matter(document, credentials=credentials, generation='fixture_v1',
                        expected_nodes={('synthetic-fabric', 1): {'SYNTHETIC-SERIAL'}},
                        dataset_name=f['raw_schema'], state_dir=state)
        with psycopg2.connect(dbname=f['database'], host=f['socket'], user=f['loader_role'], password=f['password']) as conn:
            with conn.cursor() as c:
                for table, expected in [('tapo_history_revisions', 2), ('tapo_history_current', 2),
                                        ('matter_snapshots', 1), ('matter_snapshot_documents', 1)]:
                    c.execute(sql.SQL('select count(*) from {}.{}').format(sql.Identifier(f['raw_schema']), sql.Identifier(table)))
                    assert c.fetchone()[0] == expected, table + ' replay lost or duplicated data'
                c.execute(sql.SQL('select count(distinct collection),count(distinct capture_id) from {}.catalog_current').format(sql.Identifier(f['raw_schema'])))
                assert c.fetchone() == (len(COLLECTIONS), 1)
    engine.dispose()
    print(json.dumps({'status': 'PASS', 'synthetic': True, 'native_state_replays': 2,
                      'catalog_collections': len(COLLECTIONS), 'tapo_revisions': 2,
                      'matter_snapshots': 1, 'matter_capture_documents': 1}))


if __name__ == '__main__':
    main()
