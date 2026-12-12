"""Seal only temporary TLS and authorized portal credentials, never energy data.

This initial archive preserves a successful human login and avoids discarding
TLS recovery material. Restore, certificate reuse and source session longevity
remain separate acceptance tests; archival alone does not establish autonomy.
"""

import json
import os
from pathlib import Path
import subprocess

from energy.eredes.auth_cache import crypt, trusted_context
from energy.eredes.remote_login import BASE, hostname, service_environment


def private_read(path):
    result = subprocess.run(["sudo", "cat", str(path)], capture_output=True, timeout=10,
                            env=service_environment())
    if result.returncode:
        return None
    if len(result.stdout) > 32768:
        raise ValueError("credential_size_limit")
    return result.stdout.decode("ascii")


def main():
    os.umask(0o077)
    try:
        trusted_context()
        if os.environ.get("GITHUB_REF_NAME") != "dev":
            raise ValueError("unapproved_branch")
        family = os.environ.get("EREDES_FAMILY")
        if family not in {"load_profile", "daily"}:
            raise ValueError("unknown_family")
        root = Path(os.environ["RUNNER_TEMP"])
        certificate = private_read(root / "eredes-tailscale/tls.crt")
        key = private_read(root / "eredes-tailscale/tls.key")
        if not certificate or not key:
            print(json.dumps({"credential_archive": "skipped_no_complete_tls_pair"}))
            return
        result = subprocess.run(["tailscale", "status", "--json"], capture_output=True, timeout=10,
                                check=True, env=service_environment())
        name = hostname(json.loads(result.stdout)["Self"]["DNSName"])
        portal = None
        path = root / "eredes-remote/portal-session.json"
        if path.exists():
            if path.is_symlink() or path.stat().st_size > 32768:
                raise ValueError("invalid_portal_credential_file")
            portal = json.loads(path.read_text())
            if portal.get("origin") != BASE or not isinstance(portal.get("cookies"), list):
                raise ValueError("unexpected_portal_origin")
            if any(c.get("name") != "aat" or c.get("domain", "").lstrip(".") not in
                   {"balcaodigital.e-redes.pt", "e-redes.pt"} for c in portal["cookies"]):
                raise ValueError("unexpected_portal_cookie")
        envelope = {"contract": "eredes.interactive-credentials/1", "repository": os.environ["GITHUB_REPOSITORY"],
                    "branch": "dev", "run_id": os.environ["GITHUB_RUN_ID"], "family": family,
                    "tls": {"dns_name": name, "certificate": certificate, "private_key": key},
                    "portal": portal}
        output = root / "eredes-credential-archive"
        output.mkdir(mode=0o700, exist_ok=False)
        encrypted = crypt(json.dumps(envelope).encode(), output, os.environ.get("EREDES_CACHE_KEY", ""))
        (output / "credentials.gpg").write_bytes(encrypted)
        with open(os.environ["GITHUB_OUTPUT"], "a") as stream:
            print("ready=true", file=stream)
        print(json.dumps({"credential_archive": "encrypted", "portal_included": bool(portal)}))
    except Exception:
        raise SystemExit("credential_archive_failed_private_details_suppressed") from None


if __name__ == "__main__":
    main()
