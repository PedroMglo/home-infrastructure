"""Exercise the proposed E-REDES grants on an owned, networkless tmpfs fixture.

Creates only a NEW synthetic DB/roles after exact container verification. Never
accept a production container/database or modify operational role definitions.
"""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid

import psycopg2

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'dlt/sources'),str(ROOT/'dlt/pipelines'),str(ROOT/'tests/unit')]
from eredes_originals import load_reviewed_originals  # noqa: E402
from test_eredes_contract import fixture  # noqa: E402

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--fixture-file',type=Path,required=True)
args=parser.parse_args()
f=json.loads(args.fixture_file.read_text())
if f.get('fixture') is not True or not f['database'].startswith('casa_migration_fixture_'):
    raise ValueError('synthetic_fixture_required')
o=json.loads(subprocess.check_output(['docker','inspect',f['container']],text=True))[0]
if (o['Id']!=f['id'] or o['Config']['Labels'].get('owner')!='casa-migration'
        or o['HostConfig']['NetworkMode']!='none' or not o['HostConfig']['Tmpfs']):
    raise ValueError('owned_isolated_tmpfs_fixture_required')
suffix=uuid.uuid4().hex[:8]
database='casa_migration_fixture_eredes_'+suffix
raw='casa_fixture_eraw_'+suffix
dbt='casa_fixture_edbt_'+suffix


def admin(statement,db):
    a=['docker','exec','--user','postgres','-i',f['container'],'sh','-c',
       'PGPASSWORD="$POSTGRES_PASSWORD" exec psql -h /var/run/postgresql -XqAt -v ON_ERROR_STOP=1 -U "${POSTGRES_USER:-postgres}" -d "$1"','fixture',db]
    subprocess.run(a,input=statement,text=True,capture_output=True,check=True)


def connect(role,db=database):
    return psycopg2.connect(dbname=db,host=f['socket'],user=role,password=f['password'])


admin('CREATE DATABASE '+database+';','postgres')
proposal=(ROOT/'scripts/sql/003_eredes_roles.proposed.sql').read_text()
proposal=proposal.replace('casa_migration_eredes_raw NOLOGIN',raw+' NOLOGIN').replace('casa_migration_eredes_dbt NOLOGIN',dbt+' NOLOGIN')
# Replace standalone owner/role identifiers without changing schema identifiers.
proposal=proposal.replace('TO casa_migration_eredes_raw,casa_migration_eredes_dbt',f'TO {raw},{dbt}')
proposal=proposal.replace('AUTHORIZATION casa_migration_eredes_raw','AUTHORIZATION '+raw).replace('AUTHORIZATION casa_migration_eredes_dbt','AUTHORIZATION '+dbt)
proposal=proposal.replace('TO casa_migration_eredes_dbt','TO '+dbt).replace('DATABASE acounting','DATABASE '+database)
admin(proposal,database)
# Synthetic fixture credentials only: real credential issuance is manager-owned.
password="'"+f['password'].replace("'","''")+"'"
admin(f'ALTER ROLE {raw} LOGIN PASSWORD {password}; ALTER ROLE {dbt} LOGIN PASSWORD {password}; REVOKE CREATE ON SCHEMA public FROM PUBLIC;',database)
credentials={'host':'localhost','query':{'host':f['socket']},'database':database,'username':raw,'password':f['password']}
with tempfile.TemporaryDirectory() as state:
    info=load_reviewed_originals([fixture()],credentials=credentials,dataset_name='casa_migration_eredes_raw',state_dir=state)
    info.raise_on_failed_jobs()
admin(f'GRANT SELECT ON casa_migration_eredes_raw.originals,casa_migration_eredes_raw.captures,casa_migration_eredes_raw.original_rows TO {dbt};',database)
with connect(dbt) as conn,conn.cursor() as c:
    c.execute('SELECT count(*) FROM casa_migration_eredes_raw.originals')
    assert c.fetchone()[0]==1
    c.execute('CREATE TABLE casa_migration_marts.fixture_model AS SELECT sha256 FROM casa_migration_eredes_raw.originals')
checks=[(raw,'CREATE SCHEMA forbidden'),(raw,'CREATE TABLE public.forbidden(id int)'),
        (raw,'SELECT * FROM casa_migration_marts.fixture_model'),
        (dbt,'UPDATE casa_migration_eredes_raw.originals SET bytes=0'),
        (dbt,'SELECT * FROM casa_migration_eredes_raw._dlt_pipeline_state'),
        (dbt,'SELECT * FROM casa_migration_eredes_raw_staging.originals'),
        (dbt,'CREATE SCHEMA forbidden')]
for role,statement in checks:
    try:
        with connect(role) as conn,conn.cursor() as c:
            c.execute(statement)
    except psycopg2.errors.InsufficientPrivilege:
        pass
    else:
        raise AssertionError('Cross-role/out-of-scope access accepted')
for role in (raw,dbt):
    with connect(role) as conn,conn.cursor() as c:
        c.execute('SELECT rolsuper,rolcreatedb,rolcreaterole,rolbypassrls FROM pg_roles WHERE rolname=current_user')
        assert c.fetchone()==(False,False,False,False)
print(json.dumps({'status':'PASS','synthetic':True,'proposal':'003_eredes_roles.proposed.sql',
                  'positive':['native_dlt_load','dbt_read_raw','dbt_write_marts'],
                  'negative_checks':len(checks),'workloads_superuser':False}))
