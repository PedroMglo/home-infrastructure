"""Archive requested calendar months through normal portal controls, no ingestion.

Validate request boundaries against the observed request-3 calendar contract.
Unknown periods, schemas and UI states fail closed, without private diagnostics.
"""

import calendar
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import time
from zoneinfo import ZoneInfo

from energy.eredes.auth_probe import BASE
from energy.eredes.session_reuse import inventory
from energy.eredes.browser_ui import PortalLoginRenewed

EDM = BASE + "/ms/reading/data-usage/edm/get"
METADATA = BASE + "/ms/masterdata/contract/get-contract-details"
START = date(2026, 10, 26)
MONTH_LABELS = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")


def wait_condition(predicate, tick, seconds=60):
    """UI timeouts exclude a bounded owner-security pause returned by tick."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        deadline += tick() or 0
        if predicate():
            return True
    return bool(predicate())


def month_period(month):
    start = date.fromisoformat(month + "-01")
    end = start.replace(day=calendar.monthrange(start.year, start.month)[1])
    return start, end


def requested_months(mode, today=None):
    today = today or datetime.now(ZoneInfo("Europe/Lisbon")).date()
    current = today.replace(day=1)
    reconcile = mode == "reconcile" or mode == "rolling" and today.day == 1
    if reconcile:
        # Revisit closed months on the first day; do not require a workbook
        # for a new month whose measurements may not have been published yet.
        first = max(START, today - timedelta(days=90)).replace(day=1)
        month = (current - timedelta(days=1)).replace(day=1)
        candidates = []
        while month >= first:
            if month >= START:  # October needs a partial official range export.
                candidates.append(month)
            month = (month - timedelta(days=1)).replace(day=1)
        if not candidates:
            raise ValueError("no_completed_full_ownership_month")
    elif mode == "rolling":
        first = max(START, today - timedelta(days=30)).replace(day=1)
        candidates = [current]
        while candidates[-1] > first:
            candidates.append((candidates[-1] - timedelta(days=1)).replace(day=1))
    elif mode == "current":
        candidates = [current]
    elif re.fullmatch(r"\d{4}-\d{2}", mode):
        candidates = [date.fromisoformat(mode + "-01")]
    else:
        raise ValueError("unknown_month_selection")
    if any(month < START or month > current for month in candidates):
        raise ValueError("partial_ownership_month_requires_official_date_range_export")
    return [month.strftime("%Y-%m") for month in candidates]


def navigate_calendar_year(page, year, tick):
    """Use the portal's reviewed Ant month-header controls, bounded and scoped.

    Public source: prefixCls=ant-picker-header; superPrevious/superNext change
    value by one year. Never click an unreviewed control or assign widget state.
    """
    for step in range(6):
        panel = page.locator(".ant-picker-month-panel:visible")
        if panel.count() != 1:
            return False
        header = panel.locator(".ant-picker-header-view")
        if header.count() != 1:
            return False
        value = header.inner_text().strip()
        if not re.fullmatch(r"\d{4}", value):
            return False
        if int(value) == year:
            return True
        if step == 5:
            return False
        direction = "prev" if int(value) > year else "next"
        button = panel.locator(".ant-picker-header-super-" + direction + "-btn:visible")
        if button.count() != 1 or not button.is_enabled():
            return False
        button.click(timeout=5000)
        tick()
    return False


def select_calendar_month(page, selected, tick):
    """Use the reviewed Ant controls or the observed current-year DSM picker."""
    if page.locator(".ant-picker-month-panel:visible").count() == 1:
        correct_year = navigate_calendar_year(page, selected.year, tick)
    else:
        year = [node for node in page.get_by_text(str(selected.year), exact=True).all() if node.is_visible()]
        correct_year = len(year) == 1 and selected.year == datetime.now(ZoneInfo("Europe/Lisbon")).year
    if not correct_year:
        raise ValueError("calendar_year_navigation_requires_review")
    options = [node for node in page.get_by_text(MONTH_LABELS[selected.month - 1], exact=True).all()
               if node.is_visible()]
    if len(options) != 1:
        raise ValueError("calendar_month_control_requires_review")
    options[0].click()


def calendar_smoke(page):
    """Offline year boundary, not a future request to the energy provider."""
    page.set_content('''<span>2026</span><div class="ant-picker-month-panel"><div class="ant-picker-header">
      <button class="ant-picker-header-super-prev-btn" onclick="document.querySelector('#year').textContent=2026;
        document.body.dataset.clicks=Number(document.body.dataset.clicks||0)+1">Previous year fixture</button>
      <span class="ant-picker-header-view" id="year">2027</span></div></div>''')
    assert navigate_calendar_year(page, 2026, lambda: page.wait_for_timeout(20))
    assert page.locator("body").get_attribute("data-clicks") == "1"
    assert navigate_calendar_year(page, 2026, lambda: page.wait_for_timeout(20))
    assert page.locator("body").get_attribute("data-clicks") == "1"
    # Unknown controls fail closed, with no widget-state assignments.
    page.set_content('<div class="ant-picker-month-panel"><div class="ant-picker-header-view">2027</div></div>')
    assert not navigate_calendar_year(page, 2026, lambda: None)
    # The live DSM power picker does not expose an Ant month panel. The
    # current-year header and unique visible month still permit ordinary clicks.
    year = datetime.now(ZoneInfo("Europe/Lisbon")).year
    page.set_content(f'<header>{year}</header><button onclick="document.body.dataset.month=11">nov</button>')
    select_calendar_month(page, date(year, 11, 1), lambda: None)
    assert page.locator("body").get_attribute("data-month") == "11"
    page.set_content(f'<header>{year - 1}</header><button>nov</button>')
    try:
        select_calendar_month(page, date(year - 1, 11, 1), lambda: None)
    except ValueError as exc:
        assert str(exc) == "calendar_year_navigation_requires_review"
    else:
        raise AssertionError("unknown DSM year navigation must remain closed")


def observed_month(request, month):
    start, end = month_period(month)
    return (isinstance(request, dict) and request.get("request_type") == "3"
            and request.get("start_date") == start.isoformat() + " 00:15:00"
            and request.get("end_date") == (end + timedelta(days=1)).isoformat() + " 00:00:00")


def observed_november(request):
    return observed_month(request, "2026-11")


def collect_month(page, root, month, *, state_changed=None, maintain_layout=None, allow_manual=True):
    root.mkdir(mode=0o700, exist_ok=False)
    start, end = month_period(month)
    period = {"from": start.isoformat(), "through": end.isoformat()}
    records = []
    report = {"export_status": "not_started", "source_json_count": 0, "excel_count": 0,
              "metadata_json_count": 0, "month": month}
    stage = "history_navigation"

    def tick(milliseconds=500):
        page.wait_for_timeout(milliseconds)
        if maintain_layout:
            started = time.monotonic()
            maintain_layout()
            return time.monotonic() - started
        return 0

    def stop(status):
        report.update(export_status=status, stage=stage, ui=inventory(page))
        return report

    def save(content, original, source, contract, *, kind="load_profile"):
        if not content or len(content) > 64 * 1024 * 1024:
            raise ValueError("original_size_limit")
        suffix = Path(original).suffix.lower()
        if suffix not in {".xlsx", ".json"}:
            raise ValueError("unapproved_original_format")
        local = f"original-{len(records):03d}{suffix}"
        (root / local).write_bytes(content)
        extracted = datetime.now(timezone.utc)
        snapshot_day = extracted.astimezone(ZoneInfo("Europe/Lisbon")).date().isoformat()
        metadata = {"source": source, "file_type": kind,
                    "extracted_at": extracted.isoformat(),
                    "reference_period": period if kind == "load_profile" else
                        {"from": snapshot_day, "through": snapshot_day},
                    "sha256": hashlib.sha256(content).hexdigest(),
                    "original_name": original, "contract_version": contract}
        if kind == "load_profile":
            metadata["reference_period_semantics"] = "source_requested_calendar_month"
        records.append({"local_file": local, "metadata": metadata})
        (root / "queue.json").write_text(json.dumps(records))

    def response_received(response):
        if response.url == METADATA and response.status == 200:
            try:
                raw = response.body()
                envelope = json.loads(raw).get("Body", {})
                result = envelope.get("Result")
                if (envelope.get("Success") is True and isinstance(result, dict)
                        and isinstance(result.get("pointOfDelivery"), dict)
                        and isinstance(result.get("contractData"), dict)):
                    save(raw, "contract-metadata.json", METADATA,
                         "eredes.portal.contract-metadata/observed-2026-12-12", kind="metadata")
                    report["metadata_json_count"] += 1
            except Exception:
                report["metadata_status"] = "capture_failed_private_details_suppressed"
            return
        if response.url != EDM:
            return
        report["last_edm_http_status"] = response.status
        try:
            request = response.request.post_data_json
            if isinstance(request, dict):
                # Date/type diagnostics only; never identifiers or headers.
                public = {}
                for key in ("start_date", "end_date"):
                    value = request.get(key)
                    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}(?: \d{2}:\d{2}:\d{2})?", value):
                        public[key] = value
                if request.get("request_type") in {"1", "2", "3", "4", "5", "6", "7", "8"}:
                    public["request_type"] = request["request_type"]
                report["last_edm_request_period"] = public
            if not observed_month(request, month) or response.status != 200:
                return
            raw = response.body()
            data = json.loads(raw)
            body = data.get("Body") if isinstance(data, dict) else None
            if (not isinstance(body, dict) or body.get("Success") is not True
                    or not isinstance(body.get("Result"), dict)
                    or not isinstance(body["Result"].get("utilitiesDevices"), list)):
                report["export_status"] = "source_envelope_not_accepted"
                return
            save(raw, "edm-response.json", EDM, "eredes.portal.edm.calendar-month/1")
            report["source_json_count"] += 1
        except Exception:
            report["export_status"] = "source_capture_failed_private_details_suppressed"

    def downloaded(download):
        try:
            if not report["source_json_count"]:
                raise ValueError("download_period_not_confirmed")
            path = root / "browser-download.xlsx"
            download.save_as(path)
            save(path.read_bytes(), download.suggested_filename, BASE + "/consumptions/history",
                 "eredes.portal.chart-xlsx/observed-2026-12-11")
            report["excel_count"] += 1
        except Exception:
            report["export_status"] = "download_capture_failed_private_details_suppressed"

    page.on("response", response_received)
    page.on("download", downloaded)
    try:
        for attempt in range(3):
            try:
                report["stage"] = "history_navigation"
                existing = page.locator("app-consumptions-filters:visible").count() == 1
                if not existing:
                    history = page.locator('a[href="/consumptions/history"]:visible')
                    if (history.count() == 1 and not page.get_by_role(
                            "heading", name="Validação de Segurança").is_visible()):
                        history.click()
                    else:
                        page.goto(BASE + "/consumptions/history", wait_until="domcontentloaded", timeout=45000)
                stage = "site_loading"
                deadline = time.monotonic() + 60
                while time.monotonic() < deadline:
                    if page.get_by_text("Validação de Segurança", exact=True).is_visible():
                        deadline += tick()
                        continue
                    if (page.locator("app-premises tbody tr:visible,app-premises dsm34-card:visible,"
                                     "app-consumptions-filters:visible").count()):
                        break
                    deadline += tick()
                reject = page.locator("#onetrust-reject-all-handler")
                if reject.is_visible():
                    reject.click()
                rows = page.locator("app-premises tbody tr:visible")
                cards = page.locator("app-premises dsm34-card:visible")
                report["selectable_site_rows"] = rows.count()
                report["selectable_site_cards"] = cards.count()
                report["site_widget_count"] = page.locator("app-premises").count()
                report["loading_indicator_count"] = page.locator("dsm34-loader:visible").count()
                report["stage"] = "site_selection"
                stage = "site_selection"
                if rows.count() == 1:
                    rows.click()
                elif cards.count() == 1:
                    cards.click()
                elif page.locator("app-consumptions-filters:visible").count() != 1:
                    return stop("site_selection_requires_owner")
                calendar = page.locator("app-consumptions-filters dsm34-datepicker:visible")
                report["stage"] = "calendar"
                stage = "calendar"
                if not wait_condition(lambda: calendar.is_visible(), tick, 45):
                    return stop("calendar_not_ready")
                if not existing:
                    deadline = time.monotonic() + 60
                    while time.monotonic() < deadline and "last_edm_http_status" not in report:
                        deadline += tick()
                    tick()
                if not report["source_json_count"]:
                    calendar.click()
                    tick()
                    year = [node for node in page.get_by_text(str(start.year), exact=True).all() if node.is_visible()]
                    known_panel = page.locator(".ant-picker-month-panel:visible").count() == 1
                    if known_panel:
                        correct_year = navigate_calendar_year(page, start.year, tick)
                    else:
                        correct_year = len(year) == 1 and start.year == datetime.now(ZoneInfo("Europe/Lisbon")).year
                    if not correct_year:
                        return stop("calendar_year_navigation_requires_review")
                    options = [node for node in page.get_by_text(MONTH_LABELS[start.month - 1], exact=True).all()
                               if node.is_visible()]
                    report["month_options"] = len(options)
                    if len(options) != 1:
                        return stop("month_control_requires_review")
                    options[0].click()
                report["stage"] = "month_response"
                stage = "month_response"
                deadline = time.monotonic() + 60
                while time.monotonic() < deadline and not report["source_json_count"]:
                    deadline += tick()
                if not report["source_json_count"]:
                    return stop("requested_source_response_not_confirmed")
                export = page.get_by_role("button", name=re.compile(r"^Exportar excel$", re.IGNORECASE))
                report["stage"] = "export_control"
                stage = "export_control"
                tick(0)
                export.click(timeout=15000)
                tick(1000)
                if not report["excel_count"]:
                    confirm = page.get_by_role("button", name="Exportar", exact=True)
                    if confirm.count() == 1 and confirm.is_visible():
                        tick(0)
                        confirm.click()
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline and not report["excel_count"]:
                    deadline += tick()
                report["export_status"] = "originals_captured" if report["excel_count"] else "excel_download_not_confirmed"
                return report
            except PortalLoginRenewed:
                report["reauthentication_navigation_restarts"] = attempt + 1
                for key in ("source_json_count", "excel_count", "metadata_json_count"):
                    report[key] = 0
                if attempt == 2:
                    raise
    except Exception:
        report.update(export_status="export_ui_failed_private_details_suppressed", stage=stage, ui=inventory(page))
        return report
    finally:
        if not report["excel_count"] and allow_manual:
            if state_changed:
                state_changed("manual_export_assistance_required")
            # Only an unresolved export keeps the browser open for assistance.
            # The phone is a display; disconnecting it never cancels this job.
            print(json.dumps({"status": "manual_export_assistance_required", "maximum_wait_seconds": 180,
                              "stage": stage}), flush=True)
            deadline = time.monotonic() + 180
            while time.monotonic() < deadline and not report["excel_count"]:
                tick()
            if report["excel_count"]:
                report["export_status"] = "originals_captured_with_owner_assistance"
        page.remove_listener("response", response_received)
        page.remove_listener("download", downloaded)



def collect(page, root, *, state_changed=None, maintain_layout=None, allow_manual=True):
    root.mkdir(mode=0o700, exist_ok=False)
    mode = os.environ.get("EREDES_PERIOD", "2026-11")
    today = datetime.now(ZoneInfo("Europe/Lisbon")).date()
    months = requested_months(mode, today)
    reconciliation = mode == "reconcile" or mode == "rolling" and today.day == 1
    queue = []
    reports = []
    for month in months:
        if state_changed:
            state_changed("extracting")
        directory = root / month
        report = collect_month(page, directory, month, state_changed=state_changed,
                               maintain_layout=maintain_layout, allow_manual=allow_manual)
        reports.append(report)
        path = directory / "queue.json"
        if path.exists():
            for record in json.loads(path.read_text()):
                queue.append({**record, "local_file": month + "/" + record["local_file"]})
            (root / "queue.json").write_text(json.dumps(queue))
    summary = {"months": reports, "requested_months": months,
               "collection_policy": "closed_calendar_months_90_days" if reconciliation else mode,
               "ownership_start": START.isoformat(),
               "partial_ownership_month_backfill": "REQUIRES_OFFICIAL_RANGE_EXPORT",
               "extracted_at": datetime.now(timezone.utc).isoformat(),
               "source_json_count": sum(r["source_json_count"] for r in reports),
               "excel_count": sum(r["excel_count"] for r in reports),
               "metadata_json_count": sum(r["metadata_json_count"] for r in reports),
               "all_requested_exports_captured": all(r["excel_count"] > 0 for r in reports),
               "missing_exports": [r["month"] for r in reports if not r["excel_count"]],
               "measurement_coverage_validation": "PENDING_PIF"}
    (root / "report.json").write_text(json.dumps(summary))
    return summary
