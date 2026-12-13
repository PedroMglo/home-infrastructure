#!/usr/bin/env python3
"""Local CD executor for a published, validated release; preview is the default."""
import argparse
import contextlib
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import time
import urllib.error

import home

REPOSITORY = 'PedroMglo/home-infrastructure'
UNIT = 'home-assistant.service'


def git(*args):
    return home.run(['git', '-C', str(home.ROOT), *args]).stdout.strip()


def preflight(tag):
    if not re.fullmatch(r'v\d+\.\d+\.\d+', tag):
        raise ValueError('Selecionar uma tag de release vMAJOR.MINOR.PATCH')
    if os.geteuid() == 0 or home.spec()['deployment'] != 'production':
        raise ValueError('Deploy só no checkout de produção, como utilizador normal')
    if git('status', '--porcelain'):
        raise ValueError('Checkout com alterações; preservar/rever antes de deploy')
    if git('remote', 'get-url', 'origin') not in (
            'https://github.com/' + REPOSITORY + '.git', 'https://github.com/' + REPOSITORY,
            'git@github.com:' + REPOSITORY + '.git'):
        raise ValueError('Origin não corresponde ao repositório revisto')
    release = json.loads(home.run(['gh', 'release', 'view', tag, '--repo', REPOSITORY,
                                  '--json', 'tagName,isDraft,isPrerelease']).stdout)
    if release['tagName'] != tag or release['isDraft'] or release['isPrerelease']:
        raise ValueError('Release publicada de produção não encontrada')
    # Read-only with respect to the running tree; refs are fetched without force.
    git('fetch', '--no-tags', 'origin', 'main', f'refs/tags/{tag}:refs/tags/{tag}')
    target = git('rev-parse', tag + '^{commit}')
    git('merge-base', '--is-ancestor', target, 'origin/main')
    metadata = json.loads(git('show', target + ':release.json'))
    candidate = json.loads(git('show', target + ':home.json'))
    if metadata['version'] != tag[1:] or candidate.get('deployment') != 'production':
        raise ValueError('Tag/metadados de produção incoerentes')
    expected = home.spec()
    for key in ('port', 'subnet', 'network_profile', 'cpus', 'memory'):
        if candidate.get(key) != expected.get(key):
            raise ValueError('Alteração de rede/recursos exige revisão separada: ' + key)
    if not re.fullmatch(r'ghcr.io/home-assistant/home-assistant@sha256:[0-9a-f]{64}', candidate.get('image', '')):
        raise ValueError('Imagem candidata não fixada')
    runs = json.loads(home.run(['gh', 'run', 'list', '--repo', REPOSITORY, '--workflow', 'pipeline.yml',
                               '--branch', 'main', '--event', 'push', '--commit', target,
                               '--json', 'conclusion,status', '--limit', '20']).stdout)
    if not any(r['status'] == 'completed' and r['conclusion'] == 'success' for r in runs):
        raise ValueError('Pipeline de produção ainda não terminou com sucesso')
    home.inspect()
    home.check_vpn_routes()
    return dict(tag=tag, previous=git('rev-parse', 'HEAD'), target=target,
                image=candidate['image'], previous_image=expected['image'],
                changed=git('rev-parse', 'HEAD') != target,
                web='127.0.0.1:18123', backup=True,
                effect='stop only Home Assistant, backup, check out immutable release, validate, restart',
                rollback='restore previous checkout, compatible backup and previous service')


@contextlib.contextmanager
def deployment_lock():
    state = home.private_dir(home.ROOT / '.state')
    fd = os.open(state / 'deployment.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def unit(action):
    home.run(['systemctl', '--user', action, UNIT], timeout=120)


def native_check(image):
    name = home.NAME + '-deploy-check'
    if home.podman('container', 'exists', name, allow_failure=True).returncode != 1:
        raise ValueError('Nome de validação ocupado; não removido')
    try:
        result = home.podman('run', '--rm', '--name', name, '--label', home.LABEL + '=' + str(home.ROOT),
                         '--network', 'none', '--security-opt', 'no-new-privileges',
                         '--cap-drop=ALL', '--memory', '2g', '--cpus', '2', '--pids-limit', '512',
                         '--entrypoint', 'python3', '-v', str(home.ROOT / '.state/config') + ':/config:Z',
                         image, '-m', 'homeassistant', '--script', 'check_config', '--config', '/config',
                         timeout=120, allow_failure=True)
    finally:
        row = home.podman('container', 'inspect', name, allow_failure=True)
        if row.returncode == 0 and json.loads(row.stdout)[0]['Config'].get('Labels', {}).get(home.LABEL) == str(home.ROOT):
            home.podman('stop', '--time', '5', name, timeout=15)
    if result.returncode:
        (home.ROOT / '.state/deploy-config-check.log').write_text(result.stdout + result.stderr)
        raise ValueError('Validação nativa falhou; detalhes mantidos privados')


def wait_http():
    deadline = time.monotonic() + 100
    while time.monotonic() < deadline:
        try:
            if home.health():
                return
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(2)
    raise ValueError('Home Assistant não recuperou HTTP no prazo')


def apply(plan):
    if not plan['changed']:
        return plan | dict(applied=False, reason='already deployed')
    if home.podman('image', 'exists', plan['image'], allow_failure=True).returncode:
        home.podman('pull', plan['image'], timeout=600)
    unit('stop')
    with home.lock():
        current = home.inspect()
        if current and current['State']['Running']:
            home.podman('stop', '--time', '60', home.NAME, timeout=75)
        safeguard = home.snapshot()
        changed_image = plan['image'] != plan['previous_image']
        journal = plan | dict(backup_path=safeguard['path'], state='prepared')
        path = home.ROOT / '.state/deployment.json'
        path.write_text(json.dumps(journal, indent=2))
        try:
            if changed_image and current:
                home.podman('rm', home.NAME)
            git('switch', '--detach', plan['target'])
            home.initialize_config(home.private_dir(home.ROOT / '.state/config'))
            native_check(plan['image'])
        except BaseException:
            git('switch', '--detach', plan['previous'])
            home.restore(Path(safeguard['path']), **({'failed_image': plan['image']} if changed_image else {}))
            journal['state'] = 'rolled-back-before-start'
            path.write_text(json.dumps(journal, indent=2))
            raise
    try:
        unit('start')
        wait_http()
    except BaseException:
        unit('stop')
        with home.lock():
            value = home.inspect()
            if value and value['State']['Running']:
                home.podman('stop', '--time', '60', home.NAME, timeout=75)
            if changed_image and value:
                home.podman('rm', home.NAME)
            git('switch', '--detach', plan['previous'])
            home.restore(Path(safeguard['path']), **({'failed_image': plan['image']} if changed_image else {}))
        unit('start')
        wait_http()
        journal['state'] = 'rolled-back-after-start'
        path.write_text(json.dumps(journal, indent=2))
        raise
    journal['state'] = 'applied'
    path.write_text(json.dumps(journal, indent=2))
    return plan | dict(applied=True, http=True, backup_path=safeguard['path'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tag', required=True)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    os.umask(0o077)
    with deployment_lock():
        plan = preflight(args.tag)
        if args.execute:
            try:
                result = apply(plan)
            except BaseException:
                # A failure before candidate startup must also recover service availability.
                unit('start')
                raise
        else:
            result = plan | dict(execute=False)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        raise SystemExit(str(error))
