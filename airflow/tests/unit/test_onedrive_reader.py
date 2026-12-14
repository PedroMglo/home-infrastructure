"""Dedicated ingestion read-path tests; no OAuth, network or real manifests."""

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
from casa_migration_onedrive import (  # noqa: E402
    AUTHORITY, INGESTION_CLIENT_ID, AppFolderReader, ArchiveReadError, reviewed_originals,
)
from test_eredes_contract import browser_fixture, fixture  # noqa: E402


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
client_id = ''' + INGESTION_CLIENT_ID + '''
client_secret =
drive_type = personal
tenant = consumers
auth_url = ''' + AUTHORITY + '''/oauth2/v2.0/authorize
token_url = ''' + AUTHORITY + '''/oauth2/v2.0/token
root_folder_id = synthetic-appfolder
drive_id = synthetic-drive
access_scopes = Files.Read offline_access
token = {"access_token":"synthetic-only","refresh_token":"synthetic-only"}
''')
        self.config.chmod(0o600)
        self.reader = AppFolderReader(self.config, INGESTION_CLIENT_ID)

    def test_scopes_and_unsafe_overrides_fail_closed(self):
        original = self.config.read_text()
        for change in (original.replace('Files.Read ', 'Files.ReadWrite.AppFolder '),
                       original.replace('Files.Read ', 'Files.Read.All '),
                       original.replace('Files.Read ', 'Files.Read Files.Read '),
                       original.replace('Files.Read ', 'Files.Read User.Read '),
                       original.replace('offline_access', ''),
                       original.replace('client_secret =', 'client_secret = synthetic-only'),
                       original.replace('tenant = consumers', 'tenant = common'),
                       original.replace('/consumers/', '/common/'),
                       original.replace('login.microsoftonline.com/consumers/oauth2/v2.0/token', 'example.invalid/token'),
                       original + 'region = us\n',
                       original + 'disable_site_permission = true\n',
                       original.replace('personal', 'business'), original + '[other]\ntype=local\n'):
            self.config.write_text(change)
            with self.assertRaises(ArchiveReadError):
                AppFolderReader(self.config, INGESTION_CLIENT_ID)
        self.config.write_text(original)
        self.config.chmod(0o644)
        with self.assertRaisesRegex(ArchiveReadError, 'private_config_required'):
            AppFolderReader(self.config, INGESTION_CLIENT_ID)

    def test_collector_or_other_application_cannot_be_substituted_by_runtime(self):
        self.config.write_text(self.config.read_text().replace(INGESTION_CLIENT_ID, 'synthetic-collector'))
        with self.assertRaisesRegex(ArchiveReadError, '^onedrive_dedicated_read_scope_required$'):
            AppFolderReader(self.config, 'synthetic-collector')

    def test_oauth_renewal_directory_must_be_private(self):
        self.config.parent.chmod(0o755)
        with self.assertRaisesRegex(ArchiveReadError, '^onedrive_private_config_required$'):
            AppFolderReader(self.config, INGESTION_CLIENT_ID)

    def test_separate_native_profile_has_no_secret_and_matches_dedicated_app(self):
        template = ROOT / 'dlt/onedrive-ingestion.conf.example'
        self.config.write_text(template.read_text() + 'token = {"access_token":"synthetic-only",'
                               '"refresh_token":"synthetic-only"}\n')
        AppFolderReader(self.config, INGESTION_CLIENT_ID)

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
        self.assertEqual(got, (original, content, manifest_path(manifest)))

    def test_capture_path_or_binary_tampering_is_rejected(self):
        manifest, content = fixture()
        for path, body in ((manifest_path(manifest), b'{}'), ('manifests/2026/12/' + '0' * 64 + '.json', content)):
            with patch.object(self.reader, '_read', side_effect=[json.dumps(manifest).encode(), body]):
                with self.assertRaisesRegex(ArchiveReadError, 'original_integrity_failed'):
                    self.reader.original(path)

    def test_invalid_manifest_is_rejected_before_fetching_original_bytes(self):
        manifest, _content = fixture()
        with patch.object(self.reader, '_read', return_value=json.dumps(manifest).encode()) as read:
            with self.assertRaisesRegex(ArchiveReadError, '^onedrive_original_integrity_failed$'):
                self.reader.original('manifests/2026/12/' + '0' * 64 + '.json')
        self.assertEqual(read.call_count, 1)

    def test_browser_manifest_is_listed_and_preserved_with_its_source_path(self):
        manifest, content = browser_fixture()
        name = manifest['sha256'] + '-november.json'
        entry = {'Path': name, 'Size': 798, 'IsDir': False}
        with patch.object(self.reader, '_read', return_value=json.dumps([entry]).encode()):
            self.assertEqual(self.reader.manifests('2026/12'), ['manifests/2026/12/' + name])
        path = 'manifests/2026/12/' + name
        with patch.object(self.reader, '_read', side_effect=[json.dumps(manifest).encode(), content]):
            self.assertEqual(self.reader.original(path), (manifest, content, path))
        entry['Path'] = name.replace('november', 'december')
        with patch.object(self.reader, '_read', return_value=json.dumps([entry]).encode()):
            with self.assertRaisesRegex(ArchiveReadError, '^onedrive_manifest_listing_invalid$'):
                self.reader.manifests('2026/12')

    def test_capture_folder_uses_publishers_utc_month(self):
        manifest, content = fixture()
        manifest['extracted_at'] = '2027-01-01T00:30:00+01:00'
        path = manifest_path(manifest)  # UTC is still 2026/12, as in the collector.
        with patch.object(self.reader, '_read', side_effect=[json.dumps(manifest).encode(), content]):
            self.assertEqual(self.reader.original(path), (manifest, content, path))

    def test_reviewed_iterator_keeps_the_physical_manifest_path(self):
        manifest, content = fixture()
        path = manifest_path(manifest)
        reader = SimpleNamespace(manifests=lambda _month: [path],
                                 original=lambda _path: (manifest, content, path))
        self.assertEqual(list(reviewed_originals(reader, ['2026/12'])), [(manifest, content, path)])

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
