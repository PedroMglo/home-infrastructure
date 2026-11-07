"""Disposable development probe; no production deployment or private data access."""
import datetime as dt
import ipaddress
import json
import time
import urllib.error

def isolation_probe(lab, data):
    global NAME, NET, LABEL, ROOT, podman, run, health
    NAME, NET, LABEL, ROOT = lab.NAME, lab.NET, lab.LABEL, lab.ROOT
    podman, run, health = lab.podman, lab.run, lab.health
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
               '--network', NET, '-p', f"127.0.0.1:{data['port']}:8123", '--cap-drop=ALL',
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

if __name__ == '__main__':
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import home
    data = home.spec()
    if data['deployment'] != 'development':
        raise SystemExit('Probe requires the development deployment')
    with home.lock():
        home.stopped()
        home.check_subnet(data)
        home.ensure_network(data)
        home.bound_port()
        print(json.dumps(isolation_probe(home, data), indent=2))
