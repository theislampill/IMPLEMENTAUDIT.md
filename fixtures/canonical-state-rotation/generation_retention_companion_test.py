#!/usr/bin/env python3
"""Actual Git/archive controls for one-JOIN generation and retention receiving.

The archive and current-generation owners execute unchanged custody/ref/blob
checks on disposable subjects. Fault hooks alter real retained inputs or the
explicit helper return boundary; no native identity, event or grant is issued.
Each method runs in a fresh process without subtracting inherited peak memory.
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
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zlib

sys.dont_write_bytecode = True
PARSER = argparse.ArgumentParser(add_help=False)
PARSER.add_argument('--repo-root', type=Path, required=True)
PARSER.add_argument('--evidence-directory', type=Path)
PARSER.add_argument('--tokenizer-encoding', type=Path)
PARSER.add_argument('--isolated-child', action='store_true')
OPTIONS, UNIT_ARGS = PARSER.parse_known_args()
ROOT = OPTIONS.repo_root.resolve(strict=True)
HERE = ROOT / 'fixtures/canonical-state-rotation'
if OPTIONS.tokenizer_encoding is not None:
    os.environ['R0039_TOKENIZER_ENCODING'] = str(OPTIONS.tokenizer_encoding.resolve(strict=True))
METHODS = (
    'test_companion_matches_old_pair_and_guards_with_one_archive_walk',
    'test_missing_and_changed_member_anchor_refuse_without_effect',
    'test_missing_and_changed_archive_ref_refuse_without_effect',
    'test_changed_immutable_files_modes_and_alias_refuse',
    'test_changed_archive_object_refuses_on_a_fresh_second_read',
    'test_tokenizer_anchor_and_object_body_remain_required',
    'test_claim_missing_malformed_companion_and_root_guard_refuse',
    'test_claim_rechecks_retention_after_companion_returns',
    'test_claim_rechecks_component_after_companion_returns',
    'test_first_public_join_refuses_changed_retained_anchor',
    'test_second_public_join_refuses_changed_retained_anchor',
)
if __name__ == '__main__' and not OPTIONS.isolated_child and not any(
        value.startswith('RetentionCompanion.') for value in UNIT_ARGS):
    failed = 0
    for method in METHODS:
        argv = [sys.executable, '-B', str(Path(__file__).resolve()), '--repo-root', str(ROOT), '--isolated-child']
        if OPTIONS.evidence_directory is not None:
            argv += ['--evidence-directory', str(OPTIONS.evidence_directory)]
        if OPTIONS.tokenizer_encoding is not None:
            argv += ['--tokenizer-encoding', str(OPTIONS.tokenizer_encoding)]
        result = subprocess.run([*argv, 'RetentionCompanion.' + method, '-v'], check=False, timeout=180)
        failed += result.returncode != 0
    print(json.dumps({'scope': 'GENERATION_RETENTION_COMPANION_FRESH_PROCESSES_NO_PEAK_SUBTRACTION',
                      'methods': len(METHODS), 'failed_processes': failed}, sort_keys=True), flush=True)
    raise SystemExit(1 if failed else 0)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(path):
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': sha(raw)}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


sys.path.insert(0, str(HERE))
A = load('archive_v2_test', HERE / 'archive_v2_test.py')
M = A.M


@unittest.skipUnless(sys.platform == 'linux',
                     'Constructed Linux process/file controls; other platforms are not qualified')
class RetentionCompanion(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='dg18-retention-companion-')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.events = []
        self.inputs = {name: pin(ROOT / 'skills/implementaudit/scripts' / name) for name in (
            'claim-run-rotation.py', 'rotate-canonical-state.py', 'canonical_hot_projection.py', 'canonical_custody.py')}
        self.addCleanup(self.retain)

    def retain(self):
        current = {name: pin(ROOT / 'skills/implementaudit/scripts' / name) for name in self.inputs}
        self.assertEqual(current, self.inputs)
        record = {'schema': 'dg18.generation-retention-companion-control.v1',
                  'method': self._testMethodName, 'scope': 'ACTUAL_GIT_FILES_AND_OWNERS_WITH_EXPLICIT_ADVERSE_RETURN_HOOKS',
                  'sources': self.inputs, 'fixture': pin(Path(__file__)), 'events': self.events,
                  'source_unchanged': True, 'native_qualification': False, 'model_turns': 0,
                  'acceptance_awards': 0}
        if sys.platform == 'linux':
            import resource
            record['raw_peak_rss_kib'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        print(json.dumps(record, sort_keys=True), flush=True)
        if OPTIONS.evidence_directory is not None:
            OPTIONS.evidence_directory.mkdir(parents=True, exist_ok=True)
            target = OPTIONS.evidence_directory / (self._testMethodName + '.json')
            self.assertFalse(target.exists())
            target.write_text(json.dumps(record, indent=2, sort_keys=True) + '\n')

    def generation(self, *, token=False):
        if token:
            T = load('token_admission_test', HERE / 'token_admission_test.py')
            case = T.TokenAdmission('runTest')
            case.setUp()
            self.addCleanup(case.doCleanups)
            subject = case.subject('q ' * 38000)
            prepared = case.prepare(subject)
        else:
            subject = A.make_subject(self.base / 'repo')
            prepared = A.prepare(subject)
        final = M.finalize_canonical_projection(subject['repo'], subject['run'], prepared,
                                                A.transition(subject, prepared))
        return subject, prepared, final['pointer']

    @staticmethod
    def snapshot(subject):
        return {'files': {p.relative_to(subject['run']).as_posix():
                    {'sha256': sha(p.read_bytes()), 'mode': stat.S_IMODE(p.stat().st_mode)}
                    for p in subject['run'].rglob('*') if p.is_file() and not p.is_symlink()},
                'refs': A.git(subject['repo'], 'for-each-ref', '--format=%(refname) %(objectname)').decode(),
                'objects': A.git(subject['repo'], 'count-objects', '-v').decode()}

    def read(self, subject, pointer):
        return M.read_canonical_generation_with_retention_v1(subject['repo'], subject['run'], pointer)

    def refused_without_effect(self, subject, operation, error=None):
        before = self.snapshot(subject)
        with self.assertRaises(error or M.RotationError) as caught:
            operation()
        self.assertEqual(self.snapshot(subject), before)
        self.events.append({'refusal': str(caught.exception), 'no_file_ref_or_object_effect': True})

    @contextlib.contextmanager
    def changed_ref(self, subject, ref, old, *, changed=False):
        if changed:
            foreign = A.git(subject['repo'], 'hash-object', '-w', '--stdin', data=b'constructed foreign retained blob').decode().strip()
            A.git(subject['repo'], 'update-ref', ref, foreign, old)
        else:
            A.git(subject['repo'], 'update-ref', '-d', ref, old)
        try:
            yield
        finally:
            A.git(subject['repo'], 'update-ref', ref, old)

    @contextlib.contextmanager
    def changed_body(self, subject, oid):
        path = subject['repo'] / '.git/objects' / oid[:2] / oid[2:]
        before, mode = path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
        header, body = zlib.decompress(before).split(b'\0', 1)
        self.assertTrue(header.startswith(b'blob '))
        altered = body[:-1] + bytes([body[-1] ^ 1])
        path.chmod(0o600)
        path.write_bytes(zlib.compress(header + b'\0' + altered))
        path.chmod(mode)
        try:
            yield
        finally:
            path.chmod(0o600)
            path.write_bytes(before)
            path.chmod(mode)

    def member_anchor(self, subject, prepared):
        manifest = M.verify_canonical_archive(subject['repo'], prepared['controller'],
                    prepared['archive_ref'], prepared['archive_manifest_sha256'])
        entry = next(row for row in manifest['entries'] if row['role'] == 'EVIDENCE')
        return M.ARCHIVE_PREFIX + '/' + prepared['controller'] + '/objects/' + entry['blob_oid'], entry['blob_oid']

    def owner(self, subject, pointer):
        C = load('_dg18_retention_actual_claim_' + self._testMethodName,
                 ROOT / 'skills/implementaudit/scripts/claim-run-rotation.py')
        self.addCleanup(sys.modules.pop, C.__name__, None)
        context = {'repo': subject['repo'], 'run_root': subject['run'],
                   **{key: pointer[key] for key in ('controller', 'claim_id', 'run_root_identity')}}
        return C, context, C.projection_helper()

    def test_companion_matches_old_pair_and_guards_with_one_archive_walk(self):
        subject, prepared, pointer = self.generation()
        original = M._verify_archive_one
        with mock.patch.object(M, '_verify_archive_one', wraps=original) as observed:
            expected_pair = M.read_canonical_generation(subject['repo'], subject['run'], pointer)
            expected_guards = M.archive_retention_guards(subject['repo'], prepared['controller'],
                                prepared['archive_ref'], prepared['archive_manifest_sha256'])
            self.assertEqual(observed.call_count, 2)
        before = self.snapshot(subject)
        with mock.patch.object(M, '_verify_archive_one', wraps=original) as observed:
            result = self.read(subject, pointer)
            self.assertEqual(observed.call_count, 1)
        self.assertEqual(set(result), {'generation', 'retention_guards'})
        self.assertEqual(result['generation'], expected_pair)
        self.assertEqual(result['retention_guards'], expected_guards)
        self.assertEqual(self.snapshot(subject), before)
        for output in ([], {'caller_supplied_proof': 'not accepted'}):
            with mock.patch.object(M, '_verify_archive_one', wraps=original) as observed:
                self.refused_without_effect(subject, lambda: M._checked_prepared(
                    subject['repo'], subject['run'], prepared, _retention_out=output))
                self.assertEqual(observed.call_count, 0)
        self.events.append({'old_complete_archive_walks': 2, 'companion_complete_archive_walks': 1,
                            'exact_pair_and_guard_equality': True, 'guard_count': len(expected_guards),
                            'caller_supplied_proof_refused_before_archive_walk': True})

    def test_missing_and_changed_member_anchor_refuse_without_effect(self):
        subject, prepared, pointer = self.generation()
        ref, oid = self.member_anchor(subject, prepared)
        for changed in (False, True):
            with self.subTest(changed=changed), self.changed_ref(subject, ref, oid, changed=changed):
                self.refused_without_effect(subject, lambda: self.read(subject, pointer))
        self.read(subject, pointer)

    def test_missing_and_changed_archive_ref_refuse_without_effect(self):
        subject, prepared, pointer = self.generation()
        for changed in (False, True):
            with self.subTest(changed=changed), self.changed_ref(subject, prepared['archive_ref'],
                    prepared['archive_manifest_oid'], changed=changed):
                self.refused_without_effect(subject, lambda: self.read(subject, pointer))

    def test_changed_immutable_files_modes_and_alias_refuse(self):
        subject, prepared, pointer = self.generation()
        generation = subject['run'] / 'state-generations' / pointer['projection_generation_id']
        for name in ('STATE.md', 'ROADMAP.md', 'protected-state.json', 'archive-manifest.json', 'generation-manifest.json'):
            path = generation / name
            raw, mode = path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
            with self.subTest(file=name):
                path.chmod(0o600)
                path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
                path.chmod(mode)
                try:
                    self.refused_without_effect(subject, lambda: self.read(subject, pointer))
                finally:
                    path.chmod(0o600); path.write_bytes(raw); path.chmod(mode)
        state = generation / 'STATE.md'
        state.chmod(0o644)
        try:
            self.refused_without_effect(subject, lambda: self.read(subject, pointer))
        finally:
            state.chmod(0o444)
        if os.name == 'posix':
            raw = state.read_bytes()
            target = self.base / 'aliased-state'
            target.write_bytes(raw)
            state.unlink(); state.symlink_to(target)
            try:
                self.refused_without_effect(subject, lambda: self.read(subject, pointer))
            finally:
                state.unlink(); state.write_bytes(raw); state.chmod(0o444)

    def test_changed_archive_object_refuses_on_a_fresh_second_read(self):
        subject, prepared, pointer = self.generation()
        first = self.read(subject, pointer)
        _, oid = self.member_anchor(subject, prepared)
        with self.changed_body(subject, oid):
            self.refused_without_effect(subject, lambda: self.read(subject, pointer))
        self.assertEqual(self.read(subject, pointer), first)
        self.events.append({'separate_readback_used_fresh_object_bytes': True})

    def test_tokenizer_anchor_and_object_body_remain_required(self):
        subject, prepared, pointer = self.generation(token=True)
        first = self.read(subject, pointer)
        anchor = M.ARCHIVE_PREFIX + '/' + prepared['controller'] + '/objects/' + M.TOKENIZER_OID
        self.assertEqual(first['retention_guards'][anchor], M.TOKENIZER_OID)
        with self.changed_ref(subject, anchor, M.TOKENIZER_OID):
            self.refused_without_effect(subject, lambda: self.read(subject, pointer))
        with self.changed_body(subject, M.TOKENIZER_OID):
            self.refused_without_effect(subject, lambda: self.read(subject, pointer))
        self.assertEqual(self.read(subject, pointer), first)

    def test_claim_missing_malformed_companion_and_root_guard_refuse(self):
        subject, prepared, pointer = self.generation()
        C, context, helper = self.owner(subject, pointer)
        expected = helper.read_canonical_generation_with_retention_v1(subject['repo'], subject['run'], pointer)
        missing_root = copy.deepcopy(expected)
        missing_root['retention_guards'].pop(prepared['archive_ref'])
        changed_root = copy.deepcopy(expected)
        changed_root['retention_guards'][prepared['archive_ref']] = 'f' * 40
        malformed_pair = copy.deepcopy(expected)
        malformed_pair['generation']['state_bytes'] = 'not exact bytes'
        wrong_path = copy.deepcopy(expected)
        wrong_path['generation']['state_path'] = subject['run'] / 'STATE.md'
        wrong_bytes = copy.deepcopy(expected)
        wrong_bytes['generation']['roadmap_bytes'] += b'changed helper bytes'
        wrong_manifest = copy.deepcopy(expected)
        wrong_manifest['generation']['protected_manifest'] = {}
        foreign_guard = copy.deepcopy(expected)
        foreign_guard['retention_guards']['refs/foreign/objects/' + 'f' * 40] = 'f' * 40
        wrong_member = copy.deepcopy(expected)
        member_ref, member_oid = self.member_anchor(subject, prepared)
        wrong_member['retention_guards'][member_ref] = 'f' * 40
        malformed_guards = copy.deepcopy(expected)
        malformed_guards['retention_guards'] = []
        values = (None, {}, {'generation': expected['generation']}, dict(expected, foreign='not admitted'),
                  {'generation': [], 'retention_guards': {}}, malformed_pair, wrong_path, wrong_bytes,
                  wrong_manifest, missing_root, changed_root, malformed_guards, foreign_guard, wrong_member)
        with mock.patch.object(helper, 'read_canonical_generation_with_retention_v1', None):
            self.refused_without_effect(subject, lambda: C._verify_generation_with_retention_v1(
                context, pointer, prepared), C.RotationError)
        for number, value in enumerate(values):
            with self.subTest(case=number), mock.patch.object(helper,
                    'read_canonical_generation_with_retention_v1', return_value=value):
                self.refused_without_effect(subject, lambda: C._verify_generation_with_retention_v1(
                    context, pointer, prepared), C.RotationError)

    def test_claim_rechecks_retention_after_companion_returns(self):
        subject, prepared, pointer = self.generation()
        C, context, helper = self.owner(subject, pointer)
        ref, oid = self.member_anchor(subject, prepared)
        original = helper.read_canonical_generation_with_retention_v1
        def changed(*args):
            evidence = original(*args)
            A.git(subject['repo'], 'update-ref', '-d', ref, oid)
            return evidence
        try:
            with mock.patch.object(helper, 'read_canonical_generation_with_retention_v1', side_effect=changed):
                with self.assertRaisesRegex(C.RotationError, 'retention census drifted'):
                    C._verify_generation_with_retention_v1(context, pointer, prepared)
            self.assertEqual(A.git(subject['repo'], 'for-each-ref', '--format=%(refname)', ref), b'')
        finally:
            A.git(subject['repo'], 'update-ref', ref, oid)
        self.events.append({'owner_rechecks_retention_after_helper': True})

    def test_claim_rechecks_component_after_companion_returns(self):
        subject, prepared, pointer = self.generation()
        C, context, helper = self.owner(subject, pointer)
        original = helper.read_canonical_generation_with_retention_v1
        path = subject['run'] / 'state-generations' / pointer['projection_generation_id'] / 'STATE.md'
        raw = path.read_bytes()
        def changed(*args):
            evidence = original(*args)
            path.chmod(0o600); path.write_bytes(raw + b'changed after helper\n'); path.chmod(0o444)
            return evidence
        try:
            with mock.patch.object(helper, 'read_canonical_generation_with_retention_v1', side_effect=changed):
                with self.assertRaisesRegex(C.RotationError, 'canonical component readback mismatch'):
                    C._verify_generation_with_retention_v1(context, pointer, prepared)
        finally:
            path.chmod(0o600); path.write_bytes(raw); path.chmod(0o444)
        self.events.append({'owner_rechecks_exact_component_after_helper': True})

    def public_join_mutation(self, target_read):
        C = load('_dg18_retention_current_claim_fixture', HERE / 'claim_transaction_test.py')
        case = C.RealHelperIntegration('runTest')
        case.setUp()
        self.addCleanup(case.doCleanups)
        result = case.rotate()
        self.assertEqual(result['status'], 'ROTATED')
        first = case.owner.require_current_generation_join_v1(case.context)
        record, _ = case.owner.read_epoch(case.context, first['pointer']['continuity_epoch'])
        prepared = record['prepared']
        subject = {'repo': case.fixture.repo, 'run': case.fixture.run_root}
        helper = case.owner.projection_helper()
        manifest = helper.verify_canonical_archive(subject['repo'], prepared['controller'],
                    prepared['archive_ref'], prepared['archive_manifest_sha256'])
        entry = next(row for row in manifest['entries'] if row['role'] == 'EVIDENCE')
        ref = helper.ARCHIVE_PREFIX + '/' + prepared['controller'] + '/objects/' + entry['blob_oid']
        original = helper.read_canonical_generation_with_retention_v1
        calls, after_fault = [], []
        def changed(*args):
            evidence = original(*args)
            calls.append(1)
            if len(calls) == target_read:
                A.git(subject['repo'], 'update-ref', '-d', ref, entry['blob_oid'])
                after_fault.append(self.snapshot(subject))
            return evidence
        try:
            with mock.patch.object(helper, 'read_canonical_generation_with_retention_v1', side_effect=changed):
                for number in range(1, target_read + 1):
                    if number == target_read:
                        with self.assertRaisesRegex(case.owner.RotationError, 'retention census drifted'):
                            case.owner.require_current_generation_join_v1(case.context)
                    else:
                        self.assertEqual(case.owner.require_current_generation_join_v1(case.context), first)
            self.assertEqual(len(calls), target_read)
            self.assertEqual(self.snapshot(subject), after_fault[0])
        finally:
            A.git(subject['repo'], 'update-ref', ref, entry['blob_oid'])
        self.assertEqual(case.owner.require_current_generation_join_v1(case.context), first)
        self.events.append({'actual_completed_rotation': result, 'mutated_complete_join': target_read,
                            'complete_companion_calls': len(calls), 'no_effect_after_fault': True,
                            'prior_join_never_reused_for_later_read': True})

    def test_first_public_join_refuses_changed_retained_anchor(self):
        self.public_join_mutation(1)

    def test_second_public_join_refuses_changed_retained_anchor(self):
        self.public_join_mutation(2)


if __name__ == '__main__':
    assert set(unittest.defaultTestLoader.getTestCaseNames(RetentionCompanion)) == set(METHODS)
    unittest.main(argv=[sys.argv[0], *UNIT_ARGS], verbosity=2)
