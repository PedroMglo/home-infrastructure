"""An original must never be assigned to an inferred or unobserved period."""

from datetime import date
import unittest

from energy.eredes.portal_exports import observed_november, requested_months


class ObservedExportContractTests(unittest.TestCase):
    def test_collection_never_silently_requests_the_pre_ownership_month(self):
        self.assertEqual(requested_months("rolling", date(2026, 12, 12)), ["2026-12", "2026-11"])
        self.assertEqual(requested_months("rolling", date(2027, 1, 5)), ["2027-01", "2026-12"])
        for mode in ("2026-10", "2027-01", "all"):
            with self.assertRaises(ValueError):
                requested_months(mode, date(2026, 12, 12))

    def test_only_the_observed_source_request_can_identify_november(self):
        request = {"request_type": "3", "start_date": "2026-11-01 00:15:00",
                   "end_date": "2026-12-01 00:00:00"}
        self.assertTrue(observed_november(request))
        for field, value in (("request_type", "5"), ("request_type", 3),
                             ("start_date", "2026-11-01T00:15:00Z"),
                             ("end_date", "2026-12-31 00:00:00")):
            self.assertFalse(observed_november({**request, field: value}))
        for unknown in (None, {}, []):
            self.assertFalse(observed_november(unknown))

    def test_monthly_reconciliation_uses_closed_months_without_requesting_pre_ownership(self):
        self.assertEqual(requested_months("rolling", date(2027, 1, 1)), ["2026-12", "2026-11"])
        self.assertEqual(requested_months("rolling", date(2027, 3, 1)), ["2027-02", "2027-01", "2026-12"])
        self.assertEqual(requested_months("reconcile", date(2026, 12, 12)), ["2026-11"])
        with self.assertRaises(ValueError):
            requested_months("reconcile", date(2026, 11, 1))
