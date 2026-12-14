"""Launch bounded E-REDES collection, without source or OneDrive credentials."""

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import urllib.error
import urllib.request

REPO = "PedroMglo/home-infrastructure"
EXPLORE = "eredes-explore.yml"
INCIDENT = "E-REDES: falha na recolha cloud"


def exploration_window(value, now):
    if not value:
        return False
    try:
        deadline = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return deadline.tzinfo is not None and now < deadline <= now + timedelta(hours=24)


def inputs(family, exploration, interactive=False):
    if interactive and (exploration or family == "smoke"):
        raise ValueError("interactive_requires_manual_collection")
    if family == "smoke" and not exploration:
        return {"eredes_remote_smoke": True, "eredes_unattended": True}
    if family not in {"load_profile", "daily"} or exploration and family != "load_profile":
        raise ValueError("unsupported_collection_family")
    return {"eredes_remote_load_profile": family == "load_profile",
            "eredes_remote_daily": family == "daily", "eredes_automatic_login": True,
            "eredes_unattended": not interactive, "eredes_period": "current" if exploration else "rolling"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def api(method, path, body=None):
    request = urllib.request.Request("https://api.github.com/repos/" + REPO + "/" + path,
        data=None if body is None else json.dumps(body).encode(), method=method,
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Accept": "application/vnd.github+json", "User-Agent": "eredes-scheduler",
                 "X-GitHub-Api-Version": "2026-03-10", "Content-Type": "application/json"})
    # Never retry a dispatch whose delivery is uncertain; a later schedule can
    # observe the run. Never forward GitHub bodies, headers or URLs on failure.
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=25) as response:
            data = response.read(2 * 1024 * 1024 + 1)
            if len(data) > 2 * 1024 * 1024:
                raise ValueError("github_response_limit")
            return json.loads(data) if data else None
    except urllib.error.HTTPError as error:
        raise ValueError("github_api_http_" + str(error.code)) from None


def main():
    controller = os.environ.get("EREDES_CONTROLLER_BRANCH") or "main"
    collector = os.environ.get("EREDES_COLLECTOR_BRANCH") or "dev"
    if (controller not in {"main", "airflow"} or collector not in {"dev", "airflow"}
            or os.environ.get("GITHUB_REPOSITORY") != REPO
            or os.environ.get("GITHUB_REF") != "refs/heads/" + controller
            or os.environ.get("GITHUB_REF_NAME") != controller
            or os.environ.get("GITHUB_EVENT_NAME") not in {"schedule", "workflow_dispatch"}):
        raise ValueError("unapproved_schedule_context")
    exploration = os.environ.get("EREDES_DISPATCH_MODE") == "explore"
    interactive = os.environ.get("EREDES_DISPATCH_INTERACTIVE") == "true"
    if interactive and (exploration or os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch"):
        raise ValueError("interactive_requires_manual_dispatch")
    family = os.environ.get("EREDES_DISPATCH_FAMILY", "load_profile")
    plan = inputs(family, exploration, interactive)
    if exploration:
        active = exploration_window(os.environ.get("EREDES_EXPLORATION_UNTIL", ""),
                                    datetime.now(timezone.utc))
        issues = api("GET", "issues?state=open&per_page=100") if active else []
        incident = any(issue.get("title") == INCIDENT and not issue.get("pull_request") for issue in issues)
        if not active or incident:
            api("PUT", "actions/workflows/" + EXPLORE + "/disable")
            print(json.dumps({"status": "exploration_disabled", "reason": "open_incident" if incident else "window_inactive"}))
            return
        runs = api("GET", "actions/workflows/pipeline.yml/runs?branch=" + collector
                   + "&event=workflow_dispatch&per_page=20")
        if any(run["status"] != "completed" for run in runs["workflow_runs"]):
            print(json.dumps({"status": "exploration_skipped_active_dispatch"}))
            return
    result = api("POST", "actions/workflows/pipeline.yml/dispatches", {"ref": collector, "inputs": plan})
    url = result.get("html_url", "") if isinstance(result, dict) else ""
    if not re.fullmatch(r"https://github\.com/PedroMglo/home-infrastructure/actions/runs/\d+", url):
        raise ValueError("dispatch_run_link_not_confirmed_do_not_retry")
    print(json.dumps({"status": "collection_dispatched", "family": family, "url": url}))
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as summary:
        summary.write("[Abrir a recolha E-REDES]({})\n\n".format(url)
                      + "Este job confirma o lançamento; o resultado da extração está nesse run.\n")
        if interactive:
            summary.write("\nPara login/CAPTCHA, abre a entrada móvel no resumo do run filho. "
                          "O endereço privado existe apenas enquanto o navegador está ativo. "
                          "Se o run já terminou com sucesso, não precisas de autenticar.\n")


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except Exception:
        raise SystemExit("eredes_dispatch_failed_private_details_suppressed") from None
