#!/usr/bin/env python3
"""Public-source CI contract; physical devices and private runtime are excluded."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import home


def release_metadata(root):
    data = json.loads((root / 'release.json').read_text())
    if (data.get('schema') != 1 or not re.fullmatch(r'\d+\.\d+\.\d+', data.get('version', ''))
            or not re.fullmatch(r'[0-9a-f]{40}', data.get('validation_ref', ''))
            or data.get('notes') != f"releases/{data['version']}.md"):
        raise ValueError('Invalid release contract')
    if not (root / data['notes']).is_file():
        raise ValueError('Release notes missing')
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--validation-source', type=Path)
    args = parser.parse_args()
    root = home.ROOT
    data = home.validate()
    files = subprocess.check_output(['git', 'ls-files', '-z'], cwd=root).decode().split('\0')
    forbidden = {'.state', '.private', 'backups', '.storage', 'secrets.yaml'}
    if any(set(Path(name).parts) & forbidden for name in files if name):
        raise ValueError('Private runtime must never be tracked')
    production = data['deployment'] == 'production'
    source = args.validation_source.resolve() if args.validation_source else root
    if production:
        meta = release_metadata(root)
        if any(name == p or name.startswith(p + '/') for name in files for p in ('tests', 'tools', 'DEVELOPMENT.md')):
            raise ValueError('Experiments must remain on dev')
        if not args.validation_source:
            raise ValueError('Production validation needs the pinned development checkout')
        sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=source).decode().strip()
        if sha != meta['validation_ref']:
            raise ValueError('Validation source differs from immutable reviewed ref')
        dev = json.loads((source / 'home.json').read_text())
        if (dev['deployment'] != 'development' or dev['port'] != 18124
                or dev['subnet'] != '10.204.0.0/24' or dev['network_profile'] != 'isolated'
                or dev['image'] != home.spec()['image']):
            raise ValueError('Development isolation/image contract mismatch')
        shared = ['home.py', 'lab.py', 'ci.py', 'deploy.py']
        shared += [name for name in files if name.startswith(('seeds/', 'migrations/'))]
        for name in shared:
            if (root / name).read_bytes() != (source / name).read_bytes():
                raise ValueError('Production code differs from the tested candidate: ' + name)
    elif source != root:
        raise ValueError('Development must test its own sources')
    environment = dict(os.environ, HOME_SOURCE=str(root))
    subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', str(source / 'tests')],
                   env=environment, cwd=root, check=True)
    print('CI contract and regression suite passed; no physical-device claim')


if __name__ == '__main__':
    main()
