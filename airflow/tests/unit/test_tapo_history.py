"""Synthetic domain tests; no device contact, credentials or scheduler required."""

import asyncio
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'dlt/sources'))
from casa_migration_tapo import History, HistoryError, read_history, check_options  # noqa: E402


def config(model='T315'):
    cfg = {'device_key': 'synthetic-sensor', 'model': model, 'address': '192.168.10.20',
           'device_id': 'synthetic-id', 'firmware': 'synthetic-firmware',
           'metrics': ['humidity'], 'timezone': 'Europe/Lisbon', 'library_version': '0.13.0'}
    if model in ('T310', 'T315', 'T300'):
        cfg.update(hub_id='synthetic-hub', hub_firmware='synthetic-hub-firmware')
    return cfg


def options(**changes):
    return {'start': '2026-01-01T00:00:00Z', 'end': '2026-01-01T00:30:00Z',
            'metrics': ['humidity'], 'max_records': 100, 'max_bytes': 100000,
            'timeout_seconds': 1, 'page_size': 5, 'max_pages': 4, **changes}


def response(value):
    return SimpleNamespace(to_dict=lambda: value)


class HistoryTests(unittest.TestCase):
    def test_temperature_bins_zero_missing_open_and_no_clipping(self):
        h = History(config(), options())
        h.temperatures(response({'retrieved_at': '2026-01-01T00:35:00Z', 'temperature_unit': '°C', 'records': [
            {'recorded_at': '2026-01-01T00:00:00Z', 'humidity': 0},
            {'recorded_at': '2026-01-01T00:15:00Z', 'humidity': None},
            {'recorded_at': '2026-01-01T00:30:00Z', 'humidity': 50}]}))
        self.assertEqual([x['value'] for x in h.rows if x['kind'] == 'interval'], [0, None])
        self.assertEqual(h.rows[-1]['status'], 'partial')
        self.assertEqual(h.rows[-1]['detail']['available'], 1)

    def test_out_of_retention_is_explicit(self):
        h = History(config(), options())
        h.temperatures(response({'retrieved_at': '2026-01-03T00:00:00Z', 'temperature_unit': '°C', 'records': []}))
        self.assertEqual(h.rows[-1]['status'], 'out_of_retention')

    def test_collision_and_budget_fail_entire_batch(self):
        h = History(config(), options())
        h.observation('humidity', h.start, 900, 0, '%', {})
        with self.assertRaisesRegex(HistoryError, 'identity_collision'):
            h.observation('humidity', h.start, 900, 1, '%', {})
        h = History(config(), options(max_records=1))
        h.observation('humidity', h.start, 900, 0, '%', {})
        with self.assertRaisesRegex(HistoryError, 'budget_exceeded'):
            h.coverage('humidity', 'complete')

    def test_replay_deduplicates_same_event(self):
        h = History(config(), options())
        for _ in range(2):
            h.observation('humidity', h.start, 900, False, '%', {})
        self.assertEqual(len(h.rows), 1)
        self.assertIs(h.rows[0]['value'], False)

    def test_p410m_remains_unsupported_without_authentication(self):
        cfg = config('P410M')
        cfg['metrics'] = ['energy_import', 'energy_export']
        with patch('casa_migration_tapo.collect') as call:
            rows = read_history(cfg, options(metrics=cfg['metrics']), None)
        call.assert_not_called()
        self.assertEqual({x['record']['status'] for x in rows}, {'unsupported'})
        self.assertEqual(len(rows), 2)

    def test_invalid_network_generation_or_request_fails_before_sdk(self):
        for change in ({'address': '8.8.8.8'}, {'model': 'unknown'}, {'library_version': 'latest'},
                       {'metrics': ['humidity', 'humidity']}, {'timezone': 'UTC'}):
            with self.subTest(change=change), self.assertRaises(HistoryError):
                check_options({**config(), **change})
        for change in ({'start': '2026-01-01'}, {'end': '2020-01-01T00:00:00Z'},
                       {'max_records': True}, {'metrics': ['energy_import']}):
            with self.subTest(change=change), self.assertRaises(HistoryError):
                History(config(), options(**change))

    def test_sdk_errors_are_sanitized_and_proxy_is_rejected(self):
        async def fail(*_args):
            raise RuntimeError('private-token-and-payload')
        with patch.dict('os.environ', {}, clear=True), patch('importlib.metadata.version', return_value='0.13.0'), \
                patch('casa_migration_tapo.collect', fail):
            with self.assertRaisesRegex(HistoryError, '^tapo_history_read_failed$'):
                read_history(config(), options(), {'username': 'synthetic', 'password': 'synthetic'})
        with patch.dict('os.environ', {'HTTPS_PROXY': 'http://example.invalid'}, clear=True):
            with self.assertRaisesRegex(HistoryError, 'proxy_environment_forbidden'):
                read_history(config(), options(), {'username': 'synthetic', 'password': 'synthetic'})

    def test_trigger_exhaustion_does_not_claim_complete_coverage(self):
        async def empty(*_args):
            return response({'logs': []})
        cfg = config('T300')
        cfg['metrics'] = ['trigger_event']
        h = History(cfg, options(metrics=['trigger_event']))
        asyncio.run(h.triggers(SimpleNamespace(get_trigger_logs=empty)))
        self.assertEqual(h.rows[-1]['status'], 'empty')
        self.assertIs(h.rows[-1]['detail']['retention_verified'], False)

    def test_trigger_pagination_repetition_fails(self):
        async def repeat(*_args):
            return response({'logs': [{'id': 8, 'triggered_at': '2026-01-01T00:20:00Z', 'event': 'leak'}]})
        cfg = config('T300')
        cfg['metrics'] = ['trigger_event']
        h = History(cfg, options(metrics=['trigger_event']))
        with self.assertRaisesRegex(HistoryError, 'pagination_invalid'):
            asyncio.run(h.triggers(SimpleNamespace(get_trigger_logs=repeat)))

    def test_hourly_energy_dst_keeps_source_evidence_not_fabricated_bins(self):
        async def energy(*_args):
            return response({'entries': [{'start_date_time': '2026-03-29T00:00:00Z', 'energy': 0}]})
        cfg = config('P110')
        cfg['metrics'] = ['energy_wh_hourly']
        h = History(cfg, options(start='2026-03-29T00:00:00Z', end='2026-03-29T23:00:00Z', metrics=cfg['metrics']))
        modules = {'tapo.requests': SimpleNamespace(EnergyDataInterval=SimpleNamespace(Hourly='hourly'))}
        with patch.dict(sys.modules, modules):
            asyncio.run(h.energy(SimpleNamespace(get_energy_data=energy)))
        self.assertEqual(len(h.rows), 1)
        self.assertEqual(h.rows[0]['status'], 'ambiguous_time')
        self.assertTrue(h.rows[0]['detail']['civil_bins'])

    def test_power_queries_full_native_intervals_without_resampling(self):
        calls = []
        async def power(_interval, start, end):
            calls.append((start, end))
            return response({'entries': [{'start_date_time': start, 'power': 0}]})
        cfg = config('P110')
        cfg['metrics'] = ['power_w_5min']
        h = History(cfg, options(start='2026-01-01T00:01:00Z', end='2026-01-01T00:09:00Z', metrics=cfg['metrics']))
        modules = {'tapo.requests': SimpleNamespace(PowerDataInterval=SimpleNamespace(Every5Minutes='5min'))}
        with patch.dict(sys.modules, modules):
            asyncio.run(h.power(SimpleNamespace(get_power_data=power)))
        self.assertEqual(calls, [])
        self.assertEqual(h.rows[-1]['status'], 'partial')
        self.assertEqual(h.rows[-1]['detail']['reason'], 'window_has_no_complete_source_interval')

    def test_request_does_not_mutate_configuration(self):
        cfg, request = config(), options()
        before = deepcopy((cfg, request))
        History(cfg, request)
        self.assertEqual((cfg, request), before)
