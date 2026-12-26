#!/usr/bin/env python3
"""BSO release classification through the actual CSO compatibility interfaces.

Integration controls call the real prospective CSO pure functions with
constructed v2 runtime selections (synthetic artifact and installation-receipt
pin; no official image, receipt file, receiver or native observation). The v2
selection carries no purpose or support verdict: every purpose uses the same
selection and its route's own runtime checks; historical v1 property/receiving
records and caller-added verdicts refuse. A few stub controls isolate BSO's own refusal
vocabulary. No source owner loop, process, network or authority is exercised.
"""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import types
import unittest
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / 'source-peers/native-runtime/skills/implementaudit/scripts/bounded_source_owner.py'
CSO_PATH = ROOT / 'source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BSO = load('compat_bso_under_test', PATH)
CSO = load('compat_bso_real_cso', CSO_PATH)
PROPERTIES = ('protocol', 'configuration', 'startup', 'source_identity',
              'turn_usage', 'quiescence', 'native_boundaries', 'tool_lifecycle')


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    ensure_ascii=True, allow_nan=False).encode('ascii')).hexdigest()


RECEIPT_PIN = {'path': str(Path(tempfile.gettempdir()).resolve() / 'constructed-installation-receipt.json'),
               'bytes': 700, 'sha256': 'b' * 64}  # A constructed pin; no receipt file is read by these pure checks.


def record(release='0.175.0'):
    """The CSO's own v2 builder over a constructed artifact: synthetic data only, no support verdict."""
    image = hashlib.sha256(('CONSTRUCTED-NO-NATIVE-IMAGE:' + release).encode()).hexdigest()
    return CSO.owned_stdio_runtime_selection_v2(
        {'release': release, 'platform': 'windows-x86_64', 'bytes': 123456, 'sha256': image}, dict(RECEIPT_PIN))


def historical_v1_record(release='0.175.0', *, purposes=('startup', 'health', 'maintenance'), unresolved=()):
    """The superseded v1 property/receiving record (historical engineering); the current CSO refuses it."""
    image = hashlib.sha256(('CONSTRUCTED-NO-NATIVE-IMAGE:' + release).encode()).hexdigest()
    evidence = {'locator': 'constructed-fixture:no-native-observation', 'sha256': 'b' * 64}
    value = {
        'schema': 'implementaudit.codex-owned-stdio-compatibility.v1',
        'artifact': {'release': release, 'platform': 'windows-x86_64', 'bytes': 123456, 'sha256': image},
        'origin': {'repository': 'openai/codex', 'tag': 'rust-v' + release,
                   'asset': 'codex-x86_64-pc-windows-msvc.exe', 'asset_sha256': image, 'evidence': [dict(evidence)]},
        'interface': {'surface': 'DG18-OWNED-STDIO-SURFACE-V1', 'experimental': True, 'projection_sha256': 'c' * 64,
                      'fingerprint_sha256': 'd' * 64, 'evidence': [dict(evidence)]},
        'observation': {'grammar_id': CSO.OWNED_STDIO_OBSERVATION_0174, 'config_contract': 'DG18-OWNED-STDIO-CONFIG-V1',
                        'source_contract': 'DG18-OWNED-STDIO-SOURCE-V1'},
        'properties': {name: {'status': 'ESTABLISHED', 'basis': 'CARRYOVER', 'evidence': [dict(evidence)],
                              'premises': ['CONSTRUCTED premise only'], 'limits': ['No actual native evidence']}
                       for name in PROPERTIES},
        'receiving': {'author': 'fixture-author', 'receiver': 'fixture-receiver', 'disposition': 'SUPPORTED',
                      'purposes': list(purposes), 'decision': dict(evidence), 'record_body_sha256': '',
                      'limits': ['Constructed identities only']},
        'authority_ceiling': 'NONE'}
    for name in unresolved:
        value['properties'][name].update(status='UNRESOLVED', basis='NONE', evidence=[], premises=[])
    value['receiving']['record_body_sha256'] = digest({k: v for k, v in value.items() if k != 'receiving'})
    return value


def selected(rec):
    version = rec['artifact']['release']
    return {'schema': 'implementaudit.codex-owned-stdio-provider-selection.v3', 'profile_id': CSO.WINDOW_PROFILE_V2,
            'cli_version': version, 'native_version': 'codex-cli ' + version, 'root_thread_id': 'T',
            'native_executable': {k: rec['artifact'][k] for k in ('bytes', 'sha256')},
            'native_compatibility': copy.deepcopy(rec)}


def capture(rec):
    return {'native_version': 'codex-cli ' + rec['artifact']['release'],
            'native_executable_sha256': rec['artifact']['sha256']}


def historical(version='0.166.0'):
    return {'schema': 'implementaudit.codex-owned-stdio-provider-selection.v2', 'profile_id': CSO.WINDOW_PROFILE_V2,
            'cli_version': version, 'native_version': 'codex-cli ' + version, 'root_thread_id': 'T',
            'native_executable': {'bytes': 1, 'sha256': 'e' * 64}}


def descriptor(rec):
    return {'schema': 'implementaudit.codex-observation-selection.v1',
            'grammar_id': CSO.OWNED_STDIO_OBSERVATION_0174, 'compatibility_sha256': digest(rec)}


class CurrentWindowRealCso(unittest.TestCase):
    def test_positive_selected_route(self):
        rec = record()
        self.assertIs(BSO._dg18_current_window_v1(selected(rec), CSO, capture(rec)), True)

    def test_historical_route_unchanged(self):
        value = historical()
        self.assertIs(BSO._dg18_current_window_v1(
            value, CSO, {'native_version': 'codex-cli 0.166.0', 'native_executable_sha256': 'e' * 64}), False)

    def test_unknown_release_raises_rather_than_historical(self):
        for value in (historical('0.175.0'), historical('0.999.0'), dict(historical(), schema='unrecognized'),
                      dict(selected(record()), native_compatibility=None)):
            with self.subTest(value=value), self.assertRaises(ValueError):
                BSO._dg18_current_window_v1(value, CSO, {'native_version': value['native_version'],
                                                         'native_executable_sha256': 'e' * 64})

    def test_historical_or_verdict_bearing_record_cannot_enter_health(self):
        # v2 has no purpose/property verdicts: the superseded v1 record and a caller-added verdict both refuse.
        for rec in (historical_v1_record(), historical_v1_record(purposes=('startup',)),
                    dict(record(), purposes=['startup', 'health']), dict(record(), status='SUPPORTED')):
            with self.subTest(schema=rec['schema'], keys=sorted(rec)),                     self.assertRaisesRegex(ValueError, 'NATIVE_COMPATIBILITY_RECORD'):
                BSO._dg18_current_window_v1(selected(rec), CSO, capture(rec))

    def test_capture_must_match_selected_image_and_version(self):
        rec = record()
        for changed in (dict(capture(rec), native_executable_sha256='f' * 64),
                        dict(capture(rec), native_version='codex-cli 0.176.0')):
            with self.subTest(changed=changed), \
                    self.assertRaisesRegex(ValueError, 'DG18_CURRENT_WINDOW_PROFILE_OR_IMAGE_CHANGED'):
                BSO._dg18_current_window_v1(selected(rec), CSO, changed)


class CurrentWindowStubs(unittest.TestCase):
    def test_indeterminate_or_absent_owner_refuses(self):
        rec = record()
        for value in (None, 1, 'True', descriptor(rec)):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'DG18_CURRENT_WINDOW_INDETERMINATE'):
                BSO._dg18_current_window_v1(selected(rec), types.SimpleNamespace(
                    owned_stdio_current_window_v1=lambda s, c, value=value: value), capture(rec))
        with self.assertRaisesRegex(ValueError, 'DG18_COMPATIBILITY_OWNER_ABSENT'):
            BSO._dg18_current_window_v1(selected(rec), types.SimpleNamespace(), capture(rec))


class Loop:
    def __init__(self, ledger_profile=None):
        self._state_lock = threading.RLock()
        self._raw_epoch, self._inbound = 0, 0
        self.ledger = types.SimpleNamespace(_children=set(), _observation_profile=ledger_profile)

    def _budget(self, deadline):
        return 1


class MaintenanceClassification(unittest.TestCase):
    def producer(self, owner, sealed, gate=None, runtime=None):
        value = object.__new__(BSO.OwnedStdioLiveProducerV1)
        value._sealed, value._dg18_gate, value._dg18_runtime = sealed, gate, runtime
        value._dg18_pending = mock.Mock(name='pending_owner_not_reached')
        value.source_owner, value.loop = owner, Loop()
        return value

    def unselected(self, cso=CSO):
        return types.SimpleNamespace(selected_source_pin_v1=lambda: None,
                                     owned_stdio_current_window_v1=getattr(cso, 'owned_stdio_current_window_v1', None))

    def test_unselected_historical_capture_has_no_gate(self):
        self.assertIsNone(self.producer(self.unselected(), {'native_version': 'codex-cli 0.153.4'})
                          .dg18_maintenance_gate_v1())

    def test_unselected_current_or_unknown_capture_refuses(self):
        for sealed in (capture(record()), {'native_version': 'codex-cli 0.174.0'}, {}):
            with self.subTest(sealed=sealed), \
                    self.assertRaisesRegex(ValueError, 'DG18_SEALED_CURRENT_CAPTURE_REQUIRES_FIXED_SELECTION'):
                self.producer(self.unselected(), sealed).dg18_maintenance_gate_v1()
        with self.assertRaisesRegex(ValueError, 'DG18_SEALED_CURRENT_CAPTURE_REQUIRES_FIXED_SELECTION'):
            self.producer(self.unselected(types.SimpleNamespace()),
                          {'native_version': 'codex-cli 0.153.4'}).dg18_maintenance_gate_v1()
        with self.assertRaisesRegex(ValueError, 'DG18_SEALED_CURRENT_CAPTURE_REQUIRES_FIXED_SELECTION'):
            self.producer(self.unselected(), {'native_version': 'codex-cli 0.153.4'},
                          gate=object()).dg18_maintenance_gate_v1()

    def selected_owner(self, value):
        return types.SimpleNamespace(selected_source_pin_v1=lambda: {'pin': 'constructed'},
                                     _np_selection=lambda: value,
                                     owned_stdio_current_window_v1=CSO.owned_stdio_current_window_v1,
                                     owned_stdio_selected_profile_v1=CSO.owned_stdio_selected_profile_v1)

    def test_historical_or_verdict_bearing_record_cannot_select_maintenance_hold(self):
        for rec, reason in ((historical_v1_record(purposes=('startup', 'health')), 'NATIVE_COMPATIBILITY_RECORD'),
                            (dict(record(), purposes=['maintenance']), 'NATIVE_COMPATIBILITY_RECORD')):
            value = selected(rec)
            producer = self.producer(self.selected_owner(value), capture(rec), runtime=(value, None))
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                producer.dg18_maintenance_gate_v1()
            producer._dg18_pending.read_selected_dg18_maintenance_hold_v1.assert_not_called()

    def test_selected_maintenance_record_reaches_hold_reader(self):
        rec = record()
        value = selected(rec)
        producer = self.producer(self.selected_owner(value), capture(rec), runtime=(value, None))
        producer._dg18_pending.read_selected_dg18_maintenance_hold_v1.side_effect = RuntimeError('reached')
        with self.assertRaisesRegex(RuntimeError, 'reached'):
            producer.dg18_maintenance_gate_v1()


class Stop(Exception):
    pass


class StopLock:
    def __enter__(self):
        raise Stop('constructed: comparison passed')

    def __exit__(self, *exc):
        return False


class SelectionTransfer(unittest.TestCase):
    def transfer(self, owner, ledger_profile, value):
        process = object.__new__(subprocess.Popen)
        process._child_created, process.returncode = False, 0
        loop = types.SimpleNamespace(process=process, _arm_lock=StopLock(),
                                     ledger=types.SimpleNamespace(_observation_profile=ledger_profile))
        producer = types.SimpleNamespace(loop=loop, process=process, check=lambda: None, _sealed='SEALED',
                                         dg18_maintenance_gate_v1=lambda deadline=None: None)
        owner._as_capture_v1 = lambda a, b: 'SEALED'
        return BSO.transfer_live_interval_v1((value, None, None, None, None), producer, owner, None)

    def real(self):
        return types.SimpleNamespace(owned_stdio_selected_profile_v1=CSO.owned_stdio_selected_profile_v1)

    def test_equal_descriptor_passes_at_health_scope(self):
        rec = record()
        with self.assertRaises(Stop):
            self.transfer(self.real(), descriptor(rec), selected(rec))
        selector = mock.Mock(return_value=descriptor(rec))
        with self.assertRaises(Stop):
            self.transfer(types.SimpleNamespace(owned_stdio_selected_profile_v1=selector), descriptor(rec),
                          selected(rec))
        selector.assert_called_with(selected(rec), purpose='health')

    def test_descriptor_inequality_is_detected(self):
        rec = record()
        other = record('0.176.0')
        for ledger in (descriptor(other), dict(descriptor(rec), extra=1), CSO.OWNED_STDIO_OBSERVATION_0174, None):
            with self.subTest(ledger=ledger), \
                    self.assertRaisesRegex(ValueError, 'LIVE_TRANSFER_OBSERVATION_PROFILE_CHANGED'):
                self.transfer(self.real(), ledger, selected(rec))

    def test_historical_unknown_and_absent_owner_refuse(self):
        rec = historical_v1_record(purposes=('startup',))
        with self.assertRaisesRegex(ValueError, 'NATIVE_COMPATIBILITY_RECORD'):
            self.transfer(self.real(), descriptor(rec), selected(rec))
        with self.assertRaisesRegex(ValueError, 'NATIVE_COMPATIBILITY_UNSUPPORTED_CURRENT_ROUTE'):
            self.transfer(self.real(), None, historical('0.175.0'))
        with self.assertRaisesRegex(ValueError, 'DG18_COMPATIBILITY_OWNER_ABSENT'):
            self.transfer(types.SimpleNamespace(), None, selected(record()))

    def test_historical_selected_route_keeps_conservative_profile(self):
        with self.assertRaises(Stop):
            self.transfer(self.real(), None, historical())
        with self.assertRaisesRegex(ValueError, 'LIVE_TRANSFER_OBSERVATION_PROFILE_CHANGED'):
            self.transfer(self.real(), descriptor(record()), historical())

    def test_maintenance_profile_helper_requires_maintenance_scope(self):
        rec = record()
        self.assertEqual(BSO._dg18_profile_v1(CSO, selected(rec), 'maintenance'), descriptor(rec))
        rec = historical_v1_record(purposes=('startup', 'health'))
        with self.assertRaisesRegex(ValueError, 'NATIVE_COMPATIBILITY_RECORD'):
            BSO._dg18_profile_v1(CSO, selected(rec), 'maintenance')
        with self.assertRaisesRegex(ValueError, 'NATIVE_COMPATIBILITY_PURPOSE'):
            BSO._dg18_profile_v1(CSO, selected(record()), 'support')


IMAGE_PATH = str(Path(tempfile.gettempdir()).resolve() / 'constructed-no-native-image.exe')  # Never executed.
OLD_ARGV = [IMAGE_PATH, 'app-server', '--listen', 'stdio://']
NEW_ARGV = [IMAGE_PATH, '--disable', 'hooks', '--disable', 'plugins', '--disable', 'apps',
            '-c', 'notify=[]', 'app-server', '--strict-config', '--listen', 'stdio://']
PIN = {'path': 'constructed', 'bytes': 1, 'sha256': 'a' * 64}
DEPENDENCIES = {'owned_stdio_loop.py': dict(PIN, path='loop'), 'claim-run-rotation.py': dict(PIN, path='claim'),
                'bounded_source_owner.py': dict(PIN, path='helper'),
                'compaction-source-owner-codex-app.py': dict(PIN, path='cso')}


class SealLaunchVector(unittest.TestCase):
    """The actual `_seal` boundary with the real CSO launch-vector owner; only the facts read after it is stubbed."""

    def with_path(self, value):
        value = copy.deepcopy(value)
        value['native_executable']['path'] = IMAGE_PATH
        return dict(value, capture_producer_pin=dict(PIN), producer_dependencies=copy.deepcopy(DEPENDENCIES))

    def seal(self, value, argv, *, image=IMAGE_PATH):
        producer = object.__new__(BSO.OwnedStdioLiveProducerV1)
        producer._sealed, producer.check, producer.source_owner = None, lambda: None, CSO
        producer.process = types.SimpleNamespace(args=list(argv))
        producer.process_identity = {'image': image}
        producer.pins = {'runner': dict(PIN), 'loop': dict(PIN, path='loop'), 'claim': dict(PIN, path='claim'),
                         'helper': dict(PIN, path='helper'), 'source_owner': dict(PIN, path='cso')}

        def passed():
            raise Stop('constructed: launch comparison passed')
        producer.loop = types.SimpleNamespace(live_acquisition_facts_v1=passed)
        return producer._seal((value, None, None, None, None), 'nonce', 0)

    def test_current_selection_seals_with_its_restricted_vector(self):
        with self.assertRaises(Stop):
            self.seal(self.with_path(selected(record())), NEW_ARGV)

    def test_current_selection_with_the_old_vector_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'LIVE_PRODUCER_OR_LAUNCH_DIFFERS'):
            self.seal(self.with_path(selected(record())), OLD_ARGV)

    def test_historical_selection_keeps_its_old_vector(self):
        with self.assertRaises(Stop):
            self.seal(self.with_path(historical()), OLD_ARGV)
        with self.assertRaisesRegex(ValueError, 'LIVE_PRODUCER_OR_LAUNCH_DIFFERS'):
            self.seal(self.with_path(historical()), NEW_ARGV)

    def test_altered_transport_or_guard_is_refused(self):
        value = self.with_path(selected(record()))
        tail = NEW_ARGV.index('--listen') + 1
        for argv in (NEW_ARGV[:tail] + ['ws://127.0.0.1:4500'],      # Second transport.
                     [a for a in NEW_ARGV if a != '--strict-config'],  # Missing strict config.
                     NEW_ARGV[:1] + NEW_ARGV[3:],                      # Missing `--disable hooks`.
                     NEW_ARGV + ['--extra'],                           # Extra argument.
                     ['C:/other/codex.exe'] + NEW_ARGV[1:]):           # Different image.
            with self.subTest(argv=argv), self.assertRaisesRegex(ValueError, 'LIVE_PRODUCER_OR_LAUNCH_DIFFERS'):
                self.seal(value, argv)
        with self.assertRaisesRegex(ValueError, 'LIVE_PRODUCER_OR_LAUNCH_DIFFERS'):
            self.seal(value, NEW_ARGV, image='C:/other/codex.exe')  # Image/process conjunction kept.

    def test_unknown_selection_or_relative_image_is_refused(self):
        with self.assertRaises(ValueError):
            self.seal(self.with_path(historical('0.999.0')), OLD_ARGV)
        value = self.with_path(selected(record()))
        value['native_executable']['path'] = 'codex.exe'
        with self.assertRaisesRegex(ValueError, 'NATIVE_COMPATIBILITY_LAUNCH_IMAGE_PATH'):
            self.seal(value, ['codex.exe'] + NEW_ARGV[1:], image='codex.exe')


class StaticBounds(unittest.TestCase):
    def test_no_release_literal_or_table_and_size_bound(self):
        raw = PATH.read_bytes()
        self.assertLessEqual(len(raw), 131072)
        self.assertIsNone(re.search(rb"""['"](codex-cli )?0\.174\.0['"]""", raw))
        self.assertNotIn(b'owned_stdio_observation_profile_v1', raw)
        self.assertNotIn(b'OWNED_STDIO_OBSERVATION_0174', raw)
        source = raw.decode()
        self.assertIn("_dg18_profile_v1(source_owner, runtime[0], 'maintenance')", source)  # pre-D
        self.assertIn("_dg18_profile_v1(executing_owner, runtime[0], 'maintenance')", source)  # post-D
        self.assertIn("_dg18_profile_v1(self.source_owner, runtime[0], 'maintenance')", source)  # hold gate


if __name__ == '__main__':
    unittest.main()
