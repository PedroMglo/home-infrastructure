"""Recorder loading only; Airflow owns scheduling, retries and serialization."""

from pathlib import Path
import re


def load_recorder(*, source_credentials, destination_credentials, generation,
                  dataset_name, state_dir, reconcile=False, artifact_dir=None):
    from casa_migration_json import require_simplejson

    require_simplejson()
    import dlt
    from casa_migration_recorder import recorder_source

    if (not Path(state_dir).is_absolute()
            or not re.fullmatch(r"casa_migration_[a-z0-9_]+", dataset_name)
            or not re.fullmatch(r"[a-z][a-z0-9_]{2,63}", generation)):
        raise ValueError("unapproved_recorder_configuration")
    # Generation is explicit: a restored/replaced source must not reuse old IDs/state.
    pipeline = dlt.pipeline(
        pipeline_name="casa_migration_recorder_" + generation,
        destination=dlt.destinations.postgres(credentials=destination_credentials),
        dataset_name=dataset_name, pipelines_dir=state_dir, restore_from_destination=True,
    )
    source = recorder_source(source_credentials, generation=generation, reconcile=reconcile)
    info = pipeline.run(source)
    info.raise_on_failed_jobs()
    # dlt 1.33 creates resources only after receiving data. Reserve the declared
    # schemas through its public Schema API, including its normal metadata fields,
    # so a valid empty SQL projection is queryable without placeholder records.
    from materialize_schema import materialize_declared_schema
    materialize_declared_schema(pipeline, source)
    from dlt_lineage import emit_load
    emit_load(pipeline, info)
    from load_artifacts import write_load_info
    write_load_info(info, artifact_dir)
    return info


if __name__ == "__main__":
    import json
    import logging
    import sys

    from sqlalchemy import URL, create_engine

    configuration = json.load(sys.stdin)
    source = configuration.pop("source_credentials")
    engine = create_engine(
        URL.create("postgresql+psycopg2", username=source["username"], password=source["password"],
                   host=source["host"], port=source["port"], database=source["database"],
                   query={k: str(v) for k, v in source.get("query", {}).items()}),
        connect_args={"options": "-c default_transaction_read_only=on -c statement_timeout=120000"},
    )
    # Normal Python logging; no DSN, payload, credentials or full traces in task logs.
    logging.getLogger("dlt").setLevel(logging.ERROR)
    try:
        info = load_recorder(source_credentials=engine, **configuration)
        print(json.dumps({"status": "PASS", "load_ids": info.loads_ids}))
    except Exception as error:
        print(json.dumps({"status": "FAIL", "error_type": type(error).__name__}), file=sys.stderr)
        sys.exit(1)
    finally:
        engine.dispose()
