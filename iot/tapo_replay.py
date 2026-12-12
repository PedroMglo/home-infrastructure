"""Plan or submit one reviewed Tapo replay window through the local PIF DEV CLI."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

PROJECT = "casa-inteligente"
WINDOWS = "ref:iot.tapo-history.windows.v1"
TARGET = "ref:iot.tapo-history.raw.v1"
LIMITS = ("max_records", "max_bytes", "timeout_seconds", "page_size", "max_pages")


def pif(*args, deadline=30):
    executable = str(Path(sys.executable).with_name("pif"))
    result = subprocess.run(
        [executable, "--local", *args],
        check=False,
        text=True,
        capture_output=True,
        timeout=deadline,
    )
    if result.returncode:
        raise SystemExit(
            f"A operação PIF {args[0]} falhou. Consulta o recibo no controlo DEV."
        )
    return json.loads(result.stdout)


def date(value):
    instant = datetime.fromisoformat(value)
    if instant.utcoffset() is None:
        raise ValueError("esperado timestamp absoluto")
    return instant.astimezone(UTC)


def receipt_rows(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
        raise SystemExit("O recibo de janelas deve ser um ficheiro privado.")
    receipt = json.loads(path.read_text())
    if (
        receipt.get("state") != "succeeded"
        or receipt.get("truncated") is not False
        or not isinstance(receipt.get("rows"), list)
    ):
        raise SystemExit("O recibo PIF de janelas é inválido ou incompleto.")
    return receipt["rows"]


def build_pipeline(args, bounds):
    limits = {name: getattr(args, name) for name in LIMITS}
    return {
        "api_version": "pif/pipeline/v2",
        "kind": "pipeline",
        "project_id": PROJECT,
        "pipeline_id": "iot.tapo-history.replay",
        "revision": 1,
        "execution": {"profile": "dataset"},
        "source": {
            "type": "tapo_history",
            "connection_ref": args.source_ref,
            "options": {
                "start": bounds[0].isoformat(),
                "end": bounds[1].isoformat(),
                "metrics": sorted(set(args.metric)),
                **limits,
            },
        },
        "policy": {
            "default": "deny",
            "classification_scopes": ["iot.history"],
            "source_selectors": {"all": True},
        },
        "processors": [],
        "targets": [
            {
                "id": "raw",
                "connection_ref": TARGET,
                "dataset_ref": "iot.tapo-history.raw",
                "mode": "append",
                "mapping": {"id": "id", "record": "$record"},
            }
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--window-id", type=int, required=True)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--metric", action="append", required=True)
    parser.add_argument("--window-receipt", type=Path, required=True)
    parser.add_argument("--accepted-windows", type=Path, required=True)
    for limit in LIMITS:
        parser.add_argument(f"--{limit.replace('_', '-')}", type=int, required=True)
    parser.add_argument(
        "--submit",
        action="store_true",
        help="Admitir uma única execução efémera no controlo DEV.",
    )
    args = parser.parse_args()
    if args.window_id < 1 or any(getattr(args, name) < 1 for name in LIMITS):
        parser.error("a janela e os budgets devem ser positivos")
    if (
        os.getenv("PIF_MODE") != "development"
        or os.getenv("PIF_PROJECT") != PROJECT
        or not os.getenv("PIF_HOME")
    ):
        parser.error(
            "é necessário o ambiente e controlo existentes de casa-inteligente DEV"
        )
    if os.getenv("PIF_URL") or os.getenv("PIF_CONTROL_DSN"):
        parser.error("o caller requer o controlo SQLite DEV local")

    inventory = pif("inventory", "--json")
    active = {
        item["ref"]: item["driver"]
        for item in inventory["connections"]
        if item.get("active")
    }
    if any(
        active.get(ref) != driver
        for ref, driver in (
            (WINDOWS, "postgres"),
            (TARGET, "postgres"),
            (args.source_ref, "tapo_history"),
        )
    ):
        parser.error("uma das ligações escolhidas está fora do catálogo ativo")
    selected = [
        row
        for row in receipt_rows(args.window_receipt)
        if row["window_id"] == args.window_id
    ]
    if len(selected) != 1:
        raise SystemExit("O recibo do Recorder não contém a janela única selecionada.")
    window = selected[0]
    bounds = date(window["period_start"]), date(window["period_end"])
    if (
        window["window_id"] != args.window_id
        or window["start_is_estimated"] is not False
        or bounds[0] >= bounds[1]
    ):
        raise SystemExit("A janela do Recorder requer validação manual dos limites.")

    if any(
        date(row["period_start"]) < bounds[1] and bounds[0] < date(row["period_end"])
        for row in receipt_rows(args.accepted_windows)
    ):
        print(
            json.dumps(
                {
                    "state": "accepted_window_preserved",
                    "window_id": args.window_id,
                    "submitted": False,
                }
            )
        )
        return

    pipeline = build_pipeline(args, bounds)
    identity = [
        args.window_id,
        args.source_ref,
        pipeline["source"]["options"]["metrics"],
        *map(datetime.isoformat, bounds),
    ]
    key = "tapo-replay-" + hashlib.sha256(json.dumps(identity).encode()).hexdigest()
    with tempfile.TemporaryDirectory(prefix="tapo-replay-") as temporary:
        path = Path(temporary) / "pipeline.json"
        path.write_text(json.dumps(pipeline))
        if args.submit:
            print(
                json.dumps(
                    pif(
                        "run",
                        "start",
                        "--ephemeral",
                        str(path),
                        "--key",
                        key,
                        deadline=args.timeout_seconds + 30,
                    )
                )
            )
        else:
            print(
                json.dumps(
                    {
                        "window_id": args.window_id,
                        "submitted": False,
                        "plan": pif("pipeline", "plan", str(path)),
                    }
                )
            )


if __name__ == "__main__":
    main()
