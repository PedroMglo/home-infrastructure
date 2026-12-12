"""Consumer archive policy only, not validation of energy measurements."""

import calendar
from datetime import date

START = date(2026, 10, 26)
BASE = "https://balcaodigital.e-redes.pt"
CONTRACTS = {
    ("pif.original.xlsx.v1", "load_profile", "eredes.portal.chart-xlsx/observed-2026-12-11"):
        BASE + "/consumptions/history",
    ("pif.original.xlsx.v1", "load_profile", "eredes.portal.xlsx/observed-unparsed-v1"):
        BASE + "/consumptions/history",
    ("pif.original.json.v1", "load_profile", "eredes.portal.edm.calendar-month/1"):
        BASE + "/ms/reading/data-usage/edm/get",
    ("pif.original.json.v1", "load_profile", "eredes.portal.edm.request-3/observed-2026-12-11"):
        BASE + "/ms/reading/data-usage/edm/get",
    ("pif.original.json.v1", "metadata", "eredes.portal.contract-metadata/observed-2026-12-12"):
        BASE + "/ms/masterdata/contract/get-contract-details",
    ("pif.original.json.v1", "readings", "eredes.portal.edm.request-1/observed-2026-12-12"):
        BASE + "/ms/reading/data-usage/edm/get",
    ("pif.original.xlsx.v1", "readings", "eredes.portal.readings-xlsx/observed-2026-12-12"):
        BASE + "/readings/history",
}


def validate_record(record):
    """Return a fixed failure code without leaking values from an original."""
    try:
        metadata = record["metadata"]
        key = (record["record_type"], record["file_type"], metadata["contract_version"])
        if CONTRACTS.get(key) != metadata.get("source"):
            return "eredes_original_contract_unknown"
        if metadata.get("semantic_validation") != "PENDING_PIF":
            return "eredes_original_semantic_claim_not_supported"
        start = date.fromisoformat(metadata["reference_period"]["from"])
        end = date.fromisoformat(metadata["reference_period"]["through"])
        if not START <= start <= end:
            return "eredes_original_reference_outside_ownership"
        landing = metadata.get("landing_contract_version")
        if landing not in {"eredes.landing/1", "eredes.landing/2"}:
            return "eredes_original_landing_unknown"
        if landing == "eredes.landing/2":
            if (record["file_type"] != "load_profile"
                    or metadata.get("reference_period_semantics") != "source_requested_calendar_month"
                    or start.day != 1
                    or end != start.replace(day=calendar.monthrange(start.year, start.month)[1])):
                return "eredes_original_requested_month_invalid"
        elif "reference_period_semantics" in metadata:
            return "eredes_original_reference_semantics_unknown"
        if record["file_type"] == "metadata" and start != end:
            return "eredes_original_metadata_snapshot_invalid"
    except (KeyError, TypeError, ValueError, OverflowError):
        return "eredes_original_policy_input_invalid"
    return None
