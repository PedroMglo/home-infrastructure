"""Manual infrastructure smoke DAG; no business data or scheduled ingestion."""
from datetime import datetime, timezone

from airflow.sdk import dag, task


@dag(dag_id='casa_inteligente_deployment_smoke', schedule=None,
     start_date=datetime(2026, 12, 12, tzinfo=timezone.utc), catchup=False,
     max_active_runs=1, default_args={'retries': 1}, tags=['infrastructure', 'casa-inteligente'])
def deployment_smoke():
    @task
    def locate_bundle():
        from pathlib import Path
        return str(Path(__file__).resolve().parents[1])

    @task.external_python(python='/opt/airflow/runtimes/casa-inteligente-dlt/bin/python',
                          expect_airflow=False, pool='casa_inteligente_dlt')
    def verify_runtime(bundle_root: str):
        import os
        import runpy
        from pathlib import Path

        root = Path(bundle_root)
        os.environ['DLT_PROJECT_DIR'] = str(root/'dlt')
        os.environ['DLT_CONFIG_FOLDER'] = '.dlt'
        os.environ['DLT_DATA_DIR'] = '/opt/airflow/project-state/casa-inteligente'
        os.chdir(root/'dlt')
        runpy.run_path(str(root/'scripts/runtime_smoke.py'), run_name='__main__')

    verify_runtime(locate_bundle())


deployment_smoke()
