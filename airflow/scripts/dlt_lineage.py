"""Minimal official OpenLineage bridge for dlt's public native execution metadata.

No payloads, SQL, credentials, trace dumps, queue or retry engine are emitted.
An absent physical input identity stays absent. Airflow reports load failures;
this bridge emits only load packages that actually completed successfully.
"""

import json
import logging
import os
from urllib.parse import urlsplit
import uuid

LOG = logging.getLogger(__name__)


def postgres_dataset(location, database, schema, table):
    from openlineage.client.event_v2 import Dataset
    from openlineage.client.naming.dataset import Postgres

    # dlt 1.33 public locations use host:port/database, without a URI scheme.
    address = urlsplit(location if '://' in location else 'postgres://' + location)
    if address.scheme not in {'postgres', 'postgresql', 'postgresql+psycopg2'} or not address.hostname or address.hostname == 'none':
        return None
    if not all(isinstance(part, str) and part for part in (database, schema, table)):
        return None
    # SQL sources, dlt and dbt must use the SAME reviewed server hostname/port.
    # Never infer equivalence of DNS aliases or substitute production for a fixture.
    physical = Postgres(host=address.hostname, port=str(address.port or 5432),
                        database=database, schema=schema, table=table)
    return Dataset(namespace=physical.get_namespace(), name=physical.get_name())


def load_events(pipeline, info, parent):
    """Use actual dlt inputs/outputs and timestamps, including native load IDs."""
    from openlineage.client.event_v2 import Job, Run, RunEvent, RunState
    from openlineage.client.facet_v2 import parent_run

    info.raise_on_failed_jobs()
    inputs, outputs = {}, {}
    extract = pipeline.last_trace.last_extract_info if pipeline.last_trace else None
    if extract:
        for metrics in extract.metrics.values():
            for metric in metrics:
                for item in metric.get('inputs', []):
                    if item['kind'] != 'sql_database':
                        continue
                    for table in item.get('tables', []):
                        dataset = postgres_dataset(item.get('location', ''), item.get('database'),
                                                   item.get('db_schema'), table)
                        if dataset:
                            inputs[(dataset.namespace, dataset.name)] = dataset
    for metrics in info.metrics.values():
        for metric in metrics:
            for item in metric.get('outputs', []):
                if item.get('destination_type') != 'dlt.destinations.postgres':
                    continue
                location = item.get('location', '')
                address = urlsplit(location if '://' in location else 'postgres://' + location)
                database = address.path.lstrip('/')
                for table in item.get('tables', []):
                    if table.startswith('_dlt'):
                        continue
                    dataset = postgres_dataset(item.get('location', ''), database,
                                               item.get('physical_dataset_name'), table)
                    if dataset:
                        outputs[(dataset.namespace, dataset.name)] = dataset
    if not outputs:
        return []
    run = Run(runId=str(uuid.uuid5(uuid.NAMESPACE_URL, parent['run']['runId'] + '/' +
                                  pipeline.pipeline_name + '/' + ','.join(info.loads_ids))),
              facets={'parent': parent_run.ParentRunFacet.create(parent['run']['runId'],
                       parent['job']['namespace'], parent['job']['name'])})
    job = Job(namespace=parent['job']['namespace'], name=parent['job']['name'] + '.dlt')
    # Retrospective START/COMPLETE describe native load timestamps, not fabricated
    # real-time telemetry. A failed load is reported by the parent Airflow task.
    return [RunEvent(eventType=state, eventTime=at.isoformat(), run=run, job=job,
                     inputs=list(inputs.values()), outputs=list(outputs.values()),
                     producer='https://github.com/PedroMglo/home-infrastructure')
            for state, at in ((RunState.START, info.started_at), (RunState.COMPLETE, info.finished_at))]


def emit_load(pipeline, info):
    """Transport failures must never repeat an already committed ingestion."""
    if not os.environ.get('OPENLINEAGE_CONTEXT'):
        return
    try:
        from openlineage.client import OpenLineageClient

        parent = json.loads(os.environ['OPENLINEAGE_CONTEXT'])['parent']
        client = OpenLineageClient()
        events = load_events(pipeline, info, parent)
        for event in events:
            client.emit(event)
        LOG.info('DLT_LINEAGE_PASS events=%s load_packages=%s', len(events), len(info.loads_ids))
    except Exception:
        LOG.error('DLT_LINEAGE_FAIL preserve native dlt load packages/trace for replay', exc_info=False)
