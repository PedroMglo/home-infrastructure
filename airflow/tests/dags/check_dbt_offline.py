"""Parse the complete dbt project without operational configuration or network."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--dbt-binary', type=Path, required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
sources = {'eredes_archive', 'native_iot', 'recorder', 'live_catalog', 'legacy_iot'}
results = []
for override in (None, 'isolated_override_raw'):
    with tempfile.TemporaryDirectory() as output:
        folder = Path(output)
        profile = {'casa_inteligente': {'target': 'conformance', 'outputs': {'conformance': {
            'type': 'postgres', 'host': '127.0.0.1', 'port': 5432, 'user': 'validation',
            'password': 'validation-only-not-a-credential', 'dbname': 'validation',
            'schema': 'staging', 'threads': 1}}}}
        (folder / 'profiles.yml').write_text(json.dumps(profile))
        env = dict(os.environ, DO_NOT_TRACK='1')
        env.pop('CASA_MIGRATION_RAW_SCHEMA', None)
        if override:
            env['CASA_MIGRATION_RAW_SCHEMA'] = override
        subprocess.run([str(args.dbt_binary), 'parse', '--no-partial-parse',
                        '--project-dir', str(root / 'dbt'), '--profiles-dir', output,
                        '--target-path', str(folder / 'target'), '--log-path', str(folder / 'logs')],
                       env=env, check=True, timeout=120)
        manifest = json.loads((folder / 'target/manifest.json').read_text())
        selected = {v['source_name']: v['schema'] for v in manifest['sources'].values()
                    if v['source_name'] in sources}
        assert set(selected) == sources, selected
        assert set(selected.values()) == {override or 'casa_migration_raw'}, selected
        assert all(v['database'] == 'validation' for v in manifest['sources'].values())
        results.append({'override': bool(override), 'sources': len(selected), 'status': 'PASS'})
print(json.dumps({'status': 'PASS', 'database_access': False, 'checks': results}))
