"""Validate the existing original archive, never interpret new energy contracts."""

from datetime import UTC, datetime, timedelta

from airflow.sdk import Asset, Param, TaskGroup, dag, task
from resource_gate import assert_resources_ready

PARENT_NAMESPACE = '{{ macros.OpenLineageProviderPlugin.lineage_job_namespace() }}'
PARENT_JOB = '{{ macros.OpenLineageProviderPlugin.lineage_job_name(task_instance) }}'
PARENT_RUN = '{{ macros.OpenLineageProviderPlugin.lineage_run_id(task_instance) }}'

RAW = [Asset(uri='postgres://postgres:5432/acounting/casa_migration_eredes_raw/'+table)
       for table in ('originals','captures','original_rows')]
INVENTORY = Asset(uri='postgres://postgres:5432/acounting/casa_migration_marts/eredes_archive_inventory')


@dag(dag_id='casa-inteligente.energy.build_archive',schedule=None,
     start_date=datetime(2026,12,13,tzinfo=UTC),catchup=False,is_paused_upon_creation=True,
     max_active_runs=1,max_active_tasks=1,dagrun_timeout=timedelta(minutes=20),
     default_args={'pre_execute':assert_resources_ready,'owner':'PedroMglo','retries':1,
                   'retry_delay':timedelta(minutes=1),'execution_timeout':timedelta(minutes=10),
                   'pool':'casa_inteligente_tasks'},
     tags=['project:casa-inteligente','domain:energy','type:transformation','criticality:low'],
     description='Native dbt archive validation for existing E-REDES originals and positional XLSX rows.',
     doc_md='''Manual/opt-in until approved cutover. Uses acounting with dedicated dbt
credentials, leaving existing curated objects untouched. Native dbt owns the SQL graph/tests.
No portal collection, new endpoint, monthly-power admission or new energy semantics.
''',params={'execute_migration':Param(False,type='boolean')})
def build_archive():
    with TaskGroup('transformation'):
        @task(inlets=RAW,outlets=[INVENTORY])
        def build_models(parent_namespace, parent_job, parent_run):
            import json
            import os
            from pathlib import Path
            import subprocess
            import uuid

            from airflow.sdk import Connection,Variable,get_current_context
            from airflow.sdk.exceptions import AirflowSkipException

            context=get_current_context()
            if context['params']['execute_migration'] is not True:
                raise AirflowSkipException('Archive validation is opt-in until approved cutover')
            runtime=Variable.get('casa_inteligente_runtime',deserialize_json=True)
            runtime={'eredes_raw_schema':'casa_migration_eredes_raw',**runtime}
            if runtime['environment']!='production' or runtime['eredes_raw_schema']!='casa_migration_eredes_raw':
                raise ValueError('Archive validation requires the approved production destination')
            connection=Connection.get('casa_inteligente_eredes_dbt')
            if (connection.conn_type!='postgres' or connection.host!='postgres'
                    or connection.port!=5432 or connection.schema!='acounting'
                    or not isinstance(connection.login,str) or not connection.login):
                raise ValueError('Archive Connection must match the declared PostgreSQL Assets')
            tls=connection.extra_dejson
            if (tls.get('sslmode')!='verify-full'
                    or type(tls.get('connect_timeout')) is not int
                    or not 1<=tls['connect_timeout']<=60
                    or any(not isinstance(tls.get(key),str) or not Path(tls[key]).is_absolute()
                           for key in ('sslrootcert','sslcert','sslkey'))):
                raise ValueError('Archive dbt requires the approved bounded mTLS Connection')
            root=Path(__file__).resolve().parents[2]
            key=str(uuid.uuid5(uuid.NAMESPACE_URL,context['dag'].dag_id+context['run_id']))
            output=Path(runtime['artifact_root'])/key/'transformation.build_models'/str(context['ti'].try_number)/'dbt'
            profiles=output.parent/'profiles'
            profiles.mkdir(mode=0o700,parents=True,exist_ok=True)
            profile=profiles/'profiles.yml'
            profile.write_text((root/'dbt/profiles.example.yml').read_text())
            profile.chmod(0o600)
            env=os.environ.copy()
            env['OPENLINEAGE_CONTEXT'] = json.dumps({'parent': {'run': {'runId': parent_run},
                'job': {'namespace': parent_namespace, 'name': parent_job}}})
            env.update(DBT_ENV_SECRET_CASA_PASSWORD=connection.password or '',
                       CASA_MIGRATION_RAW_SCHEMA=runtime['eredes_raw_schema'],
                       CASA_DBT_HOST=connection.host,CASA_DBT_PORT=str(connection.port),
                       CASA_DBT_DATABASE=connection.schema,CASA_DBT_USER=connection.login,
                       CASA_DBT_CONNECT_TIMEOUT=str(tls['connect_timeout']),
                       CASA_DBT_SSLROOTCERT=tls['sslrootcert'],CASA_DBT_SSLCERT=tls['sslcert'],
                       CASA_DBT_SSLKEY=tls['sslkey'])
            result = subprocess.run([runtime['dbt_binary'],'build','--select','tag:eredes_archive',
                            '--vars',json.dumps({'enable_eredes_rows':True}),
                            '--project-dir',str(root/'dbt'),'--profiles-dir',str(profiles),
                            '--target-path',str(output),'--log-path',str(output/'logs')],
                           env=env,check=False,timeout=540)
            if (output/'run_results.json').exists():
                try:
                    subprocess.run([str(Path(runtime['dbt_binary']).with_name('python')),
                        str(root/'scripts/dbt_lineage.py'),'--project-dir',str(root/'dbt'),
                        '--profiles-dir',str(profiles),'--target-path',str(output)],
                        env=env,check=False,timeout=30)
                except (OSError, subprocess.TimeoutExpired):
                    import logging
                    logging.getLogger(__name__).error('DBT_LINEAGE_FAIL preserve artifacts for replay')
            result.check_returncode()
        build_models(PARENT_NAMESPACE, PARENT_JOB, PARENT_RUN)


build_archive()
