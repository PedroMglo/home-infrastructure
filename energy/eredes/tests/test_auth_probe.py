"""Private auth values cannot escape through diagnostics, including JWT claims."""

import base64
import json
import unittest

from energy.eredes.auth_probe import is_signin_url, signin_result, timing


class ProbePrivacyTests(unittest.TestCase):
    def test_jwt_claims_are_allowlisted_and_not_authentication_proof(self):
        claims = {"iat": 1800000000, "exp": 1800005460,
                  "sub": "PRIVATE_SUBJECT", "address": "PRIVATE_ADDRESS"}
        payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
        report = timing([{"name": "aat", "value": "header." + payload + ".signature"}])
        self.assertEqual(report["unverified_jwt_lifetime_seconds"], 5460)
        self.assertEqual(len(report), 2)
        self.assertNotIn("PRIVATE", json.dumps(report))
        self.assertNotIn("authenticated", report)

    def test_challenges_and_http_200_are_not_accepted_without_success(self):
        self.assertEqual(signin_result(403, True, {}), "manual_security_challenge_required")
        self.assertEqual(signin_result(429, False, {}), "rate_limited_no_retry")
        for body in (None, {}, {"Body": {"Success": "true"}}):
            self.assertNotEqual(signin_result(200, False, body), "signin_accepted")

    def test_no_untrusted_endpoint_or_malformed_claims(self):
        for url in ("http://balcaodigital.e-redes.pt/ms/auth/auth/signin",
                    "https://balcaodigital.e-redes.pt.attacker.invalid/ms/auth/auth/signin"):
            self.assertFalse(is_signin_url(url))
        self.assertEqual(timing([{"name": "aat", "value": "not_a_jwt"}]),
                         {"unverified_jwt_lifetime_seconds": None})


if __name__ == "__main__":
    unittest.main()
