"""Technical runtime check only. No extraction, load or business SQL."""
import importlib.metadata
import os
from pathlib import Path
import subprocess
import tempfile

# DLT_PROJECT_DIR must be set by the task before this first dlt import.
import dlt

project = Path(os.environ['DLT_PROJECT_DIR'])
assert (project/'.dlt/config.toml').is_file()
assert dlt.config['runtime.dlthub_telemetry'] is False
assert dlt.config['dataset_name'] == 'casa_inteligente_raw'
state = Path(os.environ['DLT_DATA_DIR'])
assert state == Path('/opt/airflow/project-state/casa-inteligente')
state.mkdir(parents=True, exist_ok=True)
pipeline = dlt.pipeline(pipeline_name='casa_inteligente_infrastructure_smoke',
                        destination='postgres', dataset_name='casa_inteligente_raw')
assert Path(pipeline.working_dir).is_relative_to(state)
attached = dlt.attach(pipeline.pipeline_name)
assert attached.pipeline_name == pipeline.pipeline_name
assert attached.dataset_name == pipeline.dataset_name
assert importlib.metadata.version('dlt') == '1.33.0'
try:
    importlib.metadata.version('duckdb')
except importlib.metadata.PackageNotFoundError:
    pass
else:
    raise AssertionError('DuckDB must not be installed')
with tempfile.TemporaryDirectory(prefix='casa-dbt-smoke-') as output:
    subprocess.run(['/opt/airflow/runtimes/casa-inteligente/bin/dbt','parse',
                    '--project-dir',str(project.parent/'dbt'),
                    '--profiles-dir','/opt/airflow/dbt-profiles',
                    '--target-path',output+'/target','--log-path',output+'/logs'],check=True)
print('Casa Inteligente deployment OK: versioned bundle, dlt config/state, dbt parse; no data loaded')
