import copy
from datetime import timedelta
import hashlib
import io
import json
from pathlib import Path
import sys
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from casa_migration.contracts.eredes import admit_original


def fixture(content=b'{"Body":{"Success":true,"Result":[]}}'):
    digest = hashlib.sha256(content).hexdigest()
    return {
        "source": "https://balcaodigital.e-redes.pt/ms/reading/data-usage/edm/get",
        "file_type": "readings", "extracted_at": "2026-12-12T10:00:00Z",
        "reference_period": {"from": "2026-11-03", "through": "2026-12-12"},
        "sha256": digest, "original_name": "readings.json",
        "contract_version": "eredes.portal.edm.request-1/observed-2026-12-12",
        "bytes": len(content), "remote_path": f"readings/2026/12/{digest}.json",
        "status": "verified_uploaded", "remote_integrity": "sha256_readback_verified",
        "semantic_validation": "PENDING_PIF", "landing_contract_version": "eredes.landing/1",
    }, content


def browser_fixture(content=None):
    if content is None:
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as archive:
            for name, value in (('[Content_Types].xml', '<Types/>'), ('xl/workbook.xml', '<workbook/>')):
                archive.writestr(zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0)), value)
        content = buffer.getvalue()
    manifest, _ = fixture(content)
    manifest.update(source='https://balcaodigital.e-redes.pt/consumptions/history', file_type='load_profile',
                    original_name='synthetic.xlsx', contract_version='eredes.portal.xlsx/observed-unparsed-v1',
                    reference_period={'from': '2026-11-01', 'through': '2026-11-30'},
                    transport='official_browser_export')
    manifest['remote_path'] = manifest['remote_path'].replace('readings/', 'load_profile/').replace('.json', '.xlsx')
    return manifest, content


class OriginalAdmissionTests(unittest.TestCase):
    def reject(self, manifest, content):
        with self.assertRaisesRegex(ValueError, "^eredes_original_admission_failed$"):
            admit_original(manifest, content)

    def test_legacy_bytes_and_manifest_are_unchanged(self):
        manifest, content = fixture()
        before = copy.deepcopy(manifest)
        result = admit_original(manifest, content)
        self.assertEqual(result.content, content)
        self.assertEqual(json.loads(result.metadata_json), before)
        self.assertEqual(manifest, before)
        self.assertEqual(result.captured_at.utcoffset(), timedelta(0))
        self.assertEqual(result, admit_original(manifest, content))

    def test_same_binary_new_capture_keeps_two_provenances(self):
        manifest, content = fixture()
        first = admit_original(manifest, content)
        manifest["extracted_at"] = "2026-12-13T10:00:00Z"
        later = admit_original(manifest, content)
        self.assertEqual(first.sha256, later.sha256)
        self.assertNotEqual(first.manifest_id, later.manifest_id)

    def test_binary_revision_has_new_identity(self):
        old_manifest, old_bytes = fixture()
        new_manifest, new_bytes = fixture(b'{"Body":{"Success":true,"Result":[1]}}')
        self.assertNotEqual(admit_original(old_manifest, old_bytes).sha256,
                            admit_original(new_manifest, new_bytes).sha256)

    def test_documented_browser_envelope_preserves_metadata_and_two_captures(self):
        manifest, content = browser_fixture()
        path = 'manifests/2026/12/' + manifest['sha256'] + '-november.json'
        original = copy.deepcopy(manifest)
        legacy = admit_original(manifest, content, source_manifest_path=path)
        canonical = copy.deepcopy(manifest)
        del canonical['transport']
        self.assertEqual(json.loads(legacy.metadata_json), original)
        self.assertEqual(manifest, original)
        self.assertEqual(legacy.source_manifest_path, path)
        self.assertEqual(legacy.sha256, admit_original(canonical, content).sha256)
        self.assertNotEqual(legacy.manifest_id, admit_original(canonical, content).manifest_id)

    def test_browser_transport_is_not_a_generic_extra_field(self):
        for value in ('unknown', 'official_browser_export malicious', None):
            manifest, content = browser_fixture()
            manifest['transport'] = value
            self.reject(manifest, content)
        manifest, content = fixture()
        manifest['transport'] = 'official_browser_export'
        self.reject(manifest, content)

    def test_legacy_filename_proof_cannot_be_reused_for_another_window(self):
        manifest, content = browser_fixture()
        good = 'manifests/2026/12/' + manifest['sha256'] + '-november.json'
        for path in (good.replace(manifest['sha256'], '0' * 64), good.replace('november', 'december'),
                     good.replace('/2026/12/', '/2026/11/'), good.replace('manifests/', '../')):
            with self.assertRaisesRegex(ValueError, '^eredes_original_admission_failed$'):
                admit_original(manifest, content, source_manifest_path=path)
        manifest['reference_period'] = {'from': '2026-12-01', 'through': '2026-12-12'}
        with self.assertRaisesRegex(ValueError, '^eredes_original_admission_failed$'):
            admit_original(manifest, content, source_manifest_path=good)

    def test_integrity_transport_and_private_errors(self):
        for key, value in {
            "sha256": "0" * 64, "bytes": True, "source": "https://private.invalid/secret",
            "remote_path": "../../secret", "original_name": "../secret.json",
            "remote_integrity": "unknown", "semantic_validation": "validated",
            "extracted_at": "2026-12-12T10:00:00", "contract_version": "unknown",
        }.items():
            with self.subTest(key=key):
                manifest, content = fixture()
                manifest[key] = value
                self.reject(manifest, content)

    def test_unknown_power_and_landings_fail_closed(self):
        for key, value in [("file_type", "monthly_power"),
                           ("landing_contract_version", "eredes.landing/3")]:
            manifest, content = fixture()
            manifest[key] = value
            self.reject(manifest, content)

    def test_periods_and_unearned_semantics_fail_closed(self):
        for period in [{"from": "2026-10-25", "through": "2026-12-12"},
                       {"from": "2026-12-13", "through": "2026-12-12"}]:
            manifest, content = fixture()
            manifest["reference_period"] = period
            self.reject(manifest, content)
        manifest, content = fixture()
        manifest["unexpected"] = "private"
        self.reject(manifest, content)

    def test_requested_calendar_month_does_not_claim_coverage(self):
        manifest, content = fixture()
        manifest.update(file_type="load_profile", contract_version="eredes.portal.edm.calendar-month/1",
                        landing_contract_version="eredes.landing/2",
                        reference_period_semantics="source_requested_calendar_month")
        manifest["reference_period"] = {"from": "2026-12-01", "through": "2026-12-31"}
        manifest["remote_path"] = manifest["remote_path"].replace("readings/", "load_profile/")
        self.assertEqual(admit_original(manifest, content).content, content)
        manifest["reference_period"]["through"] = "2026-12-30"
        self.reject(manifest, content)

    def test_nonfinite_or_malformed_json_is_rejected(self):
        for content in [b"not json", b'{"value":NaN}', b"\xff"]:
            manifest, data = fixture(content)
            self.reject(manifest, data)

    def test_xlsx_is_archived_without_evaluating_workbook(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("[Content_Types].xml", "<Types/>")
            archive.writestr("xl/workbook.xml", "<workbook/>")
        content = buffer.getvalue()
        manifest, _ = fixture(content)
        manifest.update(original_name="readings.xlsx",
                        source="https://balcaodigital.e-redes.pt/readings/history",
                        contract_version="eredes.portal.readings-xlsx/observed-2026-12-12")
        manifest["remote_path"] = manifest["remote_path"].replace(".json", ".xlsx")
        self.assertEqual(admit_original(manifest, content).file_format, "xlsx")
        self.reject(manifest, content[:-30])


if __name__ == "__main__":
    unittest.main()
