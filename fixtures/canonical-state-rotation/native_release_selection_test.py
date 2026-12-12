#!/usr/bin/env python3
"""Pure controls for CLAIM's held legacy/runtime-admission release readback boundary.

Execute exact current CLAIM function bodies extracted by AST, with constructed
records, clocks, process identities and held-byte objects. The compatibility
record is a constructed hash/artifact operand, not an admitted CSO profile.
These controls do not import the full authority owner, execute native code,
authenticate a release/account, qualify Windows custody, or grant W1 input.
"""
from __future__ import annotations

import ast
import copy
import datetime
import hashlib
import json
from pathlib import Path
import re
import sys
import types
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
CLAIM_PATH = ROOT / 'skills/implementaudit/scripts/claim-run-rotation.py'
CLAIM_RAW = CLAIM_PATH.read_bytes()
CLAIM_AST = ast.parse(CLAIM_RAW)
# _sha256 is the owner's shared digest helper used by the release boundary.
FUNCTIONS = {'canonical', 'decode_json', '_sha256', '_verify_selected_release_v2', '_held_window_activation_v2'}
NODES = [node for node in CLAIM_AST.body if isinstance(node, ast.FunctionDef) and node.name in FUNCTIONS]
if {node.name for node in NODES} != FUNCTIONS or len(NODES) != len(FUNCTIONS):
    raise AssertionError('CLAIM release boundary is missing or ambiguous')
CODE = compile(ast.Module(body=NODES, type_ignores=[]), str(CLAIM_PATH), 'exec', dont_inherit=True)
V2 = 'implementaudit.codex-owned-stdio-provider-selection.v2'
V3 = 'implementaudit.codex-owned-stdio-provider-selection.v3'
RUNTIME_SELECTION = 'implementaudit.codex-runtime-release-selection.v1'
FILETIME_ORIGIN = 116444736000000000
WALL = int(datetime.datetime(2026, 12, 9, 12, tzinfo=datetime.timezone.utc).timestamp())
CASES = {'accepted': 0, 'refused': 0}
EFFECT_ATTEMPTS = []


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def compatibility_digest(record):
    return digest(json.dumps(record, sort_keys=True, separators=(',', ':'),
                             ensure_ascii=True, allow_nan=False).encode('ascii'))


def effect_fence(event, args):
    if event.startswith(('subprocess.', 'socket.', 'ctypes.')) or event in {
            'os.fork', 'os.exec', 'os.posix_spawn', 'os.system', 'os.kill', 'os.killpg'}:
        EFFECT_ATTEMPTS.append(event)
        raise AssertionError('PURE_RELEASE_CONTROL_FORBIDS_EXTERNAL_EFFECT:' + event)


class ReleaseSelectionControls(unittest.TestCase):
    def setUp(self):
        self.wall = WALL
        self.error = type('ConstructedRotationError', (RuntimeError,), {})
        self.owner = {'hashlib': hashlib, 'json': json, 're': re, 'RotationError': self.error,
                      'SHA256': re.compile(r'[0-9a-f]{64}\Z'),
                      'time': types.SimpleNamespace(time=lambda: self.wall,
                                                   time_ns=lambda: self.wall * 1000000000)}
        exec(CODE, self.owner)
        self.record = {
            'utc': '2026-12-09T11:00:00+00:00',
            'scope': 'FRESH_CODEX_CLI_SELECTION_ONLY_NO_HOST_OR_ROTATION_GRANT',
            'release': 'https://github.com/openai/codex/releases/tag/rust-v0.174.0',
            'stable': '0.174.0', 'windows_path': 'C:\\constructed\\codex.exe',
            'sha256': 'a' * 64, 'observed': ['codex-cli 0.174.0'] * 4,
            'controls': 'older and prerelease refused'}
        self.identity = {'issuer': 'CONSTRUCTED_NO_ISSUER_AUTHORITY', 'controller': 'constructed-release',
                         'claim_id': '1' * 32, 'run_root_identity': 'constructed-run'}
        self.provider = {
            'schema': V2, 'cli_version': '0.174.0', 'native_version': 'codex-cli 0.174.0',
            'root_thread_id': 'constructed-thread',
            'native_executable': {'path': self.record['windows_path'], 'bytes': 123, 'sha256': 'a' * 64},
            'window_activation': {
                **self.identity, 'thread_id': 'constructed-thread', 'semantic_contract_sha256': 'b' * 64,
                'host': {'name': 'codex', 'version': '0.174.0', 'binary_sha256': 'a' * 64}}}
        observed = (WALL - 3600) * 10000000 + FILETIME_ORIGIN
        self.processes = ({'pid': 41, 'creation_filetime': observed - 100},
                          {'pid': 42, 'creation_filetime': observed + 100,
                           'image': self.record['windows_path']})

    def runtime_selection(self):
        provider, record = copy.deepcopy(self.provider), copy.deepcopy(self.record)
        provider['schema'] = V3
        provider['native_compatibility'] = {
            'schema': 'implementaudit.codex-owned-stdio-compatibility.v2',
            'artifact': {'release': record['stable'], 'platform': 'windows-x86_64',
                         'bytes': 123, 'sha256': record['sha256']},
            'origin': {'kind': 'OPENAI_VENDOR_MANAGED_INSTALLATION',
                       'receipt': {'path': 'C:\\constructed\\caf\u00e9-installation.json',
                                   'bytes': 345, 'sha256': 'e' * 64}},
            'observation': {'grammar_id': 'codex-app-server-0.174.0-windows-owned-stdio-v1',
                            'config_contract': 'DG18-OWNED-STDIO-CONFIG-V2',
                            'source_contract': 'DG18-OWNED-STDIO-SOURCE-V1'},
            'acquisition': 'DIRECT_OWNED_RUNTIME_CHECKS_V1', 'authority_ceiling': 'NONE'}
        record.update(schema=RUNTIME_SELECTION,
                      compatibility_sha256=compatibility_digest(provider['native_compatibility']),
                      scope='FRESH_CODEX_IMAGE_SELECTION_FOR_RUNTIME_ADMISSION_NO_HOST_OR_ROTATION_GRANT',
                      controls='unreceived images and prerelease refused; runtime compatibility checked at use')
        return provider, record

    def bind(self, provider, record):
        raw = json.dumps(record, indent=2).encode('ascii')
        provider = copy.deepcopy(provider)
        provider['window_activation']['release_evidence_sha256'] = digest(raw)
        return provider, raw

    def verify(self, provider, record, processes=None):
        provider, raw = self.bind(provider, record)
        return self.owner['_verify_selected_release_v2'](provider, raw, processes=processes)

    def accept(self, provider, record, processes=None):
        self.assertIsNone(self.verify(provider, record, processes))
        CASES['accepted'] += 1

    def refuse(self, provider, record, processes=None):
        with self.assertRaises(self.error):
            self.verify(provider, record, processes)
        CASES['refused'] += 1

    def held(self, provider, record):
        provider, release = self.bind(provider, record)
        raw = self.owner['canonical'](provider)
        selected = {**self.identity, 'provider_selection_sha256': digest(raw),
                    'source_contract_sha256': 'b' * 64}
        context = {'repo': 'CONSTRUCTED_REPOSITORY_NO_FILESYSTEM_CUSTODY'}
        holders = tuple(types.SimpleNamespace(read=lambda value=value: value)
                        for value in (b'constructed source', raw, release, b'constructed entitlement'))
        self.owner['_NATIVE_PRIVATE_PROFILE_V1'] = (context['repo'], selected, holders)
        return context, selected, provider

    def test_legacy_truth_is_retained_after_selection_time(self):
        self.accept(self.provider, self.record, self.processes)
        self.wall += 90 * 86400  # No latest-service lookup or release-age gate exists here.
        self.accept(self.provider, self.record, self.processes)
        self.accept(self.provider, self.record)  # Historical read has no live pair.

    def test_new_producer_cannot_reuse_old_selection_timestamp(self):
        for provider, record in ((self.provider, self.record), self.runtime_selection()):
            processes = copy.deepcopy(self.processes)
            processes[0]['creation_filetime'] += 150
            self.refuse(provider, record, processes)

    def test_runtime_selection_retains_historical_truth_and_canonical_hash(self):
        provider, record = self.runtime_selection()
        self.accept(provider, record, self.processes)
        self.wall += 90 * 86400
        self.accept(provider, record, self.processes)
        compatibility = provider['native_compatibility']
        provider['native_compatibility'] = dict(reversed(list(compatibility.items())))
        self.accept(provider, record, self.processes)

    def test_compatibility_identity_covers_the_entire_record(self):
        provider, record = self.runtime_selection()
        provider['native_compatibility']['origin']['receipt']['path'] = 'C:\\changed.json'
        self.refuse(provider, record)
        provider, record = self.runtime_selection()
        for wrong in ('c' * 64, True, None):
            with self.subTest(wrong=wrong):
                record['compatibility_sha256'] = wrong
                self.refuse(provider, record)
        for ensure_ascii, suffix in ((False, b''), (True, b'\n')):
            provider, record = self.runtime_selection()
            encoded = json.dumps(provider['native_compatibility'], sort_keys=True, separators=(',', ':'),
                                 ensure_ascii=ensure_ascii, allow_nan=False).encode('utf-8') + suffix
            record['compatibility_sha256'] = digest(encoded)
            self.refuse(provider, record)

    def test_artifact_must_match_selected_image_and_release(self):
        changes = {'release': '0.175.0', 'platform': 'linux-x86_64', 'bytes': 124, 'sha256': 'c' * 64}
        for key, value in changes.items():
            with self.subTest(field=key):
                provider, record = self.runtime_selection()
                provider['native_compatibility']['artifact'][key] = value
                record['compatibility_sha256'] = compatibility_digest(provider['native_compatibility'])
                self.refuse(provider, record)
        provider, record = self.runtime_selection()
        provider['native_compatibility']['artifact']['extra'] = 'not admitted'
        record['compatibility_sha256'] = compatibility_digest(provider['native_compatibility'])
        self.refuse(provider, record)

    def test_boolean_or_nonpositive_artifact_sizes_are_not_integers(self):
        for artifact_size, image_size in ((True, 1), (1, True), (True, True), (0, 0), (-1, -1), (1.0, 1)):
            with self.subTest(artifact=artifact_size, image=image_size):
                provider, record = self.runtime_selection()
                provider['native_compatibility']['artifact']['bytes'] = artifact_size
                provider['native_executable']['bytes'] = image_size
                record['compatibility_sha256'] = compatibility_digest(provider['native_compatibility'])
                self.refuse(provider, record)

    def test_missing_or_nonfinite_compatibility_refuses(self):
        for compatibility in (None, True, [], {}, {'artifact': True}):
            provider, record = self.runtime_selection()
            provider['native_compatibility'] = compatibility
            self.refuse(provider, record)
        provider, record = self.runtime_selection()
        provider['native_compatibility']['origin']['receipt']['bytes'] = float('nan')
        self.refuse(provider, record)

    def test_schema_and_labels_cannot_substitute_for_each_other(self):
        for key, value in (('schema', 'implementaudit.codex-runtime-release-selection.v2'),
                           ('schema', True), ('schema', 'implementaudit.codex-qualified-release-selection.v1'),
                           ('scope', 'FRESH_QUALIFIED_CODEX_SELECTION_ONLY_NO_HOST_OR_ROTATION_GRANT'),
                           ('controls', 'unqualified, unsupported and prerelease refused'),
                           ('scope', self.record['scope']),
                           ('controls', self.record['controls'])):
            provider, record = self.runtime_selection()
            record[key] = value
            self.refuse(provider, record)
        for schema in ('implementaudit.codex-owned-stdio-compatibility.v1', 'unknown', True, None):
            provider, record = self.runtime_selection()
            provider['native_compatibility']['schema'] = schema
            record['compatibility_sha256'] = compatibility_digest(provider['native_compatibility'])
            self.refuse(provider, record)
        provider, record = self.runtime_selection()
        self.refuse(provider, self.record)  # v3 cannot downgrade to the legacy record.
        provider['schema'] = V2
        self.refuse(provider, record)
        provider['schema'] = 'implementaudit.codex-owned-stdio-provider-selection.v4'
        self.refuse(provider, record)
        for missing in ('schema', 'compatibility_sha256'):
            provider, record = self.runtime_selection()
            del record[missing]
            self.refuse(provider, record)

    def test_legacy_fields_and_labels_are_unchanged(self):
        for key, value in (('controls', 'unqualified, unsupported and prerelease refused'),
                           ('scope', 'FRESH_QUALIFIED_CODEX_SELECTION_ONLY_NO_HOST_OR_ROTATION_GRANT'),
                           ('extra', 'unknown')):
            record = dict(self.record, **{key: value})
            self.refuse(self.provider, record)

    def test_actual_readback_identity_remains_required(self):
        for key, value in (('stable', True), ('stable', '0.174.0-alpha'), ('windows_path', 'C:\\other.exe'),
                           ('sha256', 'd' * 64), ('observed', ['codex-cli 0.174.0'] * 3),
                           ('release', 'https://example.invalid/rust-v0.174.0')):
            provider, record = self.runtime_selection()
            record[key] = value
            self.refuse(provider, record)
        for key, value in (('cli_version', '0.175.0'), ('native_version', 'codex-cli 0.175.0')):
            provider, record = self.runtime_selection()
            provider[key] = value
            self.refuse(provider, record)

    def test_timestamp_and_process_order_remain_exact(self):
        for stamp in (True, '2026-12-10T11:00:00+00:00', '2026-12-09T11:00:00',
                      '2026-12-09T11:00:00+01:00'):
            provider, record = self.runtime_selection()
            record['utc'] = stamp
            self.refuse(provider, record)
        for process_index, key, value in ((0, 'creation_filetime', True), (1, 'creation_filetime', True),
                                          (1, 'image', 'C:\\other.exe'), (1, 'pid', 41)):
            processes = copy.deepcopy(self.processes)
            processes[process_index][key] = value
            provider, record = self.runtime_selection()
            self.refuse(provider, record, processes)

    def test_held_activation_accepts_both_admitted_provider_versions(self):
        for provider, record in ((self.provider, self.record), self.runtime_selection()):
            context, selected, bound = self.held(provider, record)
            self.assertEqual(self.owner['_held_window_activation_v2'](
                context, selected, processes=self.processes), bound['window_activation'])
            CASES['accepted'] += 1

    def test_held_activation_refuses_unknown_provider_and_changed_identity(self):
        for schema in ('unknown', True, []):
            provider = copy.deepcopy(self.provider)
            provider['schema'] = schema
            context, selected, _ = self.held(provider, self.record)
            with self.assertRaises(self.error):
                self.owner['_held_window_activation_v2'](context, selected)
            CASES['refused'] += 1
        provider, record = self.runtime_selection()
        context, selected, _ = self.held(provider, record)
        selected = dict(selected, provider_selection_sha256='f' * 64)
        with self.assertRaises(self.error):
            self.owner['_held_window_activation_v2'](context, selected)
        CASES['refused'] += 1


if __name__ == '__main__':
    sys.addaudithook(effect_fence)
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(ReleaseSelectionControls))
    print(json.dumps({'scope': 'PURE_EXACT_CLAIM_FUNCTIONS_NO_NATIVE_OR_AUTHORITY',
                      'source': CLAIM_PATH.relative_to(ROOT).as_posix(),
                      'source_bytes': len(CLAIM_RAW), 'source_sha256': digest(CLAIM_RAW),
                      'tests': result.testsRun, 'cases': CASES, 'external_effect_attempts': EFFECT_ATTEMPTS,
                      'passed': result.wasSuccessful()}, sort_keys=True))
    raise SystemExit(0 if result.wasSuccessful() else 1)
