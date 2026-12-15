"""Failed loads and linked paths must not publish qualification evidence."""

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'dlt/pipelines'))
from load_artifacts import write_load_info  # noqa: E402


class LoadArtifactSafetyTests(unittest.TestCase):
    def test_failed_load_never_publishes_evidence(self):
        info = Mock()
        info.raise_on_failed_jobs.side_effect = RuntimeError('failed native job')
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'attempt' / 'dlt'
            with self.assertRaises(RuntimeError):
                write_load_info(info, target)
            self.assertFalse(target.exists())
            info.asdict.assert_not_called()

    def test_relative_path_cannot_write_into_the_bundle(self):
        info = Mock()
        with self.assertRaises(ValueError):
            write_load_info(info, 'dlt')
        info.asdict.assert_not_called()

    def test_linked_directory_cannot_redirect_artifacts(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            real = root / 'real'
            real.mkdir()
            linked = root / 'linked'
            linked.symlink_to(real, target_is_directory=True)
            with self.assertRaises(ValueError):
                write_load_info(Mock(), linked / 'dlt')
            self.assertEqual(list(real.iterdir()), [])

    def test_linked_file_cannot_overwrite_another_attempt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            prior = root / 'prior.json'
            prior.write_text('prior evidence')
            folder = root / 'dlt'
            folder.mkdir()
            (folder / 'load_info.json').symlink_to(prior)
            with self.assertRaises(ValueError):
                write_load_info(Mock(), folder)
            self.assertEqual(prior.read_text(), 'prior evidence')
