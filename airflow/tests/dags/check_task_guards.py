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
                self.call()
            variable.assert_not_called()
            connection.assert_not_called()
            process.assert_not_called()

    def test_conformance_environment_never_accesses_live_credentials(self):
        with patch('airflow.sdk.get_current_context', return_value=self.context), \
                patch('airflow.sdk.Variable.get', return_value={'environment': 'conformance'}), \
                patch('airflow.sdk.Connection.get') as connection, patch('subprocess.run') as process:
            with self.assertRaises(ValueError):
                self.call()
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
                        patch('subprocess.run', side_effect=subprocess.CalledProcessError(1, '/fixture/dbt')) as process:
                    with self.assertRaises(subprocess.CalledProcessError):
                        self.call()
                    arguments = process.call_args.args[0]
                    self.assertTrue(process.call_args.kwargs['check'])
                    self.assertNotIn('synthetic-only', ' '.join(arguments))
                    paths.append(arguments[arguments.index('--target-path') + 1])
            self.assertNotEqual(paths[0], paths[1])

    def test_archive_opt_out_does_not_read_connections(self):
        call = BAG.dags['casa-inteligente.iot.archive_legacy'].get_task('ingestion.load_archive').python_callable
        with patch('airflow.sdk.get_current_context', return_value={'params': {'execute_migration': False}}), \
                patch('airflow.sdk.Connection.get') as connection, patch('subprocess.run') as process:
            with self.assertRaises(AirflowSkipException):
                call()
            connection.assert_not_called()
            process.assert_not_called()


if __name__ == '__main__':
    unittest.main()
