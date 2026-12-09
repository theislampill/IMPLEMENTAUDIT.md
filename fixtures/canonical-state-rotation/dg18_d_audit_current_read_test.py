#!/usr/bin/env python3
"""Actual owner controls for operation-local original14 current observations.

Every case creates a disposable real claim/rotation using the existing producer.
Adverses mutate retained files, refs or object bodies, or the private view itself;
they create no native observation, event, effect permission or acceptance award.
Each closed method runs in a fresh Linux process with raw peak accounting.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
import zlib

sys.dont_write_bytecode = True
PARSER = argparse.ArgumentParser(add_help=False)
PARSER.add_argument('--repo-root', required=True, type=Path)
PARSER.add_argument('--evidence-directory', type=Path)
PARSER.add_argument('--tokenizer-encoding', type=Path)
PARSER.add_argument('--isolated-child', action='store_true')
OPTIONS, UNIT_ARGS = PARSER.parse_known_args()
ROOT = OPTIONS.repo_root.resolve(strict=True)
HERE = ROOT / 'fixtures/canonical-state-rotation'
METHODS = (
    'test_actual_projection_matches_unchanged_public_route_owner',
    'test_current_read_requires_real_owner_and_closes_after_exit',
    'test_copied_mutated_foreign_thread_and_git_scope_views_refuse',
    'test_current_authorities_and_candidate_remain_fenced',
    'test_retained_owner_and_generation_files_remain_physical',
    'test_complete_history_ref_census_remains_live',
    'test_separate_read_reobserves_changed_archive_object_body',
    'test_stale_native_invalidation_cannot_mint_current_observation',
    'test_actual_default_bso_loader_mints_isolated_current_reads',
    'test_exact_custody_source_before_capture_and_during_read_refuses',
)
if OPTIONS.tokenizer_encoding is not None:
    os.environ['R0039_TOKENIZER_ENCODING'] = str(OPTIONS.tokenizer_encoding.resolve(strict=True))
if __name__ == '__main__' and not OPTIONS.isolated_child and not any(
        value.startswith('CurrentGenerationObservation.') for value in UNIT_ARGS):
    failed = 0
    for method in METHODS:
        argv = [sys.executable, '-B', str(Path(__file__).resolve()), '--repo-root', str(ROOT), '--isolated-child']
        if OPTIONS.evidence_directory is not None:
            argv += ['--evidence-directory', str(OPTIONS.evidence_directory)]
        if OPTIONS.tokenizer_encoding is not None:
            argv += ['--tokenizer-encoding', str(OPTIONS.tokenizer_encoding)]
        result = subprocess.run([*argv, 'CurrentGenerationObservation.' + method, '-v'], check=False, timeout=180)
        failed += result.returncode != 0
    print(json.dumps({'scope':'DG18_CURRENT_GENERATION_OBSERVATION_FRESH_PROCESSES_NO_PEAK_SUBTRACTION',
                      'methods':len(METHODS), 'failed_processes':failed}, sort_keys=True), flush=True)
    raise SystemExit(1 if failed else 0)


def pin(path):
    raw = path.read_bytes()
    return {'path':str(path), 'bytes':len(raw), 'sha256':hashlib.sha256(raw).hexdigest()}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


if OPTIONS.evidence_directory is not None:
    subjects = OPTIONS.evidence_directory / 'subjects'
    subjects.mkdir(parents=True, exist_ok=True)
    os.environ['R0039_CLAIM_EVIDENCE_DIR'] = str(subjects)
F = load('_dg18_current_observation_claim_fixture', HERE / 'claim_transaction_test.py')
F.BASE, F.POST = ROOT, ROOT / 'skills/implementaudit/scripts'


@unittest.skipUnless(sys.platform == 'linux',
                     'Constructed Linux owner/process controls; other platforms are not qualified')
class CurrentGenerationObservation(unittest.TestCase):
    def setUp(self):
        self.started, self.events = time.monotonic(), []
        self.sources = {name:pin(ROOT/name) for name in (
            'skills/implementaudit/scripts/claim-run-rotation.py',
            'skills/implementaudit/scripts/rotate-canonical-state.py',
            'skills/implementaudit/scripts/canonical_hot_projection.py',
            'skills/implementaudit/scripts/canonical_custody.py',
            'source-peers/native-runtime/skills/implementaudit/scripts/compaction-audit-pending.py',
            'source-peers/route-graph/skills/implementaudit/scripts/route-transaction.py',
            'fixtures/canonical-state-rotation/claim_transaction_test.py')}
        self.addCleanup(self.retain)
        self.case = F.RealHelperIntegration('runTest')
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.C, self.context, self.subject = self.case.owner, self.case.context, self.case.fixture
        self.rotation = self.case.rotate()
        self.assertEqual(self.rotation['status'], 'ROTATED')
        self.errors = (self.C.RotationError, self.C.CustodyError, OSError)

    def retain(self):
        import resource
        self.assertEqual({name:pin(ROOT/name) for name in self.sources}, self.sources)
        raw_peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        record = {'schema':'dg18.current-generation-observation-control.v1', 'method':self._testMethodName,
            'scope':'ACTUAL_CLAIM_ROTATION_CURRENTNESS_WITH_DECLARED_ADVERSE_MUTATIONS',
            'sources':self.sources, 'fixture':pin(Path(__file__)), 'events':self.events,
            'seconds':time.monotonic()-self.started, 'raw_peak_rss_kib':raw_peak,
            'source_unchanged':True, 'native_qualification':False, 'model_turns':0, 'acceptance_awards':0}
        print(json.dumps(record, sort_keys=True), flush=True)
        if OPTIONS.evidence_directory is not None:
            OPTIONS.evidence_directory.mkdir(parents=True, exist_ok=True)
            target = OPTIONS.evidence_directory / (self._testMethodName + '.json')
            self.assertFalse(target.exists())
            target.write_text(json.dumps(record, indent=2, sort_keys=True) + '\n')
        self.assertIs(type(raw_peak), int)
        self.assertGreater(raw_peak, 0)
        self.assertLessEqual(raw_peak, 65536, 'existing raw process memory ceiling')

    @contextlib.contextmanager
    def read(self):
        with self.C._CUSTODY.git_scope(self.context['repo'], self.C.fixed_git(), self.C.git_environment()):
            with self.C.current_generation_observation_v1(self.context) as view:
                yield view

    def snapshot(self):
        return {'refs':self.subject.git('for-each-ref', '--format=%(refname) %(objectname)'),
            'objects':self.subject.git('count-objects', '-v'),
            'files':{p.relative_to(self.subject.run_root).as_posix():
                [hashlib.sha256(p.read_bytes()).hexdigest(), stat.S_IMODE(p.stat().st_mode)]
                for p in self.subject.run_root.rglob('*') if p.is_file() and not p.is_symlink()}}

    def test_exact_custody_source_before_capture_and_during_read_refuses(self):
        # Reuse the actual already-loaded projection and custody modules, which
        # previously allowed changed physical custody to be captured later.
        self.assertIs(self.C.projection_helper(), self.case.helper)
        path = self.subject.scripts / 'canonical_custody.py'
        original, before = path.read_bytes(), self.snapshot()

        def before_capture():
            with self.read() as view:
                view.current_controller_bytes_v1()

        try:
            path.write_bytes(original + b'\n# declared pre-capture custody drift\n')
            self.refuses(before_capture)
        finally:
            path.write_bytes(original)
        self.assertEqual(self.snapshot(), before)

        def while_held():
            with self.read() as view:
                path.write_bytes(original + b'\n# declared held custody drift\n')
                view.verify_v1()

        try:
            self.refuses(while_held)
        finally:
            path.write_bytes(original)
        self.assertEqual(self.snapshot(), before)
        with self.read() as view:
            self.assertEqual(view.joined_generation_v1()['receipt_token'], self.rotation['receipt_token'])
        self.events.append({'already_loaded_projection':True, 'before_capture_refused':True,
                            'during_held_read_refused':True, 'restored_actual_read_succeeded':True})

    def refuses(self, operation, *, no_effect=False):
        before = self.snapshot() if no_effect else None
        with self.assertRaises(self.errors) as caught:
            operation()
        if no_effect:
            self.assertEqual(self.snapshot(), before)
        self.events.append({'refusal':str(caught.exception), 'no_effect_checked':no_effect})

    @contextlib.contextmanager
    def changed_ref(self, ref, oid, replacement=None):
        if replacement is None:
            self.subject.git('update-ref', '-d', ref, oid)
        else:
            self.subject.git('update-ref', ref, replacement, oid)
        try:
            yield
        finally:
            self.subject.git('update-ref', ref, oid)

    def test_actual_projection_matches_unchanged_public_route_owner(self):
        route_sources = ROOT / 'source-peers/route-graph/skills/implementaudit/scripts'
        for name in ('route-transaction.py', 'route_request_policy.py'):
            target = self.subject.scripts / name
            if target.exists():
                self.assertEqual(target.read_bytes(), (route_sources/name).read_bytes())
            else:
                shutil.copy2(route_sources/name, target)
        route = load('_dg18_current_projection_actual_route', self.subject.scripts/'route-transaction.py')
        expected = route.current_controller(self.context['repo'], self.context['controller'])
        expected_join = self.C.require_current_generation_join_v1(self.context)
        before = self.snapshot()
        original = self.C.require_current_generation_join_v1
        with mock.patch.object(self.C, 'require_current_generation_join_v1', wraps=original) as calls:
            with self.read() as first:
                self.assertEqual(json.loads(first.current_controller_bytes_v1()), expected)
                self.assertEqual(first.joined_generation_v1(), expected_join)
                detached = first.joined_generation_v1()
                detached['pointer']['exact_next_action'] = 'caller copy has no authority'
                self.assertEqual(first.joined_generation_v1(), expected_join)
                with self.read() as second:
                    self.assertIsNot(first, second)
                    self.assertEqual(json.loads(second.current_controller_bytes_v1()), expected)
                    self.assertEqual(second.joined_generation_v1(), expected_join)
                first.verify_v1()
            self.assertEqual(calls.call_count, 2)
        self.assertEqual(self.snapshot(), before)
        self.events.append({'unchanged_public_route_projection_equal':True, 'joined_pair_equal':True,
                            'fresh_complete_owner_joins':2, 'no_file_ref_or_object_effect':True})

    def test_current_read_requires_real_owner_and_closes_after_exit(self):
        self.refuses(lambda: self.C.current_generation_observation_v1(self.context).__enter__(), no_effect=True)
        with self.C._CUSTODY.git_scope(self.context['repo'], self.C.fixed_git(), self.C.git_environment()):
            wrong = dict(self.context, claim_id='foreign-owner')
            self.refuses(lambda: self.C.current_generation_observation_v1(wrong).__enter__(), no_effect=True)
            self.refuses(lambda: self.C.require_current_generation_join_v1(self.context, _current_read={}), no_effect=True)
            self.refuses(lambda: self.C._CurrentGenerationReadV1(object(), self.context, None, None), no_effect=True)
            with self.C.current_generation_observation_v1(self.context) as view:
                self.assertIs(self.C._checked_current_generation_read_v1(view, self.context), view)
            self.refuses(view.verify_v1, no_effect=True)
            self.refuses(view.joined_generation_v1, no_effect=True)
            self.refuses(view.current_controller_bytes_v1, no_effect=True)

    def test_copied_mutated_foreign_thread_and_git_scope_views_refuse(self):
        foreign = load('_dg18_foreign_current_owner', self.subject.scripts/'claim-run-rotation.py')
        with self.read() as view:
            self.refuses(copy.copy(view).verify_v1)
            with self.assertRaisesRegex(foreign.RotationError, 'foreign to its fixed owner'):
                foreign._checked_current_generation_read_v1(view, self.context)
            changed = view._guards
            view._guards = dict(changed, HEAD='f'*40)
            try:
                self.refuses(view.verify_v1)
                self.refuses(view.current_controller_bytes_v1)
            finally:
                view._guards = changed
            errors = []
            def elsewhere():
                try:
                    view.verify_v1()
                except BaseException as exc:
                    errors.append(exc)
            thread = threading.Thread(target=elsewhere)
            thread.start(); thread.join(5)
            self.assertFalse(thread.is_alive())
            self.assertEqual(len(errors), 1)
            self.assertIsInstance(errors[0], self.C.RotationError)
            token = self.C._CUSTODY._GIT_SCOPE.set(None)
            try:
                self.refuses(view.verify_v1)
            finally:
                self.C._CUSTODY._GIT_SCOPE.reset(token)
            view.verify_v1()
        self.events.append({'copied_foreign_module_thread_and_git_scope_refused':True})

    def test_current_authorities_and_candidate_remain_fenced(self):
        with self.read() as view:
            observed = self.C.authorities(self.context)
            for role in ('controller', 'pointer', 'marker', 'invalidation'):
                with self.changed_ref(self.context[role+'_ref'], observed[role]):
                    self.refuses(view.verify_v1, no_effect=True)
            changed = self.subject.git('-c','user.name=fixture','-c','user.email=fixture@example.invalid',
                'commit-tree', self.subject.tree, '-p', self.subject.head, input_bytes=b'changed candidate\n')
            with self.changed_ref('HEAD', self.subject.head, changed):
                self.refuses(view.verify_v1, no_effect=True)
            view.verify_v1()

    def test_retained_owner_and_generation_files_remain_physical(self):
        joined = self.C.require_current_generation_join_v1(self.context)
        paths = [self.subject.scripts/'claim-run-rotation.py',
                 Path(joined['state_path']), Path(joined['state_path']).parent/'generation-manifest.json']
        for path in paths:
            original, mode = path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
            try:
                with self.assertRaises(self.errors):
                    with self.read() as view:
                        path.chmod(0o600)
                        path.write_bytes(original+b'changed during live owner read\n')
                        self.refuses(view.joined_generation_v1)
            finally:
                path.write_bytes(original); path.chmod(mode)
            self.events.append({'retained_file_mutation_refused':str(path.relative_to(self.subject.repo))})

    def test_complete_history_ref_census_remains_live(self):
        with self.read() as view:
            ordinary = set(self.C.owner_guards(self.context, self.C.authorities(self.context)))
            history = {ref:oid for ref,oid in view._guards.items()
                       if ref not in ordinary and ref != 'HEAD' and '/state-archives/' in ref}
            self.assertTrue(any('/objects/' in ref for ref in history))
            self.assertTrue(any('/epochs/' in ref for ref in history))
            for ref,oid in history.items():
                with self.changed_ref(ref, oid):
                    self.refuses(view.verify_v1, no_effect=True)
            view.verify_v1()
        self.events.append({'all_captured_history_ref_omissions_refused':len(history)})

    def test_separate_read_reobserves_changed_archive_object_body(self):
        with self.read() as first:
            joined = first.joined_generation_v1()
        record, _ = self.C.read_epoch(self.context, joined['pointer']['continuity_epoch'])
        prepared = record['prepared']
        manifest = self.C.projection_helper().verify_canonical_archive(self.context['repo'],
            self.context['controller'], prepared['archive_ref'], prepared['archive_manifest_sha256'])
        member = next(row for row in manifest['entries'] if row['role']=='EVIDENCE')
        oid = member['blob_oid']
        path = self.subject.repo/'.git/objects'/oid[:2]/oid[2:]
        original, mode = path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
        header, body = zlib.decompress(original).split(b'\0',1)
        path.chmod(0o600)
        path.write_bytes(zlib.compress(header+b'\0'+body[:-1]+bytes([body[-1]^1])))
        path.chmod(mode)
        try:
            before = self.snapshot()
            with self.assertRaises(self.errors + (self.C.projection_helper().RotationError,)):
                with self.read():
                    self.fail('later current read reused an earlier archive observation')
            self.assertEqual(self.snapshot(), before)
        finally:
            path.chmod(0o600); path.write_bytes(original); path.chmod(mode)
        with self.read() as final:
            self.assertEqual(final.joined_generation_v1(), joined)
        self.events.append({'fresh_object_body_checked_on_separate_current_read':True,
                            'no_file_ref_or_object_effect_after_fault':True})

    def test_stale_native_invalidation_cannot_mint_current_observation(self):
        pending = self.subject.claim('--invalidate-continuity', self.context['controller'],
            '--boundary','new-session','--event','constructed-post-current-boundary')
        self.assertEqual(pending.returncode, 0, pending.stderr.decode())
        evidence = self.C.native_resume_source(self.context)
        self.assertNotEqual(evidence['joined']['pointer']['invalidation_oid'], evidence['observed']['invalidation'])
        before = self.snapshot()
        with self.assertRaisesRegex(self.C.RotationError, 'stale after a newer boundary'):
            with self.read():
                self.fail('historical immutable JOIN became currentness authority')
        self.assertEqual(self.snapshot(), before)
        self.events.append({'historical_native_pending_evidence_still_readable':True,
                            'same_evidence_refused_as_currentness':True, 'no_effect_after_refusal':True})

    def test_actual_default_bso_loader_mints_isolated_current_reads(self):
        helper_path = ROOT/'source-peers/native-runtime/skills/implementaudit/scripts/bounded_source_owner.py'
        source_path = ROOT/'source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py'
        helper = load('_dg18_current_actual_bso', helper_path)
        source = load('_dg18_current_actual_source_owner', source_path)
        selected = pin(self.subject.scripts/'claim-run-rotation.py')
        first = helper.load_live_claim_v1(selected, source._np_read_pin)
        second = helper.load_live_claim_v1(selected, source._np_read_pin)
        self.assertEqual(first.__name__, second.__name__)
        self.assertNotIn(first.__name__, sys.modules)
        self.assertIsNot(first.__dict__, second.__dict__)
        self.assertIsNot(first._CurrentGenerationReadV1, second._CurrentGenerationReadV1)
        context = first.discover(self.context['controller'])
        self.assertEqual(context, self.context)
        before = self.snapshot()
        with first._CUSTODY.git_scope(context['repo'], first.fixed_git(), first.git_environment()):
            with first.current_generation_observation_v1(context) as opening:
                projection = opening.current_controller_bytes_v1()
                self.assertEqual(opening.joined_generation_v1()['receipt_token'], self.rotation['receipt_token'])
                with self.assertRaises(second.RotationError):
                    second._checked_current_generation_read_v1(opening, context)
                with second.current_generation_observation_v1(context) as closing:
                    self.assertEqual(closing.current_controller_bytes_v1(), projection)
                    with self.assertRaises(first.RotationError):
                        first._checked_current_generation_read_v1(closing, context)
                opening.verify_v1()
            with self.assertRaises(first.RotationError):
                opening.current_controller_bytes_v1()
        self.assertEqual(self.snapshot(), before)
        self.events.append({'actual_default_loader':pin(helper_path), 'actual_pin_reader_owner':pin(source_path),
            'unregistered_same_name_instances_distinct':True, 'fresh_complete_current_reads':2,
            'foreign_live_instance_refused_in_both_directions':True, 'no_file_ref_or_object_effect':True})


if __name__ == '__main__':
    assert set(unittest.defaultTestLoader.getTestCaseNames(CurrentGenerationObservation)) == set(METHODS)
    unittest.main(argv=[sys.argv[0], *UNIT_ARGS], verbosity=2)
