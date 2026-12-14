#!/usr/bin/env python3
"""Validate the complete Casa source tree without accessing operational services."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import home


def release_metadata(root):
    """Read the historical Container release format for explicit comparisons."""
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
    parser.add_argument('--validation-source', type=Path,
                        help='Optional immutable dev source for historical Container comparison')
    args = parser.parse_args()
    root = home.ROOT
    home.validate()
    files = subprocess.check_output(['git', 'ls-files', '-z'], cwd=root).decode().split('\0')
    forbidden = {'.state', '.private', 'backups', '.storage', 'secrets.yaml',
                 'secrets.toml', 'profiles.yml', '__pycache__'}
    if any(set(Path(name).parts) & forbidden for name in files if name):
        raise ValueError('Private runtime must never be tracked')

    if args.validation_source:
        source = args.validation_source.resolve()
        meta = release_metadata(root)
        sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=source).decode().strip()
        if sha != meta['validation_ref']:
            raise ValueError('Validation source differs from immutable reviewed ref')
        dev = json.loads((source / 'home.json').read_text())
        if (dev['deployment'] != 'development' or dev['port'] != 18124
                or dev['subnet'] != '10.204.0.0/24' or dev['network_profile'] != 'isolated'
                or dev['image'] != home.spec()['image']):
            raise ValueError('Development isolation/image contract mismatch')
        shared = ['home.py', 'lab.py', 'deploy.py']
        shared += [name for name in files if name.startswith(('seeds/', 'migrations/'))]
        for name in shared:
            if (root / name).read_bytes() != (source / name).read_bytes():
                raise ValueError('Container source differs from the reviewed ref: ' + name)

    # Test the candidate's own suites, including on a future main branch. Tests
    # stay with production sources; source validation never deploys the workload.
    for folder in ('tests', 'airflow/tests/unit', 'energy/eredes/tests'):
        subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', folder, '-v'],
                       env=dict(os.environ, HOME_SOURCE=str(root)), cwd=root, check=True)
    print('Complete source and unit suites passed; runtime/deployment gates remain separate')


if __name__ == '__main__':
    main()
