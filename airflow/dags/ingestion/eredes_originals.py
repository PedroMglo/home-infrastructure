"""Ingest originals already delivered by the preserved GitHub cloud collector."""

from datetime import UTC, datetime, timedelta

from airflow.sdk import Asset, Param, TaskGroup, dag, task
from resource_gate import assert_resources_ready

PARENT_NAMESPACE = '{{ macros.OpenLineageProviderPlugin.lineage_job_namespace() }}'
PARENT_JOB = '{{ macros.OpenLineageProviderPlugin.lineage_job_name(task_instance) }}'
PARENT_RUN = '{{ macros.OpenLineageProviderPlugin.lineage_run_id(task_instance) }}'

ONEDRIVE = Asset(uri='onedrive://casa-inteligente/eredes/approved-appfolder')
RAW_ORIGINALS = Asset(uri='postgres://postgres:5432/acounting/casa_migration_eredes_raw/originals')
RAW_CAPTURES = Asset(uri='postgres://postgres:5432/acounting/casa_migration_eredes_raw/captures')
RAW_ROWS = Asset(uri='postgres://postgres:5432/acounting/casa_migration_eredes_raw/original_rows')


@dag(dag_id='casa-inteligente.energy.ingest_originals',schedule=None,
     start_date=datetime(2026,12,13,tzinfo=UTC),catchup=False,is_paused_upon_creation=True,
     max_active_runs=1,max_active_tasks=1,dagrun_timeout=timedelta(minutes=20),
     default_args={'pre_execute':assert_resources_ready,'owner':'PedroMglo','retries':2,
                   'retry_delay':timedelta(minutes=2),'execution_timeout':timedelta(minutes=10),
                   'pool':'casa_inteligente_tasks'},
     tags=['project:casa-inteligente','domain:energy','type:ingestion','criticality:low'],
     description='Read approved OneDrive originals; never collect E-REDES portal data.',
     doc_md='''Manual/opt-in until approved cutover. GitHub Actions remains the independent
cloud collector. This DAG only reads its existing AppFolder outputs, validates bytes and
capture manifests and invokes native dlt loading. It needs a separately approved renewable
rclone credential volume, egress and immutable runtime. No portal/browser scheduling here.
''',params={'execute_migration':Param(False,type='boolean'),
            'months':Param([],type='array',items={'type':'string','pattern':'^20[0-9]{2}/(0[1-9]|1[0-2])$'},maxItems=24)})
def ingest_originals():
    with TaskGroup('ingestion'):
        @task(pool='casa_inteligente_dlt',inlets=[ONEDRIVE],outlets=[RAW_ORIGINALS,RAW_CAPTURES,RAW_ROWS])
        def load_originals(parent_namespace, parent_job, parent_run):
            import json
            import os
            from pathlib import Path
            import subprocess
            import uuid

            from airflow.sdk import Connection,Variable,get_current_context
            from airflow.sdk.exceptions import AirflowSkipException

            context=get_current_context()
            if context['params']['execute_migration'] is not True:
                raise AirflowSkipException('OneDrive ingestion is opt-in until approved cutover')
            runtime=Variable.get('casa_inteligente_runtime',deserialize_json=True)
            runtime={'eredes_raw_schema':'casa_migration_eredes_raw',**runtime}
            if runtime['environment']!='production' or runtime['eredes_raw_schema']!='casa_migration_eredes_raw':
                raise ValueError('OneDrive ingestion requires the approved production destination')
            months=context['params']['months']
            if not months:
                raise ValueError('Explicit bounded capture months required')
            root=Path(__file__).resolve().parents[2]
            connection=Connection.get('casa_inteligente_eredes_raw')
            if (connection.conn_type!='postgres' or connection.host!='postgres'
                    or connection.port!=5432 or connection.schema!='acounting'):
                raise ValueError('Original Connection must match the declared PostgreSQL Assets')
            run_key = str(uuid.uuid5(uuid.NAMESPACE_URL, context['dag'].dag_id + context['run_id']))
            artifacts = Path(runtime['artifact_root']) / run_key / 'ingestion.load_originals' / str(context['ti'].try_number) / 'dlt'
            cfg={'credentials':{'host':connection.host,'port':connection.port,'database':connection.schema,
                                'username':connection.login,'password':connection.password,'query':connection.extra_dejson},
                 'rclone_config':runtime.get('onedrive_config',str(Path(runtime['state_dir']).parent/'onedrive-auth'/'rclone.conf')),
                 'expected_client':runtime.get('onedrive_client_id','f9bd87e8-2a3c-4a46-8657-99bef2ad872b'),
                 'rclone_binary':runtime.get('rclone_binary',str(Path(runtime['dlt_python']).parent.parent.parent/'casa-inteligente-tools'/'rclone')),
                 'months':months,'dataset_name':runtime['eredes_raw_schema'],
                 'state_dir':runtime['state_dir'],
                 'artifact_dir':str(artifacts)}
            env=os.environ.copy()
            env['OPENLINEAGE_CONTEXT'] = json.dumps({'parent': {'run': {'runId': parent_run},
                'job': {'namespace': parent_namespace, 'name': parent_job}}})
            env.update(DLT_USE_JSON='simplejson',DLT_PROJECT_DIR=str(root/'dlt'),
                       PYTHONPATH=os.pathsep.join([str(root/'scripts'),str(root/'dlt/sources')]))
            result=subprocess.run([runtime['dlt_python'],str(root/'dlt/pipelines/eredes_originals.py')],
                                  input=json.dumps(cfg),text=True,capture_output=True,env=env,cwd=root/'dlt',timeout=540)
            if result.returncode:
                raise RuntimeError('OneDrive archive ingestion failed; private details suppressed')
            report=json.loads(result.stdout)
            if report['status']=='NO_DATA':
                raise AirflowSkipException('No originals in the explicitly requested capture months')
            if report['status']!='PASS':
                raise RuntimeError('OneDrive archive did not report complete success')
            # Native task logs only; never print upstream output or archive payloads.
            import logging
            logging.getLogger(__name__).info('Original archive loaded: load_ids=%s',report['load_ids'])
            if 'DLT_LINEAGE_FAIL' in result.stderr:
                logging.getLogger(__name__).error('DLT_LINEAGE_FAIL preserve native load packages for replay')
        load_originals(PARENT_NAMESPACE, PARENT_JOB, PARENT_RUN)


ingest_originals()
