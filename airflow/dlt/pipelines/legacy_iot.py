"""Replay-safe historical loading; dlt owns merge, packages and restored state."""

from pathlib import Path
import re


def load_legacy_iot(*, source_credentials, destination_credentials, freeze_id,
                    dataset_name, state_dir, artifact_dir=None):
    from casa_migration_json import require_simplejson

    require_simplejson()
    import dlt

    from casa_migration.contracts.legacy_iot import generation
    from casa_migration_legacy_iot import legacy_iot_source

    generation(freeze_id)
    if not Path(state_dir).is_absolute() or not re.fullmatch(r'casa_migration_[a-z0-9_]+', dataset_name):
        raise ValueError('unapproved_legacy_destination')
    pipeline = dlt.pipeline(
        pipeline_name='casa_inteligente_legacy_iot_' + freeze_id,
        destination=dlt.destinations.postgres(credentials=destination_credentials),
        dataset_name=dataset_name, pipelines_dir=state_dir, restore_from_destination=True,
    )
    info = pipeline.run(legacy_iot_source(source_credentials, freeze_id=freeze_id))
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

    from sqlalchemy import URL, create_engine

    configuration = json.load(sys.stdin)
    source = configuration.pop('source_credentials')
    engine = create_engine(
        URL.create('postgresql+psycopg2', username=source['username'], password=source['password'],
                   host=source['host'], port=source['port'], database=source['database'],
                   query={k: str(v) for k, v in source.get('query', {}).items()}),
        connect_args={'options': '-c default_transaction_read_only=on -c TimeZone=UTC -c statement_timeout=480000'},
    )
    logging.getLogger('dlt').setLevel(logging.ERROR)
    try:
        info = load_legacy_iot(source_credentials=engine, **configuration)
        print(json.dumps({'status': 'PASS', 'load_ids': info.loads_ids}))
    except Exception as error:
        print(json.dumps({'status': 'FAIL', 'error_type': type(error).__name__}), file=sys.stderr)
        sys.exit(1)
    finally:
        engine.dispose()
