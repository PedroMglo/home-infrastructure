"""One library invocation; Airflow owns scheduling, retries and concurrency."""

from pathlib import Path


def load_reviewed_originals(items, *, credentials, dataset_name, state_dir):
    """No refresh/reset; callers must provide manager-authorized private resources."""
    import dlt
    from casa_migration_eredes import originals_source

    state = Path(state_dir)
    if not state.is_absolute() or not dataset_name.startswith("casa_migration_"):
        raise ValueError("unapproved_migration_destination")
    pipeline = dlt.pipeline(
        pipeline_name="casa_migration_eredes_originals",
        destination=dlt.destinations.postgres(credentials=credentials),
        dataset_name=dataset_name,
        pipelines_dir=str(state),
        restore_from_destination=True,
    )
    info = pipeline.run(originals_source(items))
    info.raise_on_failed_jobs()
    return info
