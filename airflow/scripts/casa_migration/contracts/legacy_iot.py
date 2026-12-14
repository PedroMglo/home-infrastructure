"""Admission for a frozen IoT export; no scheduler, state store or SQL execution."""

import hashlib
import json
import re
from decimal import Decimal

COLLECTIONS = frozenset({
    'iot.locations', 'iot.device_models', 'iot.devices', 'iot.device_identifiers',
    'iot.device_location_history', 'iot.device_properties', 'iot.device_config_history',
    'iot.metric_types', 'iot.channels', 'iot.source_addresses', 'iot.channel_sources',
    'iot.channel_capabilities', 'iot.observations', 'iot.observation_aggregates',
    'iot_raw.sources', 'iot_raw.records', 'iot_raw.record_revisions',
    'iot_raw.transformation_errors', 'iot_raw.tapo_history_receipts',
    'iot_raw.recorder_restart_reviews', 'iot_raw.tapo_connectivity_outages',
    'iot_raw.ingestion_runs', 'recorder_live.recorder_runs',
})


def generation(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-z][a-z0-9_]{2,63}', value):
        raise ValueError('legacy_freeze_identity_required')
    return value


def admit_row(row, freeze_id):
    """Retain PostgreSQL JSON text exactly, including arbitrary numeric precision."""
    generation(freeze_id)
    if row.get('collection') not in COLLECTIONS or row.get('record_kind') not in {'row', 'census'}:
        raise ValueError('unapproved_legacy_collection')
    payload = row.get('payload_text')
    key = row.get('record_key')
    if (not isinstance(payload, str) or len(payload.encode()) > 2 * 1024 * 1024
            or not isinstance(key, str) or len(key.encode()) > 2048):
        raise ValueError('invalid_legacy_export_size_or_type')

    def reject_constant(_):
        raise ValueError('nonfinite_legacy_json')

    def unique_object(pairs):
        value = {}
        for name, item in pairs:
            if name in value:
                raise ValueError('duplicate_legacy_json_key')
            value[name] = item
        return value

    # Parsing validates only; never round-trip the payload through binary floats.
    document = json.loads(payload, parse_float=Decimal, parse_constant=reject_constant,
                          object_pairs_hook=unique_object)
    identity = json.loads(key, parse_constant=reject_constant)
    if not isinstance(document, dict) or not isinstance(identity, list):
        raise ValueError('invalid_legacy_export_document')
    if row['record_kind'] == 'census':
        if identity or set(document) != {'count'} or type(document['count']) is not int or document['count'] < 0:
            raise ValueError('invalid_legacy_census')
    elif not identity or any(item is None for item in identity):
        raise ValueError('invalid_legacy_record_key')
    elif row['collection'] == 'recorder_live.recorder_runs' and 'created' not in document:
        # The v2 export emits null for physical schemas without this column.
        # Refuse the earlier export that silently omitted an existing value.
        raise ValueError('recorder_run_created_export_required')
    return {**row, 'source_generation': freeze_id,
            'payload_sha256': hashlib.sha256(payload.encode()).hexdigest()}
