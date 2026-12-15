"""Task-body guard tests in the Airflow runtime; mocks, not executed DAG runs."""

from pathlib import Path
import json
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid

from airflow.dag_processing.dagbag import DagBag
from airflow.sdk.exceptions import AirflowSkipException

ROOT = Path(__file__).resolve().parents[2]
BAG = DagBag(dag_folder=str(ROOT / 'dags'), safe_mode=False)
assert not BAG.import_errors, BAG.import_errors
GENERATIONS = {name: 'fixture_v1' for name in (
    'source_generation', 'catalog_generation', 'matter_generation', 'tapo_generation',
    'legacy_freeze_id', 'legacy_recorder_generation', 'legacy_matter_generation', 'legacy_tapo_generation')}


def dbt_connection(database='casa_tapo', **changes):
    values = {'conn_type': 'postgres', 'host': 'postgres', 'port': 5432, 'schema': database,
              'login': 'synthetic_dbt', 'password': 'synthetic-only',
              'extra_dejson': {'sslmode': 'verify-full', 'connect_timeout': 5,
                              'sslrootcert': '/fixture/ca.crt', 'sslcert': '/fixture/client.crt',
                              'sslkey': '/fixture/client.key'}}
    return SimpleNamespace(**(values | changes))


class TaskGuardTests(unittest.TestCase):
    def setUp(self):
        self.dag = BAG.dags['casa-inteligente.iot.build_legacy_models']
        self.call = self.dag.get_task('transformation.build_models').python_callable
        self.context = {'params': {'execute_migration': True, **GENERATIONS}, 'dag': self.dag,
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

    def test_native_manager_runtime_uses_explicit_consumer_params(self):
        with tempfile.TemporaryDirectory() as output:
            runtime = {'runtime_id': 'synthetic-runtime', 'environment': 'production',
                       'dbt_binary': '/fixture/dbt', 'dbt_profiles': '/fixture/profile',
                       'artifact_root': output, 'state_dir': '/fixture/production',
                       'dlt_python': '/fixture/python'}
            self.context['params']['legacy_freeze_id'] = 'recovered_20261214_v2'
            with patch('airflow.sdk.get_current_context', return_value=self.context), \
                    patch('airflow.sdk.Variable.get', return_value=runtime), \
                    patch('airflow.sdk.Connection.get', return_value=dbt_connection()), \
                    patch('subprocess.run', return_value=subprocess.CompletedProcess(['/fixture/dbt'], 0)) as process:
                self.call('fixture', 'fixture.task', 'fixture-run')
            command = process.call_args_list[0].args[0]
            self.assertEqual(json.loads(command[command.index('--vars') + 1]),
                             {'legacy_freeze_id': 'recovered_20261214_v2'})
            self.assertEqual(process.call_args_list[0].kwargs['env']['CASA_MIGRATION_RAW_SCHEMA'],
                             'casa_migration_raw')
            self.assertNotIn('legacy_freeze_id', runtime)

    def test_missing_consumer_generation_fails_before_credentials(self):
        self.context['params'].pop('legacy_freeze_id')
        with patch('airflow.sdk.get_current_context', return_value=self.context), \
                patch('airflow.sdk.Variable.get', return_value={'environment': 'production'}), \
                patch('airflow.sdk.Connection.get') as connection, patch('subprocess.run') as process:
            with self.assertRaises(ValueError):
                self.call('fixture', 'fixture.task', 'fixture-run')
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
                        patch('airflow.sdk.Connection.get', return_value=dbt_connection()), \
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
                    patch('airflow.sdk.Connection.get',return_value=dbt_connection()), \
                    patch('subprocess.run',side_effect=execute):
                self.call('fixture','fixture.task','00000000-0000-0000-0000-000000000001')
            self.assertEqual(len(commands),2)
            self.assertEqual(sum(cmd[0]=='/fixture/dbt' for cmd in commands),1)

    def test_all_migration_builds_bind_the_native_profile_to_the_approved_connection(self):
        cases = [('casa-inteligente.iot.build_models', 'casa_tapo'),
                 ('casa-inteligente.iot.build_legacy_models', 'casa_tapo'),
                 ('casa-inteligente.iot.build_native_models', 'casa_tapo'),
                 ('casa-inteligente.energy.build_archive', 'acounting')]
        for dag_id, database in cases:
            with self.subTest(dag_id=dag_id), tempfile.TemporaryDirectory() as output:
                runtime = {'environment': 'production', 'raw_schema': 'casa_migration_raw',
                           'eredes_raw_schema': 'casa_migration_eredes_raw',
                           'dbt_binary': '/fixture/dbt', 'artifact_root': output,
                           'dbt_profiles': '/wrong/profile', 'eredes_dbt_profiles': '/wrong/archive',
                           **{key: 'fixture_v1' for key in ('source_generation', 'catalog_generation',
                               'matter_generation', 'tapo_generation', 'legacy_freeze_id',
                               'legacy_recorder_generation', 'legacy_matter_generation', 'legacy_tapo_generation')}}
                dag = BAG.dags[dag_id]
                context = {**self.context, 'dag': dag}
                with patch('airflow.sdk.get_current_context', return_value=context), \
                        patch('airflow.sdk.Variable.get', return_value=runtime), \
                        patch('airflow.sdk.Connection.get', return_value=dbt_connection(database)), \
                        patch('subprocess.run', return_value=subprocess.CompletedProcess(['/fixture/dbt'], 0)) as process:
                    dag.get_task('transformation.build_models').python_callable('fixture', 'fixture.task', 'fixture-run')
                process.assert_called_once()
                arguments = process.call_args.args[0]
                target = Path(arguments[arguments.index('--target-path') + 1])
                parts = target.relative_to(output).parts
                self.assertEqual(parts[1:], ('transformation.build_models', '1', 'dbt'))
                self.assertEqual(str(uuid.UUID(parts[0])), parts[0])
                self.assertEqual(uuid.UUID(parts[0]).version, 5)
                profiles = Path(arguments[arguments.index('--profiles-dir') + 1])
                content = (profiles / 'profiles.yml').read_text()
                self.assertEqual(content, (ROOT / 'dbt/profiles.example.yml').read_text())
                self.assertNotIn('synthetic-only', content)
                self.assertEqual((profiles / 'profiles.yml').stat().st_mode & 0o777, 0o600)
                self.assertEqual(profiles.stat().st_mode & 0o777, 0o700)
                env = process.call_args.kwargs['env']
                self.assertEqual(env['CASA_DBT_DATABASE'], database)
                self.assertEqual(env['CASA_DBT_USER'], 'synthetic_dbt')
                self.assertEqual(env['CASA_DBT_HOST'], 'postgres')
                self.assertEqual(env['CASA_DBT_PORT'], '5432')
                self.assertEqual(env['CASA_DBT_SSLKEY'], '/fixture/client.key')
                self.assertEqual(env['DBT_ENV_SECRET_CASA_PASSWORD'], 'synthetic-only')
                self.assertNotIn('synthetic-only', ' '.join(arguments))

    def test_wrong_physical_destination_or_weaker_tls_never_starts_dbt(self):
        cases = [('casa-inteligente.iot.build_models', 'casa_tapo'),
                 ('casa-inteligente.iot.build_legacy_models', 'casa_tapo'),
                 ('casa-inteligente.iot.build_native_models', 'casa_tapo'),
                 ('casa-inteligente.energy.build_archive', 'acounting')]
        invalid = [dbt_connection(host='other-postgres'), dbt_connection(port=5433),
                   dbt_connection(schema='other_database'), dbt_connection(conn_type='http'),
                   dbt_connection(login='')]
        for field, value in (('sslmode', 'prefer'), ('sslkey', 'relative.key'), ('sslcert', None),
                             ('sslrootcert', None), ('connect_timeout', True),
                             ('connect_timeout', 0), ('connect_timeout', 61)):
            connection = dbt_connection()
            connection.extra_dejson[field] = value
            invalid.append(connection)
        for dag_id, database in cases:
            for connection in invalid:
                with self.subTest(dag_id=dag_id, connection=invalid.index(connection)), tempfile.TemporaryDirectory() as output:
                    # Preserve the selected valid DB except for the deliberate DB mismatch.
                    selected = SimpleNamespace(**vars(connection))
                    if selected.schema == 'casa_tapo':
                        selected.schema = database
                    runtime = {'environment': 'production', 'raw_schema': 'casa_migration_raw',
                               'eredes_raw_schema': 'casa_migration_eredes_raw', 'artifact_root': output}
                    context = {**self.context, 'dag': BAG.dags[dag_id]}
                    with patch('airflow.sdk.get_current_context', return_value=context), \
                            patch('airflow.sdk.Variable.get', return_value=runtime), \
                            patch('airflow.sdk.Connection.get', return_value=selected), \
                            patch('subprocess.run') as process:
                        with self.assertRaises(ValueError) as error:
                            BAG.dags[dag_id].get_task('transformation.build_models').python_callable('fixture', 'fixture.task', 'fixture-run')
                        self.assertNotIn('synthetic-only', str(error.exception))
                        process.assert_not_called()
                        self.assertEqual(list(Path(output).iterdir()), [])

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

    def test_ingestion_rejects_mismatched_asset_endpoints_before_any_loader(self):
        cases = [('casa-inteligente.iot.ingest_recorder', 'ingestion.load_recorder', True),
                 ('casa-inteligente.iot.reconcile_recorder', 'ingestion.load_recorder', True),
                 ('casa-inteligente.iot.ingest_catalog', 'ingestion.load_catalog', True),
                 ('casa-inteligente.iot.archive_legacy', 'ingestion.load_archive', True),
                 ('casa-inteligente.energy.ingest_originals', 'ingestion.load_originals', False)]
        for dag_id, task_id, sql_source in cases:
            invalid = [dbt_connection(schema='other_database'), dbt_connection(host='other-postgres'),
                       dbt_connection(port=5433), dbt_connection(conn_type='http')]
            for connection in invalid:
                sides = ('source', 'destination') if sql_source else ('destination',)
                for side in sides:
                    with self.subTest(dag_id=dag_id, side=side, invalid=invalid.index(connection)):
                        bindings = [connection, dbt_connection()] if side == 'source' else [dbt_connection(), connection]
                        if not sql_source:
                            connection = SimpleNamespace(**vars(connection))
                            if connection.schema == 'casa_tapo':
                                connection.schema = 'acounting'
                            bindings = [connection]
                        context = {**self.context, 'dag': BAG.dags[dag_id],
                                   'params': {'execute_migration': True, 'months': ['2026/12'], **GENERATIONS}}
                        runtime = {'environment': 'production', 'raw_schema': 'casa_migration_raw',
                                   'eredes_raw_schema': 'casa_migration_eredes_raw'}
                        with patch('airflow.sdk.get_current_context', return_value=context), \
                                patch('airflow.sdk.Variable.get', return_value=runtime), \
                                patch('airflow.sdk.Connection.get', side_effect=bindings), \
                                patch('subprocess.run') as process:
                            arguments = ['fixture', 'fixture.task', 'fixture-run']
                            if task_id == 'ingestion.load_recorder':
                                arguments = [{'bundle_root': str(ROOT)}, False] + arguments
                            with self.assertRaisesRegex(ValueError, 'match the declared PostgreSQL Assets'):
                                BAG.dags[dag_id].get_task(task_id).python_callable(*arguments)
                            process.assert_not_called()

    def test_ingestion_uses_the_matching_connections_without_credentials_in_argv(self):
        cases = [('casa-inteligente.iot.ingest_recorder', 'ingestion.load_recorder', True),
                 ('casa-inteligente.iot.reconcile_recorder', 'ingestion.load_recorder', True),
                 ('casa-inteligente.iot.ingest_catalog', 'ingestion.load_catalog', True),
                 ('casa-inteligente.iot.archive_legacy', 'ingestion.load_archive', True),
                 ('casa-inteligente.energy.ingest_originals', 'ingestion.load_originals', False)]
        for dag_id, task_id, sql_source in cases:
            with self.subTest(dag_id=dag_id):
                database = 'casa_tapo' if sql_source else 'acounting'
                connection = dbt_connection(database)
                context = {**self.context, 'dag': BAG.dags[dag_id],
                           'params': {'execute_migration': True, 'months': ['2026/12'], **GENERATIONS}}
                runtime = {'environment': 'production', 'raw_schema': 'casa_migration_raw',
                           'eredes_raw_schema': 'casa_migration_eredes_raw',
                           'source_generation': 'fixture_v1', 'catalog_generation': 'fixture_v1',
                           'legacy_freeze_id': 'fixture_v1', 'state_dir': '/fixture/state',
                           'artifact_root': '/fixture/artifacts',
                           'dlt_python': '/fixture/python', 'onedrive_config': '/fixture/oauth',
                           'onedrive_client_id': 'fixture-client', 'rclone_binary': '/fixture/rclone'}
                with patch('airflow.sdk.get_current_context', return_value=context), \
                        patch('airflow.sdk.Variable.get', return_value=runtime), \
                        patch('airflow.sdk.Connection.get', return_value=connection), \
                        patch('subprocess.run', return_value=subprocess.CompletedProcess(
                            ['/fixture/python'], 0, stdout='{"status":"PASS","load_ids":["synthetic"]}', stderr='')) as process:
                    arguments = ['fixture', 'fixture.task', 'fixture-run']
                    if task_id == 'ingestion.load_recorder':
                        arguments = [{'bundle_root': str(ROOT), 'artifacts': '/fixture/artifacts/run'}, dag_id.endswith('reconcile_recorder')] + arguments
                    BAG.dags[dag_id].get_task(task_id).python_callable(*arguments)
                process.assert_called_once()
                self.assertNotIn('synthetic-only', ' '.join(process.call_args.args[0]))
                cfg = json.loads(process.call_args.kwargs['input'])
                target = cfg['destination_credentials' if sql_source else 'credentials']
                self.assertEqual(target['database'], database)
                self.assertEqual(target['host'], 'postgres')
                self.assertEqual(target['password'], 'synthetic-only')
                self.assertEqual(cfg['state_dir'], runtime['state_dir'])
                self.assertTrue(cfg['artifact_dir'].startswith('/fixture/artifacts/'))
                self.assertTrue(cfg['artifact_dir'].endswith('/' + task_id + '/1/dlt'))

    def test_ingestion_retries_and_dags_do_not_share_native_artifacts(self):
        outputs = []
        for dag_id, task_id in [('casa-inteligente.iot.archive_legacy', 'ingestion.load_archive'),
                                ('casa-inteligente.iot.ingest_catalog', 'ingestion.load_catalog')]:
            for attempt in (1, 2):
                context = {**self.context, 'dag': BAG.dags[dag_id],
                           'ti': SimpleNamespace(try_number=attempt),
                           'params': {'execute_migration': True, **GENERATIONS}}
                runtime = {'environment': 'production', 'raw_schema': 'casa_migration_raw',
                           'state_dir': '/fixture/state', 'artifact_root': '/fixture/artifacts',
                           'dlt_python': '/fixture/python'}
                with patch('airflow.sdk.get_current_context', return_value=context), \
                        patch('airflow.sdk.Variable.get', return_value=runtime), \
                        patch('airflow.sdk.Connection.get', return_value=dbt_connection()), \
                        patch('subprocess.run') as process:
                    BAG.dags[dag_id].get_task(task_id).python_callable('fixture', 'fixture.task', 'fixture-run')
                    outputs.append(json.loads(process.call_args.kwargs['input'])['artifact_dir'])
        self.assertEqual(len(set(outputs)), 4)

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
