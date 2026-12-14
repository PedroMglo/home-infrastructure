"""Read-only exact parity against the frozen SQL oracle in a synthetic fixture."""

import argparse
import json
from pathlib import Path

import psycopg2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixture-file', type=Path, required=True)
    args = parser.parse_args()
    fixture = json.loads(args.fixture_file.read_text())
    if (fixture.get('fixture') is not True or fixture.get('socket') != '/fixture/socket'
            or not fixture['database'].startswith('casa_migration_fixture_')
            or not fixture['auditor_role'].startswith('casa_fixture_')):
        raise ValueError('isolated_synthetic_fixture_required')
    # Fixed projections compare the same business fields, without transient IDs,
    # dlt metadata or database-dependent numeric string formatting.
    queries = {
        'observations': """
            with expected as (
                select (r.provenance->>'fixture_case')::bigint as state_id,
                       o.channel_source_id,o.channel_id,c.device_id,o.source_code,
                       o.metric_code,o.value_kind::text,o.aggregation::text,m.unit,s.canonical,
                       o.observed_at,o.source_event_at,o.measured_at,o.time_basis::text,
                       o.value_numeric,o.value_boolean,o.value_text,o.quality::text,
                       o.period_start,o.period_end,o.source_clock
                from iot.observations o join iot_raw.records r on r.id=o.source_record_id
                join iot.channels c on c.id=o.channel_id
                join iot.metric_types m on m.code=o.metric_code
                join iot.channel_sources s on s.id=o.channel_source_id
                where r.event_key like 'projection-fixture/%%'
            ), actual as (
                select state_id,channel_source_id,channel_id,device_id,source_code,
                       metric_code,value_kind,aggregation,unit,canonical,observed_at,
                       source_event_at,measured_at,time_basis,value_numeric,value_boolean,
                       value_text,quality,period_start,period_end,source_clock
                from casa_migration_marts.recorder_observations
                where source_generation='fixture_v1'
            )
        """,
        'diagnostics': """
            with expected as (
                select (r.provenance->>'fixture_case')::bigint as state_id,
                       e.technical_key as entity_id,e.reason
                from iot_raw.transformation_errors e join iot_raw.records r on r.id=e.record_id
                where r.event_key like 'projection-fixture/%%'
            ), actual as (
                select state_id,entity_id,reason from casa_migration_marts.recorder_observation_errors
                where source_generation='fixture_v1'
            )
        """,
    }
    results = []
    with psycopg2.connect(dbname=fixture['database'], host=fixture['socket'],
                          user=fixture['auditor_role'], password=fixture['password']) as conn:
        conn.set_session(readonly=True)
        with conn.cursor() as cursor:
            cursor.execute("SET TIME ZONE 'UTC'")
            for name, query in queries.items():
                cursor.execute(query + """
                    select (select count(*) from expected), (select count(*) from actual),
                           (select count(*) from (
                               (select to_jsonb(e) from expected e except all select to_jsonb(a) from actual a)
                               union all
                               (select to_jsonb(a) from actual a except all select to_jsonb(e) from expected e)
                           ) differences)
                """)
                expected, actual, differences = cursor.fetchone()
                assert expected > 0, 'Empty oracle cannot establish parity: ' + name
                assert differences == 0, 'Synthetic SQL parity differs: ' + name
                results.append({'object': name, 'expected': expected, 'actual': actual,
                                'multiset_differences': differences})
    print(json.dumps({'status': 'PASS', 'synthetic': True, 'objects': results}))


if __name__ == '__main__':
    main()
