"""Exercise task-generated profiles with real offline dbt parsing, never a DB."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from airflow.dag_processing.dagbag import DagBag


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--dbt-binary', type=Path, required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
bag = DagBag(dag_folder=str(root / 'dags'), safe_mode=False)
assert not bag.import_errors, bag.import_errors
native_run = subprocess.run
results = []

for dag_id, database in [('casa-inteligente.iot.build_legacy_models', 'casa_tapo'),
                         ('casa-inteligente.iot.build_native_models', 'casa_tapo'),
                         ('casa-inteligente.energy.build_archive', 'acounting')]:
    with tempfile.TemporaryDirectory() as output:
        dag = bag.dags[dag_id]
        runtime = {'environment': 'production', 'raw_schema': 'casa_migration_raw',
                   'eredes_raw_schema': 'casa_migration_eredes_raw',
                   'artifact_root': output, 'dbt_binary': str(args.dbt_binary),
                   **{key: 'synthetic_profile_v1' for key in ('source_generation', 'catalog_generation',
                       'matter_generation', 'tapo_generation', 'legacy_freeze_id',
                       'legacy_recorder_generation', 'legacy_matter_generation', 'legacy_tapo_generation')},
                   'dbt_profiles': '/unrelated/profile', 'eredes_dbt_profiles': '/unrelated/archive'}
        context = {'dag': dag, 'run_id': 'synthetic-profile-parse',
                   'params': {'execute_migration': True}, 'ti': SimpleNamespace(try_number=1)}
        connection = SimpleNamespace(conn_type='postgres', host='postgres', port=5432,
            schema=database, login='synthetic_dbt', password='synthetic-only',
            extra_dejson={'sslmode': 'verify-full', 'connect_timeout': 5,
                'sslrootcert': '/nonexistent/fixture/ca.crt', 'sslcert': '/nonexistent/fixture/client.crt',
                'sslkey': '/nonexistent/fixture/client.key'})
        commands = []

        def parse_profile(arguments, **kwargs):
            commands.append(arguments)
            assert arguments[1] == 'build'
            profiles = arguments[arguments.index('--profiles-dir') + 1]
            target = arguments[arguments.index('--target-path') + 1]
            command = [str(args.dbt_binary), 'parse', '--no-partial-parse',
                       '--project-dir', str(root / 'dbt'), '--profiles-dir', profiles,
                       '--target-path', target, '--log-path', target + '/logs']
            if '--vars' in arguments:
                command += ['--vars', arguments[arguments.index('--vars') + 1]]
            # Only replace build with parse. No SQL, socket, secrets or network
            # are available; the native adapter still validates profile types.
            result = native_run(command, env=kwargs['env'] | {'DO_NOT_TRACK': '1'},
                                text=True, capture_output=True, timeout=90)
            if result.returncode:
                raise AssertionError('Native dbt parse failed; inspect private fixture diagnostics')
            manifest = json.loads((Path(target) / 'manifest.json').read_text())
            models = [node for node in manifest['nodes'].values() if node['resource_type'] == 'model']
            assert models and all(node['database'] == database for node in models)
            assert 'synthetic-only' not in json.dumps(manifest)
            assert 'synthetic-only' not in (Path(profiles) / 'profiles.yml').read_text()
            results.append({'dag': dag_id, 'database': database, 'models_parsed': len(models),
                            'native_profile': True, 'database_access': False})
            return subprocess.CompletedProcess(arguments, 0)

        with patch.dict(os.environ, {'DBT_PROFILES_DIR': '/unrelated/profile'}), \
                patch('airflow.sdk.get_current_context', return_value=context), \
                patch('airflow.sdk.Variable.get', return_value=runtime), \
                patch('airflow.sdk.Connection.get', return_value=connection), \
                patch('subprocess.run', side_effect=parse_profile):
            dag.get_task('transformation.build_models').python_callable(
                'synthetic', dag_id, '00000000-0000-0000-0000-000000000001')
        assert len(commands) == 1, 'The fixture must never run build or lineage'

print(json.dumps({'status': 'PASS', 'synthetic': True, 'profiles': results}))
