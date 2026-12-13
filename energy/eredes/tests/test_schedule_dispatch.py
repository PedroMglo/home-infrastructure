"""Bound cloud exploration and prevent retries after uncertain dispatch."""

from datetime import datetime, timedelta, timezone
import importlib.util
import os
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("eredes_schedule", Path(__file__).resolve().parents[3] / ".github/eredes_dispatch.py")
schedule = importlib.util.module_from_spec(spec)
spec.loader.exec_module(schedule)


class ScheduleBoundaries(unittest.TestCase):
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
