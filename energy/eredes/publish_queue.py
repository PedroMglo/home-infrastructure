"""Deliver browser originals to OneDrive, separate from the live browser process."""

import json
import os
from pathlib import Path
import re

from energy.eredes.transport import OneDrive, TransportError, publish


def main():
    os.umask(0o077)
    root = Path(os.environ["RUNNER_TEMP"])
    directory = root / "eredes-remote/exports"
    path = directory / "queue.json"
    if not path.exists():
        print(json.dumps({"original_upload": "no_export_queue"}))
        return
    try:
        if path.is_symlink() or path.stat().st_size > 65536:
            raise TransportError("unsafe_export_queue")
        queue = json.loads(path.read_text())
        if not isinstance(queue, list) or not 1 <= len(queue) <= 16:
            raise TransportError("unexpected_export_queue")
        remote = OneDrive(root / "eredes-auth/rclone.conf", os.environ.get("EREDES_CLIENT_ID", ""))
        reports = []
        for item in queue:
            name = item["local_file"]
            if not re.fullmatch(r"original-\d{3}\.(?:xlsx|json)", name):
                raise TransportError("unsafe_export_path")
            source = directory / name
            if source.is_symlink() or source.stat().st_size > 64 * 1024 * 1024:
                raise TransportError("unsafe_original")
            content = source.read_bytes()
            first = publish(remote, content, item["metadata"])
            second = publish(remote, content, item["metadata"])
            if second["new_binary"] or second["new_manifest"]:
                raise TransportError("publication_idempotence_failed")
            reports.append({**first, "repeat_was_noop": True})
        print(json.dumps({"original_upload": "verified", "originals": reports}))
    except Exception:
        raise SystemExit("original_upload_failed_private_details_suppressed") from None


if __name__ == "__main__":
    main()
