"""Admission of reviewed E-REDES originals; no energy interpretation or I/O."""

from dataclasses import dataclass
from datetime import UTC, date, datetime
import hashlib
import io
import json
from pathlib import PurePosixPath
import re
import zipfile

BASE = "https://balcaodigital.e-redes.pt"
START = date(2026, 10, 26)
MAX_FILE_BYTES = 16 * 1024 * 1024
MANIFEST_NAME = r'[0-9a-f]{64}(?:-november)?\.json'
LEGACY_BROWSER_CONTRACT = 'eredes.portal.xlsx/observed-unparsed-v1'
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
    source_manifest_path: str | None = None


def validate_manifest_path(manifest, path):
    """Prove publisher naming or the documented first November browser export."""
    try:
        match = re.fullmatch(r'manifests/(20[0-9]{2}/(?:0[1-9]|1[0-2]))/(' + MANIFEST_NAME + ')', path)
        if match is None:
            raise ValueError()
        captured = datetime.fromisoformat(manifest['extracted_at'].replace('Z', '+00:00'))
        if captured.utcoffset() is None or match[1] != captured.astimezone(UTC).strftime('%Y/%m'):
            raise ValueError()
        if match[2].endswith('-november.json'):
            if (match[2] != manifest['sha256'] + '-november.json'
                    or manifest['contract_version'] != LEGACY_BROWSER_CONTRACT
                    or manifest.get('transport') != 'official_browser_export'
                    or manifest['reference_period'] != {'from': '2026-11-01', 'through': '2026-11-30'}
                    or manifest['landing_contract_version'] != 'eredes.landing/1'):
                raise ValueError()
        else:
            clean = {k: manifest[k] for k in ('source', 'file_type', 'extracted_at', 'reference_period',
                                            'sha256', 'original_name', 'contract_version')}
            if 'reference_period_semantics' in manifest:
                clean['reference_period_semantics'] = manifest['reference_period_semantics']
            encoded = (json.dumps(clean, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()
            if match[2] != hashlib.sha256(encoded).hexdigest() + '.json':
                raise ValueError()
        return path
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
        raise ValueError('eredes_manifest_path_admission_failed') from None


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


def admit_original(manifest, content, *, source_manifest_path=None):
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
        if 'transport' in manifest:
            if (manifest['contract_version'] != LEGACY_BROWSER_CONTRACT
                    or manifest['transport'] != 'official_browser_export'):
                raise ValueError()
            allowed |= {'transport'}
        if set(manifest) != allowed:
            raise ValueError()
        if source_manifest_path is not None:
            validate_manifest_path(manifest, source_manifest_path)
        _container(content, suffix)
        metadata = json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
        return ReviewedOriginal(digest, content, suffix[1:],
                                hashlib.sha256(metadata.encode()).hexdigest(), captured, metadata,
                                source_manifest_path)
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError,
            RecursionError, UnicodeError, zipfile.BadZipFile):
        raise ValueError("eredes_original_admission_failed") from None
