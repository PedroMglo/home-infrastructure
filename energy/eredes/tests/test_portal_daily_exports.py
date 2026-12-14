"""Stop accidental pre-ownership/future requests before sending them."""

from datetime import date
import unittest
from unittest.mock import patch

from energy.eredes.portal_daily_exports import required_exports, requested_period, supported_result, wait_condition


class DailySourceBoundaries(unittest.TestCase):
    def test_readings_history_does_not_stop_when_ownership_exceeds_sixty_days(self):
        request = {"request_type": "1", "start_date": "2026-11-03 00:00:00",
                   "end_date": "2027-02-03 23:59:59"}
        self.assertEqual(requested_period(request, date(2027, 2, 3))["from"], "2026-11-03")
        with self.assertRaises(ValueError):
            requested_period({**request, "start_date": "2026-10-25 00:00:00"}, date(2027, 2, 3))

    def test_confirmed_readings_can_complete_without_the_unvalidated_power_probe(self):
        captured = {"readings_json_count": 1, "excel_count": 1, "monthly_power_json_count": 0}
        self.assertTrue(all(required_exports(captured).values()))
        self.assertFalse(all(required_exports(captured, include_power=True).values()))
        self.assertFalse(all(required_exports({**captured, "excel_count": 0}).values()))

    def test_owner_security_pause_does_not_consume_the_ui_loading_timeout(self):
        elapsed, calls = [0], [0]
        def tick():
            calls[0] += 1
            if calls[0] == 1:
                elapsed[0] = 100
                return 100
            elapsed[0] += 2
            return 0
        with patch("energy.eredes.portal_exports.time.monotonic", side_effect=lambda: elapsed[0]):
            self.assertTrue(wait_condition(lambda: elapsed[0] >= 102, tick, 5))
        self.assertEqual(calls[0], 2)

    def test_readings_array_is_distinct_from_monthly_power_envelope(self):
        # Shape from the public portal adapters, not invented energy values.
        self.assertTrue(supported_result("readings", [{"Readings": {}}]))
        self.assertTrue(supported_result("readings", []))
        self.assertFalse(supported_result("readings", {"utilitiesDevices": []}))
        self.assertTrue(supported_result("monthly_power", {"utilitiesDevices": []}))
        self.assertFalse(supported_result("monthly_power", []))
        self.assertFalse(supported_result("readings", [None]))

    def test_calendar_dates_are_not_converted_from_an_unverified_z_suffix(self):
        request = {"request_type": "1", "start_date": "2026-11-03 00:00:00",
                   "end_date": "2026-12-12 23:59:59"}
        self.assertEqual(requested_period(request, date(2026, 12, 12)),
                         {"from": "2026-11-03", "through": "2026-12-12"})
        with self.assertRaises(ValueError):
            requested_period({**request, "start_date": "2026-11-03T00:00:00Z"}, date(2026, 12, 12))

    def test_pre_ownership_future_reversed_and_unknown_requests_fail_closed(self):
        request = {"request_type": "5", "start_date": "2026-11-03 00:00:00",
                   "end_date": "2026-11-30 23:59:59"}
        for overrides in ({"start_date": "2026-10-25 00:00:00"},
                          {"end_date": "2026-12-13 23:59:59"},
                          {"end_date": "2026-11-02 23:59:59"},
                          {"request_type": "8"}):
            with self.assertRaises(ValueError):
                requested_period({**request, **overrides}, date(2026, 12, 12))
        self.assertEqual(requested_period(request, date(2026, 12, 12))["through"], "2026-11-30")

    def test_only_the_known_six_month_power_horizon_can_include_future_months(self):
        request = {"request_type": "5", "start_date": "2026-11-01 00:00:00",
                   "end_date": "2027-04-30 23:59:59"}
        self.assertEqual(requested_period(request, date(2026, 12, 12))["through"], "2027-04-30")
        for invalid in ({**request, "request_type": "1"},
                        {**request, "end_date": "2027-05-01 23:59:59"},
                        {**request, "start_date": "2026-06-01 00:00:00"}):
            with self.assertRaises(ValueError):
                requested_period(invalid, date(2026, 12, 12))


if __name__ == "__main__":
    unittest.main()
