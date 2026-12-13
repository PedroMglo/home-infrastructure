"""Credential replay stays bound to its source, family and portal origin."""

import copy
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from energy.eredes.auth_cache import REPO
from energy.eredes.auth_probe import BASE
from energy.eredes.interactive_archive import restore, validate_envelope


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

    def test_branch_transition_never_relabels_an_old_credential(self):
        with self.assertRaisesRegex(ValueError, "untrusted_interactive_envelope"):
            validate_envelope(self.envelope, "load_profile", 123, branch="airflow")
        migrated = {**self.envelope, "branch": "airflow"}
        validate_envelope(migrated, "load_profile", 123, branch="airflow")
        with self.assertRaisesRegex(ValueError, "untrusted_interactive_envelope"):
            validate_envelope(migrated, "load_profile", 123)

    def test_new_branch_never_downloads_old_branch_portal_or_tls_artifacts(self):
        candidate = {"name": "eredes-interactive-credentials-daily-v1", "id": 5,
                     "workflow_run": {"head_branch": "dev", "id": 122}, "size_in_bytes": 100}
        with patch.dict(os.environ, {"GITHUB_RUN_ID": "123"}), \
                patch("energy.eredes.interactive_archive.trusted_context", return_value="airflow"), \
                patch("energy.eredes.interactive_archive.api", return_value={"artifacts": [candidate]}) as api, \
                patch("energy.eredes.interactive_archive.command") as command:
            self.assertFalse(restore(Path("/unused"), "daily", tls_only=True, allow_missing=True)["tls_cache_restored"])
            api.assert_called_once()
            command.assert_not_called()

    def test_unauthorized_cookies_are_rejected_without_logging_values(self):
        for field, value in (("domain", "attacker.invalid"), ("name", "unrelated_cookie"),
                             ("secure", False), ("path", "/other"), ("value", "")):
            envelope = copy.deepcopy(self.envelope)
            envelope["portal"]["cookies"][0][field] = value
            with self.assertRaises(ValueError) as error:
                validate_envelope(envelope, "load_profile", 123)
            self.assertNotIn("SYNTHETIC", str(error.exception))

    def test_only_absent_tls_cache_allows_normal_bootstrap_not_a_corrupt_archive(self):
        env = {"GITHUB_REF_NAME": "dev", "GITHUB_RUN_ID": "123"}
        with patch.dict(os.environ, env), patch("energy.eredes.interactive_archive.trusted_context", return_value="dev"), \
                patch("energy.eredes.interactive_archive.api", return_value={"artifacts": []}):
            self.assertFalse(restore(Path("/unused"), "daily", tls_only=True, allow_missing=True)["tls_cache_restored"])
            with self.assertRaises(ValueError):
                restore(Path("/unused"), "daily", allow_missing=True)
        candidate = {"name": "eredes-interactive-credentials-daily-v1", "id": 5,
                     "workflow_run": {"head_branch": "dev", "id": 122}, "size_in_bytes": 0}
        run = {"status": "completed", "head_branch": "dev", "event": "workflow_dispatch",
               "repository": {"full_name": REPO}, "path": ".github/workflows/pipeline.yml"}
        with patch.dict(os.environ, env), patch("energy.eredes.interactive_archive.trusted_context", return_value="dev"), \
                patch("energy.eredes.interactive_archive.api", side_effect=[{"artifacts": [candidate]}, run]):
            with self.assertRaisesRegex(ValueError, "interactive_archive_size_limit"):
                restore(Path("/unused"), "daily", tls_only=True, allow_missing=True)


if __name__ == "__main__":
    unittest.main()
