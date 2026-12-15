"""One native dlt load; Airflow supplies serialization, retries and credentials."""

from pathlib import Path
import re


def load_history(receipts, *, credentials, generation, dataset_name, state_dir, artifact_dir=None):
    from casa_migration_json import require_simplejson

    require_simplejson()
    import dlt
    from casa_migration_tapo_receipts import receipts_source

    if (not Path(state_dir).is_absolute()
            or not re.fullmatch(r'casa_migration_[a-z0-9_]+', dataset_name)
            or not re.fullmatch(r'[a-z][a-z0-9_]{2,63}', generation)):
        raise ValueError('unapproved_tapo_destination')
    pipeline = dlt.pipeline(pipeline_name='casa_migration_tapo_' + generation,
                            destination=dlt.destinations.postgres(credentials=credentials),
                            dataset_name=dataset_name, pipelines_dir=state_dir,
                            restore_from_destination=True)
    info = pipeline.run(receipts_source(receipts, generation=generation))
    info.raise_on_failed_jobs()
    from dlt_lineage import emit_load
    emit_load(pipeline, info)
    from load_artifacts import write_load_info
    write_load_info(info, artifact_dir)
    return info


if __name__ == '__main__':
    import json
    import logging
    import sys
    from casa_migration_tapo import read_history

    logging.getLogger('dlt').setLevel(logging.ERROR)
    try:
        configuration = json.load(sys.stdin)
        receipts = read_history(configuration.pop('source_config'), configuration.pop('window'),
                                configuration.pop('source_credentials'))
        info = load_history(receipts, **configuration)
        print(json.dumps({'status': 'PASS', 'load_ids': info.loads_ids, 'records': len(receipts)}))
    except Exception as error:
        print(json.dumps({'status': 'FAIL', 'error_type': type(error).__name__}), file=sys.stderr)
        sys.exit(1)
