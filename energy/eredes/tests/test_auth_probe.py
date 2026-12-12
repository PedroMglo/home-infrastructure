"""Private auth values cannot escape through diagnostics, including JWT claims."""

import base64
import json
import os
import unittest
from unittest.mock import Mock, patch

from energy.eredes.auth_probe import is_signin_url, signin_result, timing
from energy.eredes.remote_login import SetupError, service_environment, validate_remote_password, wait_for_owner_security


class ProbePrivacyTests(unittest.TestCase):
    def test_expired_session_requests_login_then_waits_for_profile_not_another_captcha(self):
        page = Mock(url="https://balcaodigital.e-redes.pt/login")
        page.get_by_role.return_value.is_visible.return_value = False
        report = {"status": "authenticated", "confirmed_profile_generation": 1,
                  "source_session_reauthentication_required": True}
        phases, steps = [], []
        def finish_login():
            steps.append(1)
            report.update(accepted_login_generation=2, source_session_reauthentication_required=False,
                          confirmed_profile_generation=2 if len(steps) == 2 else 1,
                          profile_reconfirmation_required=len(steps) == 1,
                          profile_response_confirmed=len(steps) == 2)
            if len(steps) == 2:
                page.url = "https://balcaodigital.e-redes.pt/home"
        with patch("energy.eredes.remote_login.time.monotonic", side_effect=[0, 0, 1, 2]):
            wait_for_owner_security(page, deadline=5, report=report, phase=phases.append, layout=finish_login)
        self.assertEqual(phases, ["manual_login_required", "confirming_session"])
        page.click.assert_not_called()

    def test_renewed_login_waits_for_a_fresh_profile_before_ui_recovery(self):
        page = Mock()
        page.get_by_role.return_value.is_visible.return_value = True
        report, phases = {"status": "authenticated", "confirmed_profile_generation": 1}, []
        steps = []
        def renew_then_confirm():
            steps.append(1)
            report.update(accepted_login_generation=2, profile_response_confirmed=len(steps) == 2,
                          confirmed_profile_generation=2 if len(steps) == 2 else 1)
        with patch("energy.eredes.remote_login.time.monotonic", side_effect=[0, 0, 1, 2]):
            elapsed = wait_for_owner_security(page, deadline=5, report=report,
                phase=phases.append, layout=renew_then_confirm)
        self.assertEqual(elapsed, 2)
        self.assertEqual(len(steps), 2)
        self.assertEqual(phases, ["manual_security_challenge_required"])
        self.assertEqual(page.wait_for_timeout.call_count, 2)
        page.click.assert_not_called()

    def test_password_format_error_never_echoes_the_value(self):
        private_value = "SYNTHETIC_very_private\npassword"
        with self.assertRaises(SetupError) as error:
            validate_remote_password(private_value)
        self.assertNotIn(private_value, str(error.exception))
        validate_remote_password("SYNTHETIC-32-CHARACTER-ASCII-ENTRY")
        self.assertEqual(validate_remote_password("SYNTHETIC-32-CHARACTER-ASCII-ENTRY\r\n"),
                         "SYNTHETIC-32-CHARACTER-ASCII-ENTRY")

    def test_gateway_services_do_not_receive_portal_or_cloud_credentials(self):
        with patch.dict(os.environ, {"EREDES_PASSWORD": "SYNTHETIC_SECRET",
                                     "EREDES_REMOTE_PASSWORD": "SYNTHETIC_SECRET",
                                     "ACTIONS_ID_TOKEN_REQUEST_TOKEN": "SYNTHETIC_SECRET",
                                     "GH_TOKEN": "SYNTHETIC_SECRET", "PATH": "/trusted/bin"}, clear=True):
            self.assertEqual(service_environment(), {"PATH": "/trusted/bin"})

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
