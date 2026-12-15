"""Current catalog/session capture through the existing restricted SQL export."""

from datetime import UTC, datetime, timedelta

from airflow.sdk import Asset, Param, TaskGroup, dag, task
from resource_gate import assert_resources_ready

PARENT_NAMESPACE = '{{ macros.OpenLineageProviderPlugin.lineage_job_namespace() }}'
PARENT_JOB = '{{ macros.OpenLineageProviderPlugin.lineage_job_name(task_instance) }}'
PARENT_RUN = '{{ macros.OpenLineageProviderPlugin.lineage_run_id(task_instance) }}'

LEGACY_EXPORT = Asset(uri='postgres://postgres:5432/casa_tapo/iot_raw/migration_legacy_iot')
RAW_CATALOG = Asset(uri='postgres://postgres:5432/casa_tapo/casa_migration_raw/catalog_current')
RAW_REVISIONS = Asset(uri='postgres://postgres:5432/casa_tapo/casa_migration_raw/catalog_snapshot_revisions')


@dag(
    dag_id='casa-inteligente.iot.ingest_catalog', schedule=None,
    start_date=datetime(2026, 12, 13, tzinfo=UTC), catchup=False,
    is_paused_upon_creation=True, max_active_runs=1, max_active_tasks=1,
    dagrun_timeout=timedelta(minutes=20),
    default_args={'pre_execute': assert_resources_ready, 'owner': 'PedroMglo', 'retries': 2, 'retry_delay': timedelta(minutes=1),
                  'execution_timeout': timedelta(minutes=10), 'pool': 'casa_inteligente_tasks'},
    description='Capture current catalog, sessions and reviews with native dlt history/replacement.',
    doc_md='''Manual/opt-in, approved production runtime/resources only. The official
SQL source reads only catalog/session/review collections through the existing
restricted export view. dlt preserves captures and replaces its current table
through insert-from-staging, retaining dbt dependencies and grants. No source
writes, privileged VM access, custom checkpoints or PIF calls.
''',
    tags=['project:casa-inteligente', 'domain:iot', 'type:ingestion', 'criticality:low'],
    params={'execute_migration': Param(False, type='boolean'),
            'catalog_generation': Param(None, type=['null', 'string'], pattern='^[a-z][a-z0-9_]{2,63}$')},
)
def ingest_catalog():
    with TaskGroup('ingestion'):
        @task(pool='casa_inteligente_dlt', inlets=[LEGACY_EXPORT], outlets=[RAW_CATALOG, RAW_REVISIONS])
        def load_catalog(parent_namespace, parent_job, parent_run):
            import json
            import os
            import re
            from pathlib import Path
            import subprocess
            import uuid

            from airflow.sdk.exceptions import AirflowSkipException
            from airflow.sdk import Connection, Variable, get_current_context

            if get_current_context()['params']['execute_migration'] is not True:
                raise AirflowSkipException('Catalog ingestion is opt-in until approved cutover')
            runtime = Variable.get('casa_inteligente_runtime', deserialize_json=True)
            runtime = {'raw_schema': 'casa_migration_raw', **runtime}
            if runtime['environment'] != 'production' or runtime['raw_schema'] != 'casa_migration_raw':
                raise ValueError('Catalog ingestion requires the authorized production destination')
            generation = get_current_context()['params'].get('catalog_generation') or runtime.get('catalog_generation')
            if not isinstance(generation, str) or not re.fullmatch('[a-z][a-z0-9_]{2,63}', generation):
                raise ValueError('Explicit reviewed catalog_generation required')
            root = Path(__file__).resolve().parents[2]
            source = Connection.get('casa_inteligente_legacy_iot_read')
            destination = Connection.get('casa_inteligente_postgres_raw')
            if any(connection.conn_type != 'postgres' or connection.host != 'postgres'
                   or connection.port != 5432 or connection.schema != 'casa_tapo'
                   for connection in (source, destination)):
                raise ValueError('Catalog Connections must match the declared PostgreSQL Assets')

            def credentials(connection):
                return {'host': connection.host, 'port': connection.port,
                        'database': connection.schema, 'username': connection.login,
                        'password': connection.password, 'query': connection.extra_dejson}

            context = get_current_context()
            capture_id = uuid.uuid5(uuid.NAMESPACE_URL, context['dag'].dag_id + context['run_id']
                                    + '/' + str(context['ti'].try_number)).hex
            run_key = str(uuid.uuid5(uuid.NAMESPACE_URL, context['dag'].dag_id + context['run_id']))
            artifacts = Path(runtime['artifact_root']) / run_key / 'ingestion.load_catalog' / str(context['ti'].try_number) / 'dlt'
            configuration = {
                'source_credentials': credentials(source),
                'destination_credentials': credentials(destination),
                'source_generation': generation, 'capture_id': capture_id,
                'dataset_name': runtime['raw_schema'],
                'state_dir': runtime['state_dir'],
                'artifact_dir': str(artifacts),
            }
            env = os.environ.copy()
            env['OPENLINEAGE_CONTEXT'] = json.dumps({'parent': {'run': {'runId': parent_run},
                'job': {'namespace': parent_namespace, 'name': parent_job}}})
            env.update(DLT_USE_JSON='simplejson', DLT_PROJECT_DIR=str(root / 'dlt'),
                       PYTHONPATH=os.pathsep.join([str(root / 'scripts'), str(root / 'dlt/sources')]))
            subprocess.run([runtime['dlt_python'], str(root / 'dlt/pipelines/catalog.py')],
                           input=json.dumps(configuration), text=True, env=env,
                           cwd=root / 'dlt', check=True, timeout=540)

        load_catalog(PARENT_NAMESPACE, PARENT_JOB, PARENT_RUN)


ingest_catalog()
