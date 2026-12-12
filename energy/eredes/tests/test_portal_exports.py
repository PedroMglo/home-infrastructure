"""An original must never be assigned to an inferred or unobserved period."""

import unittest

from energy.eredes.portal_exports import observed_november


class ObservedExportContractTests(unittest.TestCase):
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
