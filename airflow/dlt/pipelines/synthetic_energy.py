"""Synthetic incremental load using official dlt state/contracts and OpenLineage SDK.

Lineage adapter is deliberately limited to known synthetic input and the actual
loaded resource table. No checkpoint, execution engine, queue or catalogue here.
"""
import argparse
import json
import logging
import os
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

# This script is entered with cwd/DLT_PROJECT_DIR set to its dlt project root.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ['DLT_USE_JSON']='simplejson'
import dlt
from openlineage.client import OpenLineageClient
from openlineage.client.event_v2 import Dataset, Job, Run, RunEvent
from openlineage.client.facet_v2 import parent_run
from openlineage.client.naming.dataset import Postgres
from openlineage.client.run import RunState as EventType
from sources.synthetic_energy import energy_resource

LOG=logging.getLogger(__name__)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--batch',type=int,default=1)
    parser.add_argument('--scenario',default='normal')
    parser.add_argument('--artifacts',type=Path,required=True)
    parser.add_argument('--pipeline-name',default='casa_inteligente_synthetic_energy')
    args=parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    args.artifacts.mkdir(parents=True,exist_ok=True)
    from dlt.common import json as dlt_json
    if dlt_json.__name__!='dlt.common.json._simplejson' or 'orjson' in sys.modules:
        raise RuntimeError('Conformance security exception requires the official simplejson backend')
    resource=energy_resource(args.batch,args.scenario)
    pipeline=dlt.pipeline(pipeline_name=args.pipeline_name,destination='postgres',dataset_name='raw')
    client=OpenLineageClient()
    run_id=str(uuid.uuid4())
    facets={}
    context=json.loads(os.environ.get('OPENLINEAGE_CONTEXT','{}'))
    if 'parent' in context:
        parent=context['parent']
        facets['parent']=parent_run.ParentRunFacet(
            run=parent_run.Run(runId=parent['run']['runId']),
            job=parent_run.Job(namespace=parent['job']['namespace'],name=parent['job']['name']))
    job=Job(namespace=os.environ.get('OPENLINEAGE_NAMESPACE','data-platform-conformance'),name=args.pipeline_name)
    naming=Postgres(host='postgres',port='5432',database='casa_inteligente_conformance',schema='raw',table='energy_readings')
    source=Dataset(namespace='synthetic://casa-inteligente/conformance',name='energy_readings')
    output=Dataset(namespace=naming.get_namespace(),name=naming.get_name())
    def emit(state,outputs):
        try:
            client.emit(RunEvent(eventType=state,eventTime=datetime.now(UTC).isoformat(),
                                run=Run(runId=run_id,facets=facets),job=job,inputs=[source],outputs=outputs))
        except Exception:  # noqa: BLE001 - observability failures must not retry completed data writes
            LOG.error('Lineage emission failed; data state is preserved. Inspect persistent event transport.',exc_info=False)
    emit(EventType.START,[])
    try:
        info=pipeline.run(resource)
        info.raise_on_failed_jobs()
        rows=pipeline.last_trace.last_normalize_info.row_counts if pipeline.last_trace.last_normalize_info else {}
        summary={'pipeline_name':pipeline.pipeline_name,'load_ids':info.loads_ids,'rows':rows,
                 'dataset':pipeline.dataset_name,'batch':args.batch,'scenario':args.scenario}
        (args.artifacts/'load_info.json').write_text(json.dumps(summary,indent=2,default=str)+'\n')
        LOG.info('dlt load complete: pipeline=%s loads=%s rows=%s',pipeline.pipeline_name,info.loads_ids,rows)
        emit(EventType.COMPLETE,[output])
    except Exception:
        emit(EventType.FAIL,[])
        raise


if __name__=='__main__':
    main()
