"""Admission of reviewed E-REDES originals; no energy interpretation or I/O."""

from dataclasses import dataclass
from datetime import date, datetime
import hashlib
import io
import json
from pathlib import PurePosixPath
import re
import zipfile

BASE = "https://balcaodigital.e-redes.pt"
START = date(2026, 10, 26)
MAX_FILE_BYTES = 16 * 1024 * 1024
CONTRACTS = {
    "eredes.portal.chart-xlsx/observed-2026-12-11": ("load_profile", ".xlsx", "/consumptions/history"),
    "eredes.portal.xlsx/observed-unparsed-v1": ("load_profile", ".xlsx", "/consumptions/history"),
    "eredes.portal.edm.calendar-month/1": ("load_profile", ".json", "/ms/reading/data-usage/edm/get"),
    "eredes.portal.edm.request-3/observed-2026-12-11": ("load_profile", ".json", "/ms/reading/data-usage/edm/get"),
    "eredes.portal.contract-metadata/observed-2026-12-12": ("metadata", ".json", "/ms/masterdata/contract/get-contract-details"),
    "eredes.portal.edm.request-1/observed-2026-12-12": ("readings", ".json", "/ms/reading/data-usage/edm/get"),
    "eredes.portal.readings-xlsx/observed-2026-12-12": ("readings", ".xlsx", "/readings/history"),
}
REQUIRED = {
    "source", "file_type", "extracted_at", "reference_period", "sha256", "original_name",
    "contract_version", "bytes", "remote_path", "status", "remote_integrity",
    "semantic_validation", "landing_contract_version",
}


@dataclass(frozen=True)
class ReviewedOriginal:
    sha256: str
    content: bytes
    file_format: str
    manifest_id: str
    captured_at: datetime
    metadata_json: str


def _reject_constant(_value):
    raise ValueError("nonfinite_json")


def _container(content, suffix):
    if suffix == ".json":
        def unique(pairs):
            value = dict(pairs)
            if len(value) != len(pairs):
                raise ValueError('duplicate_json_keys')
            return value
        json.loads(content, parse_constant=_reject_constant, object_pairs_hook=unique)
        return
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        members = archive.infolist()
        names = [entry.filename for entry in members]
        if (len(members) > 1024 or len(set(names)) != len(names)
                or sum(entry.file_size for entry in members) > 64 * 1024 * 1024
                or any(entry.flag_bits & 1 for entry in members)
                or not {"[Content_Types].xml", "xl/workbook.xml"} <= set(names)):
            raise ValueError("xlsx_container_invalid")
        # No extraction, formula evaluation, external links or energy parsing.


def admit_original(manifest, content):
    """Validate without mutating/relabeling a legacy manifest or exposing values."""
    try:
        if not isinstance(manifest, dict) or not REQUIRED <= manifest.keys():
            raise ValueError()
        if (not isinstance(content, bytes) or not 0 < len(content) <= MAX_FILE_BYTES
                or type(manifest["bytes"]) is not int or len(content) != manifest["bytes"]):
            raise ValueError()
        family, suffix, endpoint = CONTRACTS[manifest["contract_version"]]
        if manifest["file_type"] != family or manifest["source"] != BASE + endpoint:
            raise ValueError()
        name = manifest["original_name"]
        if (not isinstance(name, str) or not 0 < len(name) <= 255
                or any(char in name for char in "/\\\0")
                or PurePosixPath(name).suffix.lower() != suffix):
            raise ValueError()
        digest = hashlib.sha256(content).hexdigest()
        if manifest["sha256"] != digest:
            raise ValueError()
        pattern = rf"{family}/[0-9]{{4}}/[0-9]{{2}}/{digest}{re.escape(suffix)}"
        if not re.fullmatch(pattern, manifest["remote_path"]):
            raise ValueError()
        if (manifest["status"] != "verified_uploaded"
                or manifest["remote_integrity"] != "sha256_readback_verified"
                or manifest["semantic_validation"] not in {"PENDING_PIF", "unvalidated"}):
            raise ValueError()
        captured = datetime.fromisoformat(manifest["extracted_at"].replace("Z", "+00:00"))
        if captured.utcoffset() is None:
            raise ValueError()
        period = manifest["reference_period"]
        if not isinstance(period, dict) or set(period) != {"from", "through"}:
            raise ValueError()
        start, end = date.fromisoformat(period["from"]), date.fromisoformat(period["through"])
        if not START <= start <= end or family == "metadata" and start != end:
            raise ValueError()
        landing = manifest["landing_contract_version"]
        if landing == "eredes.landing/2":
            import calendar

            if (family != "load_profile"
                    or manifest.get("reference_period_semantics") != "source_requested_calendar_month"
                    or start.day != 1
                    or end.day != calendar.monthrange(start.year, start.month)[1]):
                raise ValueError()
        elif landing != "eredes.landing/1" or "reference_period_semantics" in manifest:
            raise ValueError()
        allowed = REQUIRED | ({"reference_period_semantics"} if landing.endswith("/2") else set())
        if set(manifest) != allowed:
            raise ValueError()
        _container(content, suffix)
        metadata = json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
        return ReviewedOriginal(digest, content, suffix[1:],
                                hashlib.sha256(metadata.encode()).hexdigest(), captured, metadata)
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError,
            RecursionError, UnicodeError, zipfile.BadZipFile):
        raise ValueError("eredes_original_admission_failed") from None
