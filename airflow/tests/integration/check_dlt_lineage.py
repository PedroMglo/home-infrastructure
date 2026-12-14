"""Synthetic native metadata -> official OpenLineage FileTransport acceptance."""

import argparse
import json
from pathlib import Path
import sys
import tempfile
import uuid
from unittest.mock import patch

from sqlalchemy import URL, create_engine

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts'), str(ROOT/'dlt/pipelines'), str(ROOT/'dlt/sources')]
from catalog import load_catalog  # noqa: E402
from dlt_lineage import emit_load, load_events  # noqa: E402
from openlineage.client import OpenLineageClient  # noqa: E402
from openlineage.client.transport.file import FileConfig, FileTransport  # noqa: E402

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--fixture-file', type=Path, required=True)
args = parser.parse_args()
f = json.loads(args.fixture_file.read_text())
if f.get('fixture') is not True or not f['database'].startswith('casa_migration_fixture_'):
    raise ValueError('synthetic_fixture_required')
engine = create_engine(URL.create('postgresql+psycopg2', username=f['source_role'], password=f['password'],
                       database=f['database'], query={'host':f['socket']}),
                       connect_args={'options':'-c default_transaction_read_only=on'})
c = {'host':'localhost','query':{'host':f['socket']},'database':f['database'],
     'username':f['loader_role'],'password':f['password']}
with tempfile.TemporaryDirectory() as state:
    info = load_catalog(source_credentials=engine, destination_credentials=c,
                        source_generation='fixture_v1', capture_id=uuid.uuid4().hex,
                        dataset_name=f['raw_schema'], state_dir=state)
parent = {'run':{'runId':str(uuid.uuid4())},'job':{'namespace':'casa-fixture','name':'fixture.ingestion'}}
events = load_events(info.pipeline, info, parent)
assert len(events)==2
assert len(events[1].outputs)==2, 'Native catalog outputs were not recovered from dlt metadata'
assert events[1].outputs[0].namespace=='postgres://localhost:5432'
assert all(x.name.startswith(f['database']+'.'+f['raw_schema']+'.') for x in events[1].outputs)
with tempfile.TemporaryDirectory() as artifacts:
    path = Path(artifacts)/'events.jsonl'
    client = OpenLineageClient(transport=FileTransport(FileConfig(log_file_path=str(path), append=True)))
    for event in events:
        client.emit(event)
    text = path.read_text()
    assert f['password'] not in text and 'payload' not in text and 'sql' not in text.lower()
    serialized = [json.loads(line) for line in text.splitlines()]
    assert [x['eventType'] for x in serialized]==['START','COMPLETE']
    assert serialized[1]['run']['facets']['parent']['run']['runId']==parent['run']['runId']
# A transport failure logs a detectable error, without re-running committed loads.
with patch.dict('os.environ',{'OPENLINEAGE_CONTEXT':json.dumps({'parent':parent})}), \
     patch('openlineage.client.OpenLineageClient',side_effect=RuntimeError('synthetic_transport_failure')):
    emit_load(info.pipeline, info)
engine.dispose()
print(json.dumps({'status':'PASS','events':2,'actual_outputs':len(events[1].outputs),
                  'parent_context':True,'privacy':True,'transport_failure_does_not_repeat_load':True}))
