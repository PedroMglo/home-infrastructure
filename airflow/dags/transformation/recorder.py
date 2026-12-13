"""Native dbt build; dbt owns model dependencies and quality gates."""

from datetime import UTC, datetime, timedelta

from airflow.sdk import Asset, Param, TaskGroup, dag, task
from resource_gate import assert_resources_ready

RAW_RECORDER = Asset(uri="postgres://postgres:5432/casa_tapo/casa_migration_raw/recorder_states")
RAW_STATISTICS = Asset(uri="postgres://postgres:5432/casa_tapo/casa_migration_raw/recorder_statistics")
CURRENT_RECORDER = Asset(uri="postgres://postgres:5432/casa_tapo/casa_migration_raw/recorder_state_current")
CURRENT_STATISTICS = Asset(uri="postgres://postgres:5432/casa_tapo/casa_migration_raw/recorder_statistics_current")
RECORDER_INVENTORY = Asset(
    uri="postgres://postgres:5432/casa_tapo/casa_migration_marts/recorder_archive_inventory"
)
RAW_LEGACY = Asset(uri="postgres://postgres:5432/casa_tapo/casa_migration_raw/legacy_iot_archive")
LEGACY_OBSERVATIONS = Asset(
    uri="postgres://postgres:5432/casa_tapo/casa_migration_marts/legacy_iot_canonical_observations"
)


def build_models_dag(legacy=False):
    @dag(
        dag_id="casa-inteligente.iot." + ("build_legacy_models" if legacy else "build_models"), schedule=None,
        start_date=datetime(2026, 12, 13, tzinfo=UTC), catchup=False,
        is_paused_upon_creation=True, max_active_runs=1, max_active_tasks=1,
        dagrun_timeout=timedelta(minutes=20),
        default_args={"pre_execute": assert_resources_ready, "owner": "PedroMglo", "retries": 1,
                      "retry_delay": timedelta(minutes=1),
                      "execution_timeout": timedelta(minutes=10), "pool": "casa_inteligente_tasks"},
        description="Build and test frozen historical IoT SQL." if legacy else "Build and test migrated Recorder SQL.",
        doc_md="""Manual/opt-in until approved cutover. dbt build executes SQL and tests;
    non-zero exit fails the task and prevents Asset publication. Per-run artifacts retain
    manifest.json/run_results.json/logs outside Git. Existing business marts are not replaced.
    """,
        tags=["project:casa-inteligente", "domain:iot", "type:transformation", "criticality:low"],
        params={"execute_migration": Param(False, type="boolean")},
    )
    def recorder_models():
        with TaskGroup("transformation"):
            @task(inlets=[RAW_LEGACY] if legacy else [RAW_RECORDER, RAW_STATISTICS, CURRENT_RECORDER, CURRENT_STATISTICS],
                  outlets=[LEGACY_OBSERVATIONS] if legacy else [RECORDER_INVENTORY])
            def build_models():
                import json
                import os
                from pathlib import Path
                import subprocess
                import uuid

                from airflow.sdk.exceptions import AirflowSkipException
                from airflow.sdk import Connection, Variable, get_current_context

                context = get_current_context()
                if context["params"]["execute_migration"] is not True:
                    raise AirflowSkipException("Migration execution is opt-in until cutover")
                runtime = Variable.get("casa_inteligente_runtime", deserialize_json=True)
                if runtime["environment"] != "production":
                    raise ValueError("Recorder models require the authorized production environment")
                if runtime["raw_schema"] != "casa_migration_raw":
                    raise ValueError("Model Assets require the authorized raw schema")
                connection = Connection.get("casa_inteligente_postgres_dbt")
                root = Path(__file__).resolve().parents[2]
                run_key = str(uuid.uuid5(uuid.NAMESPACE_URL, context["dag"].dag_id + context["run_id"]))
                output = (Path(runtime["artifact_root"]) / run_key / "transformation.build_models"
                          / str(context["ti"].try_number) / "dbt")
                env = os.environ.copy()
                env.update(DBT_ENV_SECRET_CASA_PASSWORD=connection.password,
                           CASA_MIGRATION_RAW_SCHEMA=runtime["raw_schema"])
                arguments = [runtime["dbt_binary"], "build", "--select",
                             "tag:legacy_iot" if legacy else "tag:recorder",
                             "--project-dir", str(root / "dbt"),
                             "--profiles-dir", runtime["dbt_profiles"],
                             "--target-path", str(output), "--log-path", str(output / "logs")]
                if legacy:
                    arguments += ["--vars", json.dumps({"legacy_freeze_id": runtime["legacy_freeze_id"]})]
                subprocess.run(arguments,
                               env=env, check=True, timeout=540)

            build_models()

    return recorder_models()


recorder = build_models_dag()
legacy = build_models_dag(legacy=True)
