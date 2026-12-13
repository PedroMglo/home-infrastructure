"""Bounded human login in a headed cloud browser through private Tailscale Serve.

No credentials, screenshots or energy values are logged. Only encrypted
credentials enter private artifacts; original exports go to OneDrive separately.
An optional test submits the ordinary login form once. Only the owner operates
any interactive security challenge; there are no automated credential retries.
"""

import base64
import json
import os
from pathlib import Path
import re
import signal
import socket
import subprocess
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from energy.eredes.auth_probe import BASE, is_signin_url, signin_result, timing


class SetupError(Exception):
    """Fixed internal codes only, safe at the CLI boundary."""


def hostname(value):
    value = value.rstrip(".")
    if not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+\.ts\.net", value):
        raise SetupError("unexpected_tailnet_hostname")
    return value


def gateway_config(root, name):
    name = hostname(name)
    if not re.fullmatch(r"/[A-Za-z0-9/_-]+", str(root)):
        raise SetupError("unsafe_gateway_root")
    return '''worker_processes 1;
pid ROOT/nginx.pid;
error_log /dev/null;
events { worker_connections 64; }
http {
    access_log off;
    map_hash_bucket_size 512;
    server_names_hash_bucket_size 512;
    client_body_temp_path ROOT/nginx-body;
    proxy_temp_path ROOT/nginx-proxy;
    fastcgi_temp_path ROOT/nginx-fastcgi;
    uwsgi_temp_path ROOT/nginx-uwsgi;
    scgi_temp_path ROOT/nginx-scgi;
    map $http_upgrade $connection_upgrade { default upgrade; '' close; }
    map "$http_upgrade|$http_origin" $bad_origin {
        default 0;
        "websocket|https://HOST" 0;
        ~*^websocket\\| 1;
    }
    server {
        listen 127.0.0.1:6081;
        server_name HOST;
        auth_basic "Eredes private runner";
        auth_basic_user_file ROOT/htpasswd;
        add_header X-Content-Type-Options nosniff always;
        add_header Referrer-Policy no-referrer always;
        add_header Content-Security-Policy "frame-ancestors 'none'" always;
        add_header Cache-Control "no-store" always;
        location = / {
            rewrite ^ /mobile.html last;
        }
        location = /mobile.html {
            alias ROOT/mobile.html;
            default_type text/html;
        }
        location = /status.json {
            alias ROOT/status.json;
            default_type application/json;
        }
        location / {
            if ($bad_origin) { return 403; }
            proxy_pass http://127.0.0.1:6080;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection $connection_upgrade;
            proxy_set_header Authorization "";
            proxy_buffering off;
            proxy_request_buffering off;
            proxy_read_timeout 600s;
        }
    }
}
'''.replace("ROOT", str(root)).replace("HOST", name)


def ready(port, processes):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if any(p.poll() is not None for p in processes):
            raise SetupError("remote_service_start_failed")
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                return
        except OSError:
            time.sleep(0.2)
    raise SetupError("remote_service_start_timeout")


def check_gateway(password, name):
    def request(headers, path="/vnc.html"):
        req = urllib.request.Request("http://127.0.0.1:6081" + path, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=5) as response:
                return response.status
        except urllib.error.HTTPError as error:
            code = error.code
            error.close()
            return code
    auth = "Basic " + base64.b64encode(("eredes:" + password).encode()).decode()
    checks = {
        "anonymous_vnc": request({}),
        "wrong_password": request({"Authorization": "Basic aW52YWxpZDppbnZhbGlk"}),
        "anonymous_entry": request({}, "/"),
        "authenticated_entry": request({"Authorization": auth}, "/"),
        "authenticated_vnc": request({"Authorization": auth}),
        "anonymous_status": request({}, "/status.json"),
        "authenticated_status": request({"Authorization": auth}, "/status.json"),
        "untrusted_websocket": request({"Authorization": auth, "Upgrade": "websocket",
                                        "Connection": "upgrade", "Origin": "https://untrusted.invalid"})}
    if checks != {"anonymous_vnc": 401, "wrong_password": 401, "anonymous_entry": 401,
                  "authenticated_entry": 200, "authenticated_vnc": 200, "anonymous_status": 401,
                  "authenticated_status": 200, "untrusted_websocket": 403}:
        print(json.dumps({"status": "private_gateway_checks_failed", "http_status": checks}), flush=True)
        raise SetupError("private_gateway_authentication_check_failed")
    if request({"Authorization": auth, "Upgrade": "websocket", "Connection": "upgrade",
                "Origin": "https://" + name, "Sec-WebSocket-Version": "13",
                "Sec-WebSocket-Key": base64.b64encode(os.urandom(16)).decode()}) != 101:
        raise SetupError("private_gateway_websocket_check_failed")


def command(args, **kwargs):
    result = subprocess.run(args, capture_output=True, timeout=60, env=service_environment(), **kwargs)
    if result.returncode:
        raise SetupError("remote_setup_command_failed")
    return result.stdout


def service_environment():
    return {key: value for key, value in os.environ.items()
            if not key.startswith(("EREDES_", "ACTIONS_ID_TOKEN_"))
            and key not in {"GH_TOKEN", "GITHUB_TOKEN", "ACTIONS_RUNTIME_TOKEN"}}


def publish_handoff():
    status = json.loads(command(["tailscale", "status", "--json"]))
    name = hostname(status["Self"]["DNSName"])
    # GitHub uploads a step summary only when its step finishes. Publish the
    # link in a separate short step, before the ten-minute human wait starts.
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as output:
        output.write("### Login E-REDES na cloud\n\nAtiva Tailscale no telemóvel e abre "
                     f"[a entrada para telemóvel](https://{name}/).\n\n"
                     "Aguarda alguns segundos pelo arranque do navegador. Utilizador: `eredes`. "
                     "Password: a guardada no KeePass para o navegador cloud. "
                     "Confirma pessoalmente o formulário E-REDES e qualquer CAPTCHA/MFA. "
                     "A automação seleciona a instalação, os períodos e as exportações. "
                     "O navegador remoto fecha ao terminar. "
                     "Podes fechar a página do telemóvel depois dos passos necessários; "
                     "isso não interrompe a execução cloud.\n")


def validate_remote_password(password):
    # Secret files/textareas can append line endings. HTTP Basic passwords
    # cannot contain CR/LF; remove only those trailing transport delimiters.
    password = password.rstrip("\r\n")
    if len(password) < 20:
        raise SetupError("remote_password_too_short_minimum_20")
    if len(password) > 128:
        raise SetupError("remote_password_too_long_maximum_128")
    if any(ord(c) < 32 or ord(c) == 127 for c in password):
        raise SetupError("remote_password_contains_control_character")
    if any(c.isspace() for c in password):
        raise SetupError("remote_password_contains_whitespace")
    if any(ord(c) > 126 for c in password):
        raise SetupError("remote_password_contains_non_ascii_character")
    return password


def prepare_normal_login(page, username, password, *, automatic, deadline, report, phase):
    """Await ordinary controls, then fill once; never submit through a security gate."""
    report["normal_form_stage"] = "waiting_for_controls"
    controls = {"username": page.locator('input#username[aria-label="username"]'),
                "password": page.locator('input#password[aria-label="password"]')}
    try:
        while time.monotonic() < deadline:
            if page.get_by_role("heading", name="Validação de Segurança").is_visible():
                report["status"] = "manual_security_challenge_required"
                return False
            if report.get("profile_response_confirmed"):
                return True
            if all(control.count() == 1 and control.is_visible() and control.is_enabled()
                   for control in controls.values()):
                break
            page.wait_for_timeout(500)
        else:
            report["normal_form_control_counts"] = {key: control.count() for key, control in controls.items()}
            report["status"] = "login_ui_not_ready"
            return False
        for key, value in (("username", username), ("password", password)):
            report["normal_form_stage"] = "fill_" + key
            controls[key].fill(value, timeout=10000)
        report["normal_form_stage"] = "prefilled"
        if automatic:
            if page.get_by_role("heading", name="Validação de Segurança").is_visible():
                report["status"] = "manual_security_challenge_required"
                return False
            report["normal_form_stage"] = "submit"
            phase("automatic_normal_form_submission")
            report["automatic_form_attempts"] = 1
            page.locator("button#submit").click(timeout=15000)
            report["normal_form_stage"] = "submitted"
        return True
    except Exception:
        report["status"] = "normal_login_ui_failed_private_details_suppressed"
        return False


def normal_form_smoke(page):
    """Offline delayed DOM fixture, plus a visible gate that must never submit."""
    page.set_content('''<script>setTimeout(() => {document.body.innerHTML =
      '<input id="username" aria-label="username"><input id="password" aria-label="password" type="password">' +
      '<button id="submit" onclick="document.body.dataset.submissions=1">Submit fixture</button>';}, 300)</script>''')
    report = {}
    assert prepare_normal_login(page, "SYNTHETIC", "SYNTHETIC", automatic=True,
                                deadline=time.monotonic() + 5, report=report, phase=lambda value: None)
    assert report["automatic_form_attempts"] == 1
    assert page.locator("body").get_attribute("data-submissions") == "1"
    page.set_content('<h1>Validação de Segurança</h1>')
    report = {}
    assert not prepare_normal_login(page, "SYNTHETIC", "SYNTHETIC", automatic=True,
                                    deadline=time.monotonic() + 5, report=report, phase=lambda value: None)
    assert report["status"] == "manual_security_challenge_required"
    assert report.get("automatic_form_attempts", 0) == 0


def wait_for_owner_security(page, *, deadline, report, phase, layout):
    """Pause for the owner, including security gates raised after login.

    Only the portal heading/session state is observed. Provider controls,
    challenge contents and verification results are never manipulated.
    """
    def blocked():
        return (page.get_by_role("heading", name="Validação de Segurança").is_visible()
                or report.get("source_session_reauthentication_required", False)
                or report.get("profile_reconfirmation_required", False)
                or report.get("status") == "authenticated" and page.url.startswith(BASE + "/login/"))
    if not blocked():
        return 0
    started = time.monotonic()
    generation = report.get("confirmed_profile_generation", 0)
    announced = None
    counted = set()
    while blocked():
        if page.get_by_role("heading", name="Validação de Segurança").is_visible():
            state = "manual_security_challenge_required"
        elif report.get("profile_reconfirmation_required", False):
            state = "confirming_session"
        else:
            state = "manual_login_required"
        if state != announced:
            phase(state)
            announced = state
        counter = "profile_confirmation_pauses" if state == "confirming_session" else "interactive_security_pauses"
        if counter not in counted:
            report[counter] = report.get(counter, 0) + 1
            counted.add(counter)
        if (report.get("confirmed_profile_generation", 0) > generation
                and report.get("profile_response_confirmed", False)):
            break
        if time.monotonic() >= deadline:
            report["interactive_security_wait_expired"] = True
            raise SetupError("manual_security_challenge_timeout")
        layout()
        page.wait_for_timeout(250)
    elapsed = time.monotonic() - started
    metric = "interactive_security_wait_seconds" if "interactive_security_pauses" in counted else "profile_confirmation_wait_seconds"
    report[metric] = round(report.get(metric, 0) + elapsed, 1)
    return elapsed


def post_login_security_smoke(page):
    """Local heading fixture only: simulate the owner finishing, no provider."""
    page.set_content('<h1 id="fixture-gate">Validação de Segurança</h1>')
    page.evaluate("setTimeout(() => document.querySelector('#fixture-gate').remove(), 150)")
    report, phases = {"status": "authenticated"}, []
    assert wait_for_owner_security(page, deadline=time.monotonic() + 3, report=report,
                                   phase=phases.append, layout=lambda: None) > 0
    assert phases == ["manual_security_challenge_required"]
    assert report["interactive_security_pauses"] == 1
    # An accepted new login is a navigation recovery signal, never proof that
    # a different page's still-visible challenge has been completed.
    page.set_content('<h1>Validação de Segurança</h1>')
    renewed = {"status": "authenticated", "confirmed_profile_generation": 1}
    steps = []
    def renew_then_confirm():
        steps.append(1)
        renewed.update(accepted_login_generation=2,
                       confirmed_profile_generation=2 if len(steps) >= 3 else 1,
                       profile_response_confirmed=len(steps) >= 3,
                       profile_reconfirmation_required=len(steps) < 3)
    wait_for_owner_security(page, deadline=time.monotonic() + 3, report=renewed,
                            phase=lambda value: None,
                            layout=renew_then_confirm)
    assert len(steps) == 3  # An accepted signin alone must not release recovery.
    assert page.get_by_role("heading", name="Validação de Segurança").is_visible()
    page.set_content('<h1>Validação de Segurança</h1>')
    try:
        wait_for_owner_security(page, deadline=time.monotonic() - 1, report=report,
                                phase=phases.append, layout=lambda: None)
    except SetupError:
        assert report["interactive_security_wait_expired"]
    else:
        raise AssertionError("owner_security_deadline_not_enforced")


def run(root, password, name, family, *, smoke=False, portal_credentials=None,
        automatic_login=False, unattended=False, include_power=False):
    from playwright.sync_api import sync_playwright

    if not unattended:
        password = validate_remote_password(password)
        name = hostname(name)
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    last_automation_phase = "manual_login_required"
    def phase(value):
        nonlocal last_automation_phase
        if not value.startswith(("manual_", "signin_")):
            last_automation_phase = value
        pending = root / "status.pending"
        pending.write_text(json.dumps({"phase": value}))
        pending.chmod(0o600)
        pending.replace(root / "status.json")
    phase("starting")
    if not unattended:
        from energy.eredes.remote_mobile import entry_html
        entry = root / "mobile.html"
        entry.write_text(entry_html(os.environ.get("GITHUB_RUN_ID", "")))
        entry.chmod(0o600)
        config = root / "nginx.conf"
        config.write_text(gateway_config(root, name))
        command(["htpasswd", "-B", "-i", "-c", str(root / "htpasswd"), "eredes"],
                input=(password + "\n").encode())
    processes = []
    diagnostics = []
    def start(args):
        log = root / (Path(args[0]).name + ".log")
        diagnostics.append(log)
        with log.open("wb") as errors:
            processes.append(subprocess.Popen(args, stdout=subprocess.DEVNULL,
                             stderr=errors, start_new_session=True, env=service_environment()))
    report = {"test": "cloud_browser_login", "family": family,
              "fresh_context": True, "credential_submissions": 0,
              "status": "automatic_login_timeout" if unattended else "manual_login_timeout",
              "profile_response_confirmed": False, "unattended": unattended,
              "private_gateway_started": not unattended}
    try:
        screen = "1280x900x24" if unattended else "480x960x24"
        start(["Xvfb", ":99", "-screen", "0", screen, "-nolisten", "tcp", "-ac"])
        deadline = time.monotonic() + 10
        while not Path("/tmp/.X11-unix/X99").exists():
            if time.monotonic() > deadline:
                raise SetupError("private_display_failed")
            time.sleep(0.2)
        if not unattended:
            start(["x11vnc", "-display", ":99", "-localhost", "-rfbport", "5900",
                   "-forever", "-shared", "-noxdamage", "-repeat", "-quiet", "-nopw"])
            ready(5900, processes)
            start(["websockify", "--web", "/usr/share/novnc", "127.0.0.1:6080", "127.0.0.1:5900"])
            ready(6080, processes)
            start(["nginx", "-p", str(root) + "/", "-c", str(config), "-g", "daemon off;"])
            ready(6081, processes)
            check_gateway(password, name)
        # Serve is tailnet-only. Never enable Funnel, routes, exit nodes or SSH.
        if not smoke and not unattended:
            # Keep node identity in memory, but give ACME certs a private
            # temporary VarRoot. Pre-issue before announcing readiness.
            certificate_root = Path(os.environ["RUNNER_TEMP"]) / "eredes-tailscale"
            command(["sudo", "tailscale", "cert", "--cert-file", str(certificate_root / "tls.crt"),
                     "--key-file", str(certificate_root / "tls.key"), name])
            command(["sudo", "tailscale", "serve", "--bg", "--https=443", "http://127.0.0.1:6081"])
        if not smoke and not unattended:
            print(json.dumps({"status": "private_browser_ready", "gateway_checks_passed": True,
                              "manual_wait_seconds": 900}), flush=True)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=False, channel="chromium",
                args=[] if unattended else ["--window-size=480,960", "--window-position=0,0"],
                env=service_environment() | {"DISPLAY": ":99"})
            try:
                context = browser.new_context(locale="pt-PT", timezone_id="Europe/Lisbon",
                                              viewport=({"width": 1280, "height": 800} if unattended
                                                        else {"width": 460, "height": 840}))
                page = context.new_page()
                api_request_generations = {}
                def session_generation():
                    return (report.get("accepted_login_generation", 0), report.get("confirmed_profile_generation", 0))
                def requested(request):
                    if request.url.startswith(BASE + "/ms/"):
                        api_request_generations[request] = session_generation()
                    if request.method == "POST" and is_signin_url(request.url):
                        report["credential_submissions"] += 1
                def responded(response):
                    generation = api_request_generations.pop(response.request, None)
                    current_response = generation == session_generation()
                    if (report.get("status") == "authenticated"
                            and current_response and response.status == 401):
                        report["source_session_reauthentication_required"] = True
                        report["profile_response_confirmed"] = False
                        phase("manual_login_required")
                    if response.url.startswith(BASE + "/ms/") and response.status == 403 and "recaptcha" in response.headers:
                        report["security_challenge_required"] = True
                        phase("manual_security_challenge_required")
                    if is_signin_url(response.url):
                        report["signin_http_status"] = response.status
                        try:
                            body = response.json()
                        except Exception:
                            body = None
                        envelope = body.get("Body") if isinstance(body, dict) else None
                        result = envelope.get("Result") if isinstance(envelope, dict) else None
                        report["signin_response_token_present"] = isinstance(result, dict) and bool(result.get("token"))
                        report["signin_result"] = signin_result(response.status, "recaptcha" in response.headers, body)
                        if report["signin_result"] == "signin_accepted":
                            report["accepted_login_generation"] = report.get("accepted_login_generation", 0) + 1
                            report["source_session_reauthentication_required"] = False
                            report["profile_response_confirmed"] = False
                            report["profile_reconfirmation_required"] = True
                        phase(report["signin_result"])
                    if response.url == BASE + "/session":
                        report["session_hint_http_status"] = response.status
                        try:
                            hint = response.json()
                            if isinstance(hint, dict) and isinstance(hint.get("token"), bool):
                                report["session_hint_token"] = hint["token"]
                        except Exception:
                            pass
                    parsed = urlsplit(response.url)
                    if (parsed.hostname in {"www.google.com", "www.recaptcha.net", "www.gstatic.com"}
                            and "/recaptcha/" in parsed.path):
                        # Observe transport only; never inspect a puzzle,
                        # click a challenge or preserve Google query tokens.
                        counters = report.setdefault("challenge_transport_http_status_counts", {})
                        key = str(response.status)
                        counters[key] = counters.get(key, 0) + 1
                    if response.url != BASE + "/ms/auth/user/get":
                        return
                    if not current_response:
                        return  # A previous login's delayed profile cannot confirm this one.
                    report["profile_http_status"] = response.status
                    if response.status != 200:
                        return
                    try:
                        data = response.json()
                        body = data.get("Body") if isinstance(data, dict) else None
                        if generation != session_generation():
                            return
                        if isinstance(body, dict) and body.get("Success") is True and body.get("Result"):
                            if not report.get("profile_response_confirmed", False):
                                report["confirmed_profile_generation"] = report.get("confirmed_profile_generation", 0) + 1
                            report["profile_response_confirmed"] = True
                            report["profile_reconfirmation_required"] = False
                            report["source_session_reauthentication_required"] = False
                    except Exception:
                        pass  # Never propagate a private response body/call log.
                context.on("request", requested)
                context.on("response", responded)
                if smoke:
                    # Existing geometric fixtures deliberately use a desktop
                    # canvas. Phone rendering is checked in an isolated client.
                    page.set_viewport_size({"width": 1280, "height": 800})
                    page.goto("data:text/html,<title>Private runner smoke test</title>")
                    if page.title() != "Private runner smoke test":
                        raise SetupError("headed_browser_smoke_failed")
                    from energy.eredes.browser_ui import smoke as ui_smoke
                    ui_smoke(page)
                    normal_form_smoke(page)
                    post_login_security_smoke(page)
                    from energy.eredes.portal_exports import calendar_smoke
                    calendar_smoke(page)
                    from energy.eredes.portal_daily_exports import smoke_site_navigation
                    smoke_site_navigation(page)
                    # The owner may finish login in a second portal page. All
                    # traffic here is intercepted; no E-REDES/provider access.
                    previous = dict(report)
                    report.update(profile_response_confirmed=False, source_session_reauthentication_required=True)
                    baseline = report.get("confirmed_profile_generation", 0)
                    profile_url = BASE + "/ms/auth/user/get"
                    context.route("**/*", lambda route: route.abort())
                    context.route(profile_url, lambda route: route.fulfill(
                        content_type="application/json", body='{"Body":{"Success":true,"Result":{"synthetic":true}}}'))
                    other = context.new_page()
                    other.goto(profile_url)
                    for _ in range(20):
                        if report["profile_response_confirmed"]:
                            break
                        other.wait_for_timeout(100)
                    if not report["profile_response_confirmed"]:
                        raise SetupError("synthetic_cross_page_profile_not_confirmed")
                    if report["source_session_reauthentication_required"]:
                        raise SetupError("synthetic_cross_page_profile_still_required")
                    if report["confirmed_profile_generation"] != baseline + 1:
                        raise SetupError("synthetic_cross_page_profile_generation_incorrect")
                    other.close()
                    context.unroute(profile_url)
                    context.unroute("**/*")
                    report.clear()
                    report.update(previous)
                    from energy.eredes.remote_mobile import mobile_entry_smoke
                    mobile_entry_smoke(playwright, service_environment(), root / "mobile-smoke.png")
                    return {"status": "headed_browser_smoke_passed" if unattended else "gateway_smoke_passed",
                            "headed_chromium": True, "private_gateway_started": not unattended,
                            "basic_auth_verified": not unattended, "websocket_verified": not unattended,
                            "cross_origin_websocket_rejected": not unattended,
                            "eredes_accessed": False, "secrets_used": False,
                            "portal_dialog_stacking_fixture_passed": True,
                            "delayed_normal_form_fixture_passed": True,
                            "year_boundary_calendar_fixture_passed": True,
                            "independent_history_site_selection_fixture_passed": True,
                            "mobile_entry_layout_and_touch_fixture_passed": True,
                            "post_login_human_security_pause_fixture_passed": True,
                            "accepted_login_ui_recovery_signal_fixture_passed": True,
                            "cross_page_authenticated_profile_fixture_passed": True,
                            "visible_security_gate_respected": True}
                deadline = time.monotonic() + (90 if unattended else 900)
                interaction_hard_deadline = time.monotonic() + (90 if unattended else 1200)
                page.goto(BASE + "/login/residential", wait_until="domcontentloaded", timeout=45000)
                # Previously authorized credentials may prefill the ordinary
                # form. The owner submits it and completes any challenge.
                username, portal_password = portal_credentials or ("", "")
                phase("manual_login_required")
                form_ready = True
                if username and portal_password:
                    form_ready = prepare_normal_login(page, username, portal_password,
                        automatic=automatic_login, deadline=min(deadline, time.monotonic() + 60),
                        report=report, phase=phase)
                    print(json.dumps({"status": "normal_form_prepared" if form_ready else "normal_form_not_prepared",
                                      "stage": report["normal_form_stage"]}), flush=True)
                active_login_generation = None
                def maintain_layout():
                    nonlocal active_login_generation
                    def check_renewed_login():
                        nonlocal active_login_generation, deadline
                        generation = report.get("confirmed_profile_generation", 0)
                        if (active_login_generation is not None and generation > active_login_generation
                                and report.get("profile_response_confirmed", False)):
                            from energy.eredes.browser_ui import PortalLoginRenewed
                            active_login_generation = generation
                            if not unattended:
                                deadline = min(interaction_hard_deadline, time.monotonic() + 900)
                            page.bring_to_front()
                            phase("resuming_after_login")
                            raise PortalLoginRenewed()
                    check_renewed_login()
                    if unattended:
                        if report.get("security_challenge_required"):
                            raise SetupError("manual_security_challenge_required")
                        return
                    from energy.eredes.browser_ui import maintain_portal_layout
                    def layout():
                        adjusted = maintain_portal_layout(page)
                        if adjusted:
                            report["portal_dialog_presentations_adjusted"] = report.get("portal_dialog_presentations_adjusted", 0) + adjusted
                            print(json.dumps({"status": "portal_dialog_presentation_adjusted",
                                              "dialogs": adjusted, "human_challenge_still_required": True}), flush=True)
                    layout()
                    resume = last_automation_phase
                    generation = report.get("confirmed_profile_generation", 0)
                    paused = wait_for_owner_security(page, deadline=deadline, report=report,
                                                     phase=phase, layout=layout)
                    if paused:
                        phase(resume)
                        if (report.get("status") == "authenticated"
                                and report.get("confirmed_profile_generation", 0) > generation):
                            check_renewed_login()
                while time.monotonic() < deadline and (form_ready or not unattended):
                    page.wait_for_timeout(1000)
                    if unattended and (report.get("security_challenge_required") or
                            page.get_by_role("heading", name="Validação de Segurança").is_visible()):
                        report["status"] = "manual_security_challenge_required"
                        break
                    maintain_layout()
                    if report["profile_response_confirmed"]:
                        report.update(status="authenticated", **timing(context.cookies([BASE])))
                        cookies = [c for c in context.cookies([BASE]) if c.get("name") == "aat"
                                   and c.get("domain", "").lstrip(".") in
                                   {"balcaodigital.e-redes.pt", "e-redes.pt"}]
                        if cookies and not unattended:
                            saved = root / "portal-session.json"
                            saved.write_text(json.dumps({"origin": BASE, "cookies": cookies}))
                            saved.chmod(0o600)
                        report["portal_credential_captured"] = bool(cookies) and not unattended
                        if family == "load_profile":
                            from energy.eredes.portal_exports import collect
                        else:
                            from energy.eredes.portal_daily_exports import collect
                        print(json.dumps({"status": "authenticated_starting_normal_portal_export"}), flush=True)
                        phase("extracting")
                        active_login_generation = report.get("confirmed_profile_generation", 0)
                        if not unattended:
                            deadline = min(interaction_hard_deadline, time.monotonic() + 900)
                        report["extraction"] = collect(page, root / "exports", state_changed=phase,
                            maintain_layout=maintain_layout,
                            **({"allow_manual": False} if family == "load_profile" else {"include_power": include_power}))
                        break
                report["source_cookie_present_at_close"] = any(
                    cookie.get("name") == "aat" for cookie in context.cookies([BASE]))
            finally:
                browser.close()
    except SetupError:
        # Only the synthetic job has no credentials, portal traffic or user
        # content. Never expose startup/browser logs during a real login.
        if smoke:
            for path in diagnostics:
                print(json.dumps({"synthetic_service": path.stem,
                                  "startup_diagnostic": path.read_text(errors="replace")[-1600:]}), flush=True)
        raise
    finally:
        if not smoke and not unattended:
            subprocess.run(["sudo", "tailscale", "serve", "reset"], capture_output=True, timeout=20)
        for process in reversed(processes):
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait(timeout=5)
    return report


def main():
    os.umask(0o077)
    def cancelled(signum, frame):
        raise KeyboardInterrupt()
    signal.signal(signal.SIGTERM, cancelled)
    stage = "context"
    try:
        if (os.environ.get("GITHUB_REPOSITORY") != "PedroMglo/home-infrastructure"
                or os.environ.get("GITHUB_REF_NAME") != "dev"
                or os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch"):
            raise ValueError("untrusted_context")
        family = os.environ.get("EREDES_FAMILY")
        if family not in {"load_profile", "daily"}:
            raise ValueError("unknown_family")
        smoke = os.environ.get("EREDES_REMOTE_SMOKE") == "true"
        automatic_login = os.environ.pop("EREDES_AUTOMATIC_LOGIN", "") == "true"
        unattended = os.environ.pop("EREDES_UNATTENDED", "") == "true"
        include_power = os.environ.pop("EREDES_POWER_PROBE", "") == "true"
        if include_power and family != "daily":
            raise SetupError("power_probe_requires_daily_family")
        if unattended and not automatic_login and not smoke:
            raise ValueError("unattended_requires_one_normal_login")
        portal_credentials = tuple(os.environ.pop(key, "") for key in ("EREDES_USERNAME", "EREDES_PASSWORD"))
        if unattended and not smoke and not all(portal_credentials):
            raise ValueError("unattended_portal_credentials_required")
        password = os.environ.pop("EREDES_REMOTE_PASSWORD", "")
        if smoke:
            import secrets
            name, password = "eredes-smoke.tail-test.ts.net", secrets.token_urlsafe(32)
        elif unattended:
            name, password = "", ""
        else:
            stage = "remote_password_format"
            password = validate_remote_password(password)
            stage = "tailscale_status"
            status = json.loads(command(["tailscale", "status", "--json"]))
            name = hostname(status["Self"]["DNSName"])
        stage = "private_gateway"
        report = run(Path(os.environ["RUNNER_TEMP"]) / "eredes-remote",
                     password, name, family, smoke=smoke,
                     portal_credentials=None if smoke else portal_credentials,
                     automatic_login=automatic_login and not smoke, unattended=unattended, include_power=include_power)
    except KeyboardInterrupt:
        report = {"status": "remote_login_cancelled"}
    except SetupError as error:
        report = {"status": str(error)}
    except Exception:
        report = {"status": "remote_login_failed_private_details_suppressed", "failure_stage": stage}
    print(json.dumps(report), flush=True)
    accepted = report["status"] in {"authenticated", "gateway_smoke_passed", "headed_browser_smoke_passed"}
    if report.get("test") == "cloud_browser_login":
        accepted = accepted and report.get("extraction", {}).get("all_requested_exports_captured") is True
    raise SystemExit(0 if accepted else 1)


if __name__ == "__main__":
    main()
