"""Persist rotated OneDrive credentials as encrypted, bounded private artifacts.

No energy data enters GitHub artifacts. The encryption key and initial credential
are repository secrets. Later runners restore the latest authenticated encrypted
cache for their trusted branch; failure to decrypt fails closed.
"""

import argparse
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import zipfile

from energy.eredes.transport import TransportError, validate_config

REPO = "PedroMglo/home-infrastructure"
ARTIFACT = "eredes-auth-cache-v1"
LIMIT = 128 * 1024


def command(args, *, data=None):
    result = subprocess.run(args, input=data, capture_output=True, timeout=60)
    if result.returncode:
        raise TransportError("credential_cache_command_failed")
    return result.stdout


def crypt(data, directory, key, *, decrypt=False):
    if len(key) < 40 or "\n" in key or not 0 < len(data) <= LIMIT:
        raise TransportError("invalid_cache_envelope")
    home = directory / "gnupg"
    home.mkdir(mode=0o700, exist_ok=True)
    source = directory / ("ciphertext.input" if decrypt else "credential.input")
    source.write_bytes(data)
    source.chmod(0o600)
    args = ["gpg", "--homedir", str(home), "--batch", "--yes", "--no-symkey-cache",
            "--pinentry-mode", "loopback", "--passphrase-fd", "0", "--output", "-"]
    if decrypt:
        args += ["--decrypt", str(source)]
    else:
        args += ["--symmetric", "--cipher-algo", "AES256", "--s2k-mode", "3",
                 "--s2k-count", "65011712", str(source)]
    # Plaintext produced on failed integrity checks is never returned/written.
    output = command(args, data=(key + "\n").encode())
    if not 0 < len(output) <= LIMIT:
        raise TransportError("cache_size_limit")
    return output


def trusted_context():
    branch = os.environ.get("EREDES_COLLECTOR_BRANCH") or "dev"
    if (branch not in {"dev", "airflow"} or os.environ.get("GITHUB_REPOSITORY") != REPO
            or os.environ.get("GITHUB_REF") != "refs/heads/" + branch
            or os.environ.get("GITHUB_REF_NAME") != branch
            or os.environ.get("GITHUB_EVENT_NAME") not in {"workflow_dispatch", "schedule"}):
        raise TransportError("untrusted_cloud_context")
    return branch


def api(path):
    raw = command(["gh", "api", "--method", "GET", f"repos/{REPO}/{path}"])
    if len(raw) > 1024 * 1024:
        raise TransportError("github_metadata_size_limit")
    return json.loads(raw)


def restore(directory):
    branch = trusted_context()
    current = int(os.environ["GITHUB_RUN_ID"])
    listing = api(f"actions/artifacts?name={ARTIFACT}&per_page=100")
    candidates = [a for a in listing["artifacts"]
                  if a.get("name") == ARTIFACT and not a.get("expired")
                  and a.get("workflow_run", {}).get("head_branch") == branch
                  and a.get("workflow_run", {}).get("id") != current]
    reset = os.environ.get("EREDES_RESET_AUTH_CACHE") == "true"
    if reset:
        if os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch":
            raise TransportError("credential_reset_requires_manual_dispatch")
        candidates = []
    selected = None
    for candidate in sorted(candidates, key=lambda a: a["id"], reverse=True):
        run = api(f"actions/runs/{int(candidate['workflow_run']['id'])}")
        if (run.get("status") == "completed" and run.get("head_branch") == branch
                and run.get("event") in {"workflow_dispatch", "schedule"}
                and run.get("repository", {}).get("full_name") == REPO
                and run.get("path") == ".github/workflows/pipeline.yml"):
            selected = candidate
            break
    if selected is None:
        # If branch caches exist but none have approved provenance, do not
        # silently adopt a less recent bootstrap credential.
        if candidates:
            raise TransportError("no_trusted_credential_cache")
        if branch == "airflow" and not reset:
            raise TransportError("branch_bootstrap_requires_manual_reset")
        raw = os.environ.get("EREDES_RCLONE_CONFIG", "").encode()
        if not raw or len(raw) > LIMIT:
            raise TransportError("bootstrap_credential_missing")
        origin = "explicit_bootstrap_secret" if reset else "bootstrap_secret"
    else:
        if not 0 < selected.get("size_in_bytes", 0) <= LIMIT:
            raise TransportError("encrypted_artifact_size_limit")
        archive = command(["gh", "api", "--method", "GET",
                           f"repos/{REPO}/actions/artifacts/{int(selected['id'])}/zip"])
        if len(archive) > LIMIT:
            raise TransportError("encrypted_artifact_size_limit")
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            entries = zipped.infolist()
            if (len(entries) != 1 or entries[0].filename != "credentials.gpg"
                    or entries[0].file_size > LIMIT
                    or stat.S_ISLNK(entries[0].external_attr >> 16)):
                raise TransportError("unexpected_cache_archive")
            encrypted = zipped.read(entries[0])
        raw = crypt(encrypted, directory, os.environ.get("EREDES_CACHE_KEY", ""), decrypt=True)
        origin = "encrypted_rotated_cache"
    config = directory / "rclone.conf"
    with config.open("xb") as stream:
        stream.write(raw)
    config.chmod(0o600)
    validate_config(config, os.environ.get("EREDES_CLIENT_ID", ""))
    return {"credential_source": origin}


def seal(directory):
    trusted_context()
    config = directory / "rclone.conf"
    validate_config(config, os.environ.get("EREDES_CLIENT_ID", ""))
    sealed = crypt(config.read_bytes(), directory, os.environ.get("EREDES_CACHE_KEY", ""))
    target = directory / "credentials.gpg"
    with target.open("xb") as stream:
        stream.write(sealed)
    target.chmod(0o600)
    return {"encrypted_cache_prepared": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("restore", "seal"))
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    os.umask(0o077)
    try:
        args.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        if args.directory.is_symlink() or stat.S_IMODE(args.directory.stat().st_mode) & 0o077:
            raise TransportError("unsafe_cache_directory")
        report = restore(args.directory) if args.operation == "restore" else seal(args.directory)
    except TransportError as error:
        parser.exit(1, str(error) + "\n")
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, subprocess.SubprocessError):
        parser.exit(1, "credential_cache_failed_private_details_suppressed\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
