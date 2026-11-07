#!/usr/bin/env python3
"""Project-owned, manual rootless lab. No host policy or automatic service management."""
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


def run(argv, timeout=30, allow_failure=False):
    p = subprocess.run(argv, text=True, capture_output=True, timeout=timeout, stdin=subprocess.DEVNULL)
    if p.returncode and not allow_failure:
        raise ValueError(f'{argv[0]} {argv[1]}: código {p.returncode}: ' + p.stderr[:500])
    return p


def podman(*args, **kwargs):
    return run(['podman', *args], **kwargs)


def spec():
    data = json.loads((ROOT / 'lab.json').read_text())
    if (data.get('schema') != 1 or data.get('port') != 18123 or data.get('cpus') != 2
            or data.get('memory') != '2g' or not re.fullmatch(
                r'ghcr.io/home-assistant/home-assistant@sha256:[0-9a-f]{64}', data.get('image', ''))):
        raise ValueError('Contrato/imagem do laboratório inválido ou digest não fixado')
    if str(ipaddress.ip_network(data['subnet'])) != '10.203.0.0/24':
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
    if ports != {'8123/tcp': [{'HostIp': '127.0.0.1', 'HostPort': '18123'}]}:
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
        sock.bind(('127.0.0.1', 18123))


def initialize_config(config):
    """Seed only declared missing files; private user data is never overwritten."""
    names = ('configuration.yaml', 'home-profile.yaml', 'home-dashboard.yaml', 'home-profile-automation.yaml')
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
        return dict(state='running', changed=False, url='http://127.0.0.1:18123')
    check_subnet(data)
    ensure_network(data)
    bound_port()
    # Image pull is explicit start work and uses the approved immutable reference.
    if podman('image', 'exists', data['image'], allow_failure=True).returncode != 0:
        podman('pull', data['image'], timeout=600)
    isolation_probe(data)
    config = private_dir(ROOT / '.state/config')
    initialize_config(config)
    if current:
        podman('start', NAME)
    else:
        podman('run', '-d', '--name', NAME, '--label', LABEL + '=' + str(ROOT),
               '--network', NET, '-p', '127.0.0.1:18123:8123', '--restart=no',
               '--cpus', str(data['cpus']), '--memory', data['memory'], '--pids-limit', '512',
               '--security-opt', 'no-new-privileges', '--cap-drop=ALL',
               '--cap-add=CHOWN,DAC_OVERRIDE,FOWNER,SETGID,SETUID',
               '--tmpfs', '/run', '--tmpfs', '/tmp', '-v', str(config) + ':/config:Z', data['image'])
    return dict(state='started', changed=True, url='http://127.0.0.1:18123')



def isolation_probe(data):
    """Gate startup on localhost forwarding and the explicitly chosen network profile."""
    probe = NAME + '-probe'
    if podman('container', 'exists', probe, allow_failure=True).returncode != 1:
        raise ValueError('Nome de probe ocupado ou consulta indisponível; não removido')
    gateway_rows = json.loads(run(['ip', '-j', '-4', 'route', 'show', 'default', 'dev', 'eth0']).stdout)
    if not gateway_rows or not gateway_rows[0].get('gateway'):
        raise ValueError('Gateway LAN indisponível para teste de isolamento')
    gateway = str(ipaddress.IPv4Address(gateway_rows[0]['gateway']))
    code = """import socket, http.server
for family, host, port in [(socket.AF_INET, GATEWAY, 80), (socket.AF_INET, '1.1.1.1', 443), (socket.AF_INET6, '2606:4700:4700::1111', 443)]:
    with socket.socket(family, socket.SOCK_STREAM) as s:
        s.settimeout(2)
        assert s.connect_ex((host,port)) != 0, 'External egress unexpectedly available'
http.server.HTTPServer(('0.0.0.0',8123), http.server.SimpleHTTPRequestHandler).serve_forever()
""".replace('GATEWAY', repr(gateway))
    connected = data.get('network_profile', 'isolated') == 'connected'
    if connected:
        code = """import urllib.request, http.server
request = urllib.request.Request('https://www.home-assistant.io/robots.txt', headers={'User-Agent': 'HomeAssistantLabSetup/1.0'})
with urllib.request.urlopen(request, timeout=10) as response:
    assert response.status == 200
http.server.HTTPServer(('0.0.0.0',8123), http.server.SimpleHTTPRequestHandler).serve_forever()
"""
    created = False
    try:
        podman('run', '--rm', '-d', '--name', probe, '--label', LABEL + '=' + str(ROOT),
               '--network', NET, '-p', '127.0.0.1:18123:8123', '--cap-drop=ALL',
               '--security-opt', 'no-new-privileges', '--entrypoint', 'python3', data['image'], '-c', code)
        created = True
        deadline = time.monotonic() + 25
        while time.monotonic() < deadline:
            try:
                if health():
                    proof = dict(at=dt.datetime.now(dt.timezone.utc).isoformat(), localhost=True,
                                 profile=data.get('network_profile', 'isolated'))
                    if connected:
                        proof.update(internet_https=True, lan_egress='permitted-not-probed')
                    else:
                        proof.update(lan_egress_blocked=True, internet_v4_blocked=True, internet_v6_blocked=True)
                    (ROOT / '.state/isolation.json').write_text(json.dumps(proof, indent=2))
                    return proof
            except (OSError, urllib.error.URLError):
                pass
            time.sleep(.5)
        raise ValueError('Isolamento/forwarding localhost não validado; Home Assistant não arrancou')
    finally:
        if created:
            row = podman('container', 'inspect', probe, allow_failure=True)
            if row.returncode == 0:
                owner = json.loads(row.stdout)[0]['Config'].get('Labels', {}).get(LABEL)
                if owner == str(ROOT):
                    podman('stop', '--time', '2', probe, timeout=10)

def stopped():
    value = inspect()
    if value and value['State']['Running']:
        raise ValueError('Parar explicitamente o laboratório antes de backup/restauro')


def snapshot():
    stopped()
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
    metadata = dict(schema=1, sha256=digest, image=spec()['image'], archive=archive.name)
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


def restore(archive):
    stopped()
    if archive is None:
        raise ValueError('Selecionar --backup exato')
    members = validate_archive(archive)
    safeguard = snapshot()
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
    request = urllib.request.Request('http://127.0.0.1:18123/')
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=3) as response:
        return response.status == 200


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('plan', 'start', 'status', 'stop', 'backup', 'restore'))
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--backup', type=Path)
    args = parser.parse_args()
    data = spec()
    if args.backup and args.action != 'restore':
        raise ValueError('--backup exige restore')
    if args.action == 'status':
        value = inspect()
        result = dict(exists=value is not None, running=bool(value and value['State']['Running']))
    elif args.action == 'plan' or not args.execute:
        result = dict(execute=False, action=args.action, rootless=True, network_internal=data.get('network_profile', 'isolated') == 'isolated',
                      network_profile=data.get('network_profile', 'isolated'),
                      image=data['image'], subnet=data['subnet'], bind='127.0.0.1:18123',
                      autostart=False, devices=[], backup_required=args.action == 'restore')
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
            elif args.action == 'backup':
                result = snapshot()
            else:
                result = restore(args.backup)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        raise SystemExit(str(error))
