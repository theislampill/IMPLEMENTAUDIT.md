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
from unittest import mock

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

def constructed_record(release='0.175.0'):
    """Constructed acquisition selection; no native image, installation or PASS."""
    artifact = {'release': release, 'platform': 'windows-x86_64', 'bytes': 123456,
                'sha256': hashlib.sha256(('CONSTRUCTED-NO-NATIVE-IMAGE:' + release).encode()).hexdigest()}
    return SOURCE.owned_stdio_runtime_selection_v2(artifact,
        {'path': 'C:/constructed/installation-receipt.json', 'bytes': 700, 'sha256': 'b' * 64})

def configuration():
    return {'config': {'features': {'hooks': False, 'plugins': False, 'apps': False},
                       'notify': [], 'mcp_servers': {}}, 'origins': {}, 'layers': []}

def initialized_ledger():
    profile = SOURCE.require_owned_stdio_release_v1(binary(constructed_record()), constructed_record())['observation_profile']
    ledger = SOURCE.OwnedStdioQuiescenceV1(queue.Queue(), observation_profile=profile)
    ledger.before_send({'id': 1, 'method': 'initialize', 'params': {'capabilities': {'experimentalApi': True}}})
    ledger.after_record({'id': 1, 'result': {}})
    ledger.before_send({'method': 'initialized'})
    return ledger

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
    def _reservation_launch_boundary(self, provider, argv, accepted):
        # Execute the actual constructor through its launch check. The next
        # owner read is an explicit sentinel; no episode or effect is created.
        class ReachedEpisode(Exception):
            pass
        class Process:
            def __init__(self):
                self.args, self.stdin, self.stdout = argv, object(), object()
            def poll(self):
                return None
        process = Process()
        with mock.patch('subprocess.Popen', Process), \
                mock.patch.object(SOURCE, 'OWNED_STDIO_SELECTION_PIN', {}), \
                mock.patch.object(SOURCE, '_np_episode', side_effect=ReachedEpisode) as next_owner:
            if accepted:
                with self.assertRaises(ReachedEpisode):
                    SOURCE.OwnedStdioRotationReservationV1((provider,), None, process, None, None, None)
                next_owner.assert_called_once()
            else:
                with self.assertRaises(ValueError):
                    SOURCE.OwnedStdioRotationReservationV1((provider,), None, process, None, None, None)
                next_owner.assert_not_called()

    def test_current_reservation_accepts_exact_restricted_launch_only(self):
        provider = selected(constructed_record())
        provider['native_executable']['path'] = 'C:/constructed/codex.exe'
        argv = ['C:/constructed/codex.exe', '--disable', 'hooks', '--disable', 'plugins',
                '--disable', 'apps', '-c', 'notify=[]', 'app-server', '--strict-config', '--listen', 'stdio://']
        self._reservation_launch_boundary(provider, argv, True)
        variants = [argv[:index] + argv[index + 1:] for index in range(1, len(argv))]
        variants += [[argv[0], 'app-server', '--listen', 'stdio://'],
                     ['C:/different/codex.exe', *argv[1:]], [*argv, '--listen', 'tcp://127.0.0.1:1234']]
        for old, new in (('hooks', 'unrelated'), ('notify=[]', 'notify=["external"]'),
                         ('--strict-config', '--startup-oauth'), ('stdio://', 'tcp://127.0.0.1:1234')):
            changed = list(argv); changed[changed.index(old)] = new; variants.append(changed)
        for index, changed in enumerate(variants):
            with self.subTest(index=index):
                self._reservation_launch_boundary(provider, changed, False)

    def test_historical_reservation_keeps_its_exact_launch_contract(self):
        image = 'C:/constructed/codex.exe'
        old = [image, 'app-server', '--listen', 'stdio://']
        current = [image, '--disable', 'hooks', '--disable', 'plugins', '--disable', 'apps',
                   '-c', 'notify=[]', 'app-server', '--strict-config', '--listen', 'stdio://']
        for schema, profile, version, artifact in (
                ('implementaudit.codex-owned-stdio-provider-selection.v1', SOURCE.OWNED_STDIO_PROFILE,
                 '0.153.4', {'bytes': 123456, 'sha256': 'e' * 64}),
                ('implementaudit.codex-owned-stdio-provider-selection.v2', SOURCE.WINDOW_PROFILE_V2,
                 '0.174.0', WIRE.IMAGE)):
            provider = {'schema': schema, 'profile_id': profile, 'cli_version': version,
                        'native_version': 'codex-cli ' + version, 'native_executable': dict(artifact, path=image)}
            with self.subTest(version=version):
                self._reservation_launch_boundary(provider, old, True)
                self._reservation_launch_boundary(provider, current, False)

    def test_launch_selector_cannot_downgrade_unknown_or_mismatched_current_records(self):
        provider = selected(constructed_record())
        provider['native_executable']['path'] = 'C:/constructed/codex.exe'
        argv = SOURCE.owned_stdio_launch_argv_v1(provider)
        variants = [dict(provider, schema='unknown'), dict(provider, cli_version='0.174.0'),
                    dict(provider, profile_id=SOURCE.OWNED_STDIO_PROFILE),
                    {k: v for k, v in provider.items() if k != 'native_compatibility'},
                    dict(provider, schema='implementaudit.codex-owned-stdio-provider-selection.v2')]
        for path in ('relative.exe', '', True, 'C:/constructed/\x00codex.exe'):
            variants.append(dict(provider, native_executable=dict(provider['native_executable'], path=path)))
        for index, changed in enumerate(variants):
            with self.subTest(index=index):
                self._reservation_launch_boundary(changed, argv, False)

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

    def test_selection_supplies_no_prior_runtime_pass(self):
        record = constructed_record()
        for purpose in ('startup', 'health', 'maintenance'):
            result = SOURCE.require_owned_stdio_release_v1(binary(record), record, purpose=purpose)
            self.assertEqual(set(result), {'cli_version', 'compatibility_sha256', 'config_contract', 'observation_profile'})
            ledger = SOURCE.OwnedStdioQuiescenceV1(queue.Queue(), observation_profile=result['observation_profile'])
            with self.assertRaises(SOURCE.QuiescenceRefusal): ledger.acquire()
        for added in ('properties', 'receiving', 'supported', 'qualified', 'purposes'):
            with self.subTest(added=added), self.assertRaises(ValueError):
                SOURCE.require_owned_stdio_release_v1(binary(record), dict(record, **{added: True}))

    def test_purpose_and_old_support_record_cannot_escape_runtime_route(self):
        record = constructed_record()
        for purpose in ('probe', 'latest', None, True, 'full'):
            with self.subTest(purpose=purpose), self.assertRaises(ValueError):
                SOURCE.require_owned_stdio_release_v1(binary(record), record, purpose=purpose)
        for schema in ('implementaudit.codex-owned-stdio-compatibility.v1', 'unknown'):
            with self.subTest(schema=schema), self.assertRaises(ValueError):
                SOURCE.require_owned_stdio_release_v1(binary(record), dict(record, schema=schema))

    def test_identity_origin_and_implemented_contract_mismatches_refuse(self):
        mutations = [('artifact', 'platform', 'linux-x86_64'), ('artifact', 'bytes', True),
            ('artifact', 'release', '0.175.0-alpha.1'), ('origin', 'kind', 'PRINTED_VERSION_ONLY'),
            ('observation', 'grammar_id', 'new-unimplemented-grammar'),
            ('observation', 'config_contract', 'DG18-OWNED-STDIO-CONFIG-V1')]
        for group, key, value in mutations:
            record = constructed_record(); record[group][key] = value
            with self.subTest(group=group, key=key), self.assertRaises(ValueError):
                SOURCE.require_owned_stdio_release_v1(binary(record), record)
        record = constructed_record()
        for pin in (None, {}, {'path': 'relative', 'bytes': 2, 'sha256': 'b' * 64},
                    {'path': 'C:/valid', 'bytes': True, 'sha256': 'b' * 64},
                    {'path': 'C:/valid', 'bytes': 65537, 'sha256': 'b' * 64}):
            changed = copy.deepcopy(record); changed['origin']['receipt'] = pin
            with self.subTest(pin=pin), self.assertRaises(ValueError):
                SOURCE.require_owned_stdio_release_v1(binary(record), changed)
        for image in (None, {}, dict(binary(record), sha256='0' * 64), dict(binary(record), bytes=True)):
            with self.subTest(image=image), self.assertRaises(ValueError):
                SOURCE.require_owned_stdio_release_v1(image, record)

    def test_installation_receipt_is_bound_not_a_behavioral_verdict(self):
        artifact = constructed_record()['artifact']
        receipt = {'schema': 'implementaudit.codex-vendor-installation-receipt.v1', 'artifact': artifact,
                   'method': 'OPENAI_VENDOR_MANAGED_INSTALLATION', 'authority_ceiling': 'NONE',
                   'evidence': [{'locator': 'constructed:no-native-installation', 'sha256': 'a' * 64}]}
        self.assertEqual(SOURCE.require_owned_stdio_installation_receipt_v1(artifact, receipt), artifact)
        for key, value in (('method', 'SELF_REPORTED_BINARY'), ('evidence', []),
                           ('authority_ceiling', 'TURN'), ('artifact', dict(artifact, release='0.1.0')),
                           ('artifact', dict(artifact, bytes=float(artifact['bytes'])))):
            with self.subTest(key=key), self.assertRaises(ValueError):
                SOURCE.require_owned_stdio_installation_receipt_v1(artifact, dict(receipt, **{key: value}))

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
        record['origin']['receipt']['sha256'] = 'c' * 64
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
            ledger.before_send({'id': 1, 'method': 'initialize', 'params': {'capabilities': {'experimentalApi': True}}})
            ledger.after_record({'id': 1, 'result': {}})
            ledger.before_send({'method': 'initialized'})
            if type(chosen) is dict:
                ledger.before_send({'id': 9, 'method': 'config/read', 'params': {'cwd': 'C:/constructed', 'includeLayers': True}})
                ledger.after_record({'id': 9, 'result': configuration()})
            ledger.before_send({'id': 2, 'method': 'thread/start', 'params': {'cwd': 'C:/constructed'}})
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

    def test_effective_config_refuses_active_or_unknown_integrations(self):
        for name in ('hooks', 'plugins', 'apps'):
            for value in (True, 0, None):
                result = configuration(); result['config']['features'][name] = value
                with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                    SOURCE.owned_stdio_runtime_configuration_v2(result, 'C:/constructed')
        for servers in (None, [], {'test': {}}, {'test': {'enabled': True}}, {'test': {'enabled': 0}}):
            result = configuration(); result['config']['mcp_servers'] = servers
            with self.subTest(servers=servers), self.assertRaises(ValueError):
                SOURCE.owned_stdio_runtime_configuration_v2(result, 'C:/constructed')
        for notify in (None, 'none', ['command']):
            result = configuration(); result['config']['notify'] = notify
            with self.subTest(notify=notify), self.assertRaises(ValueError):
                SOURCE.owned_stdio_runtime_configuration_v2(result, 'C:/constructed')

    def test_config_projection_discards_private_values_and_allows_disabled_definitions(self):
        result = configuration()
        result['config']['mcp_servers'] = {'disabled': {'enabled': False, 'secret': 'PRIVATE-CONSTRUCTED-VALUE'}}
        result['config']['profiles'] = {'unused': {'hooks': {'command': 'inactive'}}}
        projected = SOURCE.owned_stdio_runtime_configuration_v2(result, 'C:/constructed')
        self.assertNotIn('PRIVATE-CONSTRUCTED-VALUE', json.dumps(projected))
        self.assertEqual(projected['configured_mcp_count'], 1)
        self.assertEqual(projected['active_mcp_count'], 0)
        self.assertEqual(projected['authority_ceiling'], 'NONE')
        self.assertEqual(projected['canonical_response_sha256'], digest(result))
        for changed in (dict(result, layers=None), dict(result, unexpected=True)):
            with self.assertRaises(ValueError):
                SOURCE.owned_stdio_runtime_configuration_v2(changed, 'C:/constructed')

    def test_current_start_requires_actual_config_reply_for_same_cwd(self):
        ledger = initialized_ledger()
        with self.assertRaisesRegex(SOURCE.QuiescenceRefusal, 'CONFIG_NOT_ADMITTED'):
            ledger.before_send({'id': 2, 'method': 'thread/start', 'params': {'cwd': 'C:/constructed'}})
        ledger = initialized_ledger()
        ledger.before_send({'id': 2, 'method': 'config/read', 'params': {'cwd': 'C:/constructed', 'includeLayers': True}})
        ledger.after_record({'id': 2, 'result': configuration()})
        with self.assertRaisesRegex(SOURCE.QuiescenceRefusal, 'CONFIG_NOT_ADMITTED'):
            ledger.before_send({'id': 3, 'method': 'thread/start', 'params': {'cwd': 'C:/different'}})

    def test_config_probe_is_single_prethread_request_and_failure_poisoned(self):
        for params in ({'includeLayers': True}, {'cwd': 'C:/constructed', 'includeLayers': False},
                       {'cwd': 'C:/constructed', 'includeLayers': True, 'extra': True}):
            ledger = initialized_ledger()
            with self.subTest(params=params), self.assertRaises(SOURCE.QuiescenceRefusal):
                ledger.before_send({'id': 2, 'method': 'config/read', 'params': params})
        request = {'id': 2, 'method': 'config/read', 'params': {'cwd': 'C:/constructed', 'includeLayers': True}}
        ledger = initialized_ledger(); ledger.before_send(request)
        bad = configuration(); bad['config']['features']['plugins'] = True
        with self.assertRaises(SOURCE.QuiescenceRefusal): ledger.after_record({'id': 2, 'result': bad})
        with self.assertRaises(SOURCE.QuiescenceRefusal):
            ledger.before_send({'id': 3, 'method': 'thread/start', 'params': {'cwd': 'C:/constructed'}})
        ledger = initialized_ledger(); ledger.before_send(request)
        ledger.after_record({'id': 2, 'result': configuration()})
        with self.assertRaises(SOURCE.QuiescenceRefusal): ledger.before_send(dict(request, id=3))

    def test_current_initialize_requires_experimental_notifications(self):
        profile = SOURCE.require_owned_stdio_release_v1(binary(constructed_record()), constructed_record())['observation_profile']
        for params in ({}, {'capabilities': {'experimentalApi': False}},
                       {'capabilities': {'experimentalApi': True, 'optOutNotificationMethods': ['thread/started']}}):
            ledger = SOURCE.OwnedStdioQuiescenceV1(queue.Queue(), observation_profile=profile)
            with self.subTest(params=params), self.assertRaises(SOURCE.QuiescenceRefusal):
                ledger.before_send({'id': 1, 'method': 'initialize', 'params': params})

    def test_policy_probe_refuses_forced_integrations_before_regular_startup(self):
        base = {'appServerVersion': '0.175.0', 'configRequirements': {'requirements': None,
                 'supportsIndependentSpeedModes': True}}
        self.assertFalse(SOURCE.owned_stdio_startup_requirements_v2(base, '0.175.0')['integration_features_forced_on'])
        for key in ('plugins', 'hooks', 'apps', 'codex_hooks', 'connectors'):
            changed = copy.deepcopy(base)
            changed['configRequirements']['requirements'] = {'featureRequirements': {key: True}}
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'FORCED_BY_POLICY'):
                SOURCE.owned_stdio_startup_requirements_v2(changed, '0.175.0')
            changed['configRequirements']['requirements']['featureRequirements'][key] = False
            SOURCE.owned_stdio_startup_requirements_v2(changed, '0.175.0')
        with self.assertRaises(ValueError): SOURCE.owned_stdio_startup_requirements_v2(base, '0.174.0')
        for requirements in ({}, {'featureRequirements': {'plugins': 0}}, {'featureRequirements': []}):
            changed = copy.deepcopy(base); changed['configRequirements']['requirements'] = requirements
            with self.subTest(requirements=requirements), self.assertRaises(ValueError):
                SOURCE.owned_stdio_startup_requirements_v2(changed, '0.175.0')
        changed = copy.deepcopy(base)
        changed['configRequirements']['requirements'] = {'featureRequirements': {'unrelated_feature': True}}
        SOURCE.owned_stdio_startup_requirements_v2(changed, '0.175.0')

    def test_finite_bounded_canonical_record(self):
        for extra in (float('nan'), float('inf'), 'x' * 32769):
            with self.subTest(kind=type(extra).__name__), self.assertRaises(ValueError):
                SOURCE.owned_stdio_compatibility_digest_v1({'data': extra})

if __name__ == '__main__':
    unittest.main()
