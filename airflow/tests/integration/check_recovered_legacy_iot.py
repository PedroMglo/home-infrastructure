"""Private restored-backup qualification; never a synthetic or production run.

Run only in a client container sharing an explicitly verified, disposable
network-none PostgreSQL restore namespace. The outer test verifies its identity.
Only aggregate results may leave the private test area.
"""

import argparse
import json
import logging
from pathlib import Path
import re
import sys
import tempfile
import time

import psycopg2
from psycopg2 import sql
from sqlalchemy import URL, create_engine

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'dlt/sources'), str(ROOT / 'dlt/pipelines')]
from legacy_iot import load_legacy_iot  # noqa: E402


def check_old_recorder_schema(cursor):
    """Exercise the exact SQL against a synthetic four-column Recorder row."""
    source = (ROOT / 'scripts/sql/002_legacy_iot_export.proposed.sql').read_text()
    match = re.search(r'\(SELECT "run_id".*?FROM recorder_live\.recorder_runs r\) t', source, re.S)
    if not match:
        raise AssertionError('Recorder export expression unavailable')
    old_row = """(select 1::bigint as run_id, '2020-01-01T00:00:00Z'::timestamptz as start,
        null::timestamptz as "end", false as closed_incorrect) r"""
    export = match.group(0).removeprefix('(').removesuffix(') t')
    export = export.replace('recorder_live.recorder_runs r', old_row)
    cursor.execute('select created is null from (' + export + ') old_schema')
    if cursor.fetchone() != (True,):
        raise AssertionError('Missing source created must export null')
    model = (ROOT / 'dbt/models/staging/stg_legacy_recorder_live_recorder_runs.sql').read_text()
    model = '\n'.join(model.splitlines()[1:]).replace("{{ ref('stg_legacy_iot_archive') }}", """(
        select 'recorder_live.recorder_runs'::text as collection, 'row'::text as record_kind,
        jsonb_build_object('run_id',1,'start','2020-01-01T00:00:00Z',
                           'end',null,'closed_incorrect',false) as payload)""")
    cursor.execute('select created is null from (' + model + ') old_projection')
    if cursor.fetchone() != (True,):
        raise AssertionError('Missing payload created must project null')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot-file', type=Path, required=True)
    parser.add_argument('--parity', action='store_true')
    args = parser.parse_args()
    snapshot = json.loads(args.snapshot_file.read_text())
    if (snapshot.get('kind') != 'recovered_private_postgresql_backup'
            or snapshot.get('isolation_verified') is not True
            or snapshot.get('host') != '127.0.0.1' or snapshot.get('port') != 5432
            or snapshot.get('database') != 'casa_tapo'
            or not re.fullmatch(r'[a-f0-9]{64}', snapshot.get('archive_sha256', ''))
            or not re.fullmatch(r'casa_migration_recovery_[a-z0-9_]+', snapshot.get('raw_schema', ''))
            or not re.fullmatch(r'recovered_[a-z0-9_]{2,48}', snapshot.get('freeze_id', ''))
            or snapshot.get('source_role') != 'casa_migration_legacy_read'):
        raise ValueError('verified_disposable_recovered_snapshot_required')
    for role in ('loader_role', 'auditor_role'):
        if not re.fullmatch(r'casa_recovery_[a-z0-9_]+', snapshot.get(role, '')):
            raise ValueError('isolated_recovery_roles_required')
    credentials = dict(host=snapshot['host'], port=snapshot['port'],
                       database=snapshot['database'], password='isolated-local-test')

    def connect(role):
        return psycopg2.connect(dbname=credentials['database'], host=credentials['host'],
                                port=credentials['port'], user=snapshot[role],
                                password=credentials['password'],
                                options='-c default_transaction_read_only=on -c TimeZone=UTC '
                                        '-c statement_timeout=120000')

    if args.parity:
        mapping = json.loads(Path(__file__).with_name('legacy_iot_map.json').read_text())
        observations = []
        with connect('auditor_role') as connection, connection.cursor() as cursor:
            check_old_recorder_schema(cursor)
            for name, model in {**mapping['tables'], **mapping['views']}.items():
                schema = ('casa_migration_staging' if name in mapping['tables'] else
                          'casa_migration_intermediate' if name.startswith('iot_raw.') else
                          'casa_migration_marts')
                origin = sql.Identifier(*name.split('.'))
                target = sql.Identifier(schema, model)
                query = sql.SQL('''with original_rows as materialized (
                    select to_jsonb(s) as payload from {} s
                ), model_rows as materialized (
                    select to_jsonb(t) as payload from {} t
                ) select count(*) from (
                    (select payload from original_rows except all select payload from model_rows)
                    union all
                    (select payload from model_rows except all select payload from original_rows)
                ) differences''').format(origin, target)
                print(json.dumps({'checking_object': name}), flush=True)
                started = time.monotonic()
                cursor.execute(query)
                differences = cursor.fetchone()[0]
                observations.append({'source': name, 'model': schema + '.' + model,
                                     'differences': differences})
                if differences:
                    raise AssertionError('Recovered SQL parity differs: ' + name)
                print(json.dumps({'checked_object': name, 'differences': 0,
                                  'elapsed_seconds': round(time.monotonic() - started, 3)}), flush=True)
        print(json.dumps({'status': 'PASS', 'kind': snapshot['kind'],
                          'objects': len(observations), 'all_differences_zero': True,
                          'synthetic_old_schema_sql_checks': 2}))
        return

    engine = create_engine(
        URL.create('postgresql+psycopg2', username=snapshot['source_role'], **credentials),
        connect_args={'options': '-c default_transaction_read_only=on -c TimeZone=UTC '
                                 '-c statement_timeout=120000'},
    )
    logging.getLogger('dlt').setLevel(logging.ERROR)
    try:
        with engine.connect() as connection:
            expected = connection.exec_driver_sql(
                'select count(*) from iot_raw.migration_legacy_iot').scalar_one()
            for forbidden in ('select * from iot.devices', 'select * from iot_raw.records',
                              'create table public.forbidden(id int)'):
                try:
                    connection.exec_driver_sql(forbidden)
                except Exception:
                    connection.rollback()
                else:
                    raise AssertionError('Recovered source role exceeded export scope')
        destination = dict(credentials, username=snapshot['loader_role'])
        for attempt in range(3):
            with tempfile.TemporaryDirectory(prefix='recovered-backup-dlt-') as state:
                info = load_legacy_iot(source_credentials=engine, destination_credentials=destination,
                                       freeze_id=snapshot['freeze_id'],
                                       dataset_name=snapshot['raw_schema'], state_dir=state)
                info.raise_on_failed_jobs()
            with connect('loader_role') as connection, connection.cursor() as cursor:
                cursor.execute(sql.SQL('select count(*) from {}.legacy_iot_archive')
                               .format(sql.Identifier(snapshot['raw_schema'])))
                if cursor.fetchone()[0] != expected:
                    raise AssertionError('Recovered archive replay lost or duplicated rows')
            print(json.dumps({'completed_load': attempt + 1, 'row_count_matches': True}), flush=True)
    finally:
        engine.dispose()
    print(json.dumps({'status': 'PASS', 'kind': snapshot['kind'],
                      'rows_including_census': expected, 'replays': 2,
                      'native_state_restore': True, 'source_negative_permissions': True}))


if __name__ == '__main__':
    main()
