"""Cloud promotion must not cross branches or silently replay stale OAuth state."""

import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from energy.eredes import auth_cache
from energy.eredes.transport import TransportError


class CloudCredentialBoundaries(unittest.TestCase):
    def setUp(self):
        context = patch.dict(os.environ, {
            "GITHUB_REPOSITORY": auth_cache.REPO, "GITHUB_REF_NAME": "dev",
            "GITHUB_REF": "refs/heads/dev", "GITHUB_EVENT_NAME": "workflow_dispatch",
            "GITHUB_RUN_ID": "123"}, clear=True)
        context.start()
        self.addCleanup(context.stop)

    def test_existing_branch_remains_default_and_new_branch_requires_explicit_selection(self):
        self.assertEqual(auth_cache.trusted_context(), "dev")
        for branch in ("dev", "airflow"):
            with patch.dict(os.environ, {"EREDES_COLLECTOR_BRANCH": branch,
                    "GITHUB_REF_NAME": branch, "GITHUB_REF": "refs/heads/" + branch}):
                self.assertEqual(auth_cache.trusted_context(), branch)
        for change in ({"GITHUB_REF_NAME": "airflow", "GITHUB_REF": "refs/heads/airflow"},
                       {"GITHUB_REF": "refs/tags/dev"}, {"GITHUB_REF": ""},
                       {"GITHUB_REPOSITORY": "other/repo"}, {"GITHUB_EVENT_NAME": "pull_request"},
                       {"EREDES_COLLECTOR_BRANCH": "main"}, {"EREDES_COLLECTOR_BRANCH": "DEV"}):
            with self.subTest(change=change), patch.dict(os.environ, change):
                with self.assertRaisesRegex(TransportError, "untrusted_cloud_context"):
                    auth_cache.trusted_context()

    def test_first_candidate_run_never_uses_an_implicit_bootstrap(self):
        env = {"EREDES_COLLECTOR_BRANCH": "airflow", "GITHUB_REF_NAME": "airflow",
               "GITHUB_REF": "refs/heads/airflow", "EREDES_RCLONE_CONFIG": "SYNTHETIC"}
        with patch.dict(os.environ, env), patch.object(auth_cache, "api", return_value={"artifacts": []}), \
                patch.object(auth_cache, "validate_config") as validate:
            with self.assertRaisesRegex(TransportError, "branch_bootstrap_requires_manual_reset"):
                auth_cache.restore(Path("/unused"))
            validate.assert_not_called()

    def test_only_manual_reset_can_bootstrap_the_candidate(self):
        env = {"EREDES_COLLECTOR_BRANCH": "airflow", "GITHUB_REF_NAME": "airflow",
               "GITHUB_REF": "refs/heads/airflow", "EREDES_RCLONE_CONFIG": "SYNTHETIC",
               "EREDES_RESET_AUTH_CACHE": "true"}
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, env), \
                patch.object(auth_cache, "api", return_value={"artifacts": []}), \
                patch.object(auth_cache, "validate_config"):
            result = auth_cache.restore(Path(root))
            self.assertEqual(result["credential_source"], "explicit_bootstrap_secret")
            self.assertEqual((Path(root) / "rclone.conf").read_text(), "SYNTHETIC")
            self.assertEqual((Path(root) / "rclone.conf").stat().st_mode & 0o777, 0o600)
            with patch.dict(os.environ, {"GITHUB_EVENT_NAME": "schedule"}):
                with self.assertRaisesRegex(TransportError, "credential_reset_requires_manual_dispatch"):
                    auth_cache.restore(Path("/unused"))

    def test_branch_scoped_rotated_cache_wins_over_newer_foreign_artifacts(self):
        env = {"EREDES_COLLECTOR_BRANCH": "airflow", "GITHUB_REF_NAME": "airflow",
               "GITHUB_REF": "refs/heads/airflow"}
        candidates = [{"name": auth_cache.ARTIFACT, "id": identity, "size_in_bytes": 50,
                       "workflow_run": {"head_branch": branch, "id": identity}}
                      for identity, branch in ((900, "dev"), (800, "airflow"))]
        run = {"status": "completed", "head_branch": "airflow", "event": "workflow_dispatch",
               "repository": {"full_name": auth_cache.REPO}, "path": ".github/workflows/pipeline.yml"}
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("credentials.gpg", b"SYNTHETIC-CIPHER")
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, env), \
                patch.object(auth_cache, "api", side_effect=[{"artifacts": candidates}, run]) as api, \
                patch.object(auth_cache, "command", return_value=buffer.getvalue()) as command, \
                patch.object(auth_cache, "crypt", return_value=b"SYNTHETIC-ROTATED"), \
                patch.object(auth_cache, "validate_config"):
            self.assertEqual(auth_cache.restore(Path(root))["credential_source"], "encrypted_rotated_cache")
            api.assert_called_with("actions/runs/800")
            self.assertTrue(command.call_args.args[0][-1].endswith("/artifacts/800/zip"))
            self.assertEqual((Path(root) / "rclone.conf").read_bytes(), b"SYNTHETIC-ROTATED")

    def test_bad_cache_provenance_cannot_fall_back_to_bootstrap(self):
        candidate = {"name": auth_cache.ARTIFACT, "id": 5, "size_in_bytes": 50,
                     "workflow_run": {"head_branch": "dev", "id": 122}}
        run = {"status": "completed", "head_branch": "dev", "event": "pull_request"}
        with patch.object(auth_cache, "api", side_effect=[{"artifacts": [candidate]}, run]), \
                patch.object(auth_cache, "command") as command:
            with self.assertRaisesRegex(TransportError, "no_trusted_credential_cache"):
                auth_cache.restore(Path("/unused"))
            command.assert_not_called()


if __name__ == "__main__":
    unittest.main()
