#!/usr/bin/env python3
"""Focused D2 regressions with actual physical modules and real Git/file effects.

Clock/platform and native pre-effect callbacks are constructed test inputs.
These controls grant no Windows owner, Job, resource or retirement qualification.
No production pin is rewritten. Root runs against the final physical candidate;
the historical peer is copied exactly beside its manifest's frozen custody body.
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

import archive_v2_test as A

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = Path('skills/implementaudit/scripts')
PEERS = Path('source-peers/native-runtime')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def exact_copy(source, target, pin):
    raw = source.read_bytes()
    if len(raw) != pin['bytes'] or hashlib.sha256(raw).hexdigest() != pin['sha256']:
        raise AssertionError('fixture source differs from existing native manifest: ' + str(source))
    shutil.copyfile(source, target)
    shutil.copymode(source, target)


def materialize_peer(directory):
    """Test-only historical peer; active OR materialization keeps current root core."""
    manifest = json.loads((ROOT / PEERS / 'SOURCE_MANIFEST.json').read_bytes())
    for name in ('claim-run-rotation.py', 'rotate-canonical-state.py', 'canonical_hot_projection.py'):
        relative = (PEERS / SCRIPTS / name).as_posix()
        rows = [row for row in manifest['files'] if row['path'] == relative
                and row['materialized_path'] == (SCRIPTS / name).as_posix()]
        if len(rows) != 1:
            raise AssertionError('peer fixture source is missing or ambiguous: ' + name)
        exact_copy(ROOT / relative, directory / name, rows[0])
    frozen = [row for row in manifest['frozen_core_dependencies']
              if row['path'] == (SCRIPTS / 'canonical_custody.py').as_posix()]
    if len(frozen) != 1:
        raise AssertionError('peer frozen custody contract is missing or ambiguous')
    exact_copy(ROOT / 'test-support/dg18-complementary-test-history/commission03/tree' / SCRIPTS / 'canonical_custody.py',
               directory / 'canonical_custody.py', frozen[0])


@contextlib.contextmanager
def selected(helper, raw):
    with mock.patch.object(helper, '_owner_operation_windows_v1', return_value=True):
        with helper._owner_operation_scope_v1(raw) as operation:
            yield operation


class OriginalOperationDeadline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Declare cleanup before materializing or importing any copied module.
        cls.peer_temp = tempfile.TemporaryDirectory(prefix='d2-frozen-peer-')
        cls.addClassCleanup(cls.peer_temp.cleanup)
        directory = Path(cls.peer_temp.name)
        materialize_peer(directory)
        cls.claims = {
            'root': load('d2_deadline_root_claim', ROOT / SCRIPTS / 'claim-run-rotation.py'),
            'peer': load('d2_deadline_peer_claim', directory / 'claim-run-rotation.py'),
        }
        cls.helpers = {tag: owner.projection_helper() for tag, owner in cls.claims.items()}

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='d2-deadline-subject-')
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        now = time.monotonic_ns()
        self.binding = {'schema': 'implementaudit.native-owner-operation.v1',
            'run_id': 'constructed-d2-control', 'operation_id': 'original-operation',
            'owner_pid': 123, 'owner_creation_filetime': 456,
            'performance_profile': 'windows-deterministic-canonical-operation-v1',
            'started_monotonic_ns': now - 1000000000,
            'deadline_monotonic_ns': now + 59000000000, 'cutoff_ms': 60000}
        self.raw = json.dumps(self.binding, sort_keys=True, separators=(',', ':'))

    def test_full_module_imports_and_ambient_data_do_not_activate_scope(self):
        for tag, claim in self.claims.items():
            with self.subTest(source=tag):
                self.assertEqual(claim._CLAIM_LOAD_IDENTITY_V1[2],
                                 hashlib.sha256(Path(claim.__file__).read_bytes()).hexdigest())
                self.assertIsNotNone(claim.contextvars)  # Missing peer import was a real regression.
                @claim._with_forwarded_owner_operation_v1
                def observe(*, _owner_operation_v1=None):
                    return claim._FORWARDED_OWNER_OPERATION_V1.get()
                with mock.patch.dict(os.environ, {'IMPLEMENTAUDIT_OWNER_OPERATION_V1': self.raw}):
                    self.assertIsNone(observe())

    def test_explicit_profile_uses_original_remainder_and_retains_legacy_gate(self):
        helper = self.helpers['root']
        for chosen in (False, True):
            subject = A.make_subject(self.directory / ('selected' if chosen else 'legacy'))
            scope = selected(helper, self.raw) if chosen else contextlib.nullcontext()
            with mock.patch.dict(os.environ, {'IMPLEMENTAUDIT_OWNER_OPERATION_V1': self.raw}), scope:
                with helper._CUSTODY.git_scope(subject['repo'], helper.git_executable_v1(), helper.git_environment()):
                    def prepare():
                        return helper._prepare_canonical_draft(subject['repo'], subject['run'],
                            subject['predecessor']['controller'], 'G0002', subject['owner_map'],
                            subject['predecessor'], helper.calibration_contract_v1(), native_resume=False,
                            started=time.monotonic() - 6, _owner_operation_v1=self.raw if chosen else None)
                    if not chosen:
                        with self.assertRaisesRegex(helper.RotationError, 'runtime exceeds frozen bound'):
                            prepare()
                    else:
                        prepared = prepare()
                        self.assertEqual(prepared['preparation_operation_binding'], self.binding)
                        self.assertEqual(prepared['calibration'], helper.calibration_contract_v1())
                        operation = helper._OWNER_OPERATION_SCOPE_V1.get()
                        with mock.patch('time.monotonic_ns', return_value=self.binding['deadline_monotonic_ns'] - 1):
                            self.assertEqual(operation.check(), 1)
                        self.assertEqual(operation.deadline_ns, self.binding['deadline_monotonic_ns'])
                        changed = dict(self.binding, operation_id='another-operation')
                        with self.assertRaisesRegex(helper.RotationError, 'differs from the admitted forwarded scope'):
                            helper._selected_preparation_runtime_v1(json.dumps(changed, sort_keys=True, separators=(',', ':')))

    def test_expiry_after_derivation_retains_archive_without_creating_draft_directories(self):
        helper = self.helpers['root']
        subject = A.make_subject(self.directory / 'subject')
        clock = {'now': self.binding['started_monotonic_ns'] + 1000000000}
        original = helper._derive
        def derive(*args, **kwargs):
            result = original(*args, **kwargs)
            clock['now'] = self.binding['deadline_monotonic_ns']
            return result
        with mock.patch('time.monotonic_ns', side_effect=lambda: clock['now']), mock.patch.object(helper, '_derive', side_effect=derive):
            with self.assertRaises(helper._OwnerOperationDeadlineError), selected(helper, self.raw):
                helper.prepare_canonical_draft(subject['repo'], subject['run'], subject['predecessor']['controller'],
                    'G0002', subject['owner_map'], subject['predecessor'], helper.calibration_contract_v1(),
                    _owner_operation_v1=self.raw)
        self.assertFalse((subject['run'] / 'state-generations').exists())
        refs = A.git(subject['repo'], 'for-each-ref', '--format=%(refname)').decode()
        self.assertIn('/state-archives/', refs)
        self.assertNotIn('/current-generations/', refs)

    def publication(self, tag, *, expire_after_cas=False, cleanup_failure=False):
        claim, helper = self.claims[tag], self.helpers[tag]
        subject = A.make_subject(self.directory / (tag + str(expire_after_cas) + str(cleanup_failure)))
        context = {'repo': subject['repo']}
        clock = {'now': self.binding['started_monotonic_ns'] + 1000000000}
        deadline = self.binding['deadline_monotonic_ns']
        calls = []
        class Observation(claim._NativePublicationInputs):
            def __init__(self):
                self.pending = False
                self.checkpoint = object()
                self.after_calls = 0
            def verified_ref_guards_v1(self): return {}
            def verify(self): pass
            def before_effect(self):
                self.pending = True
                if not expire_after_cas: clock['now'] = deadline
                return self.checkpoint
            def after_effect(self, checkpoint):
                if checkpoint is not self.checkpoint: raise AssertionError('checkpoint changed')
                self.after_calls += 1
                if cleanup_failure: raise RuntimeError('CONSTRUCTED_CHECKPOINT_RECONCILIATION_FAILED')
                self.pending = False
        observation = Observation()
        target = 'refs/implementaudit/d2-deadline/' + tag
        oid = A.git(subject['repo'], 'hash-object', '-w', '--stdin', data=b'retained D2 control object').decode().strip()
        def refs(repo, wanted):
            all_refs = dict(line.split(' ') for line in A.git(repo, 'for-each-ref', '--format=%(refname) %(objectname)').decode().splitlines())
            return {name: all_refs.get(name) for name in wanted}
        def process(repo, *args, input_bytes=None):
            calls.append(args)
            output = A.git(repo, *args, data=input_bytes)
            clock['now'] = deadline
            return type('GitResult', (), {'returncode': 0, 'stdout': output})()
        # Actual complete update_refs executes. Only single-process test routing
        # and native callback acquisition are nominated; Git CAS/readback is real.
        with contextlib.ExitStack() as stack:
            stack.enter_context(mock.patch('time.monotonic_ns', side_effect=lambda: clock['now']))
            stack.enter_context(mock.patch.object(claim, 'ref_path', return_value=None))
            stack.enter_context(mock.patch.object(claim, 'namespace_gate', side_effect=lambda _: contextlib.nullcontext()))
            stack.enter_context(mock.patch.object(claim, 'read_refs', side_effect=refs))
            stack.enter_context(mock.patch.object(claim, 'git_process', side_effect=process))
            with self.assertRaises(Exception) as caught, selected(helper, self.raw) as operation:
                token = claim._FORWARDED_OWNER_OPERATION_V1.set(operation)
                try:
                    claim.update_refs(context, {target: (oid, None)}, {}, observation=observation)
                finally:
                    claim._FORWARDED_OWNER_OPERATION_V1.reset(token)
            if cleanup_failure:
                self.assertIn('CHECKPOINT_RECONCILIATION_FAILED', str(caught.exception))
                self.assertIsInstance(caught.exception.__context__, helper._OwnerOperationDeadlineError)
            else:
                self.assertIsInstance(caught.exception, helper._OwnerOperationDeadlineError)
            self.assertEqual(len(calls), int(expire_after_cas))
            self.assertEqual(refs(subject['repo'], {target: None})[target], oid if expire_after_cas else None)
        self.assertEqual(observation.after_calls, 1)
        self.assertEqual(observation.pending, cleanup_failure)
        self.assertIsNone(claim._FORWARDED_OWNER_OPERATION_V1.get())
        self.assertIsNone(helper._OWNER_OPERATION_SCOPE_V1.get())

    def test_native_callback_expiry_vetoes_cas_and_pairs_actual_checkpoint_cleanup(self):
        for tag in self.claims:
            for cleanup_failure in (False, True):
                with self.subTest(source=tag, cleanup_failure=cleanup_failure):
                    self.publication(tag, cleanup_failure=cleanup_failure)

    def test_expiry_after_real_cas_keeps_landed_effect_without_success(self):
        for tag in self.claims:
            with self.subTest(source=tag):
                self.publication(tag, expire_after_cas=True)


if __name__ == '__main__':
    unittest.main()
