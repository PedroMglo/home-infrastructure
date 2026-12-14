"""Synthetic Matter identity, authority and immutable snapshot admission."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from casa_migration.contracts.matter import admit_snapshot, verify_registry  # noqa: E402


def fixture():
    return {'captured_at': '2026-01-02T00:00:00Z', 'registry': [
        {'entity': 'sensor.synthetic', 'unique_id': 'synthetic-id'}],
        'nodes': [{'node': 1, 'fabric': 'synthetic-fabric', 'available': True,
                   'attributes': {'0/40/15': 'SYNTHETIC-SERIAL', '1/1026/0': 0}}],
        'attribute_names': {'0/40/15': 'BasicInformation.SerialNumber',
                            '1/1026/0': 'TemperatureMeasurement.MeasuredValue'}}


class MatterTests(unittest.TestCase):
    def admit(self, doc):
        return admit_snapshot(doc, generation='fixture_v1', expected_nodes={('synthetic-fabric', 1): {'SYNTHETIC-SERIAL'}})

    def test_snapshot_grain_time_and_zero_preserved(self):
        doc = fixture()
        original = deepcopy(doc)
        rows = self.admit(doc)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['snapshot_key'], 'fixture_v1/synthetic-fabric/1/2026-01-02T00:00:00+00:00')
        self.assertIn('"1/1026/0":0', rows[0]['payload_text'])
        self.assertEqual(doc, original)
        self.assertEqual(rows, self.admit(doc))

    def test_wrong_fabric_serial_or_missing_node_is_rejected(self):
        for kind in ('fabric', 'serial', 'missing', 'duplicate', 'naive', 'unknown_attribute'):
            doc = fixture()
            if kind == 'fabric':
                doc['nodes'][0]['fabric'] = 'another-fabric'
            elif kind == 'serial':
                doc['nodes'][0]['attributes']['0/40/15'] = 'WRONG'
            elif kind == 'missing':
                doc['nodes'] = []
            elif kind == 'duplicate':
                doc['nodes'] *= 2
            elif kind == 'naive':
                doc['captured_at'] = '2026-01-02'
            elif kind == 'unknown_attribute':
                doc['nodes'][0]['attributes']['0/999/999'] = 'not-allowed'
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, '^matter_snapshot_identity_or_contract_failed$'):
                self.admit(doc)

    def test_unavailable_keeps_evidence_without_false_identity_claim(self):
        doc = fixture()
        doc['nodes'][0]['available'] = False
        doc['nodes'][0]['attributes'] = {}
        self.assertIn('"available":false', self.admit(doc)[0]['payload_text'])

    def test_numeric_nonfinite_rejected(self):
        doc = fixture()
        doc['nodes'][0]['attributes']['1/1026/0'] = float('nan')
        with self.assertRaises(ValueError):
            self.admit(doc)

    def test_registry_identity_missing_renamed_or_duplicated_fails(self):
        expected = {'sensor.synthetic': 'synthetic-id'}
        verify_registry(fixture()['registry'], expected)
        for registry in ([], [{'entity': 'sensor.synthetic', 'unique_id': 'changed'}], fixture()['registry'] * 2):
            with self.assertRaisesRegex(ValueError, 'ha_registry_identity_review_required'):
                verify_registry(registry, expected)
