"""Synthetic bootstrap security checks; never touch a real grant or network."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from energy.eredes.pif import prepare_private_handoff as handoff


class Response:
    def __init__(self, value):
        self.content = json.dumps(value).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self, size):
        return self.content[:size]


class PrivateHandoffTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / "connections").mkdir()
        template = handoff.HERE / "connections/onedrive.template.json"
        (self.root / "connections/onedrive.template.json").write_bytes(template.read_bytes())
        self.config = self.root / "dedicated.conf"
        self.config.write_text('[eredes_app]\ntype=onedrive\nclient_id=synthetic-client\n'
                               'drive_type=personal\ntenant=consumers\nroot_folder_id=ROOT\n'
                               'drive_id=DRIVE\naccess_scopes=Files.ReadWrite.AppFolder offline_access\n'
                               'token={"access_token":"SYNTHETIC_ACCESS","refresh_token":"SYNTHETIC_REFRESH"}\n')
        self.config.chmod(0o600)
        self.output = self.root / ".private/bootstrap"
        digest = "a" * 64
        self.alias = "2026/12/" + digest + "-legacy.json"
        self.manifest = {
            "source": "https://balcaodigital.e-redes.pt/consumptions/history",
            "file_type": "load_profile", "extracted_at": "2026-12-11T00:00:00Z",
            "reference_period": {"from": "2026-11-01", "through": "2026-11-30"},
            "sha256": digest, "original_name": "SYNTHETIC.xlsx",
            "contract_version": "eredes.portal.xlsx/observed-unparsed-v1", "bytes": 10,
            "remote_path": "load_profile/2026/12/" + digest + ".xlsx",
            "status": "verified_uploaded", "remote_integrity": "sha256_readback_verified",
            "semantic_validation": "PENDING_PIF"}
        clean = {k: self.manifest[k] for k in ("source", "file_type", "extracted_at", "reference_period",
                                              "sha256", "original_name", "contract_version")}
        self.canonical_path = "manifests/2026/12/" + hashlib.sha256(handoff.canonical(clean)).hexdigest() + ".json"
        self.remote = patch.object(handoff, "OneDrive").start().return_value
        self.addCleanup(patch.stopall)
        self.remote.read.side_effect = lambda path, limit: json.dumps(self.manifest).encode()
        patch.object(handoff, "HERE", self.root).start()
        self.opener = patch.object(handoff, "build_opener").start().return_value
        redirect = HTTPError("https://graph.microsoft.com/synthetic", 302, "Found",
                             {"Location": "https://download.example.test/private?token=SYNTHETIC_SIGNED"}, None)
        self.addCleanup(redirect.close)
        self.opener.open.side_effect = [Response({"id": "ROOT", "folder": {},
                                                  "parentReference": {"driveId": "DRIVE"}}),
                                        Response({"id": "BLOB", "size": 10, "file": {}}), redirect]

    def prepare(self):
        return handoff.prepare(self.config, "synthetic-client", self.alias, self.output)

    def test_only_minimal_secret_and_inactive_proposal_no_signed_url_saved(self):
        result = self.prepare()
        self.assertFalse(result["energy_bytes_downloaded"])
        self.assertEqual(self.remote.read.call_args_list[1].args[0], self.canonical_path)
        secret = self.output / "secrets/energy.eredes.onedrive.v1"
        self.assertEqual(set(json.loads(secret.read_text())), {"client_id", "refresh_token", "scope"})
        self.assertEqual(secret.stat().st_mode & 0o777, 0o600)
        self.assertEqual(secret.parent.stat().st_mode & 0o777, 0o700)
        connection = json.loads((self.output / "onedrive.proposed.json").read_text())
        self.assertFalse(connection["active"])
        self.assertEqual(connection["config"]["download_hosts"], ["download.example.test"])
        for path in self.output.rglob("*"):
            if path.is_file():
                self.assertNotIn("SYNTHETIC_SIGNED", path.read_text())
                self.assertNotIn("SYNTHETIC_ACCESS", path.read_text())
        for call in self.opener.open.call_args_list:
            self.assertTrue(call.args[0].full_url.startswith("https://graph.microsoft.com/v1.0/"))

    def test_rotated_secret_cannot_be_overwritten_by_bootstrap(self):
        self.prepare()
        secret = self.output / "secrets/energy.eredes.onedrive.v1"
        secret.write_text('"SYNTHETIC_ROTATED"')
        with self.assertRaisesRegex(handoff.HandoffError, "new_private_handoff_directory_required"):
            self.prepare()
        self.assertEqual(secret.read_text(), '"SYNTHETIC_ROTATED"')

    def test_alias_without_equivalent_contract_creates_no_handoff(self):
        different = {**self.manifest, "source": "https://invalid.example.test"}
        self.remote.read.side_effect = [json.dumps(self.manifest).encode(), json.dumps(different).encode()]
        with self.assertRaisesRegex(handoff.HandoffError, "canonical_contract_mismatch"):
            self.prepare()
        self.assertFalse(self.output.exists())
        self.opener.open.assert_not_called()


if __name__ == "__main__":
    unittest.main()
