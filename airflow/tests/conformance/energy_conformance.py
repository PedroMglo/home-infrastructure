"""Synthetic platform conformance. Manual, paused and opt-in by default."""
from datetime import UTC, datetime, timedelta

from airflow.sdk import Asset, Param, TaskGroup, dag, task
from resource_gate import assert_resources_ready

ENERGY_DAILY = Asset(uri='postgres://postgres:5432/casa_inteligente_conformance/marts/energy_daily')
RAW_ENERGY = Asset(uri='postgres://postgres:5432/casa_inteligente_conformance/raw/energy_readings')
PARENT_NAMESPACE = '{{ macros.OpenLineageProviderPlugin.lineage_job_namespace() }}'
PARENT_JOB = '{{ macros.OpenLineageProviderPlugin.lineage_job_name(task_instance) }}'
PARENT_RUN = '{{ macros.OpenLineageProviderPlugin.lineage_run_id(task_instance) }}'
DLT_PYTHON = '{{ var.json.casa_inteligente_runtime.dlt_python }}'
DBT_BINARY = '{{ var.json.casa_inteligente_runtime.dbt_binary }}'
DBT_PROFILES = '{{ var.json.casa_inteligente_runtime.dbt_profiles }}'


@dag(dag_id='casa-inteligente.energy.conformance', schedule=None,
     start_date=datetime(2026,1,1,tzinfo=UTC),catchup=False,
     is_paused_upon_creation=True,max_active_runs=1,max_active_tasks=2,
     dagrun_timeout=timedelta(minutes=15),render_template_as_native_obj=True,
     default_args={'pre_execute':assert_resources_ready,'owner':'casa-inteligente','retries':1,'retry_delay':timedelta(seconds=10),
                   'execution_timeout':timedelta(minutes=3),'pool':'casa_inteligente_tasks'},
     description='Deterministic synthetic energy reference: dlt raw, dbt layers, quality, Asset.',
     doc_md="""Manual platform-conformance fixture only. Trigger with execute_conformance=true.
No real household data or production consumers. State and datasets are isolated;
failed quality/freshness prevents publication. Alert channel is deferred by owner.
""",
     tags=['project:casa-inteligente','domain:energy','type:conformance','criticality:low'],
     params={'execute_conformance':Param(False,type='boolean'),
             'batch':Param(1,type='integer',minimum=1,maximum=3),
             'scenario':Param('normal',enum=['normal','late','duplicate','schema_evolve','schema_freeze','extract_fail','quality_fail','quality_recover'])})
def conformance():
    with TaskGroup('prepare'):
        @task
        def authorize_run():
            import json
            import uuid
            from pathlib import Path

            from airflow.sdk import Variable, get_current_context
            from airflow.sdk.exceptions import AirflowSkipException

            context=get_current_context()
            if context['params']['execute_conformance'] is not True:
                raise AirflowSkipException('Conformance is opt-in; no data processed or Asset published')
            runtime=Variable.get('casa_inteligente_runtime',deserialize_json=True)
            if runtime['environment'] != 'conformance':
                raise RuntimeError('Synthetic fixture requires the authorized conformance environment')
            root=Path(__file__).resolve().parents[2]
            run_key=str(uuid.uuid5(uuid.NAMESPACE_URL,context['run_id']))
            artifacts=Path(runtime['artifact_root'])/run_key
            artifacts.mkdir(parents=True,exist_ok=True)
            (artifacts/'execution.json').write_text(json.dumps({'dag_id':context['dag'].dag_id,'run_id':context['run_id'],'synthetic':True}))
            return {'bundle_root':str(root),'artifacts':str(artifacts),'state_dir':runtime['state_dir']}
        prepared=authorize_run()

    with TaskGroup('ingestion'):
        @task(pool='casa_inteligente_dlt')
        def load_readings(prepared,batch,scenario,parent_namespace,parent_job,parent_run):
            import json
            import os
            import subprocess
            from pathlib import Path
            from urllib.parse import quote, urlencode

            from airflow.sdk import Connection, Variable

            root=Path(prepared['bundle_root'])
            os.environ['DLT_PROJECT_DIR']=str(root/'dlt')
            os.environ['DLT_CONFIG_FOLDER']='.dlt'
            os.environ['DLT_DATA_DIR']=prepared['state_dir']
            os.environ['DLT_USE_JSON']='simplejson'
            connection=Connection.get('casa_inteligente_test_raw')
            uri='postgresql://'+quote(connection.login or '',safe='')+':'+quote(connection.password or '',safe='')+'@'+connection.host+':'+str(connection.port)+'/'+connection.schema
            os.environ['DESTINATION__POSTGRES__CREDENTIALS']=uri+'?'+urlencode(connection.extra_dejson)
            runtime=Variable.get('casa_inteligente_runtime',deserialize_json=True)
            os.environ['OPENLINEAGE_CONTEXT']=json.dumps({'parent':{'run':{'runId':parent_run},'job':{'namespace':parent_namespace,'name':parent_job}}})
            os.chdir(root/'dlt')
            script=root/'dlt/pipelines/synthetic_energy.py'
            subprocess.run([runtime['dlt_python'],str(script),'--batch',str(batch),'--scenario',scenario,'--artifacts',str(Path(prepared['artifacts'])/'dlt')],check=True)
        ingested=load_readings(prepared,'{{ params.batch }}','{{ params.scenario }}',PARENT_NAMESPACE,PARENT_JOB,PARENT_RUN)

    @task
    def run_dbt(prepared,command,dbt_binary,profiles,parent_namespace,parent_job,parent_run):
        import json
        import os
        import subprocess
        from pathlib import Path

        from airflow.sdk import Connection

        connection=Connection.get('casa_inteligente_test_dbt')
        os.environ['DBT_ENV_SECRET_CASA_PASSWORD']=connection.password
        root=Path(prepared['bundle_root'])
        output=Path(prepared['artifacts'])/'dbt'/command
        output.mkdir(parents=True,exist_ok=True)
        os.environ['OPENLINEAGE_CONTEXT']=json.dumps({'parent':{'run':{'runId':parent_run},'job':{'namespace':parent_namespace,'name':parent_job}}})
        os.environ['PATH']=str(Path(dbt_binary).parent)+os.pathsep+os.environ.get('PATH',os.defpath)
        argv=[dbt_binary]
        if command=='freshness':
            argv+=['source','freshness']
        elif command=='docs':
            argv=[str(Path(dbt_binary).with_name('dbt')),'docs','generate']
        else:
            argv+=[command]
        if command in ['run','test','freshness']:
            argv+=['--select','tag:conformance']
        argv+=['--project-dir',str(root/'dbt'),'--profiles-dir',profiles,
               '--target-path',str(output),'--log-path',str(output/'logs')]
        result=subprocess.run(argv,check=False)
        if command in ['run','test'] and (output/'run_results.json').exists():
            subprocess.run([str(Path(dbt_binary).with_name('python')),str(root/'scripts/dbt_lineage.py'),'--project-dir',str(root/'dbt'),'--profiles-dir',profiles,'--target-path',str(output)],check=True)
        result.check_returncode()

    with TaskGroup('transformation'):
        transformed=run_dbt.override(task_id='run_models',inlets=[RAW_ENERGY])(prepared,'run',DBT_BINARY,DBT_PROFILES,PARENT_NAMESPACE,PARENT_JOB,PARENT_RUN)
    with TaskGroup('validation'):
        tested=run_dbt.override(task_id='test_models')(prepared,'test',DBT_BINARY,DBT_PROFILES,PARENT_NAMESPACE,PARENT_JOB,PARENT_RUN)
        fresh=run_dbt.override(task_id='check_freshness')(prepared,'freshness',DBT_BINARY,DBT_PROFILES,PARENT_NAMESPACE,PARENT_JOB,PARENT_RUN)
        documented=run_dbt.override(task_id='document_models')(prepared,'docs',DBT_BINARY,DBT_PROFILES,PARENT_NAMESPACE,PARENT_JOB,PARENT_RUN)
        tested >> fresh >> documented
    with TaskGroup('publish'):
        @task(outlets=[ENERGY_DAILY])
        def publish_dataset(prepared):
            import json
            from pathlib import Path

            from airflow.sdk import Metadata

            output=Path(prepared['artifacts'])/'dbt'
            results=json.loads((output/'test/run_results.json').read_text())
            if not results['results'] or any(x['status']!='pass' for x in results['results']):
                raise RuntimeError('Quality results do not authorize publication')
            if not (output/'docs/catalog.json').exists():
                raise RuntimeError('Required catalogue artifact missing')
            yield Metadata(ENERGY_DAILY,{'synthetic':True,'dbt_invocation_id':results['metadata']['invocation_id']})
        published=publish_dataset(prepared)
    ingested >> transformed >> tested
    documented >> published


conformance()
