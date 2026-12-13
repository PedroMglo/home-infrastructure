"""Local deployment guards and recovery: mocked processes, no host changes."""
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, os.environ.get('HOME_SOURCE', str(Path(__file__).resolve().parents[1])))
import deploy


class DeploymentTests(unittest.TestCase):
    def test_tag_rejected_before_any_process_or_private_state(self):
        for tag in ('main', '../dev', 'v1.2.3;id', 'v1.2.3\n'):
            with patch.object(deploy, 'git') as git, self.assertRaises(ValueError):
                deploy.preflight(tag)
            git.assert_not_called()

    def test_dirty_worktree_refused_before_github_or_service_access(self):
        with patch.object(deploy.home, 'spec', return_value={'deployment': 'production'}), \
                patch.object(deploy.os, 'geteuid', return_value=1000), \
                patch.object(deploy, 'git', return_value=' M preserved'), \
                patch.object(deploy.home, 'run') as process:
            with self.assertRaises(ValueError):
                deploy.preflight('v0.1.0')
        process.assert_not_called()

    def test_same_release_is_idempotent(self):
        with patch.object(deploy, 'unit') as unit, patch.object(deploy.home, 'podman') as podman:
            value = deploy.apply(dict(changed=False))
        self.assertFalse(value['applied'])
        unit.assert_not_called()
        podman.assert_not_called()

    def test_config_check_cleans_only_its_labelled_container_after_timeout(self):
        import json
        import subprocess
        owner = json.dumps([{'Config': {'Labels': {deploy.home.LABEL: str(deploy.home.ROOT)}}}])
        responses = [SimpleNamespace(returncode=1), subprocess.TimeoutExpired('podman', 120),
                     SimpleNamespace(returncode=0, stdout=owner), SimpleNamespace(returncode=0)]
        with patch.object(deploy.home, 'podman', side_effect=responses) as podman:
            with self.assertRaises(subprocess.TimeoutExpired):
                deploy.native_check('reviewed-image')
        self.assertEqual(podman.call_args.args[:3], ('stop', '--time', '5'))

    def test_config_check_never_stops_a_resource_with_a_different_owner(self):
        import json
        import subprocess
        owner = json.dumps([{'Config': {'Labels': {deploy.home.LABEL: '/different'}}}])
        responses = [SimpleNamespace(returncode=1), subprocess.TimeoutExpired('podman', 120),
                     SimpleNamespace(returncode=0, stdout=owner)]
        with patch.object(deploy.home, 'podman', side_effect=responses) as podman:
            with self.assertRaises(subprocess.TimeoutExpired):
                deploy.native_check('reviewed-image')
        self.assertEqual(podman.call_count, 3)

    def test_failure_before_start_restores_previous_code_and_compatible_backup(self):
        import contextlib
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / '.state').mkdir()
            plan = dict(changed=True, image='same', previous_image='same', target='new', previous='old')
            with patch.object(deploy.home, 'ROOT', root), \
                    patch.object(deploy.home, 'lock', return_value=contextlib.nullcontext()), \
                    patch.object(deploy.home, 'podman', return_value=SimpleNamespace(returncode=0)), \
                    patch.object(deploy.home, 'inspect', return_value={'State': {'Running': False}}), \
                    patch.object(deploy.home, 'snapshot', return_value={'path': '/private/compatible.tar.gz'}), \
                    patch.object(deploy.home, 'initialize_config'), \
                    patch.object(deploy.home, 'restore') as restore, \
                    patch.object(deploy, 'git') as git, patch.object(deploy, 'unit'), \
                    patch.object(deploy, 'native_check', side_effect=ValueError('invalid YAML')):
                with self.assertRaises(ValueError):
                    deploy.apply(plan)
            self.assertEqual(git.call_args.args, ('switch', '--detach', 'old'))
            restore.assert_called_once_with(Path('/private/compatible.tar.gz'))

    def test_failed_candidate_health_restores_previous_release_and_restarts_service(self):
        import contextlib
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / '.state').mkdir()
            plan = dict(changed=True, image='same', previous_image='same', target='new', previous='old')
            with patch.object(deploy.home, 'ROOT', root), \
                    patch.object(deploy.home, 'lock', side_effect=lambda: contextlib.nullcontext()), \
                    patch.object(deploy.home, 'podman', return_value=SimpleNamespace(returncode=0)), \
                    patch.object(deploy.home, 'inspect', return_value={'State': {'Running': False}}), \
                    patch.object(deploy.home, 'snapshot', return_value={'path': '/private/compatible.tar.gz'}), \
                    patch.object(deploy.home, 'initialize_config'), \
                    patch.object(deploy.home, 'restore') as restore, \
                    patch.object(deploy, 'git') as git, patch.object(deploy, 'unit') as unit, \
                    patch.object(deploy, 'native_check'), \
                    patch.object(deploy, 'wait_http', side_effect=[ValueError('unhealthy'), None]):
                with self.assertRaises(ValueError):
                    deploy.apply(plan)
            self.assertEqual(git.call_args.args, ('switch', '--detach', 'old'))
            restore.assert_called_once_with(Path('/private/compatible.tar.gz'))
            self.assertEqual([c.args[0] for c in unit.call_args_list], ['stop', 'start', 'stop', 'start'])
