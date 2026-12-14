"""Historical archive admission preserves precision and rejects malformed exports."""

import hashlib
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from casa_migration.contracts.legacy_iot import admit_row  # noqa: E402


class LegacyAdmissionTests(unittest.TestCase):
    def row(self, **changes):
        return {'collection': 'iot.observations', 'record_kind': 'row', 'record_key': '[1]',
                'payload_text': '{"id":1,"value_numeric":0.123456789012345678901234567890}', **changes}

    def test_numeric_payload_remains_byte_identical(self):
        original = self.row()
        result = admit_row(original, 'fixture_v1')
        self.assertEqual(result['payload_text'], original['payload_text'])
        self.assertEqual(result['payload_sha256'], hashlib.sha256(original['payload_text'].encode()).hexdigest())
        self.assertNotIn('source_generation', original)

    def test_empty_collection_has_explicit_census(self):
        result = admit_row(self.row(record_kind='census', record_key='[]', payload_text='{"count":0}'), 'fixture_v1')
        self.assertEqual(result['record_kind'], 'census')

    def test_invalid_export_is_rejected(self):
        for changes in ({'collection': 'recorder_live.secrets'}, {'record_kind': 'checkpoint'},
                        {'record_key': '[]'}, {'record_key': '[null]'}, {'payload_text': '[]'},
                        {'payload_text': '{"x":NaN}'}, {'payload_text': '{"x":1,"x":2}'},
                        {'record_kind': 'census', 'record_key': '[]', 'payload_text': '{"count":false}'},
                        {'payload_text': 'x' * (2 * 1024 * 1024 + 1)}):
            with self.subTest(changes=list(changes)), self.assertRaises((ValueError, TypeError)):
                admit_row(self.row(**changes), 'fixture_v1')

    def test_freeze_identity_is_explicit(self):
        for freeze in ('', '../prod', 'MAIN', None):
            with self.assertRaises(ValueError):
                admit_row(self.row(), freeze)

    def test_recorder_created_must_be_explicit_and_preserved(self):
        with self.assertRaisesRegex(ValueError, 'recorder_run_created_export_required'):
            admit_row(self.row(collection='recorder_live.recorder_runs', payload_text='{"run_id":1}'), 'fixture_v2')
        for value in ('null', '"2020-01-01T00:00:00.123456+00:00"'):
            original = self.row(collection='recorder_live.recorder_runs',
                                payload_text='{"run_id":1,"created":' + value + '}')
            self.assertEqual(admit_row(original, 'fixture_v2')['payload_text'], original['payload_text'])
