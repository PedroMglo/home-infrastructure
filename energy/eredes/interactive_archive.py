"""Seal only temporary TLS and authorized portal credentials, never energy data.

This initial archive preserves a successful human login and avoids discarding
TLS recovery material. Restore, certificate reuse and source session longevity
remain separate acceptance tests; archival alone does not establish autonomy.
"""

import argparse
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import zipfile

from energy.eredes.auth_cache import LIMIT, REPO, api, command, crypt, trusted_context
from energy.eredes.remote_login import BASE, hostname, service_environment


def private_read(path):
    result = subprocess.run(["sudo", "cat", str(path)], capture_output=True, timeout=10,
                            env=service_environment())
    if result.returncode:
        return None
    if len(result.stdout) > 32768:
        raise ValueError("credential_size_limit")
    return result.stdout.decode("ascii")


def validate_envelope(envelope, family, run_id):
    if (envelope.get("contract") != "eredes.interactive-credentials/1"
            or envelope.get("repository") != REPO or envelope.get("branch") != "dev"
            or envelope.get("family") != family or envelope.get("run_id") != str(run_id)):
        raise ValueError("untrusted_interactive_envelope")
    portal = envelope.get("portal")
    if portal is not None:
        if (portal.get("origin") != BASE or not isinstance(portal.get("cookies"), list)
                or not 1 <= len(portal["cookies"]) <= 4):
            raise ValueError("unexpected_portal_origin")
        for cookie in portal["cookies"]:
            if (cookie.get("name") != "aat" or cookie.get("domain", "").lstrip(".") not in
                    {"balcaodigital.e-redes.pt", "e-redes.pt"}
                    or cookie.get("path") != "/" or cookie.get("secure") is not True
                    or not isinstance(cookie.get("value"), str) or not 1 <= len(cookie["value"]) <= 16384):
                raise ValueError("unexpected_portal_cookie")
    return envelope


def restore(root, family, *, tls_only=False, allow_missing=False):
    """Restore only a bounded cipher from an approved completed manual run."""
    trusted_context()
    if os.environ.get("GITHUB_REF_NAME") != "dev" or family not in {"load_profile", "daily"}:
        raise ValueError("unapproved_interactive_context")
    artifact = f"eredes-interactive-credentials-{family}-v1"
    listing = api(f"actions/artifacts?name={artifact}&per_page=100")
    candidates = [a for a in listing["artifacts"] if a.get("name") == artifact
                  and not a.get("expired") and a.get("workflow_run", {}).get("head_branch") == "dev"
                  and str(a.get("workflow_run", {}).get("id")) != os.environ["GITHUB_RUN_ID"]]
    for candidate in sorted(candidates, key=lambda a: a["id"], reverse=True):
        run_id = int(candidate["workflow_run"]["id"])
        run = api(f"actions/runs/{run_id}")
        if (run.get("status") != "completed" or run.get("head_branch") != "dev"
                or run.get("event") != "workflow_dispatch"
                or run.get("repository", {}).get("full_name") != REPO
                or run.get("path") != ".github/workflows/pipeline.yml"):
            continue
        if not 0 < candidate.get("size_in_bytes", 0) <= LIMIT:
            raise ValueError("interactive_archive_size_limit")
        raw = command(["gh", "api", "--method", "GET",
                       f"repos/{REPO}/actions/artifacts/{int(candidate['id'])}/zip"])
        if len(raw) > LIMIT:
            raise ValueError("interactive_archive_size_limit")
        with zipfile.ZipFile(io.BytesIO(raw)) as zipped:
            entries = zipped.infolist()
            if (len(entries) != 1 or entries[0].filename != "credentials.gpg"
                    or entries[0].file_size > LIMIT or stat.S_ISLNK(entries[0].external_attr >> 16)):
                raise ValueError("unexpected_interactive_archive")
            encrypted = zipped.read(entries[0])
        directory = root / "eredes-interactive-restore"
        directory.mkdir(mode=0o700, exist_ok=False)
        envelope = validate_envelope(json.loads(crypt(encrypted, directory,
                            os.environ.get("EREDES_CACHE_KEY", ""), decrypt=True)), family, run_id)
        if tls_only:
            state = subprocess.run(["tailscale", "status", "--json"], capture_output=True, timeout=10,
                                   check=True, env=service_environment())
            name = hostname(json.loads(state.stdout)["Self"]["DNSName"])
            tls = envelope.get("tls", {})
            if tls.get("dns_name") != name:
                raise ValueError("tls_cache_hostname_mismatch")
            target = root / "eredes-tailscale"
            if target.is_symlink() or stat.S_IMODE(target.stat().st_mode) & 0o077:
                raise ValueError("unsafe_tls_directory")
            for field, local, suffix in (("certificate", "tls.crt", ".crt"), ("private_key", "tls.key", ".key")):
                value = tls.get(field)
                if not isinstance(value, str) or not 1 <= len(value) <= 32768 or not value.isascii():
                    raise ValueError("invalid_tls_material")
                path = target / local
                with path.open("x") as output:
                    output.write(value)
                path.chmod(0o600)
                # The exact cache layout is verified in Tailscale v1.104.5
                # feature/acme/certstore.go. Tailscale validates the restored
                # chain, hostname, private key and expiry before using it.
                subprocess.run(["sudo", "install", "-D", "-m", "0600", str(path),
                                str(target / "certs" / (name + suffix))],
                               capture_output=True, timeout=10, check=True, env=service_environment())
            return {"tls_cache_restored": True, "credential_run_id": run_id}
        if not envelope.get("portal"):
            raise ValueError("latest_archive_has_no_portal_session")
        target = directory / "portal-session.json"
        target.write_text(json.dumps(envelope["portal"]))
        target.chmod(0o600)
        return {"portal_credential_restored": True, "credential_run_id": run_id}
    if tls_only and allow_missing:
        return {"tls_cache_restored": False, "status": "no_trusted_tls_cache_normal_certificate_issuance_required"}
    raise ValueError("no_trusted_interactive_credentials")


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("seal", "restore"), default="seal", nargs="?")
    parser.add_argument("--tls-only", action="store_true")
    parser.add_argument("--allow-missing", action="store_true")
    args = parser.parse_args()
    try:
        trusted_context()
        if os.environ.get("GITHUB_REF_NAME") != "dev":
            raise ValueError("unapproved_branch")
        family = os.environ.get("EREDES_FAMILY")
        if family not in {"load_profile", "daily"}:
            raise ValueError("unknown_family")
        root = Path(os.environ["RUNNER_TEMP"])
        if args.operation == "restore":
            if args.allow_missing and not args.tls_only:
                raise ValueError("missing_cache_allowed_only_for_tls")
            print(json.dumps(restore(root, family, tls_only=args.tls_only, allow_missing=args.allow_missing)))
            return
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
