"""Run only in an isolated Airflow image; no operational connections or metadata."""

from pathlib import Path
from unittest.mock import patch
from airflow.dag_processing.dagbag import DagBag

root = Path(__file__).resolve().parents[2]
# The installed platform must reject an unregistered consumer in this isolated test.
rejected = DagBag(dag_folder=str(root / 'dags'), safe_mode=False)
assert len(rejected.import_errors) == 2
assert all('authorized project' in error for error in rejected.import_errors.values())
# Test graph semantics separately; this mock exists only in this offline test process.
# It is not a deployment approval and never changes the manager/runtime configuration.
with patch('airflow.settings.dag_policy', lambda dag: None):
    bag = DagBag(dag_folder=str(root / 'dags'), safe_mode=False)
assert not bag.import_errors, bag.import_errors
expected = {'casa-migration.iot.ingest_recorder', 'casa-migration.iot.reconcile_recorder',
            'casa-migration.iot.build_models'}
assert set(bag.dags) == expected, set(bag.dags)
for dag in bag.dags.values():
    assert dag.schedule is None and dag.is_paused_upon_creation is True
    assert dag.max_active_runs == 1
    assert dag.params['execute_migration'] is False
    assert dag.owner == 'PedroMglo'
    for task in dag.tasks:
        assert getattr(task.trigger_rule, 'value', task.trigger_rule) == 'all_success'
        assert task.execution_timeout is not None
        assert task.pool in {'casa_migration_dlt', 'casa_migration_tasks'}
for name in expected - {'casa-migration.iot.build_models'}:
    assert bag.dags[name].get_task('ingestion.load_recorder').pool == 'casa_migration_dlt'
print('PASS: 3 DAGs parsed; manual/paused/opt-in, native Pools, timeouts and failure propagation')
