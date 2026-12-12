"""Recovery journal tests with a PIF double and no network."""

import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

from tapo_recovery import (
    CONNECTIVITY_WINDOWS,
    Pif,
    date,
    discover,
    dispatch,
    open_journal,
)

WINDOW = {
    "window_id": 2,
    "period_start": "2026-01-03T08:00:00Z",
    "period_end": "2026-01-03T08:45:00Z",
    "start_is_estimated": False,
}
NOW = int(date("2026-01-03T09:00:00Z").timestamp())
SETTINGS = {
    "sources": {"ref:iot.tapo-history.test.v1": ["humidity"]},
    "limits": {
        "max_records": 10,
        "max_bytes": 4096,
        "timeout_seconds": 10,
        "page_size": 2,
        "max_pages": 2,
    },
    "max_attempts": 2,
    "poll_seconds": 10,
    "jobs_per_tick": 1,
}


class Worker:
    def __init__(self):
        self.started = set()
        self.starts = []
        self.retries = 0
        self.state = "succeeded"
        self.lose_first_reply = False

    def start(self, job):
        self.starts.append(job["id"])
        self.started.add(job["id"])
        if self.lose_first_reply and len(self.starts) == 1:
            raise RuntimeError("network response lost")
        return {"run_id": "fixture-run"}

    def call(self, operation, action, identifier):
        assert operation == "run" and identifier == "fixture-run"
        if action == "retry":
            self.retries += 1
        return {"state": self.state}


class RecoveryTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.journal = Path(self.temporary.name) / "checkpoint.sqlite"

    def test_confirmed_subwindow_recovers_prior_review_without_moving_checkpoint(self):
        candidate = {**WINDOW, "start_is_estimated": True}
        newer = {**candidate, "window_id": 4}
        reviewed = {**WINDOW, "period_start": "2026-01-03T08:15:00Z"}
        with closing(open_journal(self.journal, 0)) as db:
            discover(db, [candidate, newer], SETTINGS, [], NOW)
            job = db.execute("SELECT id FROM jobs WHERE window_id=2").fetchone()[0]
            with db:
                db.execute("UPDATE jobs SET state='reconciled' WHERE id=?", (job,))
            discover(db, [reviewed], SETTINGS, [], NOW)
            discover(db, [reviewed], SETTINGS, [], NOW)
            self.assertEqual(
                db.execute("SELECT disposition FROM windows WHERE id=2").fetchone()[0],
                "scheduled",
            )
            self.assertEqual(
                [
                    tuple(r)
                    for r in db.execute("SELECT id,state FROM jobs WHERE window_id=2")
                ],
                [(job, "delivered")],
            )
            self.assertEqual(
                db.execute(
                    "SELECT value FROM checkpoint WHERE name='window'"
                ).fetchone()[0],
                4,
            )

    def test_estimated_window_is_scheduled_once_and_previous_proof_is_reused(self):
        previous = (date(WINDOW["period_start"]), date(WINDOW["period_end"]))
        uncertain = {
            **WINDOW,
            "window_id": 3,
            "period_start": "2026-01-03T08:45:00Z",
            "period_end": "2026-01-03T09:00:00Z",
            "start_is_estimated": True,
        }
        with closing(open_journal(self.journal, 0)) as db:
            discover(db, [WINDOW, uncertain], SETTINGS, [previous], NOW)
            discover(
                db,
                [{**uncertain, "period_start": "2026-01-03T08:50:00Z"}],
                SETTINGS,
                [previous],
                NOW,
            )
            self.assertEqual(
                list(
                    map(
                        tuple,
                        db.execute("SELECT id,disposition FROM windows ORDER BY id"),
                    )
                ),
                [(2, "accepted"), (3, "estimated")],
            )
            self.assertEqual(
                [tuple(r) for r in db.execute("SELECT window_id,state FROM jobs")],
                [(3, "pending")],
            )
            self.assertEqual(
                db.execute(
                    "SELECT value FROM checkpoint WHERE name='window'"
                ).fetchone()[0],
                3,
            )

    def test_connectivity_replay_keeps_one_device_and_a_separate_durable_cursor(self):
        ref = next(iter(SETTINGS["sources"]))
        settings = {
            **SETTINGS,
            "sources": {
                **SETTINGS["sources"],
                "ref:iot.tapo-history.other.v1": ["humidity"],
            },
            "connectivity_sources": {"fixture-env": ref},
        }
        gap = {**WINDOW, "device_key": "fixture-env"}
        unmapped = {**gap, "window_id": 3, "device_key": "unknown-device"}
        with closing(open_journal(self.journal, 0)) as db:
            discover(db, [WINDOW], settings, [], NOW)
            discover(db, [gap, unmapped], settings, [], NOW, connectivity=True)
        with closing(open_journal(self.journal, 0)) as db:
            discover(db, [gap, unmapped], settings, [], NOW, connectivity=True)
            self.assertEqual(
                dict(db.execute("SELECT name,value FROM checkpoint")),
                {
                    "window": 2,
                    "connectivity_window": 3,
                },
            )
            self.assertEqual(
                dict(db.execute("SELECT id,disposition FROM windows")),
                {
                    -3: "unmapped",
                    -2: "scheduled",
                    2: "scheduled",
                },
            )
            jobs = list(db.execute("SELECT document FROM jobs WHERE window_id=-2"))
            self.assertEqual(len(jobs), 1)
            self.assertIn(ref, json.dumps(json.loads(jobs[0][0])))
            self.assertNotIn("tapo-history.other", jobs[0][0])

    def test_lost_admission_response_keeps_same_key_across_restart(self):
        pif = Worker()
        pif.lose_first_reply = True
        deliveries = []
        with closing(open_journal(self.journal, 0)) as db:
            discover(db, [WINDOW], SETTINGS, [], NOW)
            dispatch(db, pif, deliveries.append, SETTINGS, NOW)
            self.assertEqual(
                db.execute("SELECT state FROM jobs").fetchone()[0], "submitting"
            )
        with closing(open_journal(self.journal, 0)) as db:
            discover(db, [WINDOW], SETTINGS, [], NOW + 10)
            for seconds in (10, 20, 30, 40):
                dispatch(
                    db,
                    pif,
                    lambda: deliveries.append("reconciled"),
                    SETTINGS,
                    NOW + seconds,
                )
            self.assertEqual(
                tuple(db.execute("SELECT state,attempts,run_id FROM jobs").fetchone()),
                ("reconciled", 2, "fixture-run"),
            )
        self.assertEqual(len(pif.starts), 2)
        self.assertEqual(len(pif.started), 1)
        self.assertEqual(deliveries, ["reconciled"])

    def test_catalog_outage_only_processes_confirmed_deliveries(self):
        reconciled = []
        with closing(open_journal(self.journal, 0)) as db:
            for window_id in (2, 3, 4):
                discover(db, [{**WINDOW, "window_id": window_id}], SETTINGS, [], NOW)
            with db:
                db.execute("UPDATE jobs SET state='running' WHERE window_id=3")
                db.execute("UPDATE jobs SET state='delivered' WHERE window_id=4")
            dispatch(
                db,
                None,
                lambda: reconciled.append(True),
                SETTINGS,
                NOW,
                deliveries_only=True,
            )
            self.assertEqual(
                [
                    tuple(row)
                    for row in db.execute(
                        "SELECT state,attempts,errors FROM jobs ORDER BY window_id"
                    )
                ],
                [("pending", 0, 0), ("running", 0, 0), ("reconciled", 0, 0)],
            )
        self.assertEqual(reconciled, [True])

    def test_partially_confirmed_window_is_flagged_for_review(self):
        previously_tested = (date(WINDOW["period_start"]), date("2026-01-03T08:15:00Z"))
        with closing(open_journal(self.journal, 0)) as db:
            discover(db, [WINDOW], SETTINGS, [previously_tested], NOW)
            self.assertEqual(
                db.execute("SELECT disposition FROM windows").fetchone()[0], "review"
            )
            self.assertEqual(db.execute("SELECT count(*) FROM jobs").fetchone()[0], 0)

    def test_failed_run_has_one_retry_and_then_stops(self):
        pif = Worker()
        pif.state = "failed"
        with closing(open_journal(self.journal, 0)) as db:
            discover(db, [WINDOW], SETTINGS, [], NOW)
            for seconds in (0, 10, 20, 30, 40):
                dispatch(db, pif, self.fail, SETTINGS, NOW + seconds)
            self.assertEqual(
                tuple(db.execute("SELECT state,attempts FROM jobs").fetchone()),
                ("exhausted", 2),
            )
        self.assertEqual(pif.retries, 1)
        self.assertEqual(len(pif.starts), 1)

    def test_reconciliation_failure_does_not_reread_the_device(self):
        pif = Worker()

        def faulty_reconciliation():
            raise RuntimeError("database unavailable")

        with closing(open_journal(self.journal, 0)) as db:
            discover(db, [WINDOW], SETTINGS, [], NOW)
            for seconds in (0, 10, 20, 30, 40):
                dispatch(db, pif, faulty_reconciliation, SETTINGS, NOW + seconds)
            self.assertEqual(
                tuple(db.execute("SELECT state,attempts FROM jobs").fetchone()),
                ("exhausted", 1),
            )
        self.assertEqual(pif.retries, 0)
        self.assertEqual(len(pif.starts), 1)

    def test_production_requires_an_operational_handoff(self):
        with (
            patch.dict(
                "os.environ",
                {
                    "PIF_PROJECT": "casa-inteligente",
                    "PIF_URL": "https://pif.example.invalid",
                },
            ),
            self.assertRaisesRegex(ValueError, "handoff aprovado"),
        ):
            Pif(
                "production",
                set(),
                {"production_approved": True, "deployment_performed": False},
            )

    def test_production_uses_distinct_token_files_per_operation(self):
        root = Path(self.temporary.name)
        reader, runner = root / "reader", root / "runner"
        for token in (reader, runner):
            token.touch(mode=0o600)
        endpoint = "https://pif.example.invalid"
        approval = {
            "production_approved": True,
            "deployment_performed": True,
            "project": "casa-inteligente",
            "endpoint": endpoint,
            "image_digest": "sha256:" + "a" * 64,
            "connection_refs": [],
            "token_files": {"sql_reader": str(reader), "runner": str(runner)},
        }
        response = CompletedProcess(
            [], 0, stdout='{"state":"succeeded","rows":[],"truncated":false}'
        )
        with (
            patch.dict(
                "os.environ",
                {
                    "PIF_PROJECT": "casa-inteligente",
                    "PIF_URL": endpoint,
                    "PIF_TOKEN": "ignored",
                },
            ),
            patch("tapo_recovery.subprocess.run", return_value=response) as invoke,
        ):
            client = Pif("production", set(), approval)
            self.assertEqual(client.windows(0, NOW), [])
            self.assertEqual(
                invoke.call_args.kwargs["env"]["PIF_TOKEN_FILE"], str(reader)
            )
            self.assertNotIn("PIF_TOKEN", invoke.call_args.kwargs["env"])
            first = invoke.call_args.args[0]
            self.assertEqual(client.windows(0, NOW), [])
            second = invoke.call_args.args[0]
            self.assertNotEqual(
                first[first.index("--key") + 1], second[second.index("--key") + 1]
            )
            self.assertEqual(client.windows(0, NOW, connectivity=True), [])
            connectivity = invoke.call_args.args[0]
            self.assertEqual(
                connectivity[connectivity.index("--connection") + 1],
                CONNECTIVITY_WINDOWS,
            )
            self.assertIn(
                "iot_raw.tapo_connectivity_windows",
                connectivity[connectivity.index("--query") + 1],
            )
            client.call("run", "status", "fixture-run")
            self.assertEqual(
                invoke.call_args.kwargs["env"]["PIF_TOKEN_FILE"], str(runner)
            )
            approval["token_files"]["runner"] = str(reader)
            with self.assertRaisesRegex(ValueError, "principais distintos"):
                Pif("production", set(), approval)


if __name__ == "__main__":
    unittest.main()
