import base64
import json
import unittest

from energy.eredes.auth_evidence import summarize


class EvidencePrivacyTests(unittest.TestCase):
    def test_summarizes_auth_without_copying_secrets(self):
        claims = {"iat": 100, "exp": 5560, "sub": "PRIVATE-NIF", "address": "PRIVATE-ADDRESS"}
        encoded = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
        token = f"eyJhbGciOiJIUzI1NiJ9.{encoded}.c2lnbmF0dXJl"
        entry = {"startedDateTime": "2026-12-11T22:00:00Z", "request": {
            "url": "https://balcaodigital.e-redes.pt/ms/auth/auth/signin?private=SECRET",
            "method": "POST", "postData": {"text": "PRIVATE-PASSWORD"}}, "response": {
            "status": 200, "headers": [{"name": "Set-Cookie", "value": f"aat={token}; HttpOnly"}],
            "content": {"text": json.dumps({"Body": {"Success": True, "Result": {"token": token}}})}}}
        report = summarize({"log": {"entries": [entry]}})
        output = json.dumps(report)
        for secret in [token, "PRIVATE-NIF", "PRIVATE-ADDRESS", "PRIVATE-PASSWORD", "SECRET"]:
            self.assertNotIn(secret, output)
        self.assertEqual(report["unverified_jwt_lifetimes_seconds"], [5460])
        self.assertEqual(report["observed_distinct_auth_response_jwts"], 1)
        self.assertTrue(report["observations"][0]["signin_success_reported"])

    def test_does_not_confuse_http_success_with_active_session(self):
        entry = {"request": {"url": "https://balcaodigital.e-redes.pt/session", "method": "GET"},
                 "response": {"status": 200, "content": {"text": '{"token":false}'}}}
        report = summarize({"log": {"entries": [entry]}})
        self.assertFalse(report["observations"][0]["session_active_reported"])
        self.assertEqual(report["observed_distinct_auth_response_jwts"], 0)

    def test_foreign_origins_and_token_paths_are_excluded(self):
        urls = ["https://balcaodigital.e-redes.pt.attacker.example/session",
                "http://balcaodigital.e-redes.pt/session",
                "https://balcaodigital.e-redes.pt:444/session",
                "https://balcaodigital.e-redes.pt/readings/download-export/SECRET"]
        entries = [{"request": {"url": u, "method": "GET"}, "response": {"status": 200}} for u in urls]
        self.assertEqual(summarize({"log": {"entries": entries}})["observations"], [])

    def test_captcha_is_distinct_from_expired_auth(self):
        entry = {"request": {"url": "https://balcaodigital.e-redes.pt/ms/reading/data-usage/edm/get", "method": "POST"},
                 "response": {"status": 403, "headers": [{"name": "reCAPTCHA", "value": "true"}],
                              "content": {"text": "PRIVATE-ENERGY"}}}
        report = summarize({"log": {"entries": [entry]}})
        self.assertTrue(report["observations"][0]["recaptcha_header_present"])
        self.assertNotIn("PRIVATE-ENERGY", json.dumps(report))


if __name__ == "__main__":
    unittest.main()
