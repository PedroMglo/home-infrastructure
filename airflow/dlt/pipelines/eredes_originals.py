"""One library invocation; Airflow owns scheduling, retries and concurrency."""

from pathlib import Path


def load_reviewed_originals(items, *, credentials, dataset_name, state_dir, artifact_dir=None):
    """No refresh/reset; callers must provide manager-authorized private resources."""
    from casa_migration_json import require_simplejson

    require_simplejson()
    import dlt
    from casa_migration_eredes import originals_source

    state = Path(state_dir)
    if not state.is_absolute() or not dataset_name.startswith("casa_migration_"):
        raise ValueError("unapproved_migration_destination")
    pipeline = dlt.pipeline(
        pipeline_name="casa_migration_eredes_originals",
        destination=dlt.destinations.postgres(credentials=credentials),
        dataset_name=dataset_name,
        pipelines_dir=str(state),
        restore_from_destination=True,
    )
    source = originals_source(items)
    info = pipeline.run(source)
    info.raise_on_failed_jobs()
    from materialize_schema import materialize_declared_schema
    materialize_declared_schema(pipeline, source)
    from dlt_lineage import emit_load
    emit_load(pipeline, info)
    from load_artifacts import write_load_info
    write_load_info(info, artifact_dir)
    return info


if __name__ == '__main__':
    import json
    import logging
    import sys
    from casa_migration_onedrive import AppFolderReader, reviewed_originals

    logging.getLogger('dlt').setLevel(logging.ERROR)
    try:
        configuration = json.load(sys.stdin)
        reader = AppFolderReader(configuration.pop('rclone_config'), configuration.pop('expected_client'),
                                 binary=configuration.pop('rclone_binary'))
        items = list(reviewed_originals(reader, configuration.pop('months')))
        if not items:
            print(json.dumps({'status': 'NO_DATA', 'files': 0}))
            sys.exit(0)
        info = load_reviewed_originals(items, **configuration)
        print(json.dumps({'status': 'PASS', 'load_ids': info.loads_ids}))
    except Exception as error:
        print(json.dumps({'status': 'FAIL', 'error_type': type(error).__name__}), file=sys.stderr)
        sys.exit(1)
