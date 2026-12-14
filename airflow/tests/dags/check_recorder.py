"""Parse the consolidated project in an isolated Airflow image, without metadata DB."""

from pathlib import Path
from airflow.dag_processing.dagbag import DagBag
from airflow.sdk.exceptions import AirflowFailException
from resource_gate import assert_resources_ready

root = Path(__file__).resolve().parents[2]
bag = DagBag(dag_folder=str(root / 'dags'), safe_mode=False)
assert not bag.import_errors, bag.import_errors
reference = 'casa-inteligente.energy.conformance'
migration = {'casa-inteligente.iot.ingest_recorder', 'casa-inteligente.iot.reconcile_recorder',
             'casa-inteligente.iot.build_models', 'casa-inteligente.iot.archive_legacy',
             'casa-inteligente.iot.build_legacy_models', 'casa-inteligente.iot.ingest_catalog',
             'casa-inteligente.iot.build_native_models', 'casa-inteligente.energy.ingest_originals',
             'casa-inteligente.energy.build_archive'}
assert set(bag.dags) == migration, set(bag.dags)
# The synthetic reference stays available for explicit isolated tests, outside
# the production DAG discovery tree and its credential/resource declarations.
bag.process_file(str(root / 'tests/conformance/energy_conformance.py'))
assert not bag.import_errors, bag.import_errors
assert set(bag.dags) == migration | {reference}, set(bag.dags)
for name in migration:
    dag = bag.dags[name]
    assert dag.schedule is None and dag.is_paused_upon_creation is True
    assert dag.max_active_runs == 1 and dag.params['execute_migration'] is False
    assert dag.owner == 'PedroMglo'
    for task in dag.tasks:
        assert getattr(task.trigger_rule, 'value', task.trigger_rule) == 'all_success'
        assert task.execution_timeout.total_seconds() <= 600
        assert task.pool == 'casa_inteligente_resources_pending'
assert bag.dags[reference].params['execute_conformance'] is False
assert all(any(tag.endswith(':pending') for tag in dag.tags) for dag in bag.dags.values())
for dag in bag.dags.values():
    # Public DAG configuration registers the callback for native TaskRunner.
    # Calling BaseOperator.pre_execute directly would not invoke constructor hooks.
    assert dag.default_args.get('pre_execute') is assert_resources_ready
    try:
        dag.default_args['pre_execute']({'dag': dag})
    except AirflowFailException:
        pass
    else:
        raise AssertionError('Native resource guard accepted missing approvals: ' + dag.dag_id)
print('PASS: 9 production DAGs and explicit synthetic reference; native resource policy keeps tasks pending')
