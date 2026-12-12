#!/usr/bin/env python3
"""Closed window-lineage producer/consumer controls, with no native credit.

The actual source binder, policy producer, public/host proof producers and
observation consumers read real constructed source files. Native selection,
process/capture authentication, native RPC answers and the canonical OPEN
subject are explicit constructed boundaries. The existing POSIX custody owner
is explicitly selected by this fixture, never admitted as Windows custody.
The actual D assignment predicate is exercised with declared currentness and
entitlement seams. No grant, model turn, native child, Q/E or award is created.
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

sys.dont_write_bytecode = True
PARSER = argparse.ArgumentParser(add_help=False)
PARSER.add_argument('--repo-root', type=Path, required=True)
PARSER.add_argument('--evidence-directory', type=Path)
PARSER.add_argument('--isolated-child', action='store_true')
OPTIONS, UNIT_ARGS = PARSER.parse_known_args()
ROOT = OPTIONS.repo_root.resolve(strict=True)
NATIVE = ROOT / 'source-peers/native-runtime/skills/implementaudit/scripts'
SOURCE = ROOT / 'source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py'
CONTROL_DIR = ROOT / 'fixtures/operational-evidence/native-episode-controls'
WINDOW = 'codex-app-server-stable-owned-stdio-window-v2'
OWNED_ISSUER = 'codex-owned-stdio-canonical-episode-public-source-v1'
METHODS = (
    'test_actual_source_binding_reaches_exact_window_preparation_and_d_guard',
    'test_source_selected_profile_and_physical_record_mutations_refuse',
    'test_owned_window_host_and_public_proof_keep_all_exact_bindings',
    'test_window_frozen_export_preserves_existing_issuer_and_no_authority',
    'test_same_source_tick_qualification_stays_version_and_identity_bound',
    'test_historical_profiles_and_fixed_0174_image_admission_remain_closed',
)
if __name__ == '__main__' and not OPTIONS.isolated_child and not any(
        value.startswith('WindowObservationLineage.') for value in UNIT_ARGS):
    failed = 0
    for method in METHODS:
        argv = [sys.executable, '-B', str(Path(__file__).resolve()),
                '--repo-root', str(ROOT), '--isolated-child']
        if OPTIONS.evidence_directory is not None:
            argv += ['--evidence-directory', str(OPTIONS.evidence_directory)]
        child = subprocess.run([*argv, 'WindowObservationLineage.' + method, '-v'],
                               check=False, timeout=120)
        failed += child.returncode != 0
    print(json.dumps({'scope': 'DG18_WINDOW_OBSERVATION_LINEAGE_FRESH_PROCESSES_NO_PEAK_SUBTRACTION',
                      'methods': len(METHODS), 'failed_processes': failed}, sort_keys=True), flush=True)
    raise SystemExit(1 if failed else 0)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(path):
    raw = Path(path).read_bytes()
    return {'path': str(Path(path).resolve()), 'bytes': len(raw), 'sha256': sha(raw)}


def load(name, path):
    raw = Path(path).read_bytes()
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec', dont_inherit=True), module.__dict__)
    return module


@unittest.skipUnless(sys.platform == 'linux', 'Actual Linux raw-KiB controls; other hosts are not qualified')
class WindowObservationLineage(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='dg18-window-observation-')
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()
        self.events = []
        self.sources = {str(path.relative_to(ROOT)): pin(path) for path in (
            NATIVE / 'compaction-result-observation.py', SOURCE,
            NATIVE / 'compaction-audit-pending.py', NATIVE / 'bounded_source_owner.py',
            NATIVE / 'codex-recovery-native-reader.py')}
        self.dependencies = {str((CONTROL_DIR / name).relative_to(ROOT)): pin(CONTROL_DIR / name)
            for name in ('native_test_support.py', 'test_episode_export.py',
                         'test_native_startup_envelopes.py', 'test_acquisition_resource_domains.py')}
        sys.path.insert(0, str(CONTROL_DIR))
        self.addCleanup(lambda: sys.path.remove(str(CONTROL_DIR)))
        import native_test_support as support
        support.configure(ROOT, self.directory)
        self.support = support
        self.O = support.load('compaction-result-observation.py')
        self.C = load('_window_lineage_source', SOURCE)
        self.B = load('_window_lineage_helper', NATIVE / 'bounded_source_owner.py')
        self.addCleanup(self.retain)

    def retain(self):
        import resource
        unchanged = {name: pin(ROOT / name) for name in self.sources} == self.sources
        deps = {name: pin(ROOT / name) for name in self.dependencies} == self.dependencies
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        record = {'schema': 'dg18.window-observation-lineage-control.v1', 'method': self._testMethodName,
                  'scope': 'ACTUAL_SOURCE_AND_OBSERVATION_OWNERS_WITH_CONSTRUCTED_NATIVE_BOUNDARIES',
                  'sources': self.sources, 'dependencies': self.dependencies,
                  'source_unchanged': unchanged, 'dependencies_unchanged': deps,
                  'fixture': pin(Path(__file__)), 'events': self.events,
                  'raw_peak_rss_kib': peak, 'raw_peak_without_subtraction': True,
                  'native_qualification': False, 'model_turns': 0, 'acceptance_awards': 0}
        print(json.dumps(record, sort_keys=True), flush=True)
        if OPTIONS.evidence_directory is not None:
            OPTIONS.evidence_directory.mkdir(parents=True, exist_ok=True)
            target = OPTIONS.evidence_directory / (self._testMethodName + '.json')
            self.assertFalse(target.exists())
            target.write_text(json.dumps(record, sort_keys=True, indent=2) + '\n')
        self.assertTrue(unchanged and deps)
        self.assertIs(type(peak), int)
        self.assertGreater(peak, 0)
        self.assertLessEqual(peak, 65536)

    def refused(self, call, label, reason=None):
        with self.assertRaises(ValueError) as caught:
            call()
        if reason is not None:
            self.assertIn(reason, str(caught.exception))
        self.events.append({'control': label, 'actual_refusal': str(caught.exception)})

    def make_subject(self, profile=WINDOW, version='0.153.4'):
        O, C = self.O, self.C
        number = len(list(self.directory.glob('subject-*')))
        root = self.directory / ('subject-' + str(number))
        root.mkdir()
        home = root / 'codex-home'
        sessions = home / 'sessions'
        sessions.mkdir(parents=True)
        store = root / 'host-store'
        store.mkdir()
        root_id = '11111111-1111-1111-1111-111111111111'
        child_id = '33333333-3333-3333-3333-333333333333'
        task = 'window-d-audit'
        episode = {'schema': 'implementaudit.r0033-current-episode-binding.v1',
            'logical_task': task, 'selected_child_role': 'audit-state',
            'opening_digest': 'sha256:' + '1' * 64,
            'host_and_scope': {'host_session_id': root_id}, 'authority_ceiling': 'NONE',
            'canonical_route_currentness': 'VALIDATED_AT_READ'}
        rows = {}
        def row(ordinal, second, kind, payload):
            return {'timestamp': '2026-12-08T01:00:%02dZ' % second,
                    'ordinal': ordinal, 'type': kind, 'payload': payload}
        def message(ident, text):
            return {'type': 'message', 'id': ident, 'role': 'assistant', 'phase': 'commentary',
                    'content': [{'type': 'output_text', 'text': text}]}
        parent_meta = {'id': root_id, 'session_id': root_id, 'cli_version': version,
                       'cwd': str(root), 'agent_path': '/root'}
        child_meta = dict(parent_meta, id=child_id, parent_thread_id=root_id,
                          agent_path='/root/' + task)
        rows['parent'] = [row(0, 0, 'session_meta', parent_meta),
            row(1, 1, 'event_msg', {'type': 'task_started', 'turn_id': 'parent-turn'}),
            row(2, 2, 'response_item', message('open-message',
                '```ini\nCHILD_TASK=' + task + '\nCHILD_SKILL_SELECTED=audit-state\nSTATUS=OPEN\nLOAD=UNVERIFIED\n```')),
            row(3, 3, 'response_item', {'type': 'function_call', 'namespace': 'collaboration',
                'name': 'spawn_agent', 'call_id': 'constructed-spawn',
                'arguments': json.dumps({'task_name': task, 'fork_turns': 'none'})}),
            row(4, 4, 'response_item', {'type': 'function_call_output', 'call_id': 'constructed-spawn',
                'output': json.dumps({'task_name': '/root/' + task})})]
        rows['child'] = [row(0, 0, 'session_meta', child_meta),
            row(1, 5, 'event_msg', {'type': 'task_started', 'turn_id': 'child-turn'})]
        rows['child'] += [row(i + 2, i + 6, 'response_item',
                            message('child-public-' + str(i), 'constructed public record ' + str(i)))
                          for i in range(5)]
        sources, selectors = {}, {}
        for role, ident in (('parent', root_id), ('child', child_id)):
            path = sessions / ('rollout-constructed-' + ident + '.jsonl')
            raw = bytearray()
            selectors[role] = []
            for value in rows[role]:
                wire = O.canonical(value) + b'\n'
                selectors[role].append({'offset': len(raw), 'bytes': len(wire), 'sha256': sha(wire),
                    'embedded_ordinal': value['ordinal'], 'physical_line': value['ordinal'] + 1})
                raw.extend(wire)
            path.write_bytes(raw)
            info = path.stat()
            sources[role] = {'physical': {'path': str(path), 'device': info.st_dev, 'inode': info.st_ino},
                             'header_prefix': {key: selectors[role][0][key] for key in ('bytes', 'sha256')}}
        code = root / 'source-code'
        code.mkdir()
        for name, src in (('compaction-source-owner-codex-app.py', SOURCE),
                          ('compaction-result-observation.py', NATIVE / 'compaction-result-observation.py'),
                          ('codex-recovery-native-reader.py', NATIVE / 'codex-recovery-native-reader.py')):
            shutil.copyfile(src, code / name)
        code_pins = {str(Path('implementaudit/scripts') / p.name): sha(p.read_bytes()) for p in code.iterdir()}
        image = root / 'constructed-not-executable.bin'
        image.write_bytes(b'constructed image identity; never launched\n')
        capture = root / 'constructed-capture.json'
        capture.write_bytes(O.canonical({'schema': 'constructed-native-capture-seam'}) + b'\n')
        producer = root / 'constructed-capture-producer.py'
        producer.write_bytes(b'# declared fixture identity; never launched\n')
        selected = {'schema': 'implementaudit.codex-owned-stdio-provider-selection.v2',
            'profile_id': profile, 'root_thread_id': root_id, 'root_agent_path': '/root',
            'root_source': sources['parent']['physical']['path'], 'session_root': str(sessions),
            'cwd': str(root), 'cli_version': version, 'native_version': 'codex-cli ' + version,
            'native_executable': pin(image), 'codex_home': str(home),
            'runtime_helpers': {name: pin(NATIVE / name) for name in
                ('bounded_native_reader.py', 'bounded_source_owner.py', 'bounded_file_custody.py')},
            'episode_owner': {'module_pin': pin(ROOT / 'source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py'),
                              'repository': str(root), 'controller': 'constructed-controller'},
            'pending_owner': {'store': str(store), 'session_id': root_id, 'owner_id': 'constructed-owner'},
            'producer_capture_pin': pin(capture), 'capture_producer_pin': pin(producer),
            'tool_evidence_contract': 'EXACT_ORIGINAL_CUSTOM_EXEC_AND_COLLABORATION_V1'}
        if profile == WINDOW:
            selected.update(window_activation={'thread_id': root_id, 'host': {'name': 'codex',
                            'version': version, 'binary_sha256': pin(image)['sha256']}},
                            rotation_input_owner={}, producer_dependencies={})
        else:
            selected['schema'] = 'implementaudit.codex-owned-stdio-provider-selection.v1'
        C.validate_owned_stdio_selection_shape_v1(selected)
        selection = root / 'selected-provider.json'
        selection.write_bytes(O.canonical(selected) + b'\n')
        subject = {'episode': episode, 'parent_identity': {'thread_id': root_id, 'agent_path': '/root'},
            'actual_child_identity': {'thread_id': child_id, 'parent_thread_id': root_id, 'agent_path': '/root/' + task},
            'sources': sources, 'metadata': {'responses': [{'response_sha256': '2' * 64}, {'response_sha256': '3' * 64}]}}
        request = dict(open=selectors['parent'][2], spawn_call=selectors['parent'][3],
                       spawn_output=selectors['parent'][4], child_activation=selectors['child'][1],
                       parent_turn_start=selectors['parent'][1])
        return types.SimpleNamespace(root=root, home=home, selected=selected, selection=selection,
            subject=subject, episode=episode, sources=sources, selectors=selectors, rows=rows,
            request=request, code=code, code_pins=code_pins, capture=capture, image=image)

    @contextlib.contextmanager
    def selected(self, fixture):
        O, C, B = self.O, self.C, self.B
        custody = C.FreshCanaryPosixCustodyV1()
        runtime = (fixture.selected, custody, types.SimpleNamespace(), B, types.SimpleNamespace())
        with contextlib.ExitStack() as stack:
            for target, name, value in (
                (C, 'HERE', fixture.code), (C, 'OWNED_STDIO_SELECTION_PIN', pin(fixture.selection)),
                (C, '_np_selection', lambda: fixture.selected),
                (C, '_np_runtime', lambda *args: runtime),
                (C, '_np_provider_guard', lambda *args: contextlib.nullcontext()),
                (C, '_np_subject', lambda *args: fixture.subject),
                (C, '_np_episode', lambda *args: fixture.episode),
                (C, '_as_capture_v1', lambda *args: {'schema': ('implementaudit.owned-stdio-live-acquisition.v1'
                    if 'producer_dependencies' in fixture.selected else 'implementaudit.owned-stdio-source-acquisition.v1')}),
                (O, '_nonprotected_source_owner', lambda *args: C), (B, 'custody', custody)):
                stack.enter_context(mock.patch.object(target, name, value,
                    create=(target is B and name == 'custody')))
            yield runtime

    def bind(self, fixture):
        return self.O.bind_nonprotected_sources(copy.deepcopy(fixture.request), fixture.code_pins)

    def assignment_guard(self, fixture, context):
        O = self.O
        held = {'id': 'constructed-held-D', 'version': 1, 'kind': 'COMPLETED_RESUMED_BOUNDARY'}
        state = {'session_id': fixture.selected['root_thread_id']}
        ready = {'operands': {'constructed': True}}
        current = {'operation': {}, 'opening': fixture.episode, 'canonical_owner': {'constructed': True}}
        pointer = fixture.selected['pending_owner']
        selected_context = (Path(pointer['store']), state['session_id'], pointer['owner_id'],
                            fixture.code_pins, self.C, fixture.selected)
        calls = []
        class ConstructedScope:
            def __init__(self, *args):
                self.active = True
            def check_v1(self, scope, assignment):
                calls.append(('scope', copy.deepcopy(scope)))
        ns = {'contextlib': contextlib, 'Path': Path, 'require': O.require, 'OBSERVATION': O,
              '_dg18_maintenance_held_scope_v1': lambda *args: held,
              '_dg18_selected_owner_context_v1': lambda: selected_context,
              '_dg18_d_audit_current_v1': lambda *args, **kw: contextlib.nullcontext(current),
              '_dg18_effect_cell_v1': lambda operation, name: ready if name == 'AUDIT_READY' else None,
              '_dg18_require_effect_entitlement_v1': lambda *args: calls.append(('entitlement', 'constructed')),
              '_Dg18AuditScopeV1': ConstructedScope, '_DG18_AUDIT_SCOPE_ISSUER_V1': object()}
        self.support.functions('compaction-audit-pending.py', {'_dg18_d_audit_assignment_guard_v1'}, ns)
        assignment = {'scope': [held], 'reservation_request': {'scope': [held]},
                      'code': fixture.code_pins, 'observation_source': copy.deepcopy(context),
                      'child_id': context['actual_child_identity']['thread_id']}
        def invoke(value=assignment):
            with ns['_dg18_d_audit_assignment_guard_v1'](pointer['store'], state, pointer['owner_id'], value) as guard:
                self.assertTrue(guard.active)
            self.assertFalse(guard.active)
            return calls
        return assignment, invoke, calls

    def test_actual_source_binding_reaches_exact_window_preparation_and_d_guard(self):
        f = self.make_subject()
        with self.selected(f):
            context = self.bind(f)
            policy = self.O.fixed_policy(f.code_pins, WINDOW)
            self.assertEqual(context['profile_id'], f.selected['profile_id'])
            self.assertEqual(policy['descriptor']['profile_id'], WINDOW)
            self.assertEqual(context['fresh_child_boundary']['observed_fork_turns'], 'none')
            self.assertEqual(context['fresh_child_boundary']['actual_activation']['locator'], f.request['child_activation'])
            self.assertIs(context['host_producer_authenticated'], False)
            assignment, invoke, calls = self.assignment_guard(f, context)
            invoke()
            self.assertEqual([row[0] for row in calls], ['entitlement', 'scope', 'scope'])
            before = copy.deepcopy(assignment)
            for mutation in ('profile', 'code', 'source-code', 'child', 'path', 'parent', 'opening', 'host', 'reservation'):
                changed = copy.deepcopy(assignment)
                source = changed['observation_source']
                if mutation == 'profile': source['profile_id'] = WINDOW + '-caller-extension'
                elif mutation == 'code': changed['code'] = {}
                elif mutation == 'source-code': source['_source_profile_code_pins'] = {}
                elif mutation == 'child': source['actual_child_identity']['thread_id'] = 'foreign'
                elif mutation == 'path': source['actual_child_identity']['agent_path'] += '-foreign'
                elif mutation == 'parent': source['parent_identity']['thread_id'] = 'foreign'
                elif mutation == 'opening': source['canonical_episode_binding']['opening_digest'] = 'sha256:' + 'f' * 64
                elif mutation == 'host': source['canonical_episode_binding']['host_and_scope'] = {}
                else: changed['reservation_request']['scope'] = []
                self.refused(lambda: invoke(changed), 'actual D predicate with changed ' + mutation,
                             'MAINTENANCE_D_AUDIT_REQUIRES_EXACT_SOURCE_BOUND_ASSIGNMENT')
            self.assertEqual(assignment, before)
            self.events.append({'real_source_profile': context['profile_id'],
                'actual_fresh_child_boundary': context['fresh_child_boundary'],
                'fixed_policy_digest': policy['policy_digest'],
                'actual_D_assignment_predicate': True,
                'constructed_currentness_and_entitlement_seams': True})

    def test_source_selected_profile_and_physical_record_mutations_refuse(self):
        f = self.make_subject()
        with self.selected(f):
            baseline = self.bind(f)
            self.refused(lambda: self.O.bind_nonprotected_sources(dict(f.request, profile_id=WINDOW), f.code_pins),
                         'caller cannot select a source profile', 'NONPROTECTED_PUBLIC_LOCATOR_REQUEST_SHAPE')
            self.refused(lambda: self.O.fixed_policy(f.code_pins, self.O.OWNED_STDIO_PROFILE),
                         'different known profile cannot replace fixed window policy', 'FIXED_SELECTED_PROFILE_DIFFERS')
            self.refused(lambda: self.O.fixed_policy(f.code_pins, WINDOW + '-caller-extension'),
                         'unknown window extension is not a preparation profile', 'NONPROTECTED_PROJECTION_PROFILE_REQUIRED')
            parent = Path(f.sources['parent']['physical']['path'])
            original = parent.read_bytes()
            for mutation in ('task', 'fork', 'reply', 'physical'):
                if mutation == 'physical':
                    old = f.subject['sources']['parent']['physical']['inode']
                    f.subject['sources']['parent']['physical']['inode'] += 1
                    try:
                        self.refused(lambda: self.bind(f), 'actual source physical identity mismatch')
                    finally:
                        f.subject['sources']['parent']['physical']['inode'] = old
                    continue
                rows = copy.deepcopy(f.rows['parent'])
                if mutation in ('task', 'fork'):
                    args = json.loads(rows[3]['payload']['arguments'])
                    args['task_name' if mutation == 'task' else 'fork_turns'] = 'foreign' if mutation == 'task' else 'all'
                    rows[3]['payload']['arguments'] = json.dumps(args)
                else:
                    rows[4]['payload']['output'] = json.dumps({'task_name': '/root/foreign'})
                parent.write_bytes(b''.join(self.O.canonical(row) + b'\n' for row in rows))
                try:
                    self.refused(lambda: self.bind(f), 'actual pinned ' + mutation + ' record changed')
                finally:
                    parent.write_bytes(original)
            self.assertEqual(self.bind(f), baseline)
            pins = dict(f.code_pins)
            pins['implementaudit/scripts/compaction-source-owner-codex-app.py'] = '0' * 64
            self.refused(lambda: self.O.fixed_policy(pins, WINDOW),
                         'actual fixed policy rereads source owner exact bytes')

    def proof_and_host(self, f, context, runtime):
        O, C = self.O, self.C
        policy = O.fixed_policy(f.code_pins, context['profile_id'])
        host = C._as_host_binding_v1(O, context, policy, runtime)
        pins = [O.resolve_record(context, 'parent', f.selectors['parent'][2])[1]]
        pins += [O.resolve_record(context, 'child', loc)[1] for loc in f.selectors['child'][2:]]
        responses = []
        for value in pins:
            row = O.resolve_record(context, value['role'], value['locator'])[0]
            body = O.public_message(row, context=context).encode()
            responses.append({'page_complete': True, 'response_sha256': '6' * 64,
                'items': [{'id': row['payload']['id'], 'turn_id': value['role'] + '-turn',
                           'phase': 'commentary', 'body_bytes': len(body), 'body_sha256': sha(body)}]})
        with mock.patch.object(C, '_as_public_turn_v1', lambda obs, ctx, role, value: role + '-turn'), \
             mock.patch.object(C, '_np_call', lambda *args: {'responses': copy.deepcopy(responses)}):
            proof = C.nonprotected_public_binding(O, context, policy, pins)
        self.assertEqual(proof['schema'], 'implementaudit.owned-stdio-native-public-record-binding.v1')
        return policy, host, proof

    def attestation(self, context, policy, host, proof):
        O = self.O
        owner = policy['descriptor']['authenticating_source_owner']
        candidate = {'parent_identity': context['parent_identity'], 'actual_child_identity': context['actual_child_identity'],
            'obligation_digest': '7' * 64, 'exact_acceptance_digest': '8' * 64,
            'assignment_identity': '9' * 64, 'covered_boundary_versions':
                [{'id': 'constructed-D', 'version': 1, 'kind': 'COMPLETED_RESUMED_BOUNDARY'}]}
        candidate_pin, q_pin = {'sha256': 'a' * 64}, {'sha256': 'b' * 64}
        result, release = {'return_digest': 'c' * 64}, {'constructed_release': True}
        value = {'schema': 'implementaudit.source-owner-episode-attestation.v1', 'issuer_id': owner['issuer_id'],
            'policy_digest': policy['policy_digest'], 'candidate_sha256': candidate_pin['sha256'], 'Q_sha256': q_pin['sha256'],
            'parent_identity': candidate['parent_identity'], 'actual_child_identity': candidate['actual_child_identity'],
            'obligation_digest': candidate['obligation_digest'], 'result_digest': result['return_digest'],
            'acceptance_digest': candidate['exact_acceptance_digest'], 'parent_source_physical': context['parent']['physical'],
            'child_source_physical': context['child']['physical'], 'host_source_binding': host,
            'current_public_record_binding': proof, 'release_evidence': release,
            'terminal_effect_release': O.terminal_release_identity(context, {}, candidate), 'authority_ceiling': 'NONE'}
        def validate(v=value, p=policy, ctx=context, own=owner):
            return O.validate_source_owner_attestation_record(v, own, candidate, candidate_pin, ctx,
                                                            {}, result, {}, p, q_pin, release)
        return value, validate, owner

    def test_owned_window_host_and_public_proof_keep_all_exact_bindings(self):
        f = self.make_subject()
        with self.selected(f) as runtime:
            context = self.bind(f)
            policy, host, proof = self.proof_and_host(f, context, runtime)
            value, validate, owner = self.attestation(context, policy, host, proof)
            self.assertEqual(validate(), value)
            for field in ('native_reader_sha256', 'provider_selection_sha256', 'native_version',
                          'native_executable_sha256', 'producer_capture_sha256', 'codex_home',
                          'parent_thread_read_response_sha256', 'child_thread_read_response_sha256',
                          'parent_source_physical', 'child_source_physical', 'authority_ceiling', 'schema'):
                changed = copy.deepcopy(value)
                changed['host_source_binding'][field] = {} if field.endswith('physical') else 'foreign'
                self.refused(lambda: validate(changed), 'host binding field ' + field)
            for field in ('profile_id', 'native_version', 'native_executable', 'selection_pin', 'producer_capture_pin', 'codex_home'):
                changed = copy.deepcopy(policy)
                provider = changed['descriptor']['provider_selection']
                if field in ('native_executable', 'selection_pin', 'producer_capture_pin'):
                    provider[field]['sha256'] = 'd' * 64
                else:
                    provider[field] = 'foreign'
                self.refused(lambda: validate(p=changed), 'fixed provider identity field ' + field)
            for field in ('native_binary', 'producer_capture_pin'):
                for operand in ('path', 'bytes'):
                    changed = copy.deepcopy(owner)
                    changed[field][operand] = (changed[field][operand] + '-foreign' if operand == 'path'
                                               else changed[field][operand] + 1)
                    self.refused(lambda: validate(own=changed),
                                 'owner exact pin identity ' + field + ':' + operand)
            for field in ('source_header_cli_version', 'native_version', 'native_executable_sha256',
                          'provider_selection_sha256', 'producer_capture_sha256', 'codex_home'):
                changed = copy.deepcopy(policy)
                changed['descriptor']['exact_host_tuple'][field] = '0.174.0' if field == 'source_header_cli_version' else 'foreign'
                self.refused(lambda: validate(p=changed), 'fixed host tuple field ' + field)
            changed = copy.deepcopy(policy)
            changed['descriptor']['profile_id'] = self.O.OWNED_STDIO_PROFILE
            self.refused(lambda: validate(p=changed), 'fixed descriptor profile differs')
            for schema in ('implementaudit.nonprotected-native-public-record-binding.v1', 'caller-proof'):
                changed = copy.deepcopy(value)
                changed['current_public_record_binding']['schema'] = schema
                self.refused(lambda: validate(changed), 'window public proof cannot use ' + schema)
            changed = copy.deepcopy(value)
            changed['current_public_record_binding']['authority_ceiling'] = 'OWNER'
            self.refused(lambda: validate(changed), 'public proof cannot promote authority')
            self.assertEqual(validate(), value)
            self.events.append({'actual_source_produced_host_binding': host,
                'actual_source_produced_public_proof': proof, 'policy_digest': policy['policy_digest'],
                'constructed_native_RPC_and_attestation_candidate': True})

    def test_window_frozen_export_preserves_existing_issuer_and_no_authority(self):
        import test_episode_export as exports
        fixture = exports.FrozenExportTests('runTest')
        fixture.setUp()
        value = fixture.available()
        value['owner']['profile_id'] = WINDOW
        value['owner']['issuer_id'] = OWNED_ISSUER
        fixture.reseal(value)
        self.assertEqual(self.O.validate_frozen_episode_export_v1(value), value)
        self.assertEqual(fixture.validate(value), value)
        for mutation in ('profile', 'issuer', 'authority', 'H0', 'consumption', 'source'):
            changed = copy.deepcopy(value)
            if mutation == 'profile': changed['owner']['profile_id'] += '-caller-extension'
            elif mutation == 'issuer': changed['owner']['issuer_id'] = 'caller-selected-owner'
            elif mutation == 'authority': changed['authority_ceiling'] = 'OWNER'
            elif mutation == 'H0': changed['lifecycle']['h0'] = {'status': 'RECORDED', 'stage_receipts': {}}
            elif mutation == 'consumption': changed['pending']['observations'][0]['consumed_version'] = 0
            else: changed['custody']['source_cutoffs']['hold_history']['physical']['inode'] += 1
            fixture.reseal(changed)
            self.refused(lambda: self.O.validate_frozen_episode_export_v1(changed), 'frozen export ' + mutation)
        self.events.append({'constructed_frozen_export': value, 'no_filesystem_or_native_refresh_by_validator': True})

    def test_same_source_tick_qualification_stays_version_and_identity_bound(self):
        import test_native_startup_envelopes as startups
        fixture = startups.NativeStartupEnvelopeControls('runTest')
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        prefix = fixture.accepted(fixture.episode(equal_ticks=True, profile=WINDOW, version='0.153.4'))
        for version in ('0.174.0', '0.166.0', '0.164.0-alpha.11.1', '9.9.9'):
            case = fixture.episode(equal_ticks=True, profile=WINDOW, version=version)
            self.refused(case[0], 'window does not qualify same ticks for ' + version)
        for key in ('id', 'session_id'):
            def mutation(rows, labels, context, field=key):
                rows[0]['payload'][field] = 'foreign'
            case = fixture.episode(equal_ticks=True, profile=WINDOW, version='0.153.4', mutate=mutation)
            self.refused(case[0], 'same ticks require exact source ' + key)
        fixture.accepted(fixture.episode(equal_ticks=True, profile=self.O.OWNED_STDIO_PROFILE, version='0.153.4'))
        fixture.accepted(fixture.episode(equal_ticks=True, profile=self.O.NONPROTECTED_PROFILE, version='0.164.0-alpha.11.1'))
        self.events.append({'actual_window_0153_history_prefix': prefix,
                            'historical_exact_version_paths_retained': True, 'new_0174_tick_authority': False})

    def test_historical_profiles_and_fixed_0174_image_admission_remain_closed(self):
        O, C = self.O, self.C
        f = self.make_subject(profile=O.OWNED_STDIO_PROFILE)
        with self.selected(f) as runtime:
            context = self.bind(f)
            policy, host, proof = self.proof_and_host(f, context, runtime)
            value, validate, owner = self.attestation(context, policy, host, proof)
            self.assertEqual(validate(), value)
            changed = copy.deepcopy(value)
            changed['host_source_binding']['native_version'] = 'codex-cli 0.174.0'
            changed_policy = copy.deepcopy(policy)
            changed_policy['descriptor']['exact_host_tuple']['native_version'] = 'codex-cli 0.174.0'
            self.refused(lambda: validate(changed, p=changed_policy), 'historical profile still requires exact 0.153.4')
        image = {'bytes': 377832240, 'sha256': '943ad74573ce3d54e8d052600ce1a43e2aeeba8b9622743915ec4505c94409c4'}
        self.assertEqual(C.owned_stdio_observation_profile_v1('0.174.0', image), C.OWNED_STDIO_OBSERVATION_0174)
        for field, bad in (('bytes', 377832241), ('sha256', '0' * 64)):
            changed = dict(image, **{field: bad})
            self.refused(lambda: C.owned_stdio_observation_profile_v1('0.174.0', changed),
                         'existing source-selected 0.174 image field ' + field, 'OBSERVATION_0174_RELEASE_IMAGE_REQUIRED')
        self.assertIsNone(C.owned_stdio_observation_profile_v1('0.153.4', image))
        # The exact release descriptor is constructed input in this control.
        # The small physical fixture image is deliberately not that executable;
        # native image/capture authentication remains the declared seam.
        current = self.make_subject(version='0.174.0')
        current.selected['native_executable'] = {'path': str(current.image), **image}
        current.selected['window_activation']['host']['binary_sha256'] = image['sha256']
        current.selection.write_bytes(O.canonical(current.selected) + b'\n')
        C.validate_owned_stdio_selection_shape_v1(current.selected)
        self.assertNotEqual(pin(current.image)['sha256'], image['sha256'])
        with self.selected(current) as runtime:
            context = self.bind(current)
            policy, host, proof = self.proof_and_host(current, context, runtime)
            value, validate, owner = self.attestation(context, policy, host, proof)
            self.assertEqual(validate(), value)
            self.assertEqual(policy['descriptor']['exact_host_tuple']['source_header_cli_version'], '0.174.0')
            self.assertEqual(host['native_version'], 'codex-cli 0.174.0')
            self.events.append({'constructed_0174_release_descriptor': image,
                'physical_dummy_image': pin(current.image), 'actual_fixed_policy_digest': policy['policy_digest'],
                'actual_produced_host_binding': host, 'full_attestation_validator_passed': True,
                'physical_native_release_image_acquired': False, 'native_process_launched': False})
        self.assertEqual(O.SOURCE_PROFILES, (O.NONPROTECTED_PROFILE, O.OWNED_STDIO_PROFILE, WINDOW))
        self.assertNotIn(C.OWNED_STDIO_OBSERVATION_0174, O.SOURCE_PROFILES)
        self.assertEqual((O.MAX_RECORD, O.MAX_TOTAL, O.MAX_RECORDS, O.MAX_SOURCE_OWNER_BYTES),
                         (256 * 1024, 2 * 1024 * 1024, 64, 256 * 1024))
        self.events.append({'existing_0174_image_selector_executed': True,
            'observation_dialect_is_not_source_lineage_or_D_authority': True,
            'native_image_launched': False, 'old_host_schema_and_version_refusal_retained': True})


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0], *UNIT_ARGS])
