"""Existing Recorder projections: manual migration until deployment/cutover approval."""

from datetime import UTC, datetime, timedelta

from airflow.sdk import Asset, Param, TaskGroup, dag, task
from resource_gate import assert_resources_ready

PARENT_NAMESPACE = '{{ macros.OpenLineageProviderPlugin.lineage_job_namespace() }}'
PARENT_JOB = '{{ macros.OpenLineageProviderPlugin.lineage_job_name(task_instance) }}'
PARENT_RUN = '{{ macros.OpenLineageProviderPlugin.lineage_run_id(task_instance) }}'

RAW_RECORDER = Asset(uri="postgres://postgres:5432/casa_tapo/casa_migration_raw/recorder_states")
RAW_STATISTICS = Asset(uri="postgres://postgres:5432/casa_tapo/casa_migration_raw/recorder_statistics")
CURRENT_RECORDER = Asset(uri="postgres://postgres:5432/casa_tapo/casa_migration_raw/recorder_state_current")
CURRENT_STATISTICS = Asset(uri="postgres://postgres:5432/casa_tapo/casa_migration_raw/recorder_statistics_current")
SOURCE_STATES = Asset(uri="postgres://postgres:5432/casa_tapo/iot_raw/recorder_states")
SOURCE_STATISTICS = Asset(uri="postgres://postgres:5432/casa_tapo/iot_raw/recorder_statistics")


def recorder_dag(reconcile=False):
    operation = "reconcile_recorder" if reconcile else "ingest_recorder"

    @dag(
        dag_id="casa-inteligente.iot." + operation, schedule=None,
        start_date=datetime(2026, 12, 13, tzinfo=UTC), catchup=False,
        is_paused_upon_creation=True, max_active_runs=1, max_active_tasks=1,
        dagrun_timeout=timedelta(minutes=30),
        default_args={"pre_execute": assert_resources_ready, "owner": "PedroMglo", "retries": 2,
                      "retry_delay": timedelta(minutes=1),
                      "execution_timeout": timedelta(minutes=10), "pool": "casa_inteligente_tasks"},
        description="Read existing authorized Recorder projections; dlt owns native state and merge.",
        doc_md="""Manual and opt-in during migration. Airflow-Management owns admission,
runtime, Connections and Pools. Both DAGs share a one-slot dlt Pool. Reconciliation
reads retained IDs to recover late commits/revisions. No source writes or PIF calls.
Schedule/catchup changes require an approved cutover release; no parallel poller.
""",
        tags=["project:casa-inteligente", "domain:iot", "type:ingestion", "criticality:low"],
        params={"execute_migration": Param(False, type="boolean"),
                "source_generation": Param(None, type=["null", "string"], pattern="^[a-z][a-z0-9_]{2,63}$")},
    )
    def workflow():
        with TaskGroup("prepare"):
            @task
            def prepare_run():
                from pathlib import Path
                import uuid

                from airflow.sdk.exceptions import AirflowSkipException
                from airflow.sdk import Variable, get_current_context

                context = get_current_context()
                if context["params"]["execute_migration"] is not True:
                    raise AirflowSkipException("Migration execution is opt-in until cutover")
                runtime = Variable.get("casa_inteligente_runtime", deserialize_json=True)
                runtime = {"raw_schema": "casa_migration_raw", **runtime}
                if runtime["environment"] != "production":
                    raise ValueError("Live Recorder requires the authorized production environment")
                if runtime["raw_schema"] != "casa_migration_raw":
                    raise ValueError("Recorder Asset identity requires the approved raw schema")
                root = Path(__file__).resolve().parents[2]
                run_key = str(uuid.uuid5(uuid.NAMESPACE_URL, context["dag"].dag_id + context["run_id"]))
                artifacts = Path(runtime["artifact_root"]) / run_key
                artifacts.mkdir(parents=True, exist_ok=True)
                return {"bundle_root": str(root), "artifacts": str(artifacts)}

            prepared = prepare_run()

        with TaskGroup("ingestion"):
            @task(pool="casa_inteligente_dlt", inlets=[SOURCE_STATES, SOURCE_STATISTICS],
                  outlets=[RAW_RECORDER, RAW_STATISTICS, CURRENT_RECORDER, CURRENT_STATISTICS])
            def load_recorder(prepared, reconcile, parent_namespace, parent_job, parent_run):
                import json
                import os
                import re
                from pathlib import Path
                import subprocess

                from airflow.sdk import Connection, Variable, get_current_context

                runtime = Variable.get("casa_inteligente_runtime", deserialize_json=True)
                runtime = {"raw_schema": "casa_migration_raw", **runtime}
                generation = get_current_context()["params"].get("source_generation") or runtime.get("source_generation")
                if not isinstance(generation, str) or not re.fullmatch('[a-z][a-z0-9_]{2,63}', generation):
                    raise ValueError('Explicit reviewed source_generation required')
                root = Path(prepared["bundle_root"])
                source = Connection.get("casa_inteligente_recorder_read")
                destination = Connection.get("casa_inteligente_postgres_raw")
                if any(connection.conn_type != 'postgres' or connection.host != 'postgres'
                       or connection.port != 5432 or connection.schema != 'casa_tapo'
                       for connection in (source, destination)):
                    raise ValueError('Recorder Connections must match the declared PostgreSQL Assets')

                def credentials(connection):
                    return {"host": connection.host, "port": connection.port,
                            "database": connection.schema, "username": connection.login,
                            "password": connection.password, "query": connection.extra_dejson}

                configuration = {
                    "source_credentials": credentials(source),
                    "destination_credentials": credentials(destination),
                    "generation": generation,
                    "dataset_name": runtime["raw_schema"],
                    "state_dir": runtime["state_dir"],
                    "reconcile": reconcile,
                    "artifact_dir": str(Path(prepared["artifacts"]) / "ingestion.load_recorder"
                                             / str(get_current_context()["ti"].try_number) / "dlt"),
                }
                env = os.environ.copy()
                env['OPENLINEAGE_CONTEXT'] = json.dumps({'parent': {'run': {'runId': parent_run},
                    'job': {'namespace': parent_namespace, 'name': parent_job}}})
                env.update(DLT_USE_JSON="simplejson", DLT_PROJECT_DIR=str(root / "dlt"),
                           PYTHONPATH=os.pathsep.join([str(root / "scripts"), str(root / "dlt/sources")]))
                # Private credentials travel over stdin, never argv/XCom/logs or Git.
                subprocess.run([runtime["dlt_python"], str(root / "dlt/pipelines/recorder.py")],
                               input=json.dumps(configuration), text=True, env=env,
                               cwd=root / "dlt", check=True, timeout=540)

            loaded = load_recorder(prepared, reconcile, PARENT_NAMESPACE, PARENT_JOB, PARENT_RUN)
        prepared >> loaded

    return workflow()


incremental = recorder_dag()
reconciliation = recorder_dag(reconcile=True)
