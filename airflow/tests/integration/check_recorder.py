"""Synthetic PostgreSQL acceptance: incremental, late IDs, revisions and recovery."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import psycopg2
from sqlalchemy import URL, create_engine

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "dlt/sources"), str(ROOT / "dlt/pipelines")]
from recorder import load_recorder  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--fixture-file", type=Path, required=True)
args = parser.parse_args()
fixture = json.loads(args.fixture_file.read_text())
if not fixture["database"].startswith("casa_migration_fixture_") or fixture.get("fixture") is not True:
    raise SystemExit("synthetic_fixture_required")
observed = json.loads(subprocess.check_output(["docker", "inspect", fixture["container"]], text=True))[0]
if (observed["Id"] != fixture["id"] or observed["Config"]["Labels"].get("owner") != "casa-migration"
        or observed["HostConfig"]["NetworkMode"] != "none"):
    raise SystemExit("isolated_fixture_identity_mismatch")
source = create_engine(URL.create("postgresql+psycopg2", username=fixture["source_role"], password=fixture["password"],
                                 database=fixture["database"], query={"host": fixture["socket"]}),
                       connect_args={"options": "-c default_transaction_read_only=on"})
credentials = dict(host="localhost", query={"host": fixture["socket"]},
                   database=fixture["database"], username=fixture["loader_role"],
                   password=fixture["password"])
dataset = "casa_migration_fixture_recorder_raw"


def admin(sql):
    subprocess.run(["docker", "exec", "--user", "postgres", "-i", fixture["container"],
                    "sh", "-c", 'PGPASSWORD="$POSTGRES_PASSWORD" exec psql -h /var/run/postgresql -Xq -v ON_ERROR_STOP=1 -U "${POSTGRES_USER:-postgres}" -d "$1"', "fixture", fixture["database"]],
                   input=sql, text=True, capture_output=True, check=True)


def count():
    with psycopg2.connect(dbname=fixture["database"], host=fixture["socket"], user=fixture["loader_role"], password=fixture["password"]) as conn:
        with conn.cursor() as c:
            c.execute(f"SELECT count(*),count(DISTINCT state_id) FROM {dataset}.recorder_states")
            return c.fetchone()


def run(state, reconcile=False):
    artifact = Path(state) / 'attempts' / str(run.number) / 'dlt'
    run.number += 1
    info = load_recorder(source_credentials=source, destination_credentials=credentials,
                         generation="fixture_v1", dataset_name=dataset, state_dir=state,
                         reconcile=reconcile, artifact_dir=artifact)
    native = json.loads((artifact / 'load_info.json').read_text())
    assert native['pipeline']['pipeline_name'] == info.pipeline.pipeline_name
    assert native['loads_ids'] == info.loads_ids
    assert all(package['state'] == 'loaded' for package in native['load_packages'])
    assert all(job['state'] == 'completed_jobs' and not job.get('failed_message')
               for package in native['load_packages'] for job in package['jobs'])
    assert fixture['password'] not in (artifact / 'load_info.json').read_text()
    assert (artifact / 'load_info.json').stat().st_mode & 0o077 == 0
    return info


run.number = 1


def current_payload(statistic=False):
    with psycopg2.connect(dbname=fixture["database"], host=fixture["socket"], user=fixture["loader_role"], password=fixture["password"]) as conn:
        with conn.cursor() as c:
            if statistic:
                c.execute(f"""SELECT coalesce(r.payload_text::jsonb,r.payload) FROM {dataset}.recorder_statistics r
                    JOIN {dataset}.recorder_statistics_current c USING(source_generation,kind,id,payload_sha256)
                    WHERE c.source_generation='fixture_v1' AND c.kind='statistics' AND c.id=1""")
            else:
                c.execute(f"""SELECT coalesce(r.payload_text::jsonb,r.payload) FROM {dataset}.recorder_states r
                    JOIN {dataset}.recorder_state_current c USING(source_generation,state_id,payload_sha256)
                    WHERE c.source_generation='fixture_v1' AND c.state_id=1""")
            rows = c.fetchall()
            assert len(rows) == 1, 'Current projection must reference exactly one immutable revision'
            return rows[0][0]


admin("""CREATE TABLE IF NOT EXISTS iot_raw.fixture_statistics(
kind text NOT NULL,id bigint NOT NULL,statistic_id text NOT NULL,event_at timestamptz NOT NULL,
payload jsonb NOT NULL, PRIMARY KEY(kind,id));
CREATE OR REPLACE VIEW iot_raw.recorder_statistics AS SELECT * FROM iot_raw.fixture_statistics;
GRANT SELECT ON iot_raw.recorder_statistics TO casa_fixture_source;
""")
# Empty sources must create zero-row relations, never synthetic placeholder rows.
with tempfile.TemporaryDirectory(prefix="casa-recorder-empty-") as empty:
    run(empty)
assert count() == (0, 0), "Empty source did not preserve an empty target"
with psycopg2.connect(dbname=fixture["database"], host=fixture["socket"], user=fixture["loader_role"], password=fixture["password"]) as conn:
    with conn.cursor() as c:
        for table in ('recorder_state_current', 'recorder_statistics', 'recorder_statistics_current'):
            c.execute(f"SELECT count(*) FROM {dataset}.{table}")
            assert c.fetchone()[0] == 0, "Empty schema materialization invented rows"
admin("""INSERT INTO iot_raw.fixture_statistics VALUES
('statistics',1,'sensor.synthetic','2026-12-13T00:00:00Z','{"observation":{"mean":20,"precision":0.123456789012345678901234567890}}'),
('statistics_short_term',1,'sensor.synthetic','2026-12-13T00:00:00Z','{"observation":{"mean":21}}');""")
admin("""INSERT INTO iot_raw.fixture_states VALUES
(1,'sensor.synthetic','2026-12-13T00:00:00Z','{"estado":"0","atributos":"{}"}'),
(3,'sensor.synthetic','2026-12-13T00:02:00Z','{"estado":"unavailable","atributos":"{}"}');""")
with tempfile.TemporaryDirectory(prefix="casa-recorder-state-") as state:
    run(state)
    assert count() == (2, 2)
    with psycopg2.connect(dbname=fixture["database"], host=fixture["socket"], user=fixture["loader_role"], password=fixture["password"]) as conn:
        with conn.cursor() as c:
            c.execute(f"SELECT payload_text::jsonb->'observation'->>'precision' FROM {dataset}.recorder_statistics WHERE kind='statistics'")
            assert c.fetchone()[0] == '0.123456789012345678901234567890', 'Numeric precision was lost in raw transport'
    run(state)
    assert count() == (2, 2), "Incremental replay duplicated source rows"
    admin("""INSERT INTO iot_raw.fixture_states VALUES
    (2,'sensor.synthetic','2026-12-13T00:01:00Z','{"estado":"false","atributos":"{}"}'),
    (4,'sensor.synthetic','2026-12-13T00:03:00Z','{"estado":"20.5","atributos":"{}"}');""")
    run(state)
    assert count() == (3, 3), "Incremental boundary did not use official cursor"
    run(state, reconcile=True)
    assert count() == (4, 4), "Retained-range reconciliation missed lower late ID"
    admin("""UPDATE iot_raw.fixture_states SET payload='{"estado":"0","atributos":"{}","last_reported":1}' WHERE state_id=1;""")
    run(state, reconcile=True)
    assert count() == (5, 4), "Source revision overwrote raw history"
    run(state, reconcile=True)
    assert count() == (5, 4), "Reconciliation duplicated immutable revisions"
    assert current_payload().get('last_reported') == 1
    admin("""UPDATE iot_raw.fixture_states SET payload='{"estado":"0","atributos":"{}"}' WHERE state_id=1;""")
    run(state, reconcile=True)
    assert count() == (5, 4), "Reversion duplicated a previously retained payload"
    assert 'last_reported' not in current_payload(), "Current revision ignored a return to the original hash"
    # Only a fresh disposable working directory: destination data/checkpoints stay intact.
    with tempfile.TemporaryDirectory(prefix="casa-recorder-restored-") as restored:
        run(restored)
        assert count() == (5, 4), "Official checkpoint recovery duplicated source rows"
    admin("""UPDATE iot_raw.fixture_statistics SET payload='{"observation":{"mean":22}}'
    WHERE kind='statistics' AND id=1;""")
    run(state)
    with psycopg2.connect(dbname=fixture["database"], host=fixture["socket"], user=fixture["loader_role"], password=fixture["password"]) as conn:
        with conn.cursor() as c:
            c.execute(f"SELECT count(*) FROM {dataset}.recorder_statistics")
            assert c.fetchone()[0] == 3, "Recorder aggregate correction lost its prior revision"
    assert current_payload(statistic=True)['observation']['mean'] == 22
    admin("""UPDATE iot_raw.fixture_statistics SET payload='{"observation":{"mean":20,"precision":0.123456789012345678901234567890}}'
    WHERE kind='statistics' AND id=1;""")
    run(state)
    assert current_payload(statistic=True)['observation']['mean'] == 20, "Aggregate reversion ignored"
    with psycopg2.connect(dbname=fixture["database"], host=fixture["socket"], user=fixture["loader_role"], password=fixture["password"]) as conn:
        with conn.cursor() as c:
            c.execute(f"SELECT count(*) FROM {dataset}.recorder_statistics")
            assert c.fetchone()[0] == 3, "Aggregate reversion duplicated immutable history"
    admin("DELETE FROM iot_raw.fixture_states WHERE state_id=4;")
    try:
        run(state)
    except Exception as error:
        # dlt wraps source exceptions; never suppress a failure or expose credentials.
        assert "recorder_watermark_regressed_review_generation" in str(error)
    else:
        raise AssertionError("Source watermark regression was silently accepted")
    assert count() == (5, 4), "A source reset damaged retained raw data"
    admin("""INSERT INTO iot_raw.fixture_states VALUES
    (4,'sensor.synthetic','2026-12-13T00:03:00Z','{"estado":"20.5","atributos":"{}"}');""")
    # Neither source identity can write data nor loader read the operational projection.
    for role, sql in [(fixture["source_role"], "UPDATE iot_raw.fixture_states SET state_id=99"),
                      (fixture["loader_role"], "SELECT * FROM iot_raw.recorder_states")]:
        try:
            with psycopg2.connect(dbname=fixture["database"], host=fixture["socket"], user=role, password=fixture["password"]) as conn:
                with conn.cursor() as c:
                    c.execute(sql)
        except psycopg2.errors.InsufficientPrivilege:
            pass
        else:
            raise AssertionError("Cross-role privilege was not blocked")
source.dispose()
print(json.dumps({"status": "PASS", "raw_revisions": 5, "source_events": 4,
                  "checks": ["empty_schema", "exact_numeric_precision", "full_load", "incremental", "replay", "late_id_reconciliation",
                             "immutable_revision", "reconcile_replay", "state_reversion", "state_recovery", "watermark_regression", "aggregate_revisions", "aggregate_reversion", "negative_permissions", "native_load_artifacts", "private_artifacts_without_passwords"]}))
