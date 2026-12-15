"""Frozen historical export, never a replacement runtime for the retired legacy."""

from datetime import UTC, datetime, timedelta

from airflow.sdk import Asset, Param, TaskGroup, dag, task
from resource_gate import assert_resources_ready

PARENT_NAMESPACE = '{{ macros.OpenLineageProviderPlugin.lineage_job_namespace() }}'
PARENT_JOB = '{{ macros.OpenLineageProviderPlugin.lineage_job_name(task_instance) }}'
PARENT_RUN = '{{ macros.OpenLineageProviderPlugin.lineage_run_id(task_instance) }}'

LEGACY_EXPORT = Asset(uri='postgres://postgres:5432/casa_tapo/iot_raw/migration_legacy_iot')
RAW_LEGACY = Asset(uri='postgres://postgres:5432/casa_tapo/casa_migration_raw/legacy_iot_archive')


@dag(
    dag_id='casa-inteligente.iot.archive_legacy', schedule=None,
    start_date=datetime(2026, 12, 13, tzinfo=UTC), catchup=False,
    is_paused_upon_creation=True, max_active_runs=1, max_active_tasks=1,
    dagrun_timeout=timedelta(minutes=20),
    default_args={'pre_execute': assert_resources_ready, 'owner': 'PedroMglo', 'retries': 2, 'retry_delay': timedelta(minutes=1),
                  'execution_timeout': timedelta(minutes=10), 'pool': 'casa_inteligente_tasks'},
    description='Preserve an approved frozen IoT baseline with native dlt insert-only loading.',
    doc_md='''Manual/opt-in. Requires an approved export view, dedicated read-only
Connection, source freeze and production runtime. Raw payloads and census rows
are preserved; downstream dbt checks freeze consistency before publishing marts.
No source writes, device access, PIF clients or legacy checkpoint imports.
''',
    tags=['project:casa-inteligente', 'domain:iot', 'type:ingestion', 'criticality:low'],
    params={'execute_migration': Param(False, type='boolean'),
            'legacy_freeze_id': Param(None, type=['null', 'string'], pattern='^[a-z][a-z0-9_]{2,63}$')},
)
def archive_legacy():
    with TaskGroup('ingestion'):
        @task(pool='casa_inteligente_dlt', inlets=[LEGACY_EXPORT], outlets=[RAW_LEGACY])
        def load_archive(parent_namespace, parent_job, parent_run):
            import json
            import os
            import re
            from pathlib import Path
            import subprocess
            import uuid

            from airflow.sdk.exceptions import AirflowSkipException
            from airflow.sdk import Connection, Variable, get_current_context

            if get_current_context()['params']['execute_migration'] is not True:
                raise AirflowSkipException('Historical migration is opt-in until approved cutover')
            runtime = Variable.get('casa_inteligente_runtime', deserialize_json=True)
            runtime = {'raw_schema': 'casa_migration_raw', **runtime}
            if runtime['environment'] != 'production' or runtime['raw_schema'] != 'casa_migration_raw':
                raise ValueError('Historical migration requires the authorized production destination')
            freeze_id = get_current_context()['params'].get('legacy_freeze_id') or runtime.get('legacy_freeze_id')
            if not isinstance(freeze_id, str) or not re.fullmatch('[a-z][a-z0-9_]{2,63}', freeze_id):
                raise ValueError('Explicit reviewed legacy_freeze_id required')
            root = Path(__file__).resolve().parents[2]
            source = Connection.get('casa_inteligente_legacy_iot_read')
            destination = Connection.get('casa_inteligente_postgres_raw')
            if any(connection.conn_type != 'postgres' or connection.host != 'postgres'
                   or connection.port != 5432 or connection.schema != 'casa_tapo'
                   for connection in (source, destination)):
                raise ValueError('Historical Connections must match the declared PostgreSQL Assets')

            def credentials(connection):
                return {'host': connection.host, 'port': connection.port,
                        'database': connection.schema, 'username': connection.login,
                        'password': connection.password, 'query': connection.extra_dejson}

            attempt_context = get_current_context()
            run_key = str(uuid.uuid5(uuid.NAMESPACE_URL, attempt_context['dag'].dag_id + attempt_context['run_id']))
            artifacts = Path(runtime['artifact_root']) / run_key / 'ingestion.load_archive' / str(attempt_context['ti'].try_number) / 'dlt'
            configuration = {
                'source_credentials': credentials(source),
                'destination_credentials': credentials(destination),
                'freeze_id': freeze_id, 'dataset_name': runtime['raw_schema'],
                'state_dir': runtime['state_dir'],
                'artifact_dir': str(artifacts),
            }
            env = os.environ.copy()
            env['OPENLINEAGE_CONTEXT'] = json.dumps({'parent': {'run': {'runId': parent_run},
                'job': {'namespace': parent_namespace, 'name': parent_job}}})
            env.update(DLT_USE_JSON='simplejson', DLT_PROJECT_DIR=str(root / 'dlt'),
                       PYTHONPATH=os.pathsep.join([str(root / 'scripts'), str(root / 'dlt/sources')]))
            subprocess.run([runtime['dlt_python'], str(root / 'dlt/pipelines/legacy_iot.py')],
                           input=json.dumps(configuration), text=True, env=env,
                           cwd=root / 'dlt', check=True, timeout=540)

        load_archive(PARENT_NAMESPACE, PARENT_JOB, PARENT_RUN)


archive_legacy()
