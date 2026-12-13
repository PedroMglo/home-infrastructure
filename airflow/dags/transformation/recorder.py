"""Native dbt build; dbt owns model dependencies and quality gates."""

from datetime import UTC, datetime, timedelta

from airflow.sdk import Asset, Param, TaskGroup, dag, task

RAW_RECORDER = Asset(uri="postgres://postgres:5432/casa_tapo/casa_migration_raw/recorder_states")
RAW_STATISTICS = Asset(uri="postgres://postgres:5432/casa_tapo/casa_migration_raw/recorder_statistics")
RECORDER_INVENTORY = Asset(
    uri="postgres://postgres:5432/casa_tapo/casa_migration_marts/recorder_archive_inventory"
)


@dag(
    dag_id="casa-inteligente.iot.build_models", schedule=None,
    start_date=datetime(2026, 12, 13, tzinfo=UTC), catchup=False,
    is_paused_upon_creation=True, max_active_runs=1, max_active_tasks=1,
    dagrun_timeout=timedelta(minutes=20),
    default_args={"owner": "PedroMglo", "retries": 1,
                  "retry_delay": timedelta(minutes=1),
                  "execution_timeout": timedelta(minutes=10), "pool": "casa_inteligente_tasks"},
    description="Build and test migrated Recorder SQL before publishing its inventory Asset.",
    doc_md="""Manual/opt-in until approved cutover. dbt build executes SQL and tests;
non-zero exit fails the task and prevents Asset publication. Per-run artifacts retain
manifest.json/run_results.json/logs outside Git. Existing business marts are not replaced.
""",
    tags=["project:casa-inteligente", "domain:iot", "type:transformation", "criticality:low"],
    params={"execute_migration": Param(False, type="boolean")},
)
def recorder_models():
    with TaskGroup("transformation"):
        @task(inlets=[RAW_RECORDER, RAW_STATISTICS], outlets=[RECORDER_INVENTORY])
        def build_models():
            import os
            from pathlib import Path
            import subprocess
            import uuid

            from airflow.exceptions import AirflowSkipException
            from airflow.sdk import Connection, Variable, get_current_context

            context = get_current_context()
            if context["params"]["execute_migration"] is not True:
                raise AirflowSkipException("Migration execution is opt-in until cutover")
            runtime = Variable.get("casa_inteligente_runtime", deserialize_json=True)
            if runtime["environment"] != "production":
                raise ValueError("Recorder models require the authorized production environment")
            connection = Connection.get("casa_inteligente_postgres_dbt")
            root = Path(__file__).resolve().parents[2]
            run_key = str(uuid.uuid5(uuid.NAMESPACE_URL, context["dag"].dag_id + context["run_id"]))
            output = Path(runtime["artifact_root"]) / run_key / "dbt"
            env = os.environ.copy()
            env.update(DBT_ENV_SECRET_CASA_PASSWORD=connection.password,
                       CASA_MIGRATION_RAW_SCHEMA=runtime["raw_schema"])
            subprocess.run([runtime["dbt_binary"], "build", "--select", "tag:recorder",
                            "--project-dir", str(root / "dbt"),
                            "--profiles-dir", runtime["dbt_profiles"],
                            "--target-path", str(output), "--log-path", str(output / "logs")],
                           env=env, check=True, timeout=540)

        build_models()


recorder_models()
