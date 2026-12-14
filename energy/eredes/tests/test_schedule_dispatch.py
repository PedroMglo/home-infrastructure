"""Bound cloud exploration and prevent retries after uncertain dispatch."""

from datetime import datetime, timedelta, timezone
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("eredes_schedule", Path(__file__).resolve().parents[3] / ".github/eredes_dispatch.py")
schedule = importlib.util.module_from_spec(spec)
spec.loader.exec_module(schedule)


class ScheduleBoundaries(unittest.TestCase):
    def setUp(self):
        context = patch.dict(os.environ, {
            "GITHUB_REPOSITORY": schedule.REPO, "GITHUB_REF_NAME": "main",
            "GITHUB_REF": "refs/heads/main", "GITHUB_EVENT_NAME": "schedule",
            "EREDES_DISPATCH_MODE": "daily"}, clear=True)
        context.start()
        self.addCleanup(context.stop)

    def test_explicit_transition_dispatches_only_the_selected_branch(self):
        url = "https://github.com/" + schedule.REPO + "/actions/runs/123"
        for controller, collector in (("main", "dev"), ("main", "airflow"),
                                      ("airflow", "dev"), ("airflow", "airflow")):
            with self.subTest(controller=controller, collector=collector), tempfile.TemporaryDirectory() as root:
                env = {"EREDES_CONTROLLER_BRANCH": controller, "EREDES_COLLECTOR_BRANCH": collector,
                       "GITHUB_REF": "refs/heads/" + controller, "GITHUB_REF_NAME": controller,
                       "GITHUB_STEP_SUMMARY": str(Path(root) / "summary")}
                with patch.dict(os.environ, env), patch.object(schedule, "api", return_value={"html_url": url}) as api:
                    schedule.main()
                api.assert_called_once_with("POST", "actions/workflows/pipeline.yml/dispatches",
                    {"ref": collector, "inputs": schedule.inputs("load_profile", False)})
                self.assertIn(url, (Path(root) / "summary").read_text())

    def test_candidate_tags_forks_and_invalid_configuration_fail_before_dispatch(self):
        for change in ({"GITHUB_REF": "refs/heads/airflow", "GITHUB_REF_NAME": "airflow"},
                       {"GITHUB_REF": "refs/tags/main"}, {"GITHUB_REF": ""},
                       {"GITHUB_REPOSITORY": "fork/home-infrastructure"},
                       {"GITHUB_EVENT_NAME": "pull_request"},
                       {"EREDES_CONTROLLER_BRANCH": "dev"}, {"EREDES_COLLECTOR_BRANCH": "main"},
                       {"EREDES_COLLECTOR_BRANCH": "dev&event=push"},
                       {"EREDES_COLLECTOR_BRANCH": "refs/heads/airflow"}):
            with self.subTest(change=change), patch.dict(os.environ, change), patch.object(schedule, "api") as api:
                with self.assertRaisesRegex(ValueError, "unapproved_schedule_context"):
                    schedule.main()
                api.assert_not_called()

    def test_exploration_observes_active_runs_on_the_selected_collector_branch(self):
        env = {"EREDES_DISPATCH_MODE": "explore", "EREDES_COLLECTOR_BRANCH": "airflow",
               "EREDES_EXPLORATION_UNTIL": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()}
        with patch.dict(os.environ, env), patch.object(schedule, "api", side_effect=[[], {
                "workflow_runs": [{"status": "in_progress"}]}]) as api:
            schedule.main()
        self.assertEqual(api.call_count, 2)
        api.assert_called_with("GET", "actions/workflows/pipeline.yml/runs?branch=airflow&event=workflow_dispatch&per_page=20")

    def test_phone_assistance_is_explicit_and_never_opens_from_a_schedule(self):
        self.assertFalse(schedule.inputs("daily", False, True)["eredes_unattended"])
        self.assertTrue(schedule.inputs("daily", False)["eredes_unattended"])
        env = {"GITHUB_REPOSITORY": schedule.REPO, "GITHUB_REF_NAME": "main",
               "GITHUB_EVENT_NAME": "schedule", "EREDES_DISPATCH_MODE": "daily",
               "EREDES_DISPATCH_INTERACTIVE": "true"}
        with patch.dict(os.environ, env), patch.object(schedule, "api") as api:
            with self.assertRaisesRegex(ValueError, "interactive_requires_manual_dispatch"):
                schedule.main()
        api.assert_not_called()
        for family, explore in (("load_profile", True), ("smoke", False)):
            with self.assertRaises(ValueError):
                schedule.inputs(family, explore, True)

    def test_controller_smoke_cannot_select_a_real_source_collector(self):
        self.assertEqual(schedule.inputs("smoke", False),
                         {"eredes_remote_smoke": True, "eredes_unattended": True})
        with self.assertRaises(ValueError):
            schedule.inputs("smoke", True)

    def test_missing_expired_naive_and_unbounded_deadlines_never_start_exploration(self):
        now = datetime(2026, 12, 12, 6, tzinfo=timezone.utc)
        for value in ("", "invalid", now.isoformat(), "2026-12-12T12:00:00",
                      (now + timedelta(hours=25)).isoformat()):
            self.assertFalse(schedule.exploration_window(value, now))
        self.assertTrue(schedule.exploration_window((now + timedelta(hours=6)).isoformat(), now))

    def test_open_incident_stops_exploration_without_dispatching_or_retrying(self):
        env = {"GITHUB_REPOSITORY": schedule.REPO, "GITHUB_REF_NAME": "main",
               "GITHUB_EVENT_NAME": "schedule", "EREDES_DISPATCH_MODE": "explore",
               "EREDES_EXPLORATION_UNTIL": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()}
        with patch.dict(os.environ, env), patch.object(schedule, "api", side_effect=[
                [{"title": schedule.INCIDENT}], None]) as api:
            schedule.main()
        self.assertEqual([call.args[0] for call in api.call_args_list], ["GET", "PUT"])

    def test_an_uncertain_dispatch_is_never_repeated(self):
        env = {"GITHUB_REPOSITORY": schedule.REPO, "GITHUB_REF_NAME": "main",
               "GITHUB_EVENT_NAME": "schedule", "EREDES_DISPATCH_MODE": "daily"}
        with patch.dict(os.environ, env), patch.object(schedule, "api", return_value=None) as api:
            with self.assertRaisesRegex(ValueError, "do_not_retry"):
                schedule.main()
        api.assert_called_once()
        self.assertEqual(api.call_args.args[0], "POST")

    def test_foreign_context_cannot_start_a_collector(self):
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": "other/repo"}), patch.object(schedule, "api") as api:
            with self.assertRaises(ValueError):
                schedule.main()
        api.assert_not_called()


if __name__ == "__main__":
    unittest.main()
