"""Read-only synthetic exact SQL parity for migrated Matter observations/errors."""

import argparse
import json
from pathlib import Path

import psycopg2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixture-file', type=Path, required=True)
    args = parser.parse_args()
    f = json.loads(args.fixture_file.read_text())
    if (f.get('fixture') is not True or not f['database'].startswith('casa_migration_fixture_')
            or not f['auditor_role'].startswith('casa_fixture_')):
        raise ValueError('read_only_synthetic_fixture_required')
    queries = {
        'observations': """
          with expected as (
            select o.channel_source_id,o.channel_id,c.device_id,o.source_code,o.metric_code,
                   o.value_kind::text,o.aggregation::text,m.unit,s.canonical,o.observed_at,
                   o.source_event_at,o.measured_at,o.time_basis::text,o.value_numeric,o.value_boolean,
                   o.value_text,o.quality::text,o.period_start,o.period_end,o.source_clock
            from iot.observations o join iot_raw.records r on r.id=o.source_record_id
            join iot.channels c on c.id=o.channel_id join iot.devices d on d.id=c.device_id
            join iot.metric_types m on m.code=o.metric_code
            join iot.channel_sources s on s.id=o.channel_source_id
            where r.source_code='matter-home' and d.inventory_key='native-matter-fixture'
          ), actual as (
            select channel_source_id,channel_id,device_id,source_code,metric_code,value_kind,aggregation,
                   unit,canonical,observed_at,source_event_at,measured_at,time_basis,value_numeric,value_boolean,
                   value_text,quality,period_start,period_end,source_clock
            from casa_migration_marts.matter_observations where source_generation='fixture_v1'
          )
        """,
        'diagnostics': """
          with expected as (
            select r.event_at as observed_at,e.technical_key as entity_id,e.reason
            from iot_raw.transformation_errors e join iot_raw.records r on r.id=e.record_id
            where r.source_code='matter-home' and e.technical_key like 'native-matter-%%'
          ), actual as (
            select observed_at,entity_id,reason from casa_migration_marts.matter_observation_errors
            where source_generation='fixture_v1'
          )
        """,
    }
    result = []
    with psycopg2.connect(dbname=f['database'], host=f['socket'], user=f['auditor_role'], password=f['password']) as conn:
        conn.set_session(readonly=True)
        with conn.cursor() as c:
            for name, query in queries.items():
                c.execute(query + """select (select count(*) from expected),(select count(*) from actual),
                  (select count(*) from (
                    (select to_jsonb(e) from expected e except all select to_jsonb(a) from actual a)
                    union all
                    (select to_jsonb(a) from actual a except all select to_jsonb(e) from expected e)
                  ) differences)""")
                expected, actual, differences = c.fetchone()
                assert expected > 0 and differences == 0, 'Matter SQL parity differs: ' + name
                result.append({'object': name, 'expected': expected, 'actual': actual, 'differences': differences})
    print(json.dumps({'status': 'PASS', 'synthetic': True, 'objects': result}))


if __name__ == '__main__':
    main()
