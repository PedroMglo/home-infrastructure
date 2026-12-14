"""Admission/identity for existing read-only Matter snapshots, without VM access."""

from datetime import datetime, timezone
import hashlib
import json
import re

# Same named attributes as the existing snapshot, without depending on HA internals.
ALLOWED = {
    'BasicInformation': {'VendorName', 'VendorID', 'ProductName', 'ProductID', 'NodeLabel',
                         'HardwareVersion', 'HardwareVersionString', 'SoftwareVersion',
                         'SoftwareVersionString', 'SerialNumber', 'Reachable'},
    'TemperatureMeasurement': {'MeasuredValue', 'MinMeasuredValue', 'MaxMeasuredValue', 'Tolerance'},
    'RelativeHumidityMeasurement': {'MeasuredValue', 'MinMeasuredValue', 'MaxMeasuredValue', 'Tolerance'},
    'BooleanState': {'StateValue'}, 'OnOff': {'OnOff', 'StartUpOnOff', 'OnTime', 'OffWaitTime'},
    'ElectricalPowerMeasurement': {'ActivePower', 'RMSVoltage', 'RMSCurrent', 'PowerMode', 'Accuracy'},
    'ElectricalEnergyMeasurement': {'CumulativeEnergyImported', 'CumulativeEnergyExported',
                                  'PeriodicEnergyImported', 'PeriodicEnergyExported', 'Accuracy'},
    'GeneralDiagnostics': {'UpTime', 'RebootCount', 'BootReason'},
    'PowerSource': {'BatPercentRemaining', 'BatVoltage', 'BatChargeLevel'},
    'WiFiNetworkDiagnostics': {'Rssi'},
    'OtaSoftwareUpdateRequestor': {'UpdateState', 'UpdatePossible', 'UpdateStateProgress'},
    'Identify': {'IdentifyTime', 'IdentifyType'},
}
ALLOWED['BridgedDeviceBasicInformation'] = ALLOWED['BasicInformation']
PATH = re.compile(r'(0|[1-9][0-9]*)/(0|[1-9][0-9]*)/(0|[1-9][0-9]*)')


def verify_registry(registry, expected):
    """Every configured active HA entity must retain its reviewed unique_id."""
    try:
        seen = {}
        for row in registry:
            entity, unique = row['entity'], row['unique_id']
            if not isinstance(entity, str) or not isinstance(unique, str) or entity in seen:
                raise ValueError()
            seen[entity] = unique
        if not expected or any(seen.get(entity) != unique for entity, unique in expected.items()):
            raise ValueError()
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ValueError('ha_registry_identity_review_required') from None


def admit_snapshot(document, *, generation, expected_nodes):
    """Expected identities are reviewed catalog data, never snapshot self-approval.

    expected_nodes maps (fabric, node) to reviewed serials. An unavailable node
    retains evidence without pretending its missing serial was verified.
    """
    try:
        if (not re.fullmatch(r'[a-z][a-z0-9_]{2,63}', generation) or not expected_nodes
                or set(document) != {'captured_at', 'registry', 'nodes', 'attribute_names'}):
            raise ValueError()
        captured = datetime.fromisoformat(document['captured_at'].replace('Z', '+00:00'))
        if captured.utcoffset() is None:
            raise ValueError()
        captured = captured.astimezone(timezone.utc)
        dictionary = document['attribute_names']
        if not isinstance(dictionary, dict) or len(document['nodes']) > 256 or not document['nodes']:
            raise ValueError()
        for path, name in dictionary.items():
            cluster, field = name.split('.')
            if not PATH.fullmatch(path) or field not in ALLOWED.get(cluster, set()):
                raise ValueError()
        seen, rows = set(), []
        for node in document['nodes']:
            identity = node['fabric'], node['node']
            if (not isinstance(node['fabric'], str) or not node['fabric'] or type(node['node']) is not int
                    or node['node'] < 0 or identity in seen or identity not in expected_nodes
                    or type(node['available']) is not bool or not isinstance(node['attributes'], dict)):
                raise ValueError()
            if set(node) - {'node', 'fabric', 'available', 'is_bridge', 'date_commissioned',
                            'last_interview', 'matter_version', 'endpoint_parents', 'attributes'}:
                raise ValueError()
            seen.add(identity)
            if any(path not in dictionary for path in node['attributes']):
                raise ValueError()
            serials = {value for path, value in node['attributes'].items()
                       if path.split('/')[1:] in (['40', '15'], ['57', '15'])
                       and dictionary[path].endswith('.SerialNumber') and isinstance(value, str)}
            if node['available'] and not set(expected_nodes[identity]) <= serials:
                raise ValueError()
            # Canonical text preserves the exact incoming JSON numbers; no SQL
            # projection or identity mutation happens in extraction.
            payload = json.dumps(node, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
            key = '/'.join((generation, node['fabric'], str(node['node']), captured.isoformat()))
            rows.append({'source_generation': generation, 'snapshot_key': key,
                         'captured_at': captured, 'fabric': node['fabric'], 'node_id': node['node'],
                         'payload_text': payload, 'payload_sha256': hashlib.sha256(payload.encode()).hexdigest()})
        if seen != set(expected_nodes):
            raise ValueError()
        return rows
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
        raise ValueError('matter_snapshot_identity_or_contract_failed') from None
