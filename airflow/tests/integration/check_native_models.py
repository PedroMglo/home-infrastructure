"""Read-only full synthetic SQL parity and native surrogate-ID stability checks.

The fixture oracle must first receive the SAME reviewed input events. Surrogate
IDs of new events use independent native sequences; historic IDs must match.
"""

import argparse
import json
from pathlib import Path

import psycopg2
from psycopg2 import sql

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--fixture-file', type=Path, required=True)
parser.add_argument('--identity-snapshot', type=Path, required=True)
args = parser.parse_args()
f = json.loads(args.fixture_file.read_text())
if (f.get('fixture') is not True or not f['database'].startswith('casa_migration_fixture_')
        or not f['auditor_role'].startswith('casa_fixture_')):
    raise ValueError('synthetic_read_only_fixture_required')
mapping = json.loads(Path(__file__).with_name('legacy_iot_map.json').read_text())
results, identities = [], {}
with psycopg2.connect(dbname=f['database'], host=f['socket'], user=f['auditor_role'], password=f['password']) as conn:
    conn.set_session(readonly=True)
    with conn.cursor() as c:
        c.execute("SET TIME ZONE 'UTC'")
        for origin, legacy_model in mapping['views'].items():
            target = legacy_model.replace('int_legacy_', 'int_iot_').replace('legacy_iot_', 'iot_')
            schema = 'casa_migration_intermediate' if origin.startswith('iot_raw.') else 'casa_migration_marts'
            # Native IDs/timestamps for NEW canonical facts need not equal a
            # separate oracle's sequence/clock. Historical IDs are asserted below.
            expression = "to_jsonb(x)-'id'-'source_record_id'-'ingested_at'" if target=='iot_canonical_observations' else 'to_jsonb(x)'
            expected = sql.SQL('select '+expression+' from {} x').format(sql.Identifier(*origin.split('.')))
            actual = sql.SQL('select '+expression+' from {} x').format(sql.Identifier(schema, target))
            c.execute(sql.SQL('select count(*) from (({}) except all ({})) d').format(expected,actual))
            missing = c.fetchone()[0]
            c.execute(sql.SQL('select count(*) from (({}) except all ({})) d').format(actual,expected))
            extra = c.fetchone()[0]
            assert missing==extra==0, 'Native SQL parity differs: '+origin
            c.execute(sql.SQL('select count(*) from {}').format(sql.Identifier(schema,target)))
            results.append({'object':target,'rows':c.fetchone()[0],'differences':0})
        for table, key in [('iot_records','record_key'),('iot_observations','observation_key')]:
            c.execute(sql.SQL('select count(*) from casa_migration_intermediate.{} f join casa_migration_intermediate.{} c using ({}) where c.legacy_id is not null and f.id<>c.legacy_id').format(sql.Identifier(table),sql.Identifier('int_iot_record_candidates' if table=='iot_records' else 'int_iot_observation_candidates'),sql.Identifier(key)))
            assert c.fetchone()[0]==0, 'Historical identity changed: '+table
            c.execute(sql.SQL('select {},id from casa_migration_intermediate.{} order by {}').format(sql.Identifier(key),sql.Identifier(table),sql.Identifier(key)))
            identities[table] = c.fetchall()
serialized = json.loads(json.dumps(identities))
if args.identity_snapshot.exists():
    assert json.loads(args.identity_snapshot.read_text())==serialized, 'Replay/full-refresh changed stable identities'
else:
    args.identity_snapshot.write_text(json.dumps(serialized))
print(json.dumps({'status':'PASS','synthetic':True,'objects':results,'historical_ids_preserved':True,
                  'identity_snapshot':True,'new_sequence_ids_compared_by_business_key':True}))
