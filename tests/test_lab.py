"""Lab lifecycle safety; all tests use temporary data and mocked Podman."""
import io
import os
import hashlib
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.environ.get('HOME_SOURCE', str(Path(__file__).resolve().parents[1])))
import home as lab


class LabTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        source = json.loads((lab.ROOT / 'home.json').read_text())
        (self.root / 'home.json').write_text(json.dumps(source))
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
        (self.root / 'home.json').write_text(json.dumps(data))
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


    def seed_sources(self):
        folder = self.root / 'seeds'
        folder.mkdir()
        for name in lab.SEEDS:
            (folder / name).write_text('public seed\n')

    def test_initialize_preserves_private_configuration_and_seeds_missing_files(self):
        folder = self.data()
        self.seed_sources()
        before = (folder / 'configuration.yaml').read_bytes()
        lab.initialize_config(folder)
        self.assertEqual((folder / 'configuration.yaml').read_bytes(), before)
        self.assertEqual((folder / 'home-profile.yaml').stat().st_mode & 0o777, 0o600)
        (folder / 'home-profile.yaml').write_text('private user changes\n')
        lab.initialize_config(folder)
        self.assertEqual((folder / 'home-profile.yaml').read_text(), 'private user changes\n')

    def test_initialize_rejects_dangling_symlink_before_writing(self):
        folder = self.data()
        self.seed_sources()
        (folder / 'home-profile.yaml').symlink_to(self.root / 'missing')
        with self.assertRaises(ValueError):
            lab.initialize_config(folder)
        self.assertFalse((folder / 'home-dashboard.yaml').exists())

    def test_unreviewed_network_profile_is_refused(self):
        data = lab.spec()
        data['network_profile'] = 'host'
        (self.root / 'home.json').write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            lab.spec()

    def test_profile_change_never_reconfigures_an_existing_network(self):
        from types import SimpleNamespace
        data = lab.spec() | {'network_profile': 'connected'}
        value = dict(internal=True, driver='bridge', labels={lab.LABEL: str(self.root)},
                     subnets=[{'subnet': data['subnet']}])
        with patch.object(lab, 'podman', return_value=SimpleNamespace(returncode=0, stdout=json.dumps([value]))) as call:
            with self.assertRaises(ValueError):
                lab.ensure_network(data)
        self.assertEqual(call.call_count, 1)


    def test_connected_start_refuses_physical_route_before_container_operations(self):
        from types import SimpleNamespace
        response = SimpleNamespace(returncode=0, stdout=json.dumps([{'dev': 'eth0'}]), stderr='')
        with patch.object(lab, 'run', return_value=response), patch.object(lab, 'inspect') as inspect:
            with self.assertRaises(ValueError):
                lab.start(lab.spec() | {'network_profile': 'connected'})
        inspect.assert_not_called()

    def test_vpn_route_check_allows_proton_with_blocked_ipv6(self):
        from types import SimpleNamespace
        responses = [SimpleNamespace(returncode=0, stdout=json.dumps([{'dev': 'proton0'}]), stderr=''),
                     SimpleNamespace(returncode=2, stdout='', stderr='Network is unreachable')]
        with patch.object(lab, 'run', side_effect=responses):
            lab.check_vpn_routes()

    def migration_sources(self):
        self.seed_sources()
        (self.root / 'seeds/configuration.yaml').write_text('frontend: {}\nautomation: !include automations.yaml\n')
        (self.root / 'migrations').mkdir()
        (self.root / 'migrations/ui-editors-v1.yaml').write_text('frontend: {}\n')

    def test_configure_preserves_user_automations_and_creates_recovery_archive(self):
        folder = self.data()
        self.migration_sources()
        (folder / 'automations.yaml').write_text('private-user-automations\n')
        with patch.object(lab, 'stopped'):
            result = lab.configure()
        self.assertTrue(Path(result['safeguard']).is_file())
        self.assertEqual((folder / 'automations.yaml').read_text(), 'private-user-automations\n')
        self.assertEqual((folder / 'configuration.yaml').stat().st_mode & 0o777, 0o600)
        self.assertEqual((folder / 'configuration.yaml').read_bytes(), (self.root / 'seeds/configuration.yaml').read_bytes())
        with patch.object(lab, 'stopped'):
            self.assertFalse(lab.configure()['changed'])

    def test_configure_refuses_custom_configuration_without_creating_backup(self):
        folder = self.data()
        self.migration_sources()
        (folder / 'configuration.yaml').write_text('private-custom-config\n')
        with patch.object(lab, 'stopped'), patch.object(lab, 'snapshot') as backup:
            with self.assertRaises(ValueError):
                lab.configure()
        backup.assert_not_called()
        self.assertEqual((folder / 'configuration.yaml').read_text(), 'private-custom-config\n')

    def test_migration_requires_stopped_container(self):
        with patch.object(lab, 'inspect', return_value={'State': {'Running': True}}), \
                patch.object(lab, 'configuration_plan') as plan:
            with self.assertRaises(ValueError):
                lab.configure()
        plan.assert_not_called()

    def test_development_cannot_use_production_port_or_network(self):
        data = lab.spec() | dict(deployment='development', port=18123, subnet='10.203.0.0/24')
        (self.root / 'home.json').write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            lab.spec()
        data.update(port=18124, subnet='10.204.0.0/24')
        (self.root / 'home.json').write_text(json.dumps(data))
        self.assertEqual(lab.spec()['port'], 18124)

    def test_development_cannot_use_production_supervisor(self):
        with patch.object(lab, 'start') as start:
            with self.assertRaises(ValueError):
                lab.supervise(dict(deployment='development'))
        start.assert_not_called()

    def test_start_of_existing_instance_never_spawns_test_container(self):
        with patch.object(lab, 'check_vpn_routes'), \
                patch.object(lab, 'inspect', return_value={'State': {'Running': True}}), \
                patch.object(lab, 'podman') as runtime:
            result = lab.start(lab.spec())
        runtime.assert_not_called()
        self.assertFalse(result['changed'])

    def test_failed_upgrade_evidence_is_not_mislabelled_as_a_restorable_old_backup(self):
        folder = self.data()
        candidate = 'ghcr.io/home-assistant/home-assistant@sha256:' + 'a' * 64
        with patch.object(lab, 'stopped'):
            original = lab.snapshot()
            (folder / 'configuration.yaml').write_text('failed candidate state\n')
            result = lab.restore(Path(original['path']), failed_image=candidate)
        self.assertEqual((folder / 'configuration.yaml').read_text(), 'frontend: {}\n')
        sidecar = json.loads(Path(result['safeguard'] + '.json').read_text())
        self.assertEqual(sidecar['image'], candidate)
        self.assertFalse(sidecar['restorable'])
        with self.assertRaises(ValueError):
            lab.validate_archive(Path(result['safeguard']))
