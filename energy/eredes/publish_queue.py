"""Deliver browser originals to OneDrive, separate from the live browser process."""

import json
import os
from datetime import datetime
from pathlib import Path
import re

from energy.eredes.transport import OneDrive, TransportError, canonical, publish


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
        references = []
        for item in queue:
            name = item["local_file"]
            if not re.fullmatch(r"(?:\d{4}-\d{2}/)?original-\d{3}\.(?:xlsx|json)", name):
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
            references.append({"sha256": first["sha256"], "bytes": first["bytes"],
                               "remote_path": first["remote_path"], "manifest_path": first["manifest_path"],
                               "file_type": item["metadata"]["file_type"]})
        report_path = directory / "report.json"
        if report_path.exists():
            if report_path.is_symlink() or report_path.stat().st_size > 65536:
                raise TransportError("unsafe_collection_report")
            collection = json.loads(report_path.read_text())
            month = datetime.fromisoformat(collection["extracted_at"]).strftime("%Y/%m")
            run_id, attempt = os.environ.get("GITHUB_RUN_ID", ""), os.environ.get("GITHUB_RUN_ATTEMPT", "1")
            family = os.environ.get("EREDES_FAMILY", "")
            if not run_id.isdigit() or not attempt.isdigit() or family not in {"load_profile", "daily"}:
                raise TransportError("invalid_collection_identity")
            destination = f"manifests/runs/{month}/{run_id}-{attempt}-{family}.json"
            payload = canonical({"contract": "eredes.collection/1", "collection": collection,
                                 "verified_originals": references,
                                 "status": "verified" if collection["all_requested_exports_captured"] else "partial"})
            previous = remote.read(destination, 65536)
            if previous is not None and previous != payload:
                raise TransportError("collection_manifest_conflict")
            if previous is None:
                remote.put(destination, payload)
        print(json.dumps({"original_upload": "verified", "originals": reports}))
    except Exception:
        raise SystemExit("original_upload_failed_private_details_suppressed") from None


if __name__ == "__main__":
    main()
