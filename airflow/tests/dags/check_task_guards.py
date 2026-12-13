"""Task-body guard tests in the Airflow runtime; mocks, not executed DAG runs."""

from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from airflow.dag_processing.dagbag import DagBag
from airflow.sdk.exceptions import AirflowSkipException

ROOT = Path(__file__).resolve().parents[2]
BAG = DagBag(dag_folder=str(ROOT / 'dags'), safe_mode=False)
assert not BAG.import_errors, BAG.import_errors


class TaskGuardTests(unittest.TestCase):
    def setUp(self):
        self.dag = BAG.dags['casa-inteligente.iot.build_legacy_models']
        self.call = self.dag.get_task('transformation.build_models').python_callable
        self.context = {'params': {'execute_migration': True}, 'dag': self.dag,
                        'run_id': 'synthetic-guard-run', 'ti': SimpleNamespace(try_number=1)}

    def test_opt_out_never_resolves_credentials_or_runs_processes(self):
        self.context['params']['execute_migration'] = False
        with patch('airflow.sdk.get_current_context', return_value=self.context), \
                patch('airflow.sdk.Variable.get') as variable, \
                patch('airflow.sdk.Connection.get') as connection, \
                patch('subprocess.run') as process:
            with self.assertRaises(AirflowSkipException):
                self.call('fixture','fixture.task','00000000-0000-0000-0000-000000000001')
            variable.assert_not_called()
            connection.assert_not_called()
            process.assert_not_called()

    def test_conformance_environment_never_accesses_live_credentials(self):
        with patch('airflow.sdk.get_current_context', return_value=self.context), \
                patch('airflow.sdk.Variable.get', return_value={'environment': 'conformance'}), \
                patch('airflow.sdk.Connection.get') as connection, patch('subprocess.run') as process:
            with self.assertRaises(ValueError):
                self.call('fixture','fixture.task','00000000-0000-0000-0000-000000000001')
            connection.assert_not_called()
            process.assert_not_called()

    def test_dbt_failure_propagates_and_attempt_artifacts_are_distinct(self):
        with tempfile.TemporaryDirectory() as output:
            runtime = {'environment': 'production', 'raw_schema': 'casa_migration_raw',
                       'dbt_binary': '/fixture/dbt', 'dbt_profiles': '/fixture/profile',
                       'artifact_root': output, 'legacy_freeze_id': 'fixture_v1'}
            paths = []
            for attempt in (1, 2):
                self.context['ti'].try_number = attempt
                with patch('airflow.sdk.get_current_context', return_value=self.context), \
                        patch('airflow.sdk.Variable.get', return_value=runtime), \
                        patch('airflow.sdk.Connection.get', return_value=SimpleNamespace(password='synthetic-only')), \
                        patch('subprocess.run', return_value=subprocess.CompletedProcess(['/fixture/dbt'], 1)) as process:
                    with self.assertRaises(subprocess.CalledProcessError):
                        self.call('fixture','fixture.task','00000000-0000-0000-0000-000000000001')
                    arguments = process.call_args.args[0]
                    self.assertFalse(process.call_args.kwargs['check'])
                    self.assertNotIn('synthetic-only', ' '.join(arguments))
                    paths.append(arguments[arguments.index('--target-path') + 1])
            self.assertNotEqual(paths[0], paths[1])

    def test_lineage_timeout_does_not_repeat_a_successful_dbt_command(self):
        with tempfile.TemporaryDirectory() as output:
            runtime = {'environment':'production','raw_schema':'casa_migration_raw',
                       'dbt_binary':'/fixture/dbt','dbt_profiles':'/fixture/profile',
                       'artifact_root':output,'legacy_freeze_id':'fixture_v1'}
            commands = []

            def execute(arguments, **kwargs):
                commands.append(arguments)
                if arguments[0]=='/fixture/dbt':
                    artifacts = Path(arguments[arguments.index('--target-path')+1])
                    artifacts.mkdir(parents=True)
                    (artifacts/'run_results.json').write_text('{}')
                    return subprocess.CompletedProcess(arguments,0)
                raise subprocess.TimeoutExpired(arguments,30)

            with patch('airflow.sdk.get_current_context',return_value=self.context), \
                    patch('airflow.sdk.Variable.get',return_value=runtime), \
                    patch('airflow.sdk.Connection.get',return_value=SimpleNamespace(password='synthetic-only')), \
                    patch('subprocess.run',side_effect=execute):
                self.call('fixture','fixture.task','00000000-0000-0000-0000-000000000001')
            self.assertEqual(len(commands),2)
            self.assertEqual(sum(cmd[0]=='/fixture/dbt' for cmd in commands),1)

    def test_new_flows_opt_out_before_credentials_or_execution(self):
        cases = [('casa-inteligente.iot.ingest_catalog','ingestion.load_catalog'),
                 ('casa-inteligente.iot.build_native_models','transformation.build_models'),
                 ('casa-inteligente.energy.ingest_originals','ingestion.load_originals'),
                 ('casa-inteligente.energy.build_archive','transformation.build_models')]
        for dag_id, task_id in cases:
            with self.subTest(dag_id=dag_id), \
                    patch('airflow.sdk.get_current_context', return_value={'params': {'execute_migration':False}}), \
                    patch('airflow.sdk.Variable.get') as variable, \
                    patch('airflow.sdk.Connection.get') as connection, patch('subprocess.run') as process:
                with self.assertRaises(AirflowSkipException):
                    BAG.dags[dag_id].get_task(task_id).python_callable('fixture','fixture.task','00000000-0000-0000-0000-000000000001')
                variable.assert_not_called()
                connection.assert_not_called()
                process.assert_not_called()

    def test_archive_opt_out_does_not_read_connections(self):
        call = BAG.dags['casa-inteligente.iot.archive_legacy'].get_task('ingestion.load_archive').python_callable
        with patch('airflow.sdk.get_current_context', return_value={'params': {'execute_migration': False}}), \
                patch('airflow.sdk.Connection.get') as connection, patch('subprocess.run') as process:
            with self.assertRaises(AirflowSkipException):
                call('fixture','fixture.task','00000000-0000-0000-0000-000000000001')
            connection.assert_not_called()
            process.assert_not_called()


if __name__ == '__main__':
    unittest.main()
