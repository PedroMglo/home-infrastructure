"""Real cloud transport acceptance against an already authorized original export.

This does not log in to E-REDES. It downloads the private original from OneDrive,
checks SHA-256, archives it with the landing contract and proves repeatability.
"""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess

from energy.eredes.transport import OneDrive, TransportError, publish, verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    os.umask(0o077)
    try:
        if not re.fullmatch(r"manifests/\d{4}/\d{2}/[a-z0-9_-]{1,128}\.json", args.manifest):
            raise TransportError("invalid_acceptance_manifest_path")
        remote = OneDrive(args.config, os.environ.get("EREDES_CLIENT_ID", ""))
        raw = remote.read(args.manifest, 16384)
        if raw is None:
            raise TransportError("acceptance_manifest_missing")
        metadata = json.loads(raw)
        if metadata.get("sha256") != args.sha256:
            raise TransportError("unexpected_acceptance_original")
        integrity = verify(remote, metadata["remote_path"], args.sha256)
        content = remote.read(metadata["remote_path"])
        first = publish(remote, content, metadata)
        second = publish(remote, content, metadata)
        if second["new_binary"] or second["new_manifest"]:
            raise TransportError("cloud_idempotence_failed")
        report = {**integrity, "execution": "github_hosted" if os.environ.get("GITHUB_ACTIONS") else "local",
                  "original_download_verified": True, "repeat_was_noop": True,
                  "first_publish_new_binary": first["new_binary"],
                  "first_publish_new_manifest": first["new_manifest"],
                  "eredes_cloud_authentication": "NOT_TESTED_BY_THIS_WORKFLOW",
                  "semantic_validation": "PENDING_PIF"}
    except TransportError as error:
        parser.exit(1, str(error) + "\n")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
        parser.exit(1, "cloud_acceptance_failed_private_details_suppressed\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
