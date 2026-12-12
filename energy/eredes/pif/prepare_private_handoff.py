"""One-time administrative bootstrap from the already authorized AppFolder.

Not an ingestion connector: reads manifests and Graph metadata only. Never reads
energy blobs, registers connections, invokes PIF or touches PostgreSQL.
"""

import argparse
import configparser
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from subprocess import SubprocessError
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from transport import OneDrive, TransportError, canonical, validate_config  # noqa: E402

HERE = Path(__file__).resolve().parent
ALIAS = re.compile(r"\d{4}/\d{2}/[0-9a-f]{64}-[A-Za-z0-9_-]+\.json")


class HandoffError(ValueError):
    """Only fixed administrative error codes, without external response text."""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def prepare(config_path, client_id, alias, output):
    if not ALIAS.fullmatch(alias):
        raise HandoffError("alias_path_invalid")
    # Never overwrite the PIF-owned rotating credential, even on a second run.
    private = HERE / ".private"
    private.mkdir(mode=0o700, exist_ok=True)
    if private.is_symlink() or private.stat().st_mode & 0o077:
        raise HandoffError("private_directory_unsafe")
    if output.parent.resolve() != private.resolve() or output.exists() or output.is_symlink():
        raise HandoffError("new_private_handoff_directory_required")
    remote = OneDrive(config_path, client_id)
    legacy = json.loads(remote.read("manifests/" + alias, 16384))
    # Exact canonical name defined by transport.publish; no recursive discovery.
    clean = {k: legacy[k] for k in ("source", "file_type", "extracted_at", "reference_period",
                                   "sha256", "original_name", "contract_version")}
    if "reference_period_semantics" in legacy:
        clean["reference_period_semantics"] = legacy["reference_period_semantics"]
    month = datetime.fromisoformat(legacy["extracted_at"].replace("Z", "+00:00"))
    month = month.astimezone(timezone.utc).strftime("%Y/%m")
    equivalent = month + "/" + hashlib.sha256(canonical(clean)).hexdigest() + ".json"
    raw = remote.read("manifests/" + equivalent, 16384)
    if raw is None:
        raise HandoffError("legacy_original_has_no_canonical_equivalent")
    candidate = json.loads(raw)
    if not all(candidate.get(k) == legacy.get(k) for k in
               ("sha256", "remote_path", "contract_version", "source", "file_type", "bytes")):
        raise HandoffError("canonical_contract_mismatch")
    if (legacy.get("status") != "verified_uploaded"
            or legacy.get("remote_integrity") != "sha256_readback_verified"
            or legacy.get("semantic_validation") != "PENDING_PIF"
            or not re.fullmatch(r"[0-9a-f]{64}", legacy.get("sha256", ""))
            or not re.fullmatch(r"load_profile/\d{4}/\d{2}/[0-9a-f]{64}\.xlsx",
                                legacy.get("remote_path", ""))):
        raise HandoffError("legacy_provenance_invalid")
    # rclone may have renewed its own token while reading these manifests.
    validate_config(config_path, client_id)
    parser = configparser.RawConfigParser()
    parser.read(config_path)
    cfg = parser["eredes_app"]
    grant = json.loads(cfg["token"])
    opener = build_opener(ProxyHandler({}), NoRedirect())

    def request(path, redirect=False):
        req = Request("https://graph.microsoft.com/v1.0" + path, headers={
            "Authorization": "Bearer " + grant["access_token"], "Accept-Encoding": "identity"})
        try:
            with opener.open(req, timeout=30) as response:
                if redirect:
                    raise HandoffError("expected_graph_content_redirect")
                body = response.read(65537)
                if len(body) > 65536:
                    raise HandoffError("graph_metadata_limit")
                return json.loads(body)
        except HTTPError as exc:
            try:
                if redirect and exc.code == 302:
                    location = urlsplit(exc.headers["Location"])
                    if (location.scheme != "https" or location.port not in (None, 443)
                            or location.username or location.password or location.fragment
                            or not location.hostname):
                        raise HandoffError("download_redirect_invalid") from None
                    return location.hostname  # never retain the signed URL
                raise HandoffError("graph_metadata_request_failed") from None
            finally:
                exc.close()

    root = request("/me/drive/special/approot?$select=id,folder,parentReference")
    if (root.get("id") != cfg["root_folder_id"] or "folder" not in root
            or root.get("parentReference", {}).get("driveId", "").lower() != cfg["drive_id"].lower()):
        raise HandoffError("appfolder_identity_changed")
    blob = request("/me/drive/items/" + quote(root["id"], safe="") + ":/"
                   + quote(legacy["remote_path"], safe="/") + "?$select=id,size,file")
    if "file" not in blob or blob.get("size") != legacy["bytes"]:
        raise HandoffError("blob_metadata_changed")
    host = request("/me/drive/items/" + quote(blob["id"], safe="") + "/content", redirect=True)
    connection = json.loads((HERE / "connections/onedrive.template.json").read_text())
    connection["config"].update(drive_id=root["parentReference"]["driveId"], root_id=root["id"],
                                 download_hosts=[host], auxiliary_manifest_files=[alias])
    oauth = {"client_id": client_id, "refresh_token": grant["refresh_token"],
             "scope": "Files.ReadWrite.AppFolder offline_access"}
    proof = {"checked_at": datetime.now(timezone.utc).isoformat(), "alias": alias,
             "canonical": equivalent, "sha256": legacy["sha256"], "remote_path": legacy["remote_path"],
             "same_contract": True, "energy_bytes_downloaded": False,
             "graph_redirect_followed": False, "connection_active": False,
             "download_host_approval": "PENDING_OWNER_REVIEW_OF_EXACT_HOST",
             "refresh_owner": "PIF MicrosoftCredentials; sole writer of the separate OAuth alias file"}
    output.mkdir(mode=0o700)
    secrets = output / "secrets"
    secrets.mkdir(mode=0o700)
    for path, value in ((output / "onedrive.proposed.json", connection),
                        (secrets / "energy.eredes.onedrive.v1", oauth),
                        (output / "alias-proof.json", proof)):
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w") as stream:
            json.dump(value, stream, indent=2)
            stream.write("\n")
    return {"phase": "private_handoff_prepared", "canonical_equivalents": 1,
            "energy_bytes_downloaded": False, "connection_active": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--client-id", required=True)
    parser.add_argument("--legacy-alias", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = prepare(args.config, args.client_id, args.legacy_alias, args.output)
    except (OSError, ValueError, TypeError, KeyError, TransportError, SubprocessError) as exc:
        code = str(exc) if isinstance(exc, (HandoffError, TransportError)) else type(exc).__name__
        if not re.fullmatch(r"[A-Za-z_]+", code):
            code = "private_details_suppressed"
        print(json.dumps({"phase": "private_handoff_not_prepared", "code": code,
                          "owner_review_required": True}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
