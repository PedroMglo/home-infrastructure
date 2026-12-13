"""Personal AppFolder read-path tests; no OAuth, network or real manifests."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'dlt/sources'), str(ROOT / 'scripts')]
from casa_migration_onedrive import AppFolderReader, ArchiveReadError, reviewed_originals  # noqa: E402
from test_eredes_contract import fixture  # noqa: E402


def manifest_path(manifest):
    clean = {k: v for k, v in manifest.items() if k in {
        'source', 'file_type', 'extracted_at', 'reference_period', 'sha256',
        'original_name', 'contract_version', 'reference_period_semantics'}}
    encoded = (json.dumps(clean, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()
    return 'manifests/2026/12/' + hashlib.sha256(encoded).hexdigest() + '.json'


class OneDriveReaderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.config = Path(self.temp.name) / 'rclone.conf'
        self.config.write_text('''[eredes_app]
type = onedrive
client_id = synthetic-public-client
client_secret =
drive_type = personal
tenant = consumers
root_folder_id = synthetic-appfolder
drive_id = synthetic-drive
access_scopes = Files.ReadWrite.AppFolder offline_access
token = {"access_token":"synthetic-only","refresh_token":"synthetic-only"}
''')
        self.config.chmod(0o600)
        self.reader = AppFolderReader(self.config, 'synthetic-public-client')

    def test_scopes_and_unsafe_overrides_fail_closed(self):
        original = self.config.read_text()
        for change in (original.replace('AppFolder', 'All'), original + 'token_url = https://example.invalid\n',
                       original.replace('personal', 'business'), original + '[other]\ntype=local\n'):
            self.config.write_text(change)
            with self.assertRaises(ArchiveReadError):
                AppFolderReader(self.config, 'synthetic-public-client')
        self.config.write_text(original)
        self.config.chmod(0o644)
        with self.assertRaisesRegex(ArchiveReadError, 'private_config_required'):
            AppFolderReader(self.config, 'synthetic-public-client')

    def test_only_native_read_operations_and_no_ambient_credentials(self):
        calls = []
        def run(args, **kw):
            calls.append((args, kw))
            kw['stdout'].write(b'[]')
            return SimpleNamespace(returncode=0)
        with patch('subprocess.run', side_effect=run):
            self.assertEqual(self.reader.manifests('2026/12'), [])
        args, kw = calls[0]
        self.assertIn('lsjson', args)
        self.assertIn('eredes_app:manifests/2026/12', args)
        self.assertFalse(any(x in args for x in ('copy', 'copyto', 'delete', 'sync', 'rcd')))
        self.assertEqual(set(kw['env']), {'PATH'})
        self.assertNotIn('synthetic-only', ' '.join(args))
        self.assertEqual(kw['timeout'], 60)

    def test_listing_rejects_traversal_duplicates_oversize_and_directories(self):
        valid = {'Path': 'a' * 64 + '.json', 'Size': 512, 'IsDir': False}
        for entries in ([{**valid, 'Path': '../secret'}], [valid, valid],
                        [{**valid, 'Size': 16385}], [{**valid, 'IsDir': True}], {'not': 'list'}):
            with patch.object(self.reader, '_read', return_value=json.dumps(entries).encode()):
                with self.assertRaises(ArchiveReadError):
                    self.reader.manifests('2026/12')
        with self.assertRaises(ArchiveReadError):
            self.reader.manifests('../2026/12')

    def test_original_preserves_bytes_and_every_manifest_field(self):
        manifest, content = fixture()
        original = deepcopy(manifest)
        with patch.object(self.reader, '_read', side_effect=[json.dumps(manifest).encode(), content]):
            got = self.reader.original(manifest_path(manifest))
        self.assertEqual(got, (original, content))

    def test_capture_path_or_binary_tampering_is_rejected(self):
        manifest, content = fixture()
        for path, body in ((manifest_path(manifest), b'{}'), ('manifests/2026/12/' + '0' * 64 + '.json', content)):
            with patch.object(self.reader, '_read', side_effect=[json.dumps(manifest).encode(), body]):
                with self.assertRaisesRegex(ArchiveReadError, 'original_integrity_failed'):
                    self.reader.original(path)

    def test_unknown_contract_is_not_relabelled(self):
        manifest, content = fixture()
        manifest['contract_version'] = 'future-not-approved'
        with patch.object(self.reader, '_read', side_effect=[json.dumps(manifest).encode(), content]):
            with self.assertRaisesRegex(ArchiveReadError, 'original_integrity_failed'):
                self.reader.original(manifest_path(manifest))

    def test_process_failure_never_exports_upstream_error_text(self):
        with patch('subprocess.run', return_value=SimpleNamespace(returncode=1)):
            with self.assertRaisesRegex(ArchiveReadError, '^onedrive_read_or_renewal_failed$'):
                self.reader.manifests('2026/12')

    def test_months_bounded_and_no_clock_checkpoint(self):
        manifest, content = fixture()
        reader = SimpleNamespace(manifests=lambda _month: ['synthetic'], original=lambda _path: (manifest, content))
        self.assertEqual(list(reviewed_originals(reader, ['2026/12'])), [(manifest, content)])
        for months in ([], ['2026/12', '2026/12'], ['2026/09'], ['../2026/12']):
            with self.assertRaises(ArchiveReadError):
                list(reviewed_originals(reader, months))
