import configparser
import calendar
from datetime import datetime
import hashlib
import json
from pathlib import Path
import secrets
import tempfile
import unittest
from zoneinfo import ZoneInfo

from energy.eredes.auth_cache import crypt
from energy.eredes.transport import TransportError, publish, validate_config


class MemoryLanding:
    def __init__(self):
        self.files = {}
        self.writes = 0

    def read(self, path, maximum=None):
        return self.files.get(path)

    def put(self, path, data):
        if path in self.files:
            raise AssertionError("Existing object must never be overwritten")
        self.files[path] = data
        self.writes += 1


def metadata(content, **overrides):
    return {"file_type": "load_profile", "original_name": "synthetic.json",
            "source": "https://balcaodigital.e-redes.pt/consumptions/history",
            "extracted_at": "2026-11-02T12:00:00Z",
            "reference_period": {"from": "2026-10-26", "through": "2026-11-01"},
            "sha256": hashlib.sha256(content).hexdigest(),
            "contract_version": "synthetic/1", **overrides}


class LandingScenarios(unittest.TestCase):
    def test_power_original_keeps_requested_horizon_without_claiming_future_measurements(self):
        content = b'{"Body":{"Success":true,"Result":{"utilitiesDevices":[]}}}'
        description = metadata(content, file_type="monthly_power",
                               source="https://balcaodigital.e-redes.pt/ms/reading/data-usage/edm/get",
                               contract_version="eredes.portal.edm.request-5/observed-2026-12-12",
                               reference_period={"from": "2026-11-01", "through": "2027-04-30"},
                               reference_period_semantics="source_requested_power_window")
        landing = MemoryLanding()
        published = publish(landing, content, description)
        manifest = json.loads(landing.files[published["manifest_path"]])
        self.assertEqual(manifest["landing_contract_version"], "eredes.landing/3")
        self.assertEqual(manifest["reference_period_semantics"], "source_requested_power_window")
        self.assertEqual(manifest["semantic_validation"], "PENDING_PIF")
        self.assertEqual(landing.files[published["remote_path"]], content)
        with self.assertRaises(TransportError):
            publish(MemoryLanding(), content, {**description, "file_type": "readings"})

    def test_current_month_is_explicitly_a_requested_window_not_complete_measurements(self):
        today = datetime.now(ZoneInfo("Europe/Lisbon")).date()
        start = today.replace(day=1)
        end = today.replace(day=calendar.monthrange(today.year, today.month)[1])
        content = b'{"synthetic":1}'
        description = metadata(content, reference_period={"from": start.isoformat(), "through": end.isoformat()},
                               reference_period_semantics="source_requested_calendar_month")
        landing = MemoryLanding()
        published = publish(landing, content, description)
        manifest = json.loads(landing.files[published["manifest_path"]])
        self.assertEqual(manifest["landing_contract_version"], "eredes.landing/2")
        self.assertEqual(manifest["reference_period_semantics"], "source_requested_calendar_month")
        self.assertEqual(manifest["semantic_validation"], "PENDING_PIF")
        for invalid in ({**description, "file_type": "metadata"},
                        {**description, "reference_period": {"from": start.isoformat(),
                                                           "through": f"{today.year + 1}-12-31"}}):
            with self.assertRaises(TransportError):
                publish(MemoryLanding(), content, invalid)

    def test_repeat_is_noop_and_content_duplicate_reuses_binary(self):
        landing, content = MemoryLanding(), b'{"synthetic":1}'
        first = publish(landing, content, metadata(content))
        writes = landing.writes
        second = publish(landing, content, metadata(content))
        self.assertTrue(first["new_binary"])
        self.assertFalse(second["new_binary"])
        self.assertFalse(second["new_manifest"])
        self.assertEqual(landing.writes, writes)
        third = publish(landing, content, metadata(content, extracted_at="2026-12-01T12:00:00Z"))
        self.assertFalse(third["new_binary"])
        self.assertTrue(third["new_manifest"])
        self.assertEqual(sum(name.endswith(".json") and name.startswith("load_profile/")
                             for name in landing.files), 1)

    def test_retroactive_revision_preserves_both_originals(self):
        landing = MemoryLanding()
        original, revised = b'{"synthetic":1}', b'{"synthetic":2}'
        publish(landing, original, metadata(original))
        publish(landing, revised, metadata(revised, extracted_at="2026-12-01T12:00:00Z"))
        self.assertIn(original, landing.files.values())
        self.assertIn(revised, landing.files.values())
        self.assertEqual(sum(path.startswith("manifests/objects/") for path in landing.files), 2)

    def test_remote_corruption_is_never_replaced(self):
        landing, content = MemoryLanding(), b'{"synthetic":1}'
        publish(landing, content, metadata(content))
        path = next(p for p in landing.files if p.startswith("load_profile/"))
        landing.files[path] = b'corrupt'
        writes = landing.writes
        with self.assertRaisesRegex(TransportError, "corrupt_no_overwrite"):
            publish(landing, content, metadata(content))
        self.assertEqual(landing.files[path], b'corrupt')
        self.assertEqual(landing.writes, writes)

    def test_html_disguised_as_excel_is_rejected_before_upload(self):
        landing, content = MemoryLanding(), b'<html>login required</html>'
        with self.assertRaisesRegex(TransportError, "xlsx_container_changed"):
            publish(landing, content, metadata(content, original_name="synthetic.xlsx"))
        self.assertEqual(landing.files, {})

    def test_hash_and_period_guards_do_not_publish_partial_manifests(self):
        landing, content = MemoryLanding(), b'{"synthetic":1}'
        for invalid in [metadata(content, sha256="0" * 64),
                        metadata(content, reference_period={"from": "2026-10-01", "through": "2026-11-01"}),
                        metadata(content, original_name="../outside.json")]:
            with self.assertRaises(TransportError):
                publish(landing, content, invalid)
        self.assertEqual(landing.files, {})


class CredentialScenarios(unittest.TestCase):
    def test_broad_or_foreign_config_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "rclone.conf"
            config = configparser.RawConfigParser()
            config["eredes_app"] = {
                "type": "onedrive", "client_id": "synthetic-client", "tenant": "consumers",
                "drive_type": "personal", "drive_id": "synthetic", "root_folder_id": "synthetic",
                "access_scopes": "Files.ReadWrite.AppFolder offline_access",
                "token": json.dumps({"access_token": "SYNTHETIC", "refresh_token": "SYNTHETIC"}),
            }
            def save():
                with path.open("w") as stream:
                    config.write(stream)
                path.chmod(0o600)
            save()
            validate_config(path, "synthetic-client")
            config["eredes_app"]["access_scopes"] += " Files.ReadWrite.All"
            save()
            with self.assertRaisesRegex(TransportError, "unexpected_credential_scope"):
                validate_config(path, "synthetic-client")

    def test_encrypted_cache_roundtrip_and_wrong_key_rejection(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            key = secrets.token_urlsafe(48)
            clear = b'synthetic refresh credential, never a real secret'
            cipher = crypt(clear, directory, key)
            self.assertNotIn(clear, cipher)
            self.assertEqual(crypt(cipher, directory, key, decrypt=True), clear)
            with self.assertRaises(TransportError):
                crypt(cipher, directory, secrets.token_urlsafe(48), decrypt=True)


if __name__ == "__main__":
    unittest.main()
