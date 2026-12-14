"""One fresh, normal browser login. Stop on interactive security challenges.

No stealth, CAPTCHA interaction, forged headers, session import, tracing,
screenshots, cookie export, credential retry or energy extraction is used.
Only fixed status codes and non-identifying lifetime metadata are printed.
"""

import base64
from datetime import datetime, timezone
import json
import os
from urllib.parse import urlsplit

BASE = "https://balcaodigital.e-redes.pt"


def signin_result(status, recaptcha, body):
    if recaptcha and status == 403:
        return "manual_security_challenge_required"
    if status == 429:
        return "rate_limited_no_retry"
    if status == 401:
        return "credentials_rejected_no_retry"
    if status >= 500:
        return "upstream_unavailable"
    if status != 200:
        return "login_access_denied_or_unknown"
    envelope = body.get("Body") if isinstance(body, dict) else None
    if isinstance(envelope, dict) and envelope.get("Success") is True:
        return "signin_accepted"
    return "credentials_rejected_or_additional_step"


def timing(cookies):
    for cookie in cookies:
        if cookie.get("name") != "aat":
            continue
        try:
            parts = cookie["value"].split(".")
            if len(parts) != 3 or len(parts[1]) > 16384:
                continue
            data = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
            issued, expires = data.get("iat"), data.get("exp")
            if type(issued) is int and type(expires) is int and 0 < expires - issued <= 86400:
                return {"unverified_jwt_lifetime_seconds": expires - issued,
                        "unverified_jwt_expires_at": datetime.fromtimestamp(expires, timezone.utc).isoformat()}
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
            continue
    return {"unverified_jwt_lifetime_seconds": None}


def probe(username, password):
    from playwright.sync_api import Error, TimeoutError, sync_playwright

    report = {"test": "fresh_standard_chromium_login", "fresh_context": True,
              "session_imported": False, "credential_submissions": 0}
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, channel="chromium",
                env={key: value for key, value in os.environ.items()
                     if key not in {"EREDES_USERNAME", "EREDES_PASSWORD"}})
            try:
                context = browser.new_context(locale="pt-PT", timezone_id="Europe/Lisbon")
                page = context.new_page()
                def submitted(request):
                    if request.method == "POST" and is_signin_url(request.url):
                        report["credential_submissions"] += 1
                page.on("request", submitted)
                page.set_default_timeout(20000)
                page.goto(BASE + "/login/residential", wait_until="domcontentloaded", timeout=45000)
                reject = page.locator("#onetrust-reject-all-handler")
                if reject.is_visible():
                    reject.click()
                if page.get_by_role("heading", name="Validação de Segurança").is_visible():
                    return {**report, "status": "manual_security_challenge_required"}
                # Exact input attributes verified in the portal's current login
                # form. A changed form fails rather than guessing another field.
                page.locator('input#username[aria-label="username"]').fill(username)
                page.locator('input#password[aria-label="password"]').fill(password)
                def signin(response):
                    return is_signin_url(response.url)
                try:
                    with page.expect_response(signin, timeout=90000) as captured:
                        page.locator("button#submit").click()
                    response = captured.value
                except TimeoutError:
                    challenged = page.get_by_role("heading", name="Validação de Segurança").is_visible()
                    return {**report, "status": "manual_security_challenge_required" if challenged else "login_response_timeout"}
                report["signin_http_status"] = response.status
                recaptcha = "recaptcha" in response.headers
                try:
                    body = response.json()
                except (Error, ValueError):
                    body = None
                result = signin_result(response.status, recaptcha, body)
                if result != "signin_accepted":
                    return {**report, "status": result}
                session = context.request.get(BASE + "/session", timeout=20000)
                session_body = session.json() if session.status == 200 else None
                active = isinstance(session_body, dict) and session_body.get("token") is True
                return {**report, "status": "authenticated" if active else "session_not_confirmed",
                        "session_http_status": session.status, "session_authenticated": active,
                        **timing(context.cookies([BASE]))}
            finally:
                browser.close()
    except TimeoutError:
        return {**report, "status": "login_form_or_network_timeout"}
    except Error:
        return {**report, "status": "browser_or_login_form_failed"}


def is_signin_url(value):
    url = urlsplit(value)
    return (url.scheme == "https" and url.netloc == "balcaodigital.e-redes.pt"
            and url.path == "/ms/auth/auth/signin")


def main():
    username, password = os.environ.get("EREDES_USERNAME"), os.environ.get("EREDES_PASSWORD")
    if not username or not password:
        print(json.dumps({"status": "missing_github_secrets", "credential_submissions": 0}))
        raise SystemExit(2)
    try:
        report = probe(username, password)
    except Exception:
        # Never expose Playwright call logs, request bodies, DOM text or values.
        report = {"status": "auth_probe_failed_private_details_suppressed"}
    print(json.dumps(report))
    raise SystemExit(0 if report["status"] == "authenticated" else 1)


if __name__ == "__main__":
    main()
