#!/usr/bin/env python3
"""Constructed compatibility controls. No native release or authority is qualified."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import queue
import sys
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
SOURCE_PATH = ROOT / 'source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py'

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

SOURCE = load('compatibility_source_under_test', SOURCE_PATH)
WIRE = load('compatibility_historical_frames', Path(__file__).with_name('native_observation_0174_test.py'))

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    ensure_ascii=True, allow_nan=False).encode('ascii')).hexdigest()

def reseal(record):
    record['receiving']['record_body_sha256'] = digest({k: v for k, v in record.items() if k != 'receiving'})
    return record

def constructed_record(release='0.175.0', *, purposes=('startup', 'health', 'maintenance')):
    """Synthetic review data, not official-image or independent receiving evidence."""
    image = hashlib.sha256(('CONSTRUCTED-NO-NATIVE-IMAGE:' + release).encode()).hexdigest()
    evidence = {'locator': 'constructed-fixture:no-native-observation', 'sha256': 'b' * 64}
    record = {
        'schema': 'implementaudit.codex-owned-stdio-compatibility.v1',
        'artifact': {'release': release, 'platform': 'windows-x86_64', 'bytes': 123456, 'sha256': image},
        'origin': {'repository': 'openai/codex', 'tag': 'rust-v' + release,
                   'asset': 'codex-x86_64-pc-windows-msvc.exe', 'asset_sha256': image,
                   'evidence': [dict(evidence)]},
        'interface': {'surface': 'DG18-OWNED-STDIO-SURFACE-V1', 'experimental': True,
                      'projection_sha256': 'c' * 64, 'fingerprint_sha256': 'd' * 64,
                      'evidence': [dict(evidence)]},
        'observation': {'grammar_id': SOURCE.OWNED_STDIO_OBSERVATION_0174,
                        'config_contract': 'DG18-OWNED-STDIO-CONFIG-V1',
                        'source_contract': 'DG18-OWNED-STDIO-SOURCE-V1'},
        'properties': {name: {'status': 'ESTABLISHED', 'basis': 'CARRYOVER',
                             'evidence': [dict(evidence)], 'premises': ['CONSTRUCTED premise only'],
                             'limits': ['No actual native evidence or authority']}
                       for name in ('protocol', 'configuration', 'startup', 'source_identity',
                                    'turn_usage', 'quiescence', 'native_boundaries', 'tool_lifecycle')},
        'receiving': {'author': 'fixture-author', 'receiver': 'fixture-receiver',
                      'disposition': 'SUPPORTED', 'purposes': list(purposes), 'decision': dict(evidence),
                      'record_body_sha256': '', 'limits': ['Constructed identities only']},
        'authority_ceiling': 'NONE',
    }
    return reseal(record)

def binary(record):
    return {k: record['artifact'][k] for k in ('bytes', 'sha256')}

def selected(record):
    version = record['artifact']['release']
    return {'schema': 'implementaudit.codex-owned-stdio-provider-selection.v3',
            'profile_id': SOURCE.WINDOW_PROFILE_V2, 'cli_version': version,
            'native_version': 'codex-cli ' + version, 'native_executable': binary(record),
            'native_compatibility': copy.deepcopy(record)}

def capture(record):
    return {'native_version': 'codex-cli ' + record['artifact']['release'],
            'native_executable_sha256': record['artifact']['sha256']}

class CompatibilityControls(unittest.TestCase):
    def test_compatible_release_data_changes_without_core_amendment(self):
        source_before = SOURCE_PATH.read_bytes()
        profiles = []
        for version in ('0.174.0', '0.175.0', '14.27.9'):
            record = constructed_record(version)
            result = SOURCE.require_owned_stdio_release_v1(binary(record), record, purpose='health')
            self.assertEqual(result['cli_version'], version)
            self.assertEqual(result['compatibility_sha256'], digest(record))
            self.assertTrue(SOURCE.owned_stdio_current_window_v1(selected(record), capture(record)))
            profiles.append(result['observation_profile'])
        self.assertEqual(len({p['compatibility_sha256'] for p in profiles}), 3)
        self.assertEqual(SOURCE_PATH.read_bytes(), source_before)

    def test_release_number_and_matching_schema_do_not_supply_behavior(self):
        record = constructed_record()
        record['properties']['quiescence'].update(status='UNRESOLVED', basis='NONE', evidence=[], premises=[])
        reseal(record)
        SOURCE.require_owned_stdio_release_v1(binary(record), record, purpose='startup')
        with self.assertRaisesRegex(ValueError, 'UNESTABLISHED:quiescence'):
            SOURCE.require_owned_stdio_release_v1(binary(record), record, purpose='health')
        with self.assertRaises(ValueError):
            SOURCE.owned_stdio_current_window_v1(selected(record), capture(record))

    def test_startup_scope_is_not_health_or_maintenance(self):
        record = constructed_record(purposes=('startup',))
        SOURCE.require_owned_stdio_release_v1(binary(record), record)
        for purpose in ('health', 'maintenance', 'probe', 'latest', None, True):
            with self.subTest(purpose=purpose), self.assertRaises(ValueError):
                SOURCE.require_owned_stdio_release_v1(binary(record), record, purpose=purpose)

    def test_missing_native_boundary_does_not_erase_qualified_health(self):
        record = constructed_record()
        record['properties']['native_boundaries'].update(status='UNRESOLVED', basis='NONE', evidence=[], premises=[])
        reseal(record)
        SOURCE.require_owned_stdio_release_v1(binary(record), record, purpose='health')
        with self.assertRaisesRegex(ValueError, 'UNESTABLISHED:native_boundaries'):
            SOURCE.owned_stdio_selected_profile_v1(selected(record), purpose='maintenance')

    def test_identity_authenticity_and_contract_mismatches_refuse(self):
        mutations = [
            ('artifact', 'platform', 'linux-x86_64'), ('artifact', 'bytes', True),
            ('artifact', 'release', '0.175.0-alpha.1'), ('origin', 'tag', 'rust-v0.174.0'),
            ('origin', 'asset_sha256', '0' * 64), ('origin', 'repository', 'another/codex'),
            ('origin', 'evidence', []), ('interface', 'experimental', False),
            ('interface', 'surface', 'MY_REDUCED_SURFACE'), ('interface', 'fingerprint_sha256', 'unknown'),
            ('observation', 'grammar_id', 'new-unimplemented-grammar'),
        ]
        for group, key, value in mutations:
            record = constructed_record()
            record[group][key] = value
            reseal(record)
            with self.subTest(group=group, key=key), self.assertRaises(ValueError):
                SOURCE.require_owned_stdio_release_v1(binary(record), record)
        record = constructed_record()
        for image in (None, {}, dict(binary(record), sha256='0' * 64), dict(binary(record), bytes=True)):
            with self.subTest(image=image), self.assertRaises(ValueError):
                SOURCE.require_owned_stdio_release_v1(image, record)

    def test_receive_body_identity_and_explicit_support_required(self):
        for value in ('UNSUPPORTED', 'INDETERMINATE'):
            record = constructed_record()
            record['receiving']['disposition'] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'SCOPE_NOT_SUPPORTED'):
                SOURCE.require_owned_stdio_release_v1(binary(record), record)
        record = constructed_record()
        record['properties']['startup']['premises'].append('changed after receiving')
        with self.assertRaisesRegex(ValueError, 'RECEIVING'):
            SOURCE.require_owned_stdio_release_v1(binary(record), record)
        record = constructed_record()
        record['receiving']['receiver'] = record['receiving']['author']
        with self.assertRaisesRegex(ValueError, 'RECEIVING'):
            SOURCE.require_owned_stdio_release_v1(binary(record), record)

    def test_no_authority_can_be_added_to_data(self):
        for key, value in (('authority_ceiling', 'MODEL_TURN'), ('grant', True), ('qualified', True)):
            record = constructed_record()
            record[key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'RECORD'):
                SOURCE.require_owned_stdio_release_v1(binary(record), record)
        # Even the valid constructed record creates only a parser descriptor;
        # no source selection is installed and no operation function is called.
        before = SOURCE.OWNED_STDIO_SELECTION_PIN
        SOURCE.require_owned_stdio_release_v1(binary(constructed_record()), constructed_record())
        self.assertIs(SOURCE.OWNED_STDIO_SELECTION_PIN, before)

    def test_unknown_current_cannot_fall_into_historical_route(self):
        record = constructed_record()
        for provider in (dict(selected(record), schema='unknown'),
                         {k: v for k, v in selected(record).items() if k != 'native_compatibility'},
                         dict(selected(record), profile_id=SOURCE.OWNED_STDIO_PROFILE)):
            with self.subTest(provider=provider.get('schema')), self.assertRaises(ValueError):
                SOURCE.owned_stdio_current_window_v1(provider, capture(record))
        with self.assertRaisesRegex(ValueError, 'FIXED_SELECTION'):
            SOURCE.owned_stdio_current_window_v1(None, capture(record))
        historical = {'schema': 'implementaudit.codex-owned-stdio-provider-selection.v1',
                      'profile_id': SOURCE.OWNED_STDIO_PROFILE, 'cli_version': '0.153.4',
                      'native_version': 'codex-cli 0.153.4', 'native_executable': {'sha256': 'e' * 64}}
        self.assertFalse(SOURCE.owned_stdio_current_window_v1(historical,
            {'native_version': 'codex-cli 0.153.4', 'native_executable_sha256': 'e' * 64}))

    def test_historical_labels_cannot_bypass_schema_or_ignore_successor_data(self):
        for schema, profile, version in (
                ('implementaudit.codex-owned-stdio-provider-selection.v1', SOURCE.OWNED_STDIO_PROFILE, '0.153.4'),
                ('implementaudit.codex-fresh-canary-provider-selection.v1', SOURCE.FRESH_CANARY_PROFILE, '0.166.0'),
                ('implementaudit.codex0166-mechanical-selection.v1', SOURCE.MECHANICAL_PROFILE, '0.166.0'),
                ('implementaudit.codex-owned-stdio-provider-selection.v2', SOURCE.WINDOW_PROFILE_V2, '0.166.0')):
            provider = {'schema': schema, 'profile_id': profile, 'cli_version': version,
                        'native_version': 'codex-cli ' + version, 'native_executable': {'sha256': 'e' * 64}}
            captured = {'native_version': 'codex-cli ' + version, 'native_executable_sha256': 'e' * 64}
            for changed in (dict(provider, schema='unrecognized-provider-schema'),
                            dict(provider, native_executable=None), dict(provider, native_compatibility={})):
                with self.subTest(schema=schema, changed=changed), self.assertRaises(ValueError):
                    SOURCE.owned_stdio_current_window_v1(changed, captured)
        legacy = {'schema': 'implementaudit.codex-owned-stdio-provider-selection.v2',
                  'profile_id': SOURCE.WINDOW_PROFILE_V2, 'cli_version': '0.174.0',
                  'native_version': 'codex-cli 0.174.0', 'native_executable': WIRE.IMAGE}
        captured = {'native_version': 'codex-cli 0.174.0', 'native_executable_sha256': WIRE.IMAGE['sha256']}
        self.assertTrue(SOURCE.owned_stdio_current_window_v1(legacy, captured))
        with self.assertRaises(ValueError):
            SOURCE.owned_stdio_current_window_v1(dict(legacy, native_compatibility=constructed_record()), captured)

    def test_actual_capture_must_match_selected_artifact_and_version(self):
        record = constructed_record()
        for field, value in (('native_version', 'codex-cli 0.174.0'), ('native_executable_sha256', 'f' * 64)):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'IMAGE_CHANGED'):
                SOURCE.owned_stdio_current_window_v1(selected(record), dict(capture(record), **{field: value}))

    def test_bound_record_changes_descriptor_even_with_same_grammar(self):
        record = constructed_record()
        first = SOURCE.require_owned_stdio_release_v1(binary(record), record)['observation_profile']
        record['receiving']['limits'].append('additional retained limit')
        second = SOURCE.require_owned_stdio_release_v1(binary(record), record)['observation_profile']
        self.assertNotEqual(first, second)
        self.assertEqual(SOURCE.owned_stdio_observation_grammar_v1(first),
                         SOURCE.owned_stdio_observation_grammar_v1(second))

    def test_descriptor_uses_same_actual_ledger_and_preserves_late_refusal(self):
        record = constructed_record()
        profile = SOURCE.require_owned_stdio_release_v1(binary(record), record)['observation_profile']
        outcomes = []
        for chosen in (SOURCE.OWNED_STDIO_OBSERVATION_0174, profile):
            ledger = SOURCE.OwnedStdioQuiescenceV1(queue.Queue(), observation_profile=chosen)
            ledger.before_send({'id': 1, 'method': 'initialize', 'params': {}})
            ledger.after_record({'id': 1, 'result': {}})
            ledger.before_send({'method': 'initialized'})
            ledger.before_send({'id': 2, 'method': 'thread/start', 'params': {}})
            ledger.after_record({'id': 2, 'result': {'thread': {'id': WIRE.THREAD}}})
            ledger.before_send({'id': 3, 'method': 'turn/start', 'params': {'threadId': WIRE.THREAD}})
            ledger.after_record({'id': 3, 'result': {'turn': WIRE.turn()}})
            records = WIRE.frames()
            before = copy.deepcopy(records)
            for message in records:
                ledger.after_record(message)
            ledger.before_send({'id': 4, 'method': 'thread/read', 'params': {'threadId': WIRE.THREAD}})
            ledger.after_record({'id': 4, 'result': {'thread': {'id': WIRE.THREAD}}})
            fence = ledger.acquire()
            fence.verify()
            outcomes.append((fence.thread_id, fence.turn_id))
            self.assertEqual(records, before)
            with self.assertRaises(SOURCE.QuiescenceRefusal):
                ledger.after_record({'method': 'new/unknown/notification', 'params': {}})
            with self.assertRaises(SOURCE.QuiescenceRefusal):
                fence.verify()
            self.assertIsNotNone(ledger._failure)
        self.assertEqual(outcomes[0], outcomes[1])

    def test_descriptor_is_copied_and_unknown_grammar_refuses(self):
        record = constructed_record()
        profile = SOURCE.require_owned_stdio_release_v1(binary(record), record)['observation_profile']
        ledger = SOURCE.OwnedStdioQuiescenceV1(queue.Queue(), observation_profile=profile)
        original = dict(profile)
        profile['compatibility_sha256'] = '0' * 64
        self.assertEqual(ledger._observation_profile, original)
        for key, value in (('schema', 'unknown'), ('grammar_id', 'unknown'), ('compatibility_sha256', True)):
            with self.subTest(key=key), self.assertRaises(SOURCE.QuiescenceRefusal):
                SOURCE.OwnedStdioQuiescenceV1(queue.Queue(), observation_profile=dict(original, **{key: value}))

    def test_finite_bounded_canonical_record(self):
        for extra in (float('nan'), float('inf'), 'x' * 32769):
            with self.subTest(kind=type(extra).__name__), self.assertRaises(ValueError):
                SOURCE.owned_stdio_compatibility_digest_v1({'data': extra})

if __name__ == '__main__':
    unittest.main()
