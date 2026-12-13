"""Parse the consolidated project in an isolated Airflow image, without metadata DB."""

from pathlib import Path
from airflow.dag_processing.dagbag import DagBag

root = Path(__file__).resolve().parents[2]
bag = DagBag(dag_folder=str(root / 'dags'), safe_mode=False)
assert not bag.import_errors, bag.import_errors
reference = 'casa-inteligente.energy.conformance'
migration = {'casa-inteligente.iot.ingest_recorder', 'casa-inteligente.iot.reconcile_recorder',
             'casa-inteligente.iot.build_models', 'casa-inteligente.iot.archive_legacy',
             'casa-inteligente.iot.build_legacy_models'}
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
for name in migration - {'casa-inteligente.iot.build_models', 'casa-inteligente.iot.archive_legacy',
             'casa-inteligente.iot.build_legacy_models'}:
    assert bag.dags[name].get_task('ingestion.load_recorder').pool == 'casa_inteligente_resources_pending'
assert bag.dags[reference].params['execute_conformance'] is False
assert all(any(tag.endswith(':pending') for tag in dag.tags) for dag in bag.dags.values())
print('PASS: 6 DAGs parsed; conformance preserved, native resource policy routes every task to pending')
