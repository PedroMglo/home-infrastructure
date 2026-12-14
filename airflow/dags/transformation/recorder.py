"""Native dbt build; dbt owns model dependencies and quality gates."""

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
RECORDER_INVENTORY = Asset(
    uri="postgres://postgres:5432/casa_tapo/casa_migration_marts/recorder_archive_inventory"
)
RAW_LEGACY = Asset(uri="postgres://postgres:5432/casa_tapo/casa_migration_raw/legacy_iot_archive")
LEGACY_OBSERVATIONS = Asset(
    uri="postgres://postgres:5432/casa_tapo/casa_migration_marts/legacy_iot_canonical_observations"
)


def build_models_dag(legacy=False, native=False):
    native_inputs = [Asset(uri='postgres://postgres:5432/casa_tapo/casa_migration_raw/' + table)
                     for table in ('catalog_current', 'catalog_snapshot_revisions', 'matter_snapshots',
                                   'tapo_history_revisions', 'tapo_history_current')]
    native_outputs = [Asset(uri='postgres://postgres:5432/casa_tapo/casa_migration_marts/' + table)
                      for table in ('iot_canonical_observations','iot_device_current_state')]
    @dag(
        dag_id="casa-inteligente.iot." + ("build_native_models" if native else "build_legacy_models" if legacy else "build_models"), schedule=None,
        start_date=datetime(2026, 12, 13, tzinfo=UTC), catchup=False,
        is_paused_upon_creation=True, max_active_runs=1, max_active_tasks=1,
        dagrun_timeout=timedelta(minutes=20),
        default_args={"pre_execute": assert_resources_ready, "owner": "PedroMglo", "retries": 1,
                      "retry_delay": timedelta(minutes=1),
                      "execution_timeout": timedelta(minutes=10), "pool": "casa_inteligente_tasks"},
        description=("Build and test composed historical/current IoT SQL." if native else
                     "Build and test frozen historical IoT SQL." if legacy else "Build and test migrated Recorder SQL."),
        doc_md="""Manual/opt-in until approved cutover. dbt build executes SQL and tests;
    non-zero exit fails the task and prevents Asset publication. Per-run artifacts retain
    manifest.json/run_results.json/logs outside Git. Existing business marts are not replaced.
    """,
        tags=["project:casa-inteligente", "domain:iot", "type:transformation", "criticality:low"],
        params={"execute_migration": Param(False, type="boolean"),
                **{name: Param(None, type=["null", "string"], pattern="^[a-z][a-z0-9_]{2,63}$")
                   for name in (('catalog_generation','source_generation','matter_generation','tapo_generation',
                                 'legacy_freeze_id','legacy_recorder_generation','legacy_matter_generation',
                                 'legacy_tapo_generation') if native else ('legacy_freeze_id',) if legacy else ())}},
    )
    def recorder_models():
        with TaskGroup("transformation"):
            @task(inlets=([RAW_LEGACY, RAW_RECORDER, RAW_STATISTICS, CURRENT_RECORDER, CURRENT_STATISTICS]+native_inputs) if native else [RAW_LEGACY] if legacy else [RAW_RECORDER, RAW_STATISTICS, CURRENT_RECORDER, CURRENT_STATISTICS],
                  outlets=native_outputs if native else [LEGACY_OBSERVATIONS] if legacy else [RECORDER_INVENTORY])
            def build_models(parent_namespace, parent_job, parent_run):
                import json
                import os
                import re
                from pathlib import Path
                import subprocess
                import uuid

                from airflow.sdk.exceptions import AirflowSkipException
                from airflow.sdk import Connection, Variable, get_current_context

                context = get_current_context()
                if context["params"]["execute_migration"] is not True:
                    raise AirflowSkipException("Migration execution is opt-in until cutover")
                runtime = Variable.get("casa_inteligente_runtime", deserialize_json=True)
                runtime = {"raw_schema": "casa_migration_raw", **runtime}
                if runtime["environment"] != "production":
                    raise ValueError("Recorder models require the authorized production environment")
                if runtime["raw_schema"] != "casa_migration_raw":
                    raise ValueError("Model Assets require the authorized raw schema")
                required = (('catalog_generation','source_generation','matter_generation','tapo_generation',
                             'legacy_freeze_id','legacy_recorder_generation','legacy_matter_generation',
                             'legacy_tapo_generation') if native else ('legacy_freeze_id',) if legacy else ())
                for name in required:
                    value = context['params'].get(name) or runtime.get(name)
                    if not isinstance(value, str) or not re.fullmatch('[a-z][a-z0-9_]{2,63}', value):
                        raise ValueError('Explicit reviewed generation required: ' + name)
                    runtime[name] = value
                connection = Connection.get("casa_inteligente_postgres_dbt")
                if (connection.conn_type != 'postgres' or connection.host != 'postgres'
                        or connection.port != 5432 or connection.schema != 'casa_tapo'
                        or not isinstance(connection.login, str) or not connection.login):
                    raise ValueError('dbt Connection must match the declared PostgreSQL Assets')
                tls = connection.extra_dejson
                if (tls.get('sslmode') != 'verify-full'
                        or type(tls.get('connect_timeout')) is not int
                        or not 1 <= tls['connect_timeout'] <= 60
                        or any(not isinstance(tls.get(key), str) or not Path(tls[key]).is_absolute()
                               for key in ('sslrootcert', 'sslcert', 'sslkey'))):
                    raise ValueError('dbt requires the approved bounded mTLS Connection')
                root = Path(__file__).resolve().parents[2]
                run_key = str(uuid.uuid5(uuid.NAMESPACE_URL, context["dag"].dag_id + context["run_id"]))
                output = (Path(runtime["artifact_root"]) / run_key / "transformation.build_models"
                          / str(context["ti"].try_number) / "dbt")
                profiles = output.parent / 'profiles'
                profiles.mkdir(mode=0o700, parents=True, exist_ok=True)
                profile = profiles / 'profiles.yml'
                profile.write_text((root / 'dbt/profiles.example.yml').read_text())
                profile.chmod(0o600)
                env = os.environ.copy()
                env['OPENLINEAGE_CONTEXT'] = json.dumps({'parent': {'run': {'runId': parent_run},
                    'job': {'namespace': parent_namespace, 'name': parent_job}}})
                env.update(DBT_ENV_SECRET_CASA_PASSWORD=connection.password or '',
                           CASA_MIGRATION_RAW_SCHEMA=runtime["raw_schema"],
                           CASA_DBT_HOST=connection.host, CASA_DBT_PORT=str(connection.port),
                           CASA_DBT_DATABASE=connection.schema, CASA_DBT_USER=connection.login,
                           CASA_DBT_CONNECT_TIMEOUT=str(tls['connect_timeout']),
                           CASA_DBT_SSLROOTCERT=tls['sslrootcert'],
                           CASA_DBT_SSLCERT=tls['sslcert'], CASA_DBT_SSLKEY=tls['sslkey'])
                arguments = [runtime["dbt_binary"], "build", "--select",
                             "+tag:iot_composition" if native else "tag:legacy_iot" if legacy else "tag:recorder",
                             "--project-dir", str(root / "dbt"),
                             "--profiles-dir", str(profiles),
                             "--target-path", str(output), "--log-path", str(output / "logs")]
                if native:
                    variables = {name: runtime[name] for name in (
                        'catalog_generation','source_generation','matter_generation','tapo_generation',
                        'legacy_freeze_id','legacy_recorder_generation','legacy_matter_generation','legacy_tapo_generation')}
                    variables['recorder_generation'] = variables.pop('source_generation')
                    variables.update(enable_live_catalog=True,enable_recorder_projection=True,
                                     enable_matter_projection=True,enable_tapo_projection=True,enable_iot_composition=True)
                    arguments += ['--vars',json.dumps(variables)]
                elif legacy:
                    arguments += ["--vars", json.dumps({"legacy_freeze_id": runtime["legacy_freeze_id"]})]
                result = subprocess.run(arguments, env=env, check=False, timeout=540)
                if (output / 'run_results.json').exists():
                    try:
                        subprocess.run([str(Path(runtime['dbt_binary']).with_name('python')),
                            str(root / 'scripts/dbt_lineage.py'), '--project-dir', str(root / 'dbt'),
                            '--profiles-dir', str(profiles), '--target-path', str(output)],
                            env=env, check=False, timeout=30)
                    except (OSError, subprocess.TimeoutExpired):
                        import logging
                        logging.getLogger(__name__).error('DBT_LINEAGE_FAIL preserve artifacts for replay')
                result.check_returncode()

            build_models(PARENT_NAMESPACE, PARENT_JOB, PARENT_RUN)

    return recorder_models()


recorder = build_models_dag()
legacy = build_models_dag(legacy=True)

native = build_models_dag(native=True)
