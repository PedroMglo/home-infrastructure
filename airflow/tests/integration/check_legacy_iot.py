"""Synthetic archive replay/restore and exact SQL parity; never use production DSNs."""

import argparse
import json
from pathlib import Path
import re
import sys
import tempfile

import psycopg2
from psycopg2 import sql
from sqlalchemy import URL, create_engine

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'dlt/sources'), str(ROOT / 'dlt/pipelines')]
from legacy_iot import load_legacy_iot  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixture-file', type=Path, required=True)
    parser.add_argument('--freeze-id', default='fixture_v1')
    parser.add_argument('--parity', action='store_true')
    args = parser.parse_args()
    fixture = json.loads(args.fixture_file.read_text())
    if (fixture.get('fixture') is not True or fixture.get('socket') != '/fixture/socket'
            or not fixture['database'].startswith('casa_migration_fixture_')
            or not re.fullmatch(r'casa_migration_fixture_[a-z0-9_]+', fixture['raw_schema'])):
        raise ValueError('isolated_synthetic_fixture_required')
    for role in ('source_role', 'loader_role', 'dbt_role', 'auditor_role'):
        if not fixture[role].startswith('casa_fixture_'):
            raise ValueError('synthetic_roles_required')

    def connect(role):
        return psycopg2.connect(dbname=fixture['database'], host=fixture['socket'],
                                user=fixture[role], password=fixture['password'])

    if args.parity:
        mapping = json.loads(Path(__file__).with_name('legacy_iot_map.json').read_text())
        observations = []
        with connect('auditor_role') as connection, connection.cursor() as cursor:
            cursor.execute("SET TIME ZONE 'UTC'")
            for name, model in {**mapping['tables'], **mapping['views']}.items():
                schema = ('casa_migration_staging' if name in mapping['tables'] else
                          'casa_migration_intermediate' if name.startswith('iot_raw.') else
                          'casa_migration_marts')
                origin = sql.Identifier(*name.split('.'))
                target = sql.Identifier(schema, model)
                target_row = sql.SQL('to_jsonb(t)')
                if name == 'recorder_live.recorder_runs':
                    cursor.execute("""select exists(select 1 from information_schema.columns
                        where table_schema='recorder_live' and table_name='recorder_runs'
                        and column_name='created')""")
                    if not cursor.fetchone()[0]:
                        cursor.execute(sql.SQL('select count(*) from {} where created is not null').format(target))
                        assert cursor.fetchone()[0] == 0, 'Missing original created must remain null'
                        target_row = sql.SQL("to_jsonb(t)-'created'")
                query = sql.SQL('''with original_rows as materialized (
                    select to_jsonb(s) as payload from {} s
                ), model_rows as materialized (
                    select {} as payload from {} t
                ) select count(*) from (
                    (select payload from original_rows except all select payload from model_rows)
                    union all
                    (select payload from model_rows except all select payload from original_rows)
                ) differences''').format(origin, target_row, target)
                cursor.execute(query)
                assert cursor.fetchone()[0] == 0, 'SQL parity differs: ' + name
                cursor.execute(sql.SQL('select count(*) from {}').format(origin))
                observations.append({'source': name, 'model': schema + '.' + model,
                                     'rows': cursor.fetchone()[0], 'differences': 0})
        print(json.dumps({'status': 'PASS', 'objects': observations}))
        return

    engine = create_engine(
        URL.create('postgresql+psycopg2', username=fixture['source_role'], password=fixture['password'],
                   database=fixture['database'], query={'host': fixture['socket']}),
        connect_args={'options': '-c default_transaction_read_only=on -c TimeZone=UTC'},
    )
    try:
        with engine.connect() as connection:
            expected = connection.exec_driver_sql('select count(*) from iot_raw.migration_legacy_iot').scalar_one()
            for forbidden in ('select * from iot.devices', 'select * from iot_raw.records',
                              'create table public.forbidden(id int)'):
                try:
                    connection.exec_driver_sql(forbidden)
                except Exception:
                    connection.rollback()
                else:
                    raise AssertionError('Source access exceeded the fixture contract')
        credentials = {'host': 'localhost', 'query': {'host': fixture['socket']},
                       'database': fixture['database'], 'username': fixture['loader_role'],
                       'password': fixture['password']}
        for _ in range(3):
            with tempfile.TemporaryDirectory(prefix='legacy-fixture-state-') as state:
                info = load_legacy_iot(source_credentials=engine, destination_credentials=credentials,
                                       freeze_id=args.freeze_id, dataset_name=fixture['raw_schema'], state_dir=state)
                info.raise_on_failed_jobs()
            # Only a discarded fixture working directory is removed. Native dlt
            # restores destination state; raw data/revisions are never deleted.
            with connect('loader_role') as connection, connection.cursor() as cursor:
                cursor.execute(sql.SQL('select count(*) from {}.legacy_iot_archive where source_generation=%s')
                               .format(sql.Identifier(fixture['raw_schema'])), (args.freeze_id,))
                assert cursor.fetchone()[0] == expected, 'Replay duplicated or lost frozen source rows'
    finally:
        engine.dispose()
    print(json.dumps({'status': 'PASS', 'rows_including_census': expected,
                      'replays': 2, 'native_state_restore': True, 'source_negative_permissions': True}))


if __name__ == '__main__':
    main()
