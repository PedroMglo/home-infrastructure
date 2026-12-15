"""One dlt invocation for a reviewed read-only snapshot; Airflow owns execution."""

from pathlib import Path
import re


def load_matter(document, *, credentials, generation, expected_nodes, dataset_name, state_dir, artifact_dir=None):
    from casa_migration_json import require_simplejson

    require_simplejson()
    import dlt
    from casa_migration_matter import matter_source

    if (not Path(state_dir).is_absolute()
            or not re.fullmatch(r'casa_migration_[a-z0-9_]+', dataset_name)
            or not re.fullmatch(r'[a-z][a-z0-9_]{2,63}', generation)):
        raise ValueError('unapproved_matter_destination')
    pipeline = dlt.pipeline(pipeline_name='casa_migration_matter_' + generation,
                            destination=dlt.destinations.postgres(credentials=credentials),
                            dataset_name=dataset_name, pipelines_dir=state_dir,
                            restore_from_destination=True)
    info = pipeline.run(matter_source(document, generation=generation, expected_nodes=expected_nodes))
    info.raise_on_failed_jobs()
    from dlt_lineage import emit_load
    emit_load(pipeline, info)
    from load_artifacts import write_load_info
    write_load_info(info, artifact_dir)
    return info


if __name__ == '__main__':
    import json
    import logging
    import os
    import sys

    logging.getLogger('dlt').setLevel(logging.ERROR)
    try:
        configuration = json.load(sys.stdin)
        path = Path(configuration.pop('snapshot_file'))
        if (path.is_symlink() or not path.is_file() or path.stat().st_uid != os.getuid()
                or path.stat().st_mode & 0o077 or not 0 < path.stat().st_size <= 4 * 1024 * 1024):
            raise ValueError('private_bounded_snapshot_required')
        expected = configuration.pop('expected_nodes')
        nodes = {(n['fabric'], n['node']): set(n['serials']) for n in expected}
        if len(nodes) != len(expected):
            raise ValueError('ambiguous_expected_nodes')
        info = load_matter(json.loads(path.read_text()), expected_nodes=nodes, **configuration)
        print(json.dumps({'status': 'PASS', 'load_ids': info.loads_ids}))
    except Exception as error:
        print(json.dumps({'status': 'FAIL', 'error_type': type(error).__name__}), file=sys.stderr)
        sys.exit(1)
