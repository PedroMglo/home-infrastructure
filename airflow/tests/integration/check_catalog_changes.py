"""Synthetic-only source changes, deletion, census gate and state recovery.

Uses an explicitly labelled isolated fixture and temporarily substitutes ONLY its
export view. The original fixture definition is restored even on test failure.
"""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid

import psycopg2
from psycopg2 import sql
from sqlalchemy import URL, create_engine

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts'),str(ROOT/'dlt/sources'),str(ROOT/'dlt/pipelines')]
from catalog import load_catalog  # noqa: E402
from casa_migration_catalog import COLLECTIONS  # noqa: E402

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--fixture-file',type=Path,required=True)
args = parser.parse_args()
f = json.loads(args.fixture_file.read_text())
if f.get('fixture') is not True or not f['database'].startswith('casa_migration_fixture_'):
    raise ValueError('synthetic_fixture_required')
o = json.loads(subprocess.check_output(['docker','inspect',f['container']],text=True))[0]
if (o['Id']!=f['id'] or o['Config']['Labels'].get('owner')!='casa-migration'
        or o['HostConfig']['NetworkMode']!='none' or not o['HostConfig']['Tmpfs']):
    raise ValueError('isolated_owned_fixture_required')


def admin(statement):
    a=['docker','exec','--user','postgres','-i',f['container'],'sh','-c',
       'PGPASSWORD="$POSTGRES_PASSWORD" exec psql -h /var/run/postgresql -XqAt -v ON_ERROR_STOP=1 -U "${POSTGRES_USER:-postgres}" -d "$1"','fixture',f['database']]
    return subprocess.run(a,input=statement,text=True,capture_output=True,check=True).stdout.strip()


def query(statement):
    with psycopg2.connect(dbname=f['database'],host=f['socket'],user=f['loader_role'],password=f['password']) as conn,conn.cursor() as c:
        c.execute(statement)
        return c.fetchall()


original = admin("select pg_get_viewdef('iot_raw.migration_legacy_iot'::regclass,true)")
engine = create_engine(URL.create('postgresql+psycopg2',username=f['source_role'],password=f['password'],
                       database=f['database'],query={'host':f['socket']}),
                       connect_args={'options':'-c default_transaction_read_only=on'})
credentials={'host':'localhost','query':{'host':f['socket']},'database':f['database'],
             'username':f['loader_role'],'password':f['password']}
dataset='casa_migration_fixture_catalog_'+uuid.uuid4().hex[:8]
try:
    admin('CREATE TABLE iot_raw.fixture_catalog_changes AS SELECT * FROM iot_raw.migration_legacy_iot;\n'
          'CREATE OR REPLACE VIEW iot_raw.migration_legacy_iot AS SELECT * FROM iot_raw.fixture_catalog_changes;')
    counts=[]
    for number in range(3):
        if number==1:
            admin("UPDATE iot_raw.fixture_catalog_changes SET payload_text=jsonb_set(payload_text::jsonb,'{name}','\"changed\"')::text WHERE collection='iot.devices' AND record_kind='row';")
        if number==2:
            admin("DELETE FROM iot_raw.fixture_catalog_changes WHERE collection='iot.devices' AND record_kind='row'; UPDATE iot_raw.fixture_catalog_changes SET payload_text='{\"count\":0}' WHERE collection='iot.devices' AND record_kind='census';")
        with tempfile.TemporaryDirectory() as state:
            load_catalog(source_credentials=engine,destination_credentials=credentials,
                         source_generation='fixture_changes',capture_id=str(number)*32,
                         dataset_name=dataset,state_dir=state)
        table=sql.Identifier(dataset,'catalog_current')
        counts.append(query(sql.SQL("select count(*) from {} where collection='iot.devices' and record_kind='row'").format(table))[0][0])
        assert query(sql.SQL('select count(distinct collection) from {}').format(table))[0][0]==len(COLLECTIONS)
    assert counts[0]>0 and counts[0]==counts[1] and counts[2]==0, 'Native replace lost update/delete semantics'
    revisions=sql.Identifier(dataset,'catalog_snapshot_revisions')
    assert query(sql.SQL("select count(distinct capture_id),count(distinct payload_sha256) from {} where collection='iot.devices' and record_kind='row'").format(revisions))[0]==(2,2*counts[0]), 'Immutable captures were overwritten'
    assert query(sql.SQL('select count(distinct capture_id) from {}').format(revisions))[0][0]==3
    # Native SQL census gate used by dbt must reject an incomplete capture.
    admin("UPDATE iot_raw.fixture_catalog_changes SET payload_text='{\"count\":1}' WHERE collection='iot.devices' AND record_kind='census';")
    with tempfile.TemporaryDirectory() as state:
        load_catalog(source_credentials=engine,destination_credentials=credentials,source_generation='fixture_changes',
                     capture_id='f'*32,dataset_name=dataset,state_dir=state)
    assert query(sql.SQL("select (select (payload_text::jsonb->>'count')::bigint from {} where collection='iot.devices' and record_kind='census')<>(select count(*) from {} where collection='iot.devices' and record_kind='row')").format(table,table))[0][0], 'Incomplete export was not detectable by native census gate'
finally:
    engine.dispose()
    admin('CREATE OR REPLACE VIEW iot_raw.migration_legacy_iot AS '+original)
print(json.dumps({'status':'PASS','synthetic':True,'checks':['update','delete','immutable_captures','fresh_directory_restore','incomplete_census_detected','fixture_view_restored']}))
