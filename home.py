#!/usr/bin/env python3
"""Home Assistant on Fedora: rootless lifecycle, validation and private recovery."""
import argparse
import contextlib
import datetime as dt
import fcntl
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import tarfile
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parent
LABEL = 'io.sysworkspace.household.project'
IDENTITY = hashlib.sha256(str(ROOT).encode()).hexdigest()[:12]
NAME = 'sw-home-lab-' + IDENTITY
NET = NAME + '-net'
# Legacy resource names deliberately preserve the existing installation and backups.
SEEDS = ('configuration.yaml', 'home-profile.yaml', 'home-dashboard.yaml',
         'home-profile-automation.yaml', 'automations.yaml', 'scripts.yaml', 'scenes.yaml')


def run(argv, timeout=30, allow_failure=False):
    p = subprocess.run(argv, text=True, capture_output=True, timeout=timeout, stdin=subprocess.DEVNULL)
    if p.returncode and not allow_failure:
        raise ValueError(f'{argv[0]} {argv[1]}: código {p.returncode}: ' + p.stderr[:500])
    return p


def podman(*args, **kwargs):
    return run(['podman', *args], **kwargs)


def spec():
    data = json.loads((ROOT / 'home.json').read_text())
    if (data.get('schema') != 1 or data.get('port') != (18124 if data.get('deployment') == 'development' else 18123) or data.get('cpus') != 2
            or data.get('memory') != '2g' or not re.fullmatch(
                r'ghcr.io/home-assistant/home-assistant@sha256:[0-9a-f]{64}', data.get('image', ''))):
        raise ValueError('Contrato/imagem do laboratório inválido ou digest não fixado')
    if data.get('deployment') not in ('production', 'development'):
        raise ValueError('Selecionar deployment production/development')
    expected = '10.204.0.0/24' if data['deployment'] == 'development' else '10.203.0.0/24'
    if str(ipaddress.ip_network(data['subnet'])) != expected:
        raise ValueError('Prefixo do laboratório não revisto')
    if data.get('network_profile', 'isolated') not in ('isolated', 'connected'):
        raise ValueError('Perfil de rede não revisto')
    return data


def private_dir(path):
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('Diretório redirecionado recusado')
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.chmod(0o700)
    return path


@contextlib.contextmanager
def lock():
    state = private_dir(ROOT / '.state')
    fd = os.open(state / 'operation.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def inspect():
    p = podman('container', 'inspect', NAME, allow_failure=True)
    if p.returncode:
        exists = podman('container', 'exists', NAME, allow_failure=True)
        if exists.returncode != 1:
            raise ValueError('Não foi possível determinar se o laboratório existe')
        return None
    value = json.loads(p.stdout)[0]
    if value.get('Config', {}).get('Labels', {}).get(LABEL) != str(ROOT):
        raise ValueError('Nome do container pertence a outro recurso')
    if value['HostConfig'].get('Privileged') or set(value.get('NetworkSettings', {}).get('Networks', {})) != {NET}:
        raise ValueError('Isolamento do container divergiu; recusado')
    image = json.loads(podman('image', 'inspect', spec()['image']).stdout)[0]
    if value.get('Image') != image.get('Id'):
        raise ValueError('Imagem do container divergiu do digest revisto')
    ports = value['HostConfig'].get('PortBindings') or {}
    if ports != {'8123/tcp': [{'HostIp': '127.0.0.1', 'HostPort': str(spec()['port'])}]}:
        raise ValueError('Publicação de portas divergiu; recusado')
    return value


def check_subnet(data):
    wanted = ipaddress.ip_network(data['subnet'])
    observed = json.loads(run(['ip', '-j', '-4', 'route', 'show', 'table', 'all']).stdout)
    for r in observed:
        dst = r.get('dst')
        if dst and dst != 'default' and wanted.overlaps(ipaddress.ip_network(dst, strict=False)):
            raise ValueError('Conflito do prefixo de laboratório com routing atual')
    networks = json.loads(podman('network', 'ls', '--format', 'json').stdout)
    for item in networks:
        if item.get('name') == NET:
            continue
        for subnet in item.get('subnets') or []:
            prefix = ipaddress.ip_network(subnet['subnet'])
            if prefix.version == 4 and wanted.overlaps(prefix):
                raise ValueError('Conflito do prefixo com rede Podman existente')
    # Docker is read only if already active; no socket activation.
    active = run(['systemctl', 'is-active', 'docker'], allow_failure=True)
    if active.returncode == 0:
        ids = run(['docker', 'network', 'ls', '-q']).stdout.split()
        for item in json.loads(run(['docker', 'network', 'inspect', *ids]).stdout) if ids else []:
            for r in item.get('IPAM', {}).get('Config') or []:
                prefix = ipaddress.ip_network(r['Subnet']) if r.get('Subnet') else None
                if prefix is not None and prefix.version == 4 and wanted.overlaps(prefix):
                    raise ValueError('Conflito do prefixo com rede Docker existente')


def ensure_network(data):
    p = podman('network', 'inspect', NET, allow_failure=True)
    if p.returncode:
        if podman('network', 'exists', NET, allow_failure=True).returncode != 1:
            raise ValueError('Consulta de rede indisponível')
        flags = ['--internal', '--disable-dns'] if data.get('network_profile', 'isolated') == 'isolated' else []
        podman('network', 'create', *flags, '--subnet', data['subnet'],
               '--label', LABEL + '=' + str(ROOT), NET)
        p = podman('network', 'inspect', NET)
    value = json.loads(p.stdout)[0]
    expected_internal = data.get('network_profile', 'isolated') == 'isolated'
    if (value.get('internal') != expected_internal or value.get('driver') != 'bridge'
            or value.get('labels', {}).get(LABEL) != str(ROOT)
            or [r['subnet'] for r in value.get('subnets', [])] != [data['subnet']]):
        raise ValueError('Rede com propriedade/configuração diferente; não alterada')


def bound_port():
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(('127.0.0.1', spec()['port']))


def initialize_config(config):
    """Seed only declared missing files; private user data is never overwritten."""
    names = SEEDS
    for name in names:
        source, target = ROOT / 'seeds' / name, config / name
        if source.is_symlink() or not source.is_file() or target.is_symlink():
            raise ValueError('Seed/configuração ausente ou redirecionada')
        if target.exists() and not target.is_file():
            raise ValueError('Destino de configuração não é um ficheiro')
    for name in names:
        target = config / name
        if not target.exists():
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, 'wb') as output:
                output.write((ROOT / 'seeds' / name).read_bytes())



def check_vpn_routes():
    """Bounded observations, not a claim of packet-level kill-switch testing."""
    for family, destination in (('-4', '1.1.1.1'), ('-6', '2606:4700:4700::1111')):
        p = run(['ip', '-j', family, 'route', 'get', destination], allow_failure=True)
        if p.returncode:
            if family == '-6' and any(word in p.stderr.lower() for word in ('unreachable', 'no route')):
                continue
            raise ValueError('Não foi possível verificar routing VPN; perfil conectado não iniciado')
        rows = json.loads(p.stdout)
        if not isinstance(rows, list) or len(rows) != 1:
            raise ValueError('Resposta de routing inesperada')
        route = rows[0]
        device = route.get('dev', '')
        if family == '-4' and device != 'proton0':
            raise ValueError('IPv4 não aponta para Proton; perfil conectado não iniciado')
        if family == '-6' and device != 'proton0' and not device.startswith(('pvpnks', 'ipv6leak')):
            if route.get('type') not in ('unreachable', 'blackhole', 'prohibit'):
                raise ValueError('Routing IPv6 não confirmado como VPN/bloqueio')

def start(data):
    if data.get('network_profile', 'isolated') == 'connected':
        check_vpn_routes()
    current = inspect()
    if current and current['State']['Running']:
        return dict(state='running', changed=False, url=f"http://127.0.0.1:{data['port']}")
    check_subnet(data)
    ensure_network(data)
    bound_port()
    # Image pull is explicit start work and uses the approved immutable reference.
    if podman('image', 'exists', data['image'], allow_failure=True).returncode != 0:
        podman('pull', data['image'], timeout=600)
    config = private_dir(ROOT / '.state/config')
    initialize_config(config)
    if current:
        podman('start', NAME)
    else:
        podman('run', '-d', '--name', NAME, '--label', LABEL + '=' + str(ROOT),
               '--network', NET, '-p', f"127.0.0.1:{data['port']}:8123", '--restart=no',
               '--cpus', str(data['cpus']), '--memory', data['memory'], '--pids-limit', '512',
               '--security-opt', 'no-new-privileges', '--cap-drop=ALL',
               '--cap-add=CHOWN,DAC_OVERRIDE,FOWNER,SETGID,SETUID',
               '--tmpfs', '/run', '--tmpfs', '/tmp', '-v', str(config) + ':/config:Z', data['image'])
    return dict(state='started', changed=True, url=f"http://127.0.0.1:{data['port']}")




def stopped():
    value = inspect()
    if value and value['State']['Running']:
        raise ValueError('Parar explicitamente o laboratório antes de backup/restauro')


def snapshot(*, image=None, restorable=True):
    stopped()
    image = image or spec()['image']
    if not re.fullmatch(r'ghcr.io/home-assistant/home-assistant@sha256:[0-9a-f]{64}', image) or not isinstance(restorable, bool):
        raise ValueError('Proveniência do backup inválida')
    folder = private_dir(ROOT / 'backups')
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    archive = folder / (stamp + '.tar.gz')
    config = ROOT / '.state/config'
    if not config.is_dir() or config.is_symlink():
        raise ValueError('Dados do laboratório ausentes/redirecionados')
    for path in config.rglob('*'):
        if path.is_symlink() or (not path.is_file() and not path.is_dir()):
            raise ValueError('Dados contêm links ou ficheiros especiais; backup recusado')
    fd = os.open(archive, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, 'wb') as f, tarfile.open(fileobj=f, mode='w:gz') as tar:
        tar.add(config, arcname='config', recursive=True)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    metadata = dict(schema=1, sha256=digest, image=image, restorable=restorable, archive=archive.name)
    fd = os.open(str(archive) + '.json', os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, 'w') as f:
        json.dump(metadata, f, indent=2)
    return metadata | dict(path=str(archive))


def validate_archive(archive):
    archive = archive.absolute()
    if any(p.is_symlink() for p in (archive, *archive.parents)) or archive.stat().st_size > 2_000_000_000:
        raise ValueError('Backup redirecionado ou acima do limite')
    sidecar = Path(str(archive) + '.json')
    if sidecar.is_symlink() or sidecar.stat().st_size > 65536:
        raise ValueError('Metadados de backup redirecionados ou excessivos')
    meta = json.loads(sidecar.read_text())
    if meta.get('restorable', True) is not True:
        raise ValueError('Estado de upgrade falhado é apenas diagnóstico, não um backup restaurável')
    if meta['sha256'] != hashlib.sha256(archive.read_bytes()).hexdigest() or meta['image'] != spec()['image']:
        raise ValueError('Checksum ou imagem do backup não coincide')
    with tarfile.open(archive) as tar:
        members = tar.getmembers()
        if len(members) > 100000 or sum(m.size for m in members) > 4_000_000_000:
            raise ValueError('Arquivo acima do limite')
        for m in members:
            path = Path(m.name)
            if path.is_absolute() or '..' in path.parts or not path.parts or path.parts[0] != 'config' or not (m.isfile() or m.isdir()):
                raise ValueError('Caminho, link ou tipo perigoso no backup')
    return members


def restore(archive, *, failed_image=None):
    stopped()
    if archive is None:
        raise ValueError('Selecionar --backup exato')
    members = validate_archive(archive)
    # A failed newer image may have migrated data: preserve evidence but never
    # mislabel it as an automatically restorable backup of the previous image.
    safeguard = snapshot(image=failed_image, restorable=failed_image is None)
    state = private_dir(ROOT / '.state')
    with tempfile.TemporaryDirectory(dir=state) as temp:
        staging = Path(temp)
        with tarfile.open(archive) as tar:
            tar.extractall(staging, members=members, filter='data')
        incoming = staging / 'config'
        if not (incoming / 'configuration.yaml').is_file():
            raise ValueError('Backup sem configuração Home Assistant')
        old = state / ('before-restore-' + str(time.time_ns()))
        current = state / 'config'
        current.rename(old)
        try:
            incoming.rename(current)
        except BaseException:
            old.rename(current)
            raise
        shutil.rmtree(old)
    return dict(restored=True, safeguard=safeguard['path'], running=False)


def health():
    request = urllib.request.Request(f"http://127.0.0.1:{spec()['port']}/")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=3) as response:
        return response.status == 200



def validate():
    """Validate declared source only; never inspect private home/authentication data."""
    data = spec()
    for name in SEEDS:
        path = ROOT / 'seeds' / name
        if path.is_symlink() or not path.is_file():
            raise ValueError('Fonte YAML ausente ou redirecionada')
    if (ROOT / 'seeds/automations.yaml').read_text().strip() != '[]':
        raise ValueError('Seed de automações deve estar vazio; dados reais são privados')
    return dict(valid=True, deployment=data['deployment'], image_pinned=True,
                bind=f"127.0.0.1:{data['port']}", native_yaml_validation='homeassistant --script check_config')


def configuration_plan():
    target = ROOT / '.state/config/configuration.yaml'
    if target.is_symlink() or not target.is_file():
        raise ValueError('Configuração ativa ausente ou redirecionada')
    before = target.read_bytes()
    desired = (ROOT / 'seeds/configuration.yaml').read_bytes()
    reviewed = (ROOT / 'migrations/ui-editors-v1.yaml').read_bytes()
    if before not in (reviewed, desired):
        raise ValueError('Configuração personalizada: exige revisão; não será substituída')
    return dict(changed=before != desired,
                files=['configuration.yaml', 'automations.yaml', 'scripts.yaml', 'scenes.yaml'],
                requires_stopped=True, backup=True,
                preserves='existing UI settings, credentials, coordinates and user automations')


def configure():
    """Explicit, stopped migration of one exact reviewed configuration, with backup."""
    stopped()
    plan = configuration_plan()
    if not plan['changed']:
        initialize_config(private_dir(ROOT / '.state/config'))
        return plan
    safeguard = snapshot()
    folder = private_dir(ROOT / '.state/config')
    initialize_config(folder)
    fd, name = tempfile.mkstemp(prefix='.configuration-', dir=folder)
    try:
        with os.fdopen(fd, 'wb') as output:
            output.write((ROOT / 'seeds/configuration.yaml').read_bytes())
            output.flush()
            os.fsync(output.fileno())
        os.replace(name, folder / 'configuration.yaml')
    finally:
        if os.path.exists(name):
            os.unlink(name)
    return plan | dict(safeguard=safeguard['path'], running=False,
                       next='validate native YAML, then start; restore safeguard if validation fails')


def doctor():
    data = validate()
    current = inspect()
    result = dict(deployment=data['deployment'], running=bool(current and current['State']['Running']),
                  http=False, vpn_routes='not-required',
                  limitations=['Computer must stay powered on and awake',
                               'LAN discovery, callbacks and Matter/Thread not validated',
                               'Web UI bound to localhost; mobile access not enabled'])
    if result['running']:
        try:
            result['http'] = health()
        except (OSError, urllib.error.URLError):
            pass
    if spec().get('network_profile', 'isolated') == 'connected':
        try:
            check_vpn_routes()
            result['vpn_routes'] = 'observed-proton-or-blocked-ipv6'
        except ValueError:
            result['vpn_routes'] = 'unconfirmed'
    result['healthy'] = result['running'] and result['http'] and result['vpn_routes'] != 'unconfirmed'
    return result


def supervise(data):
    """Foreground process for the separately managed user systemd service."""
    if os.geteuid() == 0 or data['deployment'] != 'production':
        raise ValueError('Supervisão exige utilizador normal e deployment production')
    with lock():
        start(data)
    # Do not hold the project lock while waiting: explicit stop/recovery must work.
    podman('wait', NAME, timeout=None)
    raise ValueError('Home Assistant terminou; o gestor de serviço decide o reinício')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('plan', 'start', 'status', 'stop', 'backup', 'restore', 'validate', 'doctor', 'configure', 'supervise'))
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--backup', type=Path)
    args = parser.parse_args()
    data = spec()
    if args.backup and args.action != 'restore':
        raise ValueError('--backup exige restore')
    if args.action == 'validate':
        result = validate()
    elif args.action == 'doctor':
        result = doctor()
    elif args.action == 'supervise' and args.execute:
        supervise(data)
        return
    elif args.action == 'status':
        value = inspect()
        result = dict(exists=value is not None, running=bool(value and value['State']['Running']),
                      deployment=data['deployment'], url=f"http://127.0.0.1:{data['port']}")
    elif args.action == 'plan' or not args.execute:
        result = dict(execute=False, action=args.action, rootless=True, network_internal=data.get('network_profile', 'isolated') == 'isolated',
                      network_profile=data.get('network_profile', 'isolated'),
                      image=data['image'], subnet=data['subnet'], bind=f"127.0.0.1:{data['port']}",
                      autostart='host-managed separately', deployment=data['deployment'], devices=[],
                      backup_required=args.action in ('restore', 'configure'),
                      configuration=configuration_plan() if args.action == 'configure' else None)
    else:
        if os.geteuid() == 0:
            raise ValueError('Executar como utilizador normal; root recusado')
        with lock():
            if args.action == 'start':
                result = start(data)
            elif args.action == 'stop':
                current = inspect()
                if current and current['State']['Running']:
                    podman('stop', '--time', '60', NAME, timeout=75)
                result = dict(running=False)
            elif args.action == 'configure':
                result = configure()
            elif args.action == 'backup':
                result = snapshot()
            else:
                result = restore(args.backup)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.action == 'doctor' and not result['healthy']:
        raise SystemExit(1)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        raise SystemExit(str(error))
