"""Deterministic platform-conformance fixture, never real household data."""
from datetime import UTC, datetime, timedelta

import dlt


def readings(batch=1, scenario='normal'):
    end = 6 if batch == 1 else 10
    rows = []
    start = datetime(2026,1,1,tzinfo=UTC)
    for number in range(1,end+1):
        rows.append({'reading_id':number,'sensor_id':'synthetic_meter_'+str(number%2+1),
                     'observed_at':(start+timedelta(minutes=number*5)).isoformat(),
                     'revision':number+(100 if batch>=3 else 0),
                     'energy_kwh':round(number/10,3)})
    if scenario in ['late','duplicate'] or batch>=3:
        rows.append({'reading_id':11,'sensor_id':'synthetic_meter_1',
                     'observed_at':'2025-12-30T12:00:00+00:00','revision':111 if batch>=3 else 11,'energy_kwh':1.1})
    if scenario=='duplicate':
        rows.extend([dict(rows[-1]),dict(rows[-1])])
    if scenario in ['schema_evolve','schema_freeze']:
        rows.append({'reading_id':12,'sensor_id':'synthetic_meter_1',
                     'observed_at':'2026-01-01T01:00:00+00:00','revision':120,
                     'energy_kwh':1.2,'quality_flag':'synthetic'})
    if scenario=='quality_fail':
        rows.append({'reading_id':13,'sensor_id':'synthetic_meter_1',
                     'observed_at':'2026-01-01T01:05:00+00:00','revision':130,'energy_kwh':-1.0})
    if scenario=='quality_recover':
        # A new source revision repairs the deliberately invalid test record;
        # code rollback must never roll back this destination checkpoint.
        rows.append({'reading_id':13,'sensor_id':'synthetic_meter_1',
                     'observed_at':'2026-01-01T01:05:00+00:00','revision':131,'energy_kwh':1.3})
    return rows


def energy_resource(batch=1,scenario='normal'):
    @dlt.resource(name='energy_readings',primary_key='reading_id',write_disposition='merge',
                  columns={'reading_id':{'data_type':'bigint','nullable':False},
                           'revision':{'data_type':'bigint','nullable':False}},
                  schema_contract={'tables':'evolve','columns':'freeze' if scenario=='schema_freeze' else 'evolve','data_type':'freeze'})
    def resource(cursor=dlt.sources.incremental('revision',initial_value=0)):  # noqa: B008 -- official dlt configuration injection
        yield from readings(batch,scenario)
        if scenario=='extract_fail':
            raise RuntimeError('Synthetic extraction failure requested')
    return resource()
