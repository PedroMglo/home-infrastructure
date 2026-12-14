"""Archive original exports in the approved OneDrive AppFolder. No ingestion."""

import argparse
import calendar
import configparser
from datetime import date, datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import tempfile
import zipfile
from zoneinfo import ZoneInfo

MAX_BYTES = 64 * 1024 * 1024
START = date(2026, 10, 26)
KINDS = {"readings", "load_profile", "monthly_power", "metadata"}
POWER_WINDOW_SEMANTICS = "source_requested_power_window"
SOURCES = {"https://balcaodigital.e-redes.pt" + path for path in (
    "/consumptions/history", "/readings/history", "/premises/detail",
    "/ms/reading/data-usage/edm/get",
    "/ms/masterdata/contract/get-contract-details",
)}
SHA = re.compile(r"[0-9a-f]{64}")
BLOB = re.compile(r"(?:readings|load_profile|monthly_power|metadata)/\d{4}/\d{2}/[0-9a-f]{64}\.(?:xlsx|xls|json)")


class TransportError(Exception):
    """Only fixed, non-personal error codes may cross the CLI boundary."""


def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def validate_config(path, expected_client):
    if path.is_symlink() or stat.S_IMODE(path.stat().st_mode) & 0o077:
        raise TransportError("unsafe_credential_file")
    config = configparser.RawConfigParser()
    config.read(path)
    if config.sections() != ["eredes_app"]:
        raise TransportError("unexpected_remote")
    remote = config["eredes_app"]
    if (remote.get("type") != "onedrive" or remote.get("client_id") != expected_client
            or not expected_client or remote.get("drive_type") != "personal"
            or remote.get("tenant") != "consumers" or not remote.get("root_folder_id")
            or not remote.get("drive_id") or remote.get("client_secret", "")
            or set(remote.get("access_scopes", "").split()) != {"Files.ReadWrite.AppFolder", "offline_access"}):
        raise TransportError("unexpected_credential_scope")
    token = json.loads(remote["token"])
    if not token.get("access_token") or not token.get("refresh_token"):
        raise TransportError("incomplete_oauth_grant")


class OneDrive:
    def __init__(self, config, expected_client):
        validate_config(Path(config), expected_client)
        self.config = Path(config).resolve()

    def command(self, *args):
        result = subprocess.run(
            ["rclone", "--config", str(self.config), "--retries", "2",
             "--low-level-retries", "2", "--contimeout", "15s", "--timeout", "45s",
             "--log-level", "ERROR", *args], capture_output=True, timeout=180,
        )
        # Never forward rclone stderr: upstream errors can contain identifiers,
        # authenticated URLs or credential information.
        if result.returncode:
            message = result.stderr.lower()
            if any(code in message for code in (b"invalid_grant", b"invalidauthenticationtoken", b"token has expired")):
                raise TransportError("microsoft_reauthorization_required")
        return result

    @staticmethod
    def remote(path):
        p = PurePosixPath(path)
        if p.is_absolute() or ".." in p.parts or ":" in path or "\\" in path:
            raise TransportError("unsafe_remote_path")
        return "eredes_app:" + path

    def read(self, path, maximum=MAX_BYTES):
        result = self.command("cat", self.remote(path), "--count", str(maximum + 1))
        if result.returncode in (3, 4):
            return None
        if result.returncode:
            raise TransportError("onedrive_read_failed")
        if len(result.stdout) > maximum:
            raise TransportError("remote_size_limit")
        return result.stdout

    def put(self, path, data):
        with tempfile.TemporaryDirectory(prefix="eredes-upload-") as temporary:
            source = Path(temporary) / "payload"
            source.write_bytes(data)
            source.chmod(0o600)
            result = self.command("copyto", str(source), self.remote(path),
                                  "--immutable", "--no-update-modtime")
            if result.returncode:
                raise TransportError("onedrive_immutable_upload_failed")
        if self.read(path) != data:
            raise TransportError("remote_readback_mismatch")


def power_window_end(start):
    month = start.year * 12 + start.month - 1 + 5
    year, index = divmod(month, 12)
    return date(year, index + 1, calendar.monthrange(year, index + 1)[1])


def validated_export(content, metadata):
    if not content or len(content) > MAX_BYTES:
        raise TransportError("local_size_limit")
    if metadata.get("file_type") not in KINDS:
        raise TransportError("unknown_file_type")
    if metadata.get("source") not in SOURCES:
        raise TransportError("unapproved_source_contract")
    extracted = datetime.fromisoformat(metadata["extracted_at"].replace("Z", "+00:00"))
    if extracted.tzinfo is None or extracted > datetime.now(timezone.utc):
        raise TransportError("invalid_extraction_time")
    period = metadata["reference_period"]
    start, end = date.fromisoformat(period["from"]), date.fromisoformat(period["through"])
    today = datetime.now(ZoneInfo("Europe/Lisbon")).date()
    requested_month = metadata.get("reference_period_semantics") == "source_requested_calendar_month"
    requested_power = metadata.get("reference_period_semantics") == POWER_WINDOW_SEMANTICS
    if "reference_period_semantics" in metadata and not (requested_month or requested_power):
        raise TransportError("unknown_reference_period_semantics")
    if requested_month and metadata["file_type"] != "load_profile":
        raise TransportError("requested_calendar_month_requires_load_profile")
    if requested_month and (start.day != 1 or end != start.replace(day=calendar.monthrange(start.year, start.month)[1])):
        raise TransportError("invalid_requested_calendar_month")
    if requested_power and (metadata["file_type"] != "monthly_power"
                            or metadata.get("source") != "https://balcaodigital.e-redes.pt/ms/reading/data-usage/edm/get"
                            or Path(metadata["original_name"]).suffix.lower() != ".json"
                            or end > power_window_end(start)):
        raise TransportError("invalid_requested_power_window")
    future_current_month = (requested_month and start.year == today.year and start.month == today.month)
    future_power_window = requested_power and start <= today and end == power_window_end(start)
    if not (START <= start <= end and (end <= today or future_current_month or future_power_window)):
        raise TransportError("invalid_reference_period")
    name = metadata["original_name"]
    if not isinstance(name, str) or not name or len(name) > 255 or any(c in name for c in "/\\\x00"):
        raise TransportError("invalid_original_name")
    suffix = Path(name).suffix.lower()
    if suffix == ".xlsx":
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as workbook:
                if not {"[Content_Types].xml", "xl/workbook.xml"} <= set(workbook.namelist()):
                    raise TransportError("xlsx_container_changed")
        except zipfile.BadZipFile:
            raise TransportError("xlsx_container_changed") from None
    elif suffix == ".xls":
        if not content.startswith(bytes.fromhex("d0cf11e0a1b11ae1")):
            raise TransportError("xls_container_changed")
    elif suffix == ".json":
        json.loads(content)  # Syntax only; no energy parsing or normalization.
    else:
        raise TransportError("unsupported_original_format")
    digest = hashlib.sha256(content).hexdigest()
    if not SHA.fullmatch(str(metadata.get("sha256", ""))) or digest != metadata["sha256"]:
        raise TransportError("local_sha256_mismatch")
    if not isinstance(metadata.get("contract_version"), str) or not metadata["contract_version"]:
        raise TransportError("missing_source_contract")
    clean = {key: metadata[key] for key in (
        "source", "file_type", "extracted_at", "reference_period", "sha256",
        "original_name", "contract_version",
    )}
    if requested_month or requested_power:
        clean["reference_period_semantics"] = metadata["reference_period_semantics"]
    return clean, extracted.astimezone(timezone.utc).strftime("%Y/%m"), suffix


def publish(remote, content, metadata):
    clean, month, suffix = validated_export(content, metadata)
    digest = clean["sha256"]
    ledger_path = f"manifests/objects/{digest}.json"
    ledger_bytes = remote.read(ledger_path, 8192)
    if ledger_bytes is not None:
        ledger = json.loads(ledger_bytes)
        blob = ledger["remote_path"]
        if not BLOB.fullmatch(blob) or ledger.get("sha256") != digest or Path(blob).stem != digest:
            raise TransportError("invalid_content_ledger")
    else:
        blob = f"{clean['file_type']}/{month}/{digest}{suffix}"
    previous = remote.read(blob)
    if previous is not None and hashlib.sha256(previous).hexdigest() != digest:
        raise TransportError("existing_original_corrupt_no_overwrite")
    if previous is None:
        remote.put(blob, content)
    if ledger_bytes is None:
        remote.put(ledger_path, canonical({"sha256": digest, "remote_path": blob}))
    extraction_id = hashlib.sha256(canonical(clean)).hexdigest()
    manifest_path = f"manifests/{month}/{extraction_id}.json"
    semantics = clean.get("reference_period_semantics")
    contract = ("eredes.landing/3" if semantics == POWER_WINDOW_SEMANTICS else
                "eredes.landing/2" if semantics else "eredes.landing/1")
    manifest = canonical({**clean, "landing_contract_version": contract,
                          "bytes": len(content), "remote_path": blob,
                          "status": "verified_uploaded", "remote_integrity": "sha256_readback_verified",
                          "semantic_validation": "PENDING_PIF"})
    previous_manifest = remote.read(manifest_path, 16384)
    if previous_manifest is not None and previous_manifest != manifest:
        raise TransportError("manifest_conflict_no_overwrite")
    if previous_manifest is None:
        remote.put(manifest_path, manifest)
    return {"status": "verified", "sha256": digest, "bytes": len(content),
            "new_binary": previous is None, "new_manifest": previous_manifest is None,
            "remote_path": blob, "manifest_path": manifest_path}


def verify(remote, blob, expected):
    if not BLOB.fullmatch(blob) or not SHA.fullmatch(expected) or Path(blob).stem != expected:
        raise TransportError("invalid_verification_target")
    content = remote.read(blob)
    if content is None or hashlib.sha256(content).hexdigest() != expected:
        raise TransportError("cloud_integrity_failed")
    return {"status": "verified", "sha256": expected, "bytes": len(content)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    sub = parser.add_subparsers(dest="operation", required=True)
    send = sub.add_parser("publish")
    send.add_argument("--file", type=Path, required=True)
    send.add_argument("--metadata", type=Path, required=True)
    check = sub.add_parser("verify")
    check.add_argument("--blob", required=True)
    check.add_argument("--sha256", required=True)
    args = parser.parse_args()
    os.umask(0o077)
    try:
        remote = OneDrive(args.config, os.environ.get("EREDES_CLIENT_ID", ""))
        if args.operation == "verify":
            report = verify(remote, args.blob, args.sha256)
        else:
            if args.file.is_symlink() or args.file.stat().st_size > MAX_BYTES:
                raise TransportError("unsafe_local_file")
            metadata = json.loads(args.metadata.read_text())
            report = publish(remote, args.file.read_bytes(), metadata)
    except TransportError as error:
        parser.exit(1, str(error) + "\n")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
        parser.exit(1, "transport_failed_private_details_suppressed\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
