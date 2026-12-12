"""Preserve readings and monthly power originals through ordinary portal UI.

No energy normalization: source request bounds identify the requested window,
not the presence, units, quality or completeness of its measurements.
"""

from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time
from zoneinfo import ZoneInfo

from energy.eredes.auth_probe import BASE
from energy.eredes.portal_exports import EDM, METADATA, START
from energy.eredes.session_reuse import inventory


def requested_period(request, today=None):
    """Reject unreviewed kinds, timestamps and any pre-ownership/future window."""
    today = today or datetime.now(ZoneInfo("Europe/Lisbon")).date()
    if not isinstance(request, dict) or request.get("request_type") not in {"1", "5"}:
        raise ValueError("unapproved_daily_request")
    values = []
    for key, clock in (("start_date", "00:00:00"), ("end_date", "23:59:59")):
        value = request.get(key)
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2} " + clock, value):
            raise ValueError("unreviewed_daily_timestamp")
        values.append(date.fromisoformat(value[:10]))
    start, end = values
    maximum = 60 if request["request_type"] == "1" else 366
    if not START <= start <= end <= today or (end - start).days > maximum:
        raise ValueError("daily_request_outside_authorized_period")
    return {"from": start.isoformat(), "through": end.isoformat()}


def collect(page, root, *, state_changed=None, maintain_layout=None):
    root.mkdir(mode=0o700, exist_ok=False)
    records = []
    report = {"source_json_count": 0, "excel_count": 0, "metadata_json_count": 0,
              "readings_json_count": 0, "monthly_power_json_count": 0,
              "out_of_scope_requests_blocked": 0}
    stage = "readings_navigation"
    readings_period = None

    def tick(milliseconds=500):
        page.wait_for_timeout(milliseconds)
        if maintain_layout:
            maintain_layout()

    def wait_for(predicate, seconds=60):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if predicate():
                return True
            tick()
        return False

    def save(content, original, source, kind, period, contract):
        if not content or len(content) > 64 * 1024 * 1024 or len(records) >= 12:
            raise ValueError("daily_original_limit")
        suffix = Path(original).suffix.lower()
        if suffix not in {".xlsx", ".json"}:
            raise ValueError("unapproved_original_format")
        local = f"original-{len(records):03d}{suffix}"
        (root / local).write_bytes(content)
        records.append({"local_file": local, "metadata": {
            "source": source, "file_type": kind,
            "extracted_at": datetime.now(timezone.utc).isoformat(),
            "reference_period": period, "sha256": hashlib.sha256(content).hexdigest(),
            "original_name": original, "contract_version": contract}})
        (root / "queue.json").write_text(json.dumps(records))

    def guard(route):
        # Never rewrite dates, security headers, tokens or access controls.
        # An out-of-scope ordinary data request is stopped before transmission.
        try:
            request = route.request.post_data_json
            if isinstance(request, dict) and request.get("request_type") in {"1", "5"}:
                requested_period(request)
        except Exception:
            report["out_of_scope_requests_blocked"] += 1
            route.abort()
            return
        route.continue_()

    def responded(response):
        nonlocal readings_period
        if response.url not in {EDM, METADATA} or response.status != 200:
            return
        try:
            raw = response.body()
            envelope = json.loads(raw).get("Body", {})
            result = envelope.get("Result")
            if envelope.get("Success") is not True or not isinstance(result, dict):
                return
            if response.url == METADATA:
                if (report["metadata_json_count"] or not isinstance(result.get("pointOfDelivery"), dict)
                        or not isinstance(result.get("contractData"), dict)):
                    return
                day = datetime.now(ZoneInfo("Europe/Lisbon")).date().isoformat()
                save(raw, "contract-metadata.json", METADATA, "metadata", {"from": day, "through": day},
                     "eredes.portal.contract-metadata/observed-2026-12-12")
                report["metadata_json_count"] += 1
                return
            request = response.request.post_data_json
            if not isinstance(request, dict) or request.get("request_type") not in {"1", "5"}:
                return
            period = requested_period(request)
            if not isinstance(result.get("utilitiesDevices"), list):
                report["source_envelope_changed"] = True
                return
            kind = "readings" if request["request_type"] == "1" else "monthly_power"
            save(raw, kind + "-response.json", EDM, kind, period,
                 "eredes.portal.edm.request-" + request["request_type"] + "/observed-2026-12-12")
            report["source_json_count"] += 1
            report[kind + "_json_count"] += 1
            report[kind + "_requested_period"] = period
            if kind == "readings":
                readings_period = period
        except Exception:
            report["capture_failed_private_details_suppressed"] = True

    def downloaded(download):
        try:
            if stage != "readings_export" or readings_period is None:
                raise ValueError("unconfirmed_download_period")
            path = root / "browser-download.xlsx"
            download.save_as(path)
            save(path.read_bytes(), download.suggested_filename, BASE + "/readings/history",
                 "readings", readings_period, "eredes.portal.readings-xlsx/observed-2026-12-12")
            report["excel_count"] += 1
        except Exception:
            report["download_capture_failed_private_details_suppressed"] = True

    page.route(EDM, guard)
    page.on("response", responded)
    page.on("download", downloaded)
    try:
        page.goto(BASE + "/readings/history", wait_until="domcontentloaded", timeout=45000)
        wait_for(lambda: report["readings_json_count"] > 0 or page.locator(
            "app-premises tbody tr:visible,app-premises dsm34-card:visible,"
            "app-history dsm34-datepicker:visible").count() > 0)
        reject = page.locator("#onetrust-reject-all-handler")
        if reject.is_visible():
            reject.click()
        rows = page.locator("app-premises tbody tr:visible")
        cards = page.locator("app-premises dsm34-card:visible")
        report["selectable_site_rows"], report["selectable_site_cards"] = rows.count(), cards.count()
        if rows.count() == 1:
            rows.click()
        elif cards.count() == 1:
            cards.click()
        elif not report["readings_json_count"]:
            report["site_selection_requires_review"] = True
        stage = "readings_response"
        if wait_for(lambda: report["readings_json_count"] > 0):
            stage = "readings_export"
            page.get_by_role("button", name=re.compile(r"^Exportar excel$", re.IGNORECASE)).click(timeout=15000)
            wait_for(lambda: report["excel_count"] > 0, 30)
        stage = "power_navigation"
        link = page.locator('a[href="/consumptions/history"]:visible')
        if link.count() == 1:
            link.click()
        else:
            page.goto(BASE + "/consumptions/history", wait_until="domcontentloaded", timeout=45000)
        tab = page.locator("dsm34-tab:visible").filter(has_text=re.compile(r"^\s*Potência máxima tomada mensal\s*$"))
        tab.wait_for(state="visible", timeout=45000)
        stage = "power_response"
        tab.click()
        wait_for(lambda: report["monthly_power_json_count"] > 0)
    except Exception:
        report.update(ui_failed_private_details_suppressed=True, ui=inventory(page))
    finally:
        page.unroute(EDM, guard)
        page.remove_listener("response", responded)
        page.remove_listener("download", downloaded)
    required = {"readings_json": report["readings_json_count"] > 0,
                "readings_excel": report["excel_count"] > 0,
                "monthly_power_json": report["monthly_power_json_count"] > 0}
    report.update(stage=stage, extracted_at=datetime.now(timezone.utc).isoformat(),
                  all_requested_exports_captured=all(required.values()),
                  missing_exports=[key for key, present in required.items() if not present],
                  measurement_coverage_validation="PENDING_PIF")
    (root / "report.json").write_text(json.dumps(report))
    if state_changed:
        state_changed("extraction_complete" if all(required.values()) else "extraction_partial")
    return report
