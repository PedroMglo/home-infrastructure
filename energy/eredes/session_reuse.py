"""Controlled reuse of the owner's authorized portal cookie on a fresh runner.

No password, challenge interaction, raw DOM, headers or personal values in logs.
Only reviewed static UI labels and control names cross the diagnostic boundary.
"""

import json
import os
from pathlib import Path
import re
import time
from urllib.parse import urlsplit

from energy.eredes.auth_cache import trusted_context
from energy.eredes.auth_probe import BASE, timing
from energy.eredes.remote_login import service_environment

LABELS = ("Histórico de Consumos", "Histórico de Leituras", "Consumos", "Leituras",
          "Potências", "Potências mensais", "Exportar excel", "Exportar Excel", "Exportar",
          "Consultar", "Ver histórico", "Novembro", "Dezembro", "2026", "Mensal", "Diário",
          "Produção, consumos e potências", "Validação de Segurança")
LABELS += ("nov", "nov.", "NOV", "NOV.", "novembro", "Consultar histórico", "Período",
           "Escolher uma data até um ano", "Exportação diagrama atual", "Potência máxima tomada mensal")
ATTRIBUTES = {"id", "type", "role", "formcontrolname", "placeholder"}
STATIC_VALUE = re.compile(r"(?:text|search|radio|checkbox|button|submit|combobox|textbox|"
                          r"period|date|range|month|year|startDate|endDate|equipment|meterReader|"
                          r"indicator|calendar|Pesquisar|Selecione|Selecione a data)")
ROUTES = {"/home", "/home/consumptions", "/consumptions/history", "/readings/history", "/premises/detail"}
ROUTES |= {"/home/readings", "/login", "/login/residential"}


def inventory(page):
    labels = {label: page.get_by_text(label, exact=True).count() for label in LABELS}
    controls = []
    for node in page.locator("input,select,dsm34-select,dsm34-tree-select").all()[:40]:
        attributes = {key: value for key in ATTRIBUTES
                      if (value := node.get_attribute(key)) and STATIC_VALUE.fullmatch(value)}
        controls.append({"tag": node.evaluate("e => e.tagName.toLowerCase()"), **attributes})
    parsed = urlsplit(page.url)
    return {"route": parsed.path if parsed.path in ROUTES else "other_route",
            "static_labels": {k: v for k, v in labels.items() if v}, "controls": controls}


def probe(path):
    from playwright.sync_api import sync_playwright

    portal = json.loads(path.read_text())
    report = {"test": "authorized_session_reuse", "credential_submissions": 0,
              "profile_response_confirmed": False, "status": "session_not_confirmed",
              "headed_chromium": True}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False, channel="chromium", env=service_environment())
        try:
            context = browser.new_context(locale="pt-PT", timezone_id="Europe/Lisbon",
                                          viewport={"width": 1280, "height": 800})
            context.add_cookies(portal["cookies"])
            page = context.new_page()
            def observed(response):
                if response.url != BASE + "/ms/auth/user/get" or response.status != 200:
                    return
                try:
                    data = response.json()
                    body = data.get("Body") if isinstance(data, dict) else None
                    if isinstance(body, dict) and body.get("Success") is True and body.get("Result"):
                        report["profile_response_confirmed"] = True
                except Exception:
                    pass
            page.on("response", observed)
            page.goto(BASE + "/home/consumptions", wait_until="domcontentloaded", timeout=45000)
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline and not report["profile_response_confirmed"]:
                page.wait_for_timeout(500)
            if not report["profile_response_confirmed"]:
                return {**report, "ui": inventory(page)}
            report.update(status="authenticated", **timing(context.cookies([BASE])))
            page.wait_for_timeout(3000)
            report["landing_ui"] = inventory(page)
            links = page.locator('a[href*="/consumptions/history"]')
            report["consumption_history_links"] = links.count()
            if links.count() == 1:
                href = links.get_attribute("href")
                parsed = urlsplit(href)
                if parsed.path == "/consumptions/history" and parsed.netloc in {"", "balcaodigital.e-redes.pt"}:
                    page.goto(BASE + href if not parsed.netloc else href,
                              wait_until="domcontentloaded", timeout=45000)
            else:
                page.goto(BASE + "/consumptions/history", wait_until="domcontentloaded", timeout=45000)
            page.wait_for_timeout(8000)
            report["history_ui"] = inventory(page)
            return report
        finally:
            browser.close()


def main():
    os.umask(0o077)
    try:
        trusted_context()
        if os.environ.get("GITHUB_REF_NAME") != "dev":
            raise ValueError("unapproved_branch")
        path = Path(os.environ["RUNNER_TEMP"]) / "eredes-interactive-restore/portal-session.json"
        report = probe(path)
    except Exception:
        raise SystemExit("session_reuse_failed_private_details_suppressed") from None
    print(json.dumps(report), flush=True)
    raise SystemExit(0 if report["status"] == "authenticated" else 1)


if __name__ == "__main__":
    main()
