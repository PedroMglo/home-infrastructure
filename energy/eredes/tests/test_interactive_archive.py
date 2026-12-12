"""Credential replay stays bound to its source, family and portal origin."""

import copy
import unittest

from energy.eredes.auth_cache import REPO
from energy.eredes.auth_probe import BASE
from energy.eredes.interactive_archive import validate_envelope


class InteractiveCredentialTests(unittest.TestCase):
    def setUp(self):
        self.envelope = {"contract": "eredes.interactive-credentials/1", "repository": REPO,
                         "branch": "dev", "family": "load_profile", "run_id": "123",
                         "portal": {"origin": BASE, "cookies": [{"name": "aat", "value": "SYNTHETIC",
                                    "domain": "balcaodigital.e-redes.pt", "path": "/", "secure": True}]}}

    def test_wrong_provenance_never_replays_a_cookie(self):
        validate_envelope(self.envelope, "load_profile", 123)
        for field, value in (("repository", "other/repo"), ("branch", "untrusted"),
                             ("family", "daily"), ("run_id", "456")):
            envelope = {**self.envelope, field: value}
            with self.assertRaises(ValueError):
                validate_envelope(envelope, "load_profile", 123)

    def test_unauthorized_cookies_are_rejected_without_logging_values(self):
        for field, value in (("domain", "attacker.invalid"), ("name", "unrelated_cookie"),
                             ("secure", False), ("path", "/other"), ("value", "")):
            envelope = copy.deepcopy(self.envelope)
            envelope["portal"]["cookies"][0][field] = value
            with self.assertRaises(ValueError) as error:
                validate_envelope(envelope, "load_profile", 123)
            self.assertNotIn("SYNTHETIC", str(error.exception))


if __name__ == "__main__":
    unittest.main()
