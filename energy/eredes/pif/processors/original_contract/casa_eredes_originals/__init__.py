"""PIF interface-1 adapter; SDK is supplied by the approved worker."""

from .policy import validate_record


class Guard:
    def process(self, batch, context):
        from pif_sdk.processors import Failure, ProcessResult

        failures = []
        for index, record in enumerate(batch.records):
            code = validate_record(record)
            if code:
                failures.append(Failure(code=code, record_index=index))
        if failures:
            return ProcessResult(failures=failures)
        # Preserve the exact core-produced original, parser rows and provenance.
        # No energy facts, units, clock conversion, hashes or parsing duplicated.
        return ProcessResult(records=list(batch.records))
