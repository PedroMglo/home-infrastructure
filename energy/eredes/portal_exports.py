"""Exploratory November export through normal portal controls, no ingestion.

Capture originals only for the already observed request-3 November contract.
Unknown periods, schemas and UI states fail closed, without private diagnostics.
"""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time

from energy.eredes.auth_probe import BASE
from energy.eredes.session_reuse import inventory

EDM = BASE + "/ms/reading/data-usage/edm/get"
PERIOD = {"from": "2026-11-01", "through": "2026-11-30"}


def observed_november(request):
    return (isinstance(request, dict) and request.get("request_type") == "3"
            and request.get("start_date") == "2026-11-01 00:15:00"
            and request.get("end_date") == "2026-12-01 00:00:00")


def collect(page, root, *, state_changed=None):
    root.mkdir(mode=0o700, exist_ok=False)
    records = []
    report = {"export_status": "not_started", "source_json_count": 0, "excel_count": 0}
    stage = "history_navigation"

    def stop(status):
        report.update(export_status=status, stage=stage, ui=inventory(page))
        return report

    def save(content, original, source, contract):
        if not content or len(content) > 64 * 1024 * 1024:
            raise ValueError("original_size_limit")
        suffix = Path(original).suffix.lower()
        if suffix not in {".xlsx", ".json"}:
            raise ValueError("unapproved_original_format")
        local = f"original-{len(records):03d}{suffix}"
        (root / local).write_bytes(content)
        metadata = {"source": source, "file_type": "load_profile",
                    "extracted_at": datetime.now(timezone.utc).isoformat(),
                    "reference_period": PERIOD, "sha256": hashlib.sha256(content).hexdigest(),
                    "original_name": original, "contract_version": contract}
        records.append({"local_file": local, "metadata": metadata})
        (root / "queue.json").write_text(json.dumps(records))

    def response_received(response):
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
            if not observed_november(request) or response.status != 200:
                return
            raw = response.body()
            data = json.loads(raw)
            body = data.get("Body") if isinstance(data, dict) else None
            if (not isinstance(body, dict) or body.get("Success") is not True
                    or not isinstance(body.get("Result"), dict)
                    or not isinstance(body["Result"].get("utilitiesDevices"), list)):
                report["export_status"] = "source_envelope_not_accepted"
                return
            save(raw, "edm-response.json", EDM, "eredes.portal.edm.request-3/observed-2026-12-11")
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
        report["stage"] = "history_navigation"
        history = page.locator('a[href="/consumptions/history"]:visible')
        if history.count() == 1:
            history.click()
        else:
            page.goto(BASE + "/consumptions/history", wait_until="domcontentloaded", timeout=45000)
        stage = "site_loading"
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            if (page.locator("app-premises tbody tr:visible,app-premises dsm34-card:visible,"
                             "app-consumptions-filters:visible").count()
                    or page.get_by_text("Validação de Segurança", exact=True).is_visible()):
                break
            page.wait_for_timeout(500)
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
        calendar.wait_for(state="visible", timeout=45000)
        page.wait_for_timeout(3000)
        calendar.click()
        page.wait_for_timeout(500)
        # Exact text normalizes the source template's surrounding whitespace;
        # the previous anchored regex did not match the observed "nov" cell.
        november = [node for node in page.get_by_text("nov", exact=True).all()
                    if node.is_visible()]
        report["november_month_options"] = len(november)
        if len(november) != 1:
            return stop("month_control_requires_review")
        november[0].click()
        report["stage"] = "november_response"
        stage = "november_response"
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline and not report["source_json_count"]:
            page.wait_for_timeout(500)
        if not report["source_json_count"]:
            return stop("november_source_response_not_confirmed")
        export = page.get_by_role("button", name=re.compile(r"^Exportar excel$", re.IGNORECASE))
        report["stage"] = "export_control"
        stage = "export_control"
        export.click(timeout=15000)
        page.wait_for_timeout(1000)
        if not report["excel_count"]:
            if state_changed:
                state_changed("manual_export_assistance_required")
            confirm = page.get_by_role("button", name="Exportar", exact=True)
            if confirm.count() == 1 and confirm.is_visible():
                confirm.click()
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline and not report["excel_count"]:
            page.wait_for_timeout(500)
        report["export_status"] = "originals_captured" if report["excel_count"] else "excel_download_not_confirmed"
        return report
    except Exception:
        report.update(export_status="export_ui_failed_private_details_suppressed", stage=stage, ui=inventory(page))
        return report
    finally:
        if not report["excel_count"]:
            # Only an unresolved export keeps the browser open for assistance.
            # The phone is a display; disconnecting it never cancels this job.
            print(json.dumps({"status": "manual_export_assistance_required", "maximum_wait_seconds": 180,
                              "stage": stage}), flush=True)
            deadline = time.monotonic() + 180
            while time.monotonic() < deadline and not report["excel_count"]:
                page.wait_for_timeout(500)
            if report["excel_count"]:
                report["export_status"] = "originals_captured_with_owner_assistance"
        page.remove_listener("response", response_received)
        page.remove_listener("download", downloaded)

