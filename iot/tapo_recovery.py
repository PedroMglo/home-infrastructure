"""One recovery tick. The scheduler and the PIF worker own their own lifecycles."""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import uuid
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

from tapo_replay import (
    LIMITS,
    PROJECT,
    TARGET,
    WINDOWS,
    build_pipeline,
    date,
    receipt_rows,
)

WINDOW_QUERY = """
SELECT resumed_run_id AS window_id, lower(candidate_window) AS period_start,
       upper(candidate_window) AS period_end, start_is_estimated
FROM iot_raw.recorder_restart_windows WHERE resumed_run_id >= %(after)s
ORDER BY resumed_run_id LIMIT 50
"""
CONNECTIVITY_WINDOWS = "ref:iot.tapo-history.connectivity-windows.v1"
CONNECTIVITY_QUERY = """
SELECT window_id,device_key,period_start,period_end
FROM iot_raw.tapo_connectivity_windows WHERE window_id > %(after)s
ORDER BY window_id LIMIT 50
"""
SCHEMA = """
CREATE TABLE IF NOT EXISTS windows (
    id INTEGER PRIMARY KEY, start_at TEXT NOT NULL, end_at TEXT NOT NULL, disposition TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY, window_id INTEGER NOT NULL REFERENCES windows,
    document TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'pending', run_id TEXT,
    attempts INTEGER NOT NULL DEFAULT 0, errors INTEGER NOT NULL DEFAULT 0,
    due INTEGER NOT NULL DEFAULT 0, detail TEXT
);
CREATE TABLE IF NOT EXISTS checkpoint (name TEXT PRIMARY KEY, value INTEGER NOT NULL);
"""


def private_json(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
        raise ValueError("esperado ficheiro privado regular")
    return json.loads(path.read_text())


def key_for(window_id, options, source):
    identity = [window_id, source, options["start"], options["end"], options["metrics"]]
    return "tapo-recovery-" + hashlib.sha256(json.dumps(identity).encode()).hexdigest()


class Pif:
    def __init__(self, mode, scopes, approval=None):
        self.local = mode == "development"
        self.executable = str(Path(sys.executable).with_name("pif"))
        self.token_files = {}
        if os.getenv("PIF_PROJECT") != PROJECT:
            raise ValueError("o projeto PIF deve ser casa-inteligente")
        if self.local:
            if (
                not os.getenv("PIF_HOME")
                or os.getenv("PIF_URL")
                or os.getenv("PIF_CONTROL_DSN")
            ):
                raise ValueError("esperado o controlo SQLite DEV existente")
        elif (
            mode != "production"
            or not approval
            or approval.get("production_approved") is not True
            or approval.get("deployment_performed") is not True
            or approval.get("project") != PROJECT
            or not re.fullmatch(
                r"sha256:[0-9a-f]{64}", approval.get("image_digest", "")
            )
            or not approval.get("endpoint", "").startswith("https://")
            or approval.get("endpoint") != os.getenv("PIF_URL")
            or not scopes.issubset(approval.get("connection_refs", []))
        ):
            raise ValueError(
                "falta o handoff aprovado do runtime e das ligações de produção"
            )
        if not self.local:
            for principal in ("sql_reader", "runner"):
                path = Path(approval.get("token_files", {}).get(principal, ""))
                if (
                    not path.is_absolute()
                    or path.is_symlink()
                    or not path.is_file()
                    or path.stat().st_mode & 0o077
                    or path.stat().st_uid != os.getuid()
                ):
                    raise ValueError(
                        "falta a referência privada de um principal de serviço"
                    )
                self.token_files[principal] = path
            if self.token_files["sql_reader"].samefile(self.token_files["runner"]):
                raise ValueError(
                    "leitura de janelas e execução requerem principais distintos"
                )

    def call(self, *args, principal="runner"):
        prefix = [self.executable, "--local"] if self.local else [self.executable]
        env = os.environ.copy()
        if not self.local:
            env.pop("PIF_TOKEN", None)
            env["PIF_TOKEN_FILE"] = str(self.token_files[principal])
        result = subprocess.run(
            [*prefix, *args],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
            env=env,
        )
        if result.returncode:
            raise RuntimeError(f"PIF {args[0]} falhou")
        return json.loads(result.stdout)

    def windows(self, after, now, *, connectivity=False):
        request = json.dumps({"after": after})
        connection = CONNECTIVITY_WINDOWS if connectivity else WINDOWS
        query = CONNECTIVITY_QUERY if connectivity else WINDOW_QUERY
        key_kind = "connectivity" if connectivity else "window"
        result = self.call(
            "sql",
            "execute",
            "--mode",
            "read",
            "--connection",
            connection,
            "--query",
            query,
            "--params",
            request,
            "--key",
            f"tapo-{key_kind}-poll-{after}-{now // 60}-{uuid.uuid4().hex}",
            "--max-rows",
            "50",
            principal="sql_reader",
        )
        if result.get("state") != "succeeded" or result.get("truncated") is not False:
            raise RuntimeError("a PIF não devolveu a lista completa de janelas")
        return result["rows"]

    def start(self, job):
        with tempfile.TemporaryDirectory(prefix="tapo-recovery-") as temporary:
            path = Path(temporary) / "pipeline.json"
            path.write_text(job["document"])
            return self.call(
                "run",
                "start",
                "--ephemeral",
                str(path),
                "--key",
                job["id"],
                "--ttl",
                "900",
            )


def discover(db, windows, settings, accepted, now, *, connectivity=False):
    stream = "connectivity_window" if connectivity else "window"
    with db:
        after = db.execute(
            "SELECT value FROM checkpoint WHERE name=?", (stream,)
        ).fetchone()[0]
        for window in sorted(windows, key=lambda row: row["window_id"]):
            cursor = window["window_id"]
            # The journal already uses positive Recorder IDs. Connectivity IDs
            # form a separate namespace and keep a separate discovery cursor.
            window_id = -cursor if connectivity else cursor
            start, end = date(window["period_start"]), date(window["period_end"])
            estimated = not connectivity and window["start_is_estimated"] is not False
            source_refs = settings["sources"]
            if connectivity:
                target = settings["connectivity_sources"].get(window["device_key"])
                source_refs = {target: source_refs[target]} if target else {}
            previous = db.execute(
                "SELECT start_at,end_at,disposition FROM windows WHERE id=?",
                (window_id,),
            ).fetchone()
            if previous:
                prior_start, prior_end = (
                    date(previous["start_at"]),
                    date(previous["end_at"]),
                )
                reviewed = (
                    previous["disposition"] in ("review", "estimated")
                    and not estimated
                    and prior_start <= start
                    and end <= prior_end
                )
                if not reviewed:
                    if (
                        estimated
                        and end == prior_end
                        and previous["disposition"]
                        in ("review", "estimated", "accepted")
                    ):
                        # Late direct states can move the lower estimate after discovery.
                        continue
                    if (prior_start, prior_end) != (start, end):
                        raise ValueError("a identidade da janela mudou")
                    continue
            elif cursor <= after:
                continue
            if start >= end or end.timestamp() > now:
                raise ValueError("a janela de recuperação não está encerrada")
            if not source_refs:
                disposition = "unmapped"
            elif any(left <= start and end <= right for left, right in accepted):
                disposition = "accepted"
            elif any(left < end and start < right for left, right in accepted):
                disposition = "review"
            elif estimated:
                disposition = "estimated"
            else:
                disposition = "scheduled"
            if previous and disposition == "review":
                continue
            db.execute(
                """INSERT INTO windows VALUES (?,?,?,?) ON CONFLICT(id) DO UPDATE SET
                start_at=excluded.start_at,end_at=excluded.end_at,disposition=excluded.disposition""",
                (window_id, start.isoformat(), end.isoformat(), disposition),
            )
            if previous and previous["disposition"] == "estimated":
                # The wider search already has jobs. Confirmed bounds only change
                # which of the persisted results can enter the canonical model.
                db.execute(
                    """UPDATE jobs SET state='delivered',due=0
                       WHERE window_id=? AND state='reconciled'""",
                    (window_id,),
                )
            elif disposition in ("scheduled", "estimated"):
                for source, metrics in sorted(source_refs.items()):
                    args = SimpleNamespace(
                        source_ref=source, metric=metrics, **settings["limits"]
                    )
                    document = build_pipeline(args, (start, end))
                    key = key_for(window_id, document["source"]["options"], source)
                    db.execute(
                        "INSERT INTO jobs (id,window_id,document) VALUES (?,?,?)",
                        (key, window_id, json.dumps(document)),
                    )
            after = max(after, cursor)
            db.execute("UPDATE checkpoint SET value=? WHERE name=?", (after, stream))


def transition(
    db, key, now, status, *, detail=None, run_id=None, attempted=False, error=False
):
    with db:
        db.execute(
            """UPDATE jobs SET state=?, due=?, detail=?, run_id=coalesce(?,run_id),
                attempts=attempts+?,errors=CASE WHEN ? THEN errors+1 ELSE 0 END WHERE id=?""",
            (status, now, detail, run_id, int(attempted), error, key),
        )


def dispatch(db, client, reconcile, settings, now, *, deliveries_only=False):
    limit = settings["max_attempts"]
    pause = settings["poll_seconds"]
    jobs = db.execute(
        """SELECT * FROM jobs WHERE state NOT IN ('reconciled','exhausted') AND due<=?
        AND (NOT ? OR state='delivered')
        ORDER BY due, window_id, id LIMIT ?""",
        (now, deliveries_only, settings["jobs_per_tick"]),
    ).fetchall()
    for job in jobs:
        key, state, run_id, attempts = (
            job[k] for k in ("id", "state", "run_id", "attempts")
        )
        if state in ("pending", "submitting") and attempts >= limit:
            transition(db, key, now, "exhausted", detail="attempt_limit")
            continue
        try:
            if state == "delivered":
                reconcile()
                transition(db, key, now, "reconciled")
            elif state in ("pending", "submitting"):
                # Persist the same key before I/O, including a possible lost acknowledgement.
                transition(db, key, now + pause, "submitting", attempted=True)
                result = client.start(job)
                transition(
                    db,
                    key,
                    now + pause,
                    "running",
                    run_id=result.get("run_id") or result["id"],
                )
            elif state == "retrying":
                # Check that a retry with a lost response has not already requeued the run.
                status = client.call("run", "status", run_id)["state"]
                if status in ("failed", "partially_succeeded"):
                    if attempts >= limit:
                        transition(db, key, now, "exhausted", detail="attempt_limit")
                        continue
                    transition(db, key, now + pause, "retrying", attempted=True)
                    client.call("run", "retry", run_id)
                transition(db, key, now + pause, "running")
            else:
                status = client.call("run", "status", run_id)["state"]
                if status == "succeeded":
                    transition(db, key, now, "delivered")
                elif status in ("failed", "partially_succeeded") and attempts < limit:
                    transition(db, key, now + pause, "retrying")
                elif status in (
                    "failed",
                    "partially_succeeded",
                    "cancelled",
                    "expired",
                ):
                    transition(db, key, now, "exhausted", detail=status)
                elif status in ("queued", "retrying", "running"):
                    transition(db, key, now + pause, "running")
                else:
                    raise ValueError("a PIF devolveu um estado desconhecido")
        except (
            RuntimeError,
            ValueError,
            KeyError,
            OSError,
            subprocess.SubprocessError,
        ):
            current = db.execute(
                "SELECT state,errors FROM jobs WHERE id=?", (key,)
            ).fetchone()
            given_up = current["errors"] + 1 >= limit
            transition(
                db,
                key,
                now + pause,
                "exhausted" if given_up else current["state"],
                detail="operation_failed",
                error=True,
            )


def open_journal(path, first_window):
    if (
        path.is_symlink()
        or not path.parent.is_dir()
        or path.parent.is_symlink()
        or path.parent.stat().st_mode & 0o077
    ):
        raise ValueError("o diário de recuperação requer um diretório privado")
    if path.exists() and (not path.is_file() or path.stat().st_mode & 0o077):
        raise ValueError("o diário de recuperação deve ser um ficheiro privado")
    os.close(os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600))
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=FULL")
    db.executescript(SCHEMA)
    with db:
        db.execute(
            "INSERT OR IGNORE INTO checkpoint VALUES ('window',?)", (first_window,)
        )
        db.execute("INSERT OR IGNORE INTO checkpoint VALUES ('connectivity_window',0)")
    return db


def validate_catalog(client, scopes, sources):
    inventory = client.call("inventory", "--json")
    active = {
        r["ref"]: r["driver"] for r in inventory["connections"] if r.get("active")
    }
    if not client.local:
        reader_inventory = client.call("inventory", "--json", principal="sql_reader")
        reader = {
            r["ref"]: r["driver"]
            for r in reader_inventory["connections"]
            if r.get("active")
        }
        expected_reader = {WINDOWS: "postgres"}
        if CONNECTIVITY_WINDOWS in scopes:
            expected_reader[CONNECTIVITY_WINDOWS] = "postgres"
        if reader != expected_reader or expected_reader.keys() & active.keys():
            raise ValueError(
                "os catálogos de produção não separam leitura de janelas e execução"
            )
        active.update(reader)
    if any(
        active.get(ref) != ("tapo_history" if ref in sources else "postgres")
        for ref in scopes
    ):
        raise ValueError("uma ligação está fora do catálogo ativo")


def main():
    import fcntl

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--journal", type=Path, required=True)
    parser.add_argument("--accepted-windows", type=Path, required=True)
    parser.add_argument("--window-receipt", type=Path)
    parser.add_argument(
        "--recheck-window",
        type=int,
        help="Reler uma janela antiga em revisão sem recuar o checkpoint.",
    )
    parser.add_argument("--approval", type=Path)
    parser.add_argument(
        "--reconcile-command",
        type=Path,
        help="Executável fixo do consumidor com o role de reconciliação.",
    )
    parser.add_argument(
        "--dispatch",
        action="store_true",
        help="Admitir ou acompanhar os trabalhos descobertos.",
    )
    args = parser.parse_args()
    if args.recheck_window is not None and args.recheck_window < 1:
        parser.error("--recheck-window requer um ID positivo de sessão do Recorder")
    os.umask(0o077)
    settings = private_json(args.config)
    accepted = [
        (date(w["period_start"]), date(w["period_end"]))
        for w in receipt_rows(args.accepted_windows)
    ]
    if (
        set(settings["limits"]) != set(LIMITS)
        or not settings["sources"]
        or any(
            type(value) is not int or value < 1
            for value in (
                *settings["limits"].values(),
                settings["max_attempts"],
                settings["poll_seconds"],
                settings["jobs_per_tick"],
            )
        )
    ):
        parser.error("a configuração deve declarar as origens e os limites de execução")
    scopes = {WINDOWS, TARGET, *settings["sources"]}
    connectivity = settings.get("connectivity_sources")
    if connectivity:
        if not isinstance(connectivity, dict) or any(
            not isinstance(ref, str) or ref not in settings["sources"]
            for ref in connectivity.values()
        ):
            parser.error(
                "os equipamentos de conectividade devem usar origens Tapo aprovadas"
            )
        scopes.add(CONNECTIVITY_WINDOWS)
    client = Pif(
        os.getenv("PIF_MODE"),
        scopes,
        private_json(args.approval) if args.approval else None,
    )
    if client.local != (args.window_receipt is not None):
        parser.error(
            "em DEV usa o recibo de SQL aprovado; produção lê a janela pela API PIF"
        )
    if args.dispatch and (
        not args.reconcile_command or not args.reconcile_command.is_absolute()
    ):
        parser.error("a execução requer o reconciliador aprovado do consumidor")
    catalog = "ok"
    try:
        validate_catalog(client, scopes, settings["sources"])
    except ValueError as exc:
        parser.error(str(exc))
    except (RuntimeError, subprocess.SubprocessError):
        if client.local or not args.dispatch or args.recheck_window is not None:
            raise
        catalog = "deferred"

    def reconcile():
        result = subprocess.run(
            [str(args.reconcile_command)],
            check=False,
            text=True,
            capture_output=True,
            timeout=30,
        )
        if result.returncode:
            raise RuntimeError("a reconciliação do consumidor falhou")

    # Serializa ticks e mantém o checkpoint anterior intacto se um processo morrer.
    if args.journal.parent.is_symlink() or args.journal.parent.stat().st_mode & 0o077:
        parser.error("o diário requer um diretório privado")
    lock_path = args.journal.with_suffix(".lock")
    lock_fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(lock_fd, "r+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(json.dumps({"state": "busy"}))
            return
        with closing(open_journal(args.journal, settings.get("first_window", 0))) as db:
            now = int(time.time())
            after = db.execute(
                "SELECT value FROM checkpoint WHERE name='window'"
            ).fetchone()[0]
            if args.recheck_window is not None:
                if (
                    client.local
                    or not db.execute(
                        "SELECT 1 FROM windows WHERE id=? AND disposition IN ('review','estimated')",
                        (args.recheck_window,),
                    ).fetchone()
                ):
                    parser.error("a releitura exige uma janela de produção em revisão")
                after = args.recheck_window
            discovery = "ok"
            if catalog == "deferred":
                upcoming = []
                discovery = "deferred"
            elif client.local:
                upcoming = receipt_rows(args.window_receipt)
            else:
                try:
                    upcoming = client.windows(after, now)
                except (RuntimeError, subprocess.SubprocessError):
                    upcoming = []
                    discovery = "deferred"
            discover(db, upcoming, settings, accepted, now)
            connectivity_discovery = "disabled"
            if connectivity and not client.local:
                connectivity_discovery = "deferred"
                if catalog == "ok" and args.recheck_window is None:
                    connectivity_after = db.execute(
                        "SELECT value FROM checkpoint WHERE name='connectivity_window'"
                    ).fetchone()[0]
                    try:
                        interruptions = client.windows(
                            connectivity_after, now, connectivity=True
                        )
                    except (RuntimeError, subprocess.SubprocessError):
                        pass
                    else:
                        discover(
                            db,
                            interruptions,
                            settings,
                            accepted,
                            now,
                            connectivity=True,
                        )
                        connectivity_discovery = "ok"
            if args.dispatch:
                dispatch(
                    db,
                    client,
                    reconcile,
                    settings,
                    now,
                    deliveries_only=catalog == "deferred",
                )
            counts = dict(db.execute("SELECT state,count(*) FROM jobs GROUP BY state"))
            print(
                json.dumps(
                    {
                        "state": "ok",
                        "jobs": counts,
                        "dispatch": args.dispatch,
                        "catalog": catalog,
                        "discovery": discovery,
                        "connectivity_discovery": connectivity_discovery,
                    }
                )
            )


if __name__ == "__main__":
    main()
