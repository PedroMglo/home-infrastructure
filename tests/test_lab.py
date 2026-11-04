"""Lab lifecycle safety; all tests use temporary data and mocked Podman."""
import io
import hashlib
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lab


class LabTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        source = json.loads((lab.ROOT / 'lab.json').read_text())
        (self.root / 'lab.json').write_text(json.dumps(source))
        self.patch = patch.object(lab, 'ROOT', self.root)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def data(self):
        folder = self.root / '.state/config'
        folder.mkdir(parents=True)
        (folder / 'configuration.yaml').write_text('frontend: {}\n')
        return folder

    def test_backups_roundtrip_and_safeguard(self):
        folder = self.data()
        with patch.object(lab, 'stopped'):
            original = lab.snapshot()
            self.assertEqual(Path(original['path']).stat().st_mode & 0o777, 0o600)
            (folder / 'configuration.yaml').write_text('changed\n')
            result = lab.restore(Path(original['path']))
            self.assertEqual((folder / 'configuration.yaml').read_text(), 'frontend: {}\n')
            self.assertTrue(Path(result['safeguard']).is_file())
            self.assertFalse(result['running'])

    def test_archive_rejects_escape_and_links(self):
        for name, kind in (('../escape', None), ('config/link', tarfile.SYMTYPE), ('/abs', None)):
            path = self.root / 'bad.tar.gz'
            with tarfile.open(path, 'w:gz') as tar:
                entry = tarfile.TarInfo(name)
                if kind:
                    entry.type = kind
                    entry.linkname = '/etc/passwd'
                else:
                    entry.size = 1
                tar.addfile(entry, None if kind else io.BytesIO(b'x'))
            meta = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), image=lab.spec()['image'])
            Path(str(path) + '.json').write_text(json.dumps(meta))
            with self.assertRaises(ValueError):
                lab.validate_archive(path)

    def test_checksum_mismatch_refused(self):
        self.data()
        with patch.object(lab, 'stopped'):
            value = lab.snapshot()
        path = Path(value['path'])
        path.write_bytes(path.read_bytes() + b'x')
        with self.assertRaises(ValueError):
            lab.validate_archive(path)

    def test_backup_refuses_symlink_data(self):
        folder = self.data()
        (folder / 'secret').symlink_to('/etc/passwd')
        with patch.object(lab, 'stopped'), self.assertRaises(ValueError):
            lab.snapshot()

    def test_mutations_refuse_running_lab(self):
        with patch.object(lab, 'inspect', return_value={'State': {'Running': True}}), self.assertRaises(ValueError):
            lab.stopped()

    def test_project_lock_excludes_competing_writers(self):
        with lab.lock(), self.assertRaises(BlockingIOError), lab.lock():
            pass

    def test_image_must_be_pinned(self):
        data = lab.spec()
        data['image'] = 'ghcr.io/home-assistant/home-assistant:stable'
        (self.root / 'lab.json').write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            lab.spec()

    def test_sidecar_symlink_is_refused(self):
        self.data()
        with patch.object(lab, 'stopped'):
            value = lab.snapshot()
        path = Path(value['path'])
        sidecar = Path(str(path) + '.json')
        target = self.root / 'metadata.json'
        sidecar.rename(target)
        sidecar.symlink_to(target)
        with self.assertRaises(ValueError):
            lab.validate_archive(path)
