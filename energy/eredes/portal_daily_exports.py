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
from urllib.parse import urlsplit

from energy.eredes.auth_probe import BASE
from energy.eredes.browser_ui import PortalLoginRenewed
from energy.eredes.portal_exports import EDM, METADATA, START, select_calendar_month, requested_months, wait_condition
from energy.eredes.session_reuse import inventory
from energy.eredes.transport import POWER_WINDOW_SEMANTICS, power_window_end


def supported_result(kind, result):
    """Observed portal adapters use different envelopes for the two datasets."""
    if kind == "readings":
        return isinstance(result, list) and all(isinstance(item, dict) for item in result)
    return (kind == "monthly_power" and isinstance(result, dict)
            and isinstance(result.get("utilitiesDevices"), list))


def select_single_site(page, ready_selector, wait):
    """Each history route has its own installation selection after navigation."""
    ready = page.locator(ready_selector)
    rows = page.locator("app-premises tbody tr:visible")
    cards = page.locator("app-premises dsm34-card:visible")
    if not wait(lambda: ready.count() > 0 or rows.count() > 0 or cards.count() > 0):
        raise ValueError("daily_site_loading_timeout")
    counts = {"rows": rows.count(), "cards": cards.count()}
    if ready.count() > 0:
        return counts
    for _ in range(2):
        if rows.count() == 1:
            rows.click()
        elif cards.count() == 1:
            cards.click()
        else:
            raise ValueError("daily_site_selection_ambiguous")
        if wait(lambda: ready.count() > 0):
            return counts
    raise ValueError("daily_site_selection_not_confirmed")


def smoke_site_navigation(page):
    """Two independent synthetic history routes; no portal or provider traffic."""
    page.route("**/*", lambda route: route.abort())
    def wait(predicate):
        for _ in range(10):
            if predicate():
                return True
            page.wait_for_timeout(50)
        return False
    for ready in ("app-readings", "app-consumptions-filters"):
        page.set_content('<app-premises><dsm34-card style="display:block;padding:20px" '
                         'onclick="this.parentElement.outerHTML=\'<'+ready+'>Ready</'+ready+'>\'">'
                         'Synthetic installation</dsm34-card></app-premises>')
        assert select_single_site(page, ready + ":visible", wait) == {"rows": 0, "cards": 1}
        assert page.locator(ready + ":visible").count() == 1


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
    future_power = request["request_type"] == "5" and end == power_window_end(start)
    if (not START <= start <= end or start > today or (end > today and not future_power)
            or request["request_type"] == "5" and (end - start).days > 366):
        raise ValueError("daily_request_outside_authorized_period")
    # Cumulative readings may request all owned history. A fixed 60-day span
    # would stop working as the installation ages; capture byte limits still apply.
    return {"from": start.isoformat(), "through": end.isoformat()}


def required_exports(report, include_power=False):
    required = {"readings_json": report.get("readings_json_count", 0) > 0,
                "readings_excel": report.get("excel_count", 0) > 0}
    if include_power:
        required["monthly_power_json"] = report.get("monthly_power_json_count", 0) > 0
    return required


def collect(page, root, *, state_changed=None, maintain_layout=None, include_power=False):
    root.mkdir(mode=0o700, exist_ok=False)
    records = []
    report = {"source_json_count": 0, "excel_count": 0, "metadata_json_count": 0,
              "readings_json_count": 0, "monthly_power_json_count": 0,
              "out_of_scope_requests_blocked": 0,
              "monthly_power_probe_requested": include_power}
    stage = "readings_navigation"
    readings_period = None

    def set_stage(value):
        nonlocal stage
        stage = value
        if state_changed:
            state_changed(value)

    def tick(milliseconds=500):
        page.wait_for_timeout(milliseconds)
        if maintain_layout:
            started = time.monotonic()
            maintain_layout()
            return time.monotonic() - started
        return 0

    def wait_for(predicate, seconds=60):
        return wait_condition(predicate, tick, seconds)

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
        if kind == "monthly_power":
            records[-1]["metadata"]["reference_period_semantics"] = POWER_WINDOW_SEMANTICS
        (root / "queue.json").write_text(json.dumps(records))

    def guard(route):
        # Never rewrite dates, security headers, tokens or access controls.
        # An out-of-scope ordinary data request is stopped before transmission.
        try:
            request = route.request.post_data_json
            if isinstance(request, dict) and request.get("request_type") == "5" and not include_power:
                report["out_of_scope_requests_blocked"] += 1
                route.abort()
                return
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
            if envelope.get("Success") is not True:
                return
            if response.url == METADATA:
                if (report["metadata_json_count"] or not isinstance(result, dict)
                        or not isinstance(result.get("pointOfDelivery"), dict)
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
            kind = "readings" if request["request_type"] == "1" else "monthly_power"
            report.setdefault("source_http_status", {})[kind] = response.status
            if not supported_result(kind, result):
                report["source_envelope_changed"] = True
                return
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
        for attempt in range(3):
            try:
                set_stage("readings_navigation")
                if urlsplit(page.url).path != "/readings/history":
                    history = page.locator('a[href="/readings/history"]:visible')
                    if (history.count() == 1 and not page.get_by_role(
                            "heading", name="Validação de Segurança").is_visible()):
                        history.click()
                    else:
                        page.goto(BASE + "/readings/history", wait_until="domcontentloaded", timeout=45000)
                reject = page.locator("#onetrust-reject-all-handler")
                if reject.is_visible():
                    reject.click()
                set_stage("readings_site_selection")
                selected = select_single_site(page, "app-readings dsm34-datepicker:visible", wait_for)
                report["selectable_site_rows"], report["selectable_site_cards"] = selected["rows"], selected["cards"]
                set_stage("readings_response")
                if wait_for(lambda: report["readings_json_count"] > 0):
                    set_stage("readings_export")
                    page.get_by_role("button", name=re.compile(r"^Exportar excel$", re.IGNORECASE)).click(timeout=15000)
                    wait_for(lambda: report["excel_count"] > 0, 30)
                if not include_power:
                    break
                set_stage("power_navigation")
                link = page.locator('a[href="/consumptions/history"]:visible')
                if link.count() == 1:
                    link.click()
                else:
                    page.goto(BASE + "/consumptions/history", wait_until="domcontentloaded", timeout=45000)
                set_stage("power_site_selection")
                selected = select_single_site(page, "app-consumptions-filters:visible", wait_for)
                report["power_site_rows"], report["power_site_cards"] = selected["rows"], selected["cards"]
                tab = page.locator("dsm34-tab:visible").filter(has_text=re.compile(r"^\s*Potência máxima tomada mensal\s*$"))
                tab.wait_for(state="visible", timeout=45000)
                set_stage("power_response")
                tab.click()
                set_stage("power_period_selection")
                # The portal's public MonthlyPower component always requests six
                # months. Select the earliest closed month in the reconciliation window
                # through its normal calendar, rather than its pre-ownership default.
                month = requested_months("reconcile")[-1]
                selected_month = date.fromisoformat(month + "-01")
                calendar = page.locator("app-monthly-power-filters dsm34-datepicker:visible")
                if not wait_for(lambda: calendar.is_visible(), 45):
                    raise ValueError("power_calendar_not_ready")
                wait_for(lambda: calendar.locator("input:visible").count() != 1
                         or calendar.locator("input:visible").is_enabled(), 15)
                calendar.click()
                tick()
                select_calendar_month(page, selected_month, tick)
                report["power_filter_month"] = month
                set_stage("power_response")
                wait_for(lambda: report["monthly_power_json_count"] > 0)
                break
            except PortalLoginRenewed:
                report["reauthentication_navigation_restarts"] = attempt + 1
                for key in ("source_json_count", "excel_count", "metadata_json_count", "readings_json_count", "monthly_power_json_count"):
                    report[key] = 0
                readings_period = None
                if attempt == 2:
                    raise
    except Exception as exc:
        reviewed = {"calendar_year_navigation_requires_review", "calendar_month_control_requires_review",
                    "power_calendar_not_ready", "daily_site_loading_timeout", "daily_site_selection_ambiguous",
                    "daily_site_selection_not_confirmed"}
        report["ui_failure_code"] = str(exc) if isinstance(exc, ValueError) and str(exc) in reviewed else "unclassified_ui_failure"
        report.update(ui_failed_private_details_suppressed=True, ui=inventory(page))
    finally:
        page.unroute(EDM, guard)
        page.remove_listener("response", responded)
        page.remove_listener("download", downloaded)
    required = required_exports(report, include_power)
    report.update(stage=stage, extracted_at=datetime.now(timezone.utc).isoformat(),
                  all_requested_exports_captured=all(required.values()),
                  missing_exports=[key for key, present in required.items() if not present],
                  measurement_coverage_validation="PENDING_PIF")
    (root / "report.json").write_text(json.dumps(report))
    if state_changed:
        state_changed("extraction_complete" if all(required.values()) else "extraction_partial")
    return report
