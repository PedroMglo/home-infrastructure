"""Official openlineage-dbt artifact processor with a minimal facet privacy filter.

No SQL dependency resolution, custom event model, store or transport. Native
artifacts determine actual model/dataset states. Transport failure never retries
an already completed dbt command. Airflow owns command success/failure.
"""
import argparse
import json
import logging
import os

from openlineage.client import OpenLineageClient
from openlineage.common.provider.dbt import DbtLocalArtifactProcessor, ParentRunMetadata

LOG = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--project-dir', required=True)
    parser.add_argument('--profiles-dir', required=True)
    parser.add_argument('--target-path', required=True)
    args = parser.parse_args()
    # The processor uses dbt's native profile discovery.
    os.environ['DBT_PROFILES_DIR'] = args.profiles_dir
    processor = DbtLocalArtifactProcessor(
        project_dir=args.project_dir, target_path=args.target_path,
        producer='https://github.com/OpenLineage/OpenLineage',
        job_namespace=os.environ.get('OPENLINEAGE_NAMESPACE','data-platform-conformance'))
    parent = json.loads(os.environ.get('OPENLINEAGE_CONTEXT','{}')).get('parent')
    if parent:
        processor.dbt_run_metadata = ParentRunMetadata(
            run_id=parent['run']['runId'],job_name=parent['job']['name'],
            job_namespace=parent['job']['namespace'])
    status = {'status': 'PASS', 'events': 0}
    try:
        events = processor.parse().events()
        client = OpenLineageClient()
        count = 0
        for event in events:
            # Native Python client 1.55 has no general facet-denylist setting.
            # Strip only source/SQL facets while retaining the official graph.
            for owner in [event.job,event.run,*event.inputs,*event.outputs]:
                for name in list(owner.facets):
                    if name.lower() in {'sql','sourcecode','sourcecodelocation'}:
                        del owner.facets[name]
            client.emit(event)
            count += 1
        status['events'] = count
        LOG.info('Official dbt lineage events emitted: %s',count)
    except Exception:  # noqa: BLE001 - observability failures must not retry completed data writes
        status['status'] = 'FAIL'
        LOG.error('DBT_LINEAGE_FAIL preserve native artifacts for replay',exc_info=False)
    from pathlib import Path
    (Path(args.target_path) / 'lineage-status.json').write_text(json.dumps(status))


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    main()
