"""Run the PostgreSQL IoT poll and read-only Matter snapshot for this project."""

import argparse
import base64
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parent


def postgres(sql, db="casa_tapo", container="pmglo-postgresql"):
    args = [
        "/usr/bin/docker", "--context", "default", "exec", "-i", "--user", "postgres", container,
        "psql", "-X", "-qAt", "-U", "postgres", "-d", db, "-v", "ON_ERROR_STOP=1",
        "-v", "VERBOSITY=terse",
    ]
    result = subprocess.run(args, input=sql, text=True, capture_output=True, timeout=110)
    if result.returncode:
        raise RuntimeError(result.stderr.strip().splitlines()[0] if result.stderr.strip() else "psql failed")
    return result.stdout.strip()


def copy_json(table, records):
    buffer = io.StringIO()
    buffer.write(f"COPY {table} FROM STDIN WITH (FORMAT csv);\n")
    writer = csv.writer(buffer, lineterminator="\n")
    for row in records:
        writer.writerow([json.dumps(row, ensure_ascii=False, allow_nan=False, separators=(",", ":"))])
    buffer.write("\\.\n")
    return buffer.getvalue()


def read_matter(domain_name, registry_only=False):
    import libvirt
    import libvirt_qemu

    libvirt.registerErrorHandler(lambda *_: None, None)
    connection = libvirt.open("qemu:///system")
    try:
        domain = connection.lookupByName(domain_name)

        def qga(action, **arguments):
            payload = json.dumps({"execute": action, "arguments": arguments})
            return json.loads(libvirt_qemu.qemuAgentCommand(domain, payload, 6, 0))["return"]

        guest_args = ["exec", "homeassistant", "python", "-c", (ROOT / "matter_snapshot.py").read_text()]
        if registry_only:
            guest_args.append("--registry-only")
        pid = qga(
            "guest-exec", path="/usr/bin/docker",
            arg=guest_args,
            **{"capture-output": True},
        )["pid"]
        deadline = time.monotonic() + 22
        while time.monotonic() < deadline:
            status = qga("guest-exec-status", pid=pid)
            if status["exited"]:
                if status.get("exitcode") or status.get("out-truncated"):
                    raise RuntimeError("Matter read failed or exceeded guest agent output")
                return json.loads(base64.b64decode(status["out-data"], validate=True))
            time.sleep(0.25)
        raise TimeoutError("Matter read exceeded the guest agent deadline")
    finally:
        connection.close()


def matter_sql(document):
    return (
        "BEGIN; CREATE TEMP TABLE incoming (document jsonb);"
        "GRANT SELECT ON incoming TO casa_iot_runtime;\n"
        + copy_json("incoming", [document])
        + "SET SESSION AUTHORIZATION casa_iot_runtime;"
        "SELECT iot_raw.sync_matter(document) FROM incoming; COMMIT;"
    )


def poll(config, force_matter=False):
    failure = False
    try:
        registry = read_matter(config["vm"], registry_only=True)
        result = postgres(
            "BEGIN; CREATE TEMP TABLE current_registry (document jsonb);"
            "GRANT SELECT ON current_registry TO casa_iot_runtime;\n"
            + copy_json("current_registry", [registry])
            + "SET SESSION AUTHORIZATION casa_iot_runtime;"
            "SELECT iot_raw.verify_ha_identity(document) FROM current_registry;"
            "SELECT iot_raw.sync_home_assistant() AS inserted\n\\gset\n"
            "SELECT :inserted;"
            "SELECT CASE WHEN :inserted > 0 THEN iot_raw.capture_tapo_connectivity_windows() ELSE 0 END; COMMIT;",
            config["database"], config["container"],
        ).splitlines()
        count, closed_windows = result[-2:]
        if count == "-1":
            failure = True
            print("home_assistant paused (watermark regressed)", file=sys.stderr)
        else:
            print(f"home_assistant inserted={count}", flush=True)
            if closed_windows != "0":
                print(f"tapo connectivity_windows_closed={closed_windows}", flush=True)
    except Exception as error:
        failure = True
        kind = "identity_changed" if "registry changed" in str(error) else type(error).__name__
        print(f"home_assistant failed ({kind})", file=sys.stderr)
        note_failure(config, "ha-home", kind)

    try:
        scheduled = postgres(
            "SET SESSION AUTHORIZATION casa_iot_runtime;"
            "SELECT NOT EXISTS (SELECT 1 FROM iot_raw.checkpoints "
            "WHERE name='matter' AND processed_at>clock_timestamp()-interval '5 minutes');",
            config["database"], config["container"],
        )
        if scheduled != "t" and not force_matter:
            return int(failure)
        document = read_matter(config["vm"])
        count = postgres(matter_sql(document), config["database"], config["container"])
        print(f"matter snapshots={count}", flush=True)
    except Exception as error:
        failure = True
        print(f"matter failed ({type(error).__name__})", file=sys.stderr)
        note_failure(config, "matter-home", type(error).__name__)
    return int(failure)


def note_failure(config, source, kind):
    try:
        postgres(
            "SET SESSION AUTHORIZATION casa_iot_runtime;"
            "INSERT INTO iot_raw.ingestion_runs(source_code,operation,status,finished_at,detail)"
            f" VALUES ('{source}','scheduled','failed',clock_timestamp(),'{kind}');",
            config["database"], config["container"],
        )
    except (RuntimeError, subprocess.SubprocessError):
        print("could not record the failure in PostgreSQL", file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--force-matter", action="store_true", help="Collect a new snapshot immediately")
    args = parser.parse_args()
    sys.exit(poll(json.loads(args.config.read_text()), args.force_matter))
