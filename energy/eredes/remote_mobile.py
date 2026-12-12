"""Phone entry UI; the energy portal retains the stock desktop browser identity."""

from pathlib import Path
import re


def entry_html(run_id=""):
    link = "https://github.com/PedroMglo/home-infrastructure/actions"
    if re.fullmatch(r"[0-9]+", run_id):
        link += "/runs/" + run_id
    return Path(__file__).with_name("mobile_entry.html").read_text().replace("RUN_URL", link)


def mobile_entry_smoke(playwright, environment, screenshot):
    """Synthetic phone renderer/touch test, not a portal or CAPTCHA interaction."""
    browser = playwright.chromium.launch(headless=True, channel="chromium", env=environment)
    try:
        context = browser.new_context(viewport={"width": 390, "height": 844},
                                      is_mobile=True, has_touch=True, locale="pt-PT")
        context.route("**/*", lambda route: route.abort())
        context.route("https://mobile.example/", lambda route: route.fulfill(
            content_type="text/html", body=entry_html()))
        context.route("https://mobile.example/status.json", lambda route: route.fulfill(
            content_type="application/json", body='{"phase":"readings_export"}'))
        page = context.new_page()
        page.goto("https://mobile.example/")
        page.get_by_text("A exportar o Excel das leituras.", exact=True).wait_for()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        button = page.get_by_role("link", name="Abrir navegador", exact=True)
        assert button.bounding_box()["height"] >= 48
        assert button.get_attribute("href") == "/vnc.html?resize=scale&autoconnect=1"
        page.locator("summary").tap()
        assert page.locator("details").get_attribute("open") is not None
        page.screenshot(path=str(screenshot), full_page=True)
    finally:
        browser.close()
