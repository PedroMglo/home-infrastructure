"""Persist the official dlt LoadInfo in the current Airflow task attempt."""

import os
from pathlib import Path
import tempfile


def write_load_info(info, artifact_dir):
    if artifact_dir is None:
        return
    info.raise_on_failed_jobs()
    folder = Path(artifact_dir)
    if not folder.is_absolute() or folder.resolve() != folder:
        raise ValueError('absolute_unlinked_artifact_directory_required')
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = folder / 'load_info.json'
    if target.is_symlink():
        raise ValueError('linked_load_info_refused')
    from dlt.common import json

    # Keep the native schema, package/job states and load IDs. No summary or
    # PASS attestation substitutes for the actual LoadInfo consumed by the manager.
    payload = json.dumps(info.asdict()).encode('utf-8')
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=folder, prefix='.load-info-', delete=False) as stream:
            temporary = Path(stream.name)
            os.fchmod(stream.fileno(), 0o600)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(target)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
