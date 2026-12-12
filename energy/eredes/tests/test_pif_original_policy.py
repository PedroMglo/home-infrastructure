"""Domain-policy tests only; no PIF identity, network, SQL or energy parsing."""

import copy
import json
from pathlib import Path
import unittest

from energy.eredes.pif.processors.original_contract.casa_eredes_originals.policy import validate_record


class OriginalPolicyTests(unittest.TestCase):
    def test_existing_request3_original_is_retained_with_pending_semantics(self):
        record = copy.deepcopy(self.record)
        record["metadata"].update(contract_version="eredes.portal.edm.request-3/observed-2026-12-11",
                                  landing_contract_version="eredes.landing/1")
        record["metadata"].pop("reference_period_semantics")
        before = copy.deepcopy(record)
        self.assertIsNone(validate_record(record))
        self.assertEqual(record, before)

    def test_unobserved_power_contract_is_rejected_before_delivery(self):
        record = copy.deepcopy(self.record)
        record["file_type"] = record["metadata"]["file_type"] = "monthly_power"
        record["metadata"].update(contract_version="eredes.portal.edm.request-5/observed-2026-12-12",
                                  landing_contract_version="eredes.landing/3",
                                  reference_period_semantics="source_requested_power_window",
                                  reference_period={"from": "2026-11-03", "through": "2027-04-30"})
        self.assertEqual(validate_record(record), "eredes_original_contract_unknown")
        self.assertEqual(record["metadata"]["semantic_validation"], "PENDING_PIF")
        record["metadata"]["reference_period"]["through"] = "2027-05-01"
        self.assertEqual(validate_record(record), "eredes_original_contract_unknown")

    def setUp(self):
        case = Path(__file__).parents[1] / "pif/processors/original_contract/test-case.json"
        self.record = json.loads(case.read_text())["input"][0]

    def test_requested_future_month_is_not_a_claim_of_observed_measurements(self):
        record = copy.deepcopy(self.record)
        record["metadata"]["reference_period"] = {"from": "2026-12-01", "through": "2026-12-31"}
        before = copy.deepcopy(record)
        self.assertIsNone(validate_record(record))
        self.assertEqual(record, before)
        self.assertEqual(record["metadata"]["semantic_validation"], "PENDING_PIF")

    def test_pre_ownership_or_malformed_reference_fails_without_exposing_values(self):
        for period in ({"from": "2026-10-01", "through": "2026-10-31"},
                       {"from": "2026-11-01T00:00:00Z", "through": "2026-11-30"},
                       {"from": "2026-12-31", "through": "2026-12-01"}):
            record = copy.deepcopy(self.record)
            record["metadata"]["reference_period"] = period
            code = validate_record(record)
            self.assertTrue(code.startswith("eredes_original_"))
            self.assertNotIn("2026-", code)

    def test_metadata_cannot_be_forced_into_the_xlsx_store_contract(self):
        record = copy.deepcopy(self.record)
        record["record_type"], record["file_type"] = "pif.original.xlsx.v1", "metadata"
        record["metadata"]["contract_version"] = "eredes.portal.contract-metadata/observed-2026-12-12"
        self.assertEqual(validate_record(record), "eredes_original_contract_unknown")

    def test_unknown_contract_or_unearned_semantic_claim_is_rejected(self):
        for key, value in (("contract_version", "future.contract/2"), ("semantic_validation", "validated")):
            record = copy.deepcopy(self.record)
            record["metadata"][key] = value
            self.assertIsNotNone(validate_record(record))


if __name__ == "__main__":
    unittest.main()
