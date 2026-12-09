#!/usr/bin/env python3
"""Actual writer-retention controls for fresh, independently owned ref censuses.

Real CLAIM publication, Git objects/refs, archive and tokenizer owners execute.
The reused full-OR preparation explicitly constructs its historical native input
and lease; it earns no native qualification. Adverse return, scope and source
changes are named fixture seams. Each method has its own Linux process and raw
peak ceiling; no process peak or helper/window cost is subtracted.
"""
from __future__ import annotations

import argparse
import contextlib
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
    'test_actual_writer_keeps_six_distinct_retention_fences_and_five_cas_boundaries',
    'test_full_or_companion_repeats_all_old_object_and_token_reads',
    'test_strict_companion_and_final_owner_ref_fence_refuse_without_effect',
    'test_actual_ref_blob_source_and_scope_failures_close_each_read',
)
if __name__ == '__main__' and not OPTIONS.isolated_child and not any(
        value.startswith('WriterRetentionRefs.') for value in UNIT_ARGS):
    failed = 0
    for method in METHODS:
        argv = [sys.executable, '-B', str(Path(__file__).resolve()),
                '--repo-root', str(ROOT), '--isolated-child']
        if OPTIONS.evidence_directory is not None:
            argv += ['--evidence-directory', str(OPTIONS.evidence_directory)]
        if OPTIONS.tokenizer_encoding is not None:
            argv += ['--tokenizer-encoding', str(OPTIONS.tokenizer_encoding)]
        child = subprocess.run([*argv, 'WriterRetentionRefs.' + method, '-v'],
                               check=False, timeout=240)
        failed += child.returncode != 0
    print(json.dumps({'scope': 'DG18_WRITER_RETENTION_REF_FRESH_PROCESSES_NO_PEAK_SUBTRACTION',
                      'methods': len(METHODS), 'failed_processes': failed}, sort_keys=True), flush=True)
    raise SystemExit(1 if failed else 0)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(path):
    raw = Path(path).read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': sha(raw)}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


sys.path.insert(0, str(HERE))
if OPTIONS.evidence_directory is not None:
    subjects = OPTIONS.evidence_directory / 'subjects'
    subjects.mkdir(parents=True, exist_ok=True)
    os.environ['R0039_CLAIM_EVIDENCE_DIR'] = str(subjects)
F = load('_dg18_writer_retention_actual_fixture', HERE / 'claim_transaction_test.py')
F.BASE, F.POST = ROOT, ROOT / 'skills/implementaudit/scripts'


@unittest.skipUnless(sys.platform == 'linux', 'Actual Linux raw-KiB controls; other hosts are not qualified')
class WriterRetentionRefs(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='dg18-writer-retention-')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.events = []
        self.sources = {name: pin(ROOT / name) for name in (
            'skills/implementaudit/scripts/claim-run-rotation.py',
            'skills/implementaudit/scripts/claim-run.sh',
            'skills/implementaudit/scripts/rotate-canonical-state.py',
            'skills/implementaudit/scripts/canonical_hot_projection.py',
            'skills/implementaudit/scripts/canonical_rotation_inputs.py',
            'skills/implementaudit/scripts/canonical_custody.py')}
        self.dependencies = {name: pin(ROOT / name) for name in (
            'fixtures/canonical-state-rotation/claim_transaction_test.py',
            'fixtures/canonical-state-rotation/dg18_token_count_companion_test.py',
            'fixtures/canonical-state-rotation/protected_projection_v2_test.py',
            'fixtures/canonical-state-rotation/archive_v2_test.py',
            'fixtures/canonical-state-rotation/token_admission_test.py',
            'fixtures/canonical-state-rotation/native_or_rotation_test.py',
            'fixtures/canonical-state-rotation/native_input_adapter_test.py',
            'fixtures/canonical-state-rotation/v2/source.json',
            'fixtures/controller-initialization/author_checkpoint.py')}
        self.addCleanup(self.retain)

    def retain(self):
        import resource
        unchanged = {name: pin(ROOT / name) for name in self.sources} == self.sources
        dependencies_unchanged = {name: pin(ROOT / name) for name in self.dependencies} == self.dependencies
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        record = {'schema': 'dg18.writer-retention-ref-control.v1', 'method': self._testMethodName,
                  'scope': 'ACTUAL_PUBLICATION_RETENTION_OBJECTS_REFS_AND_TOKENIZER_WITH_DECLARED_ADVERSES',
                  'sources': self.sources, 'dependencies': self.dependencies,
                  'source_unchanged': unchanged, 'dependencies_unchanged': dependencies_unchanged,
                  'fixture': pin(Path(__file__)), 'events': self.events,
                  'raw_peak_rss_kib': peak, 'raw_peak_without_subtraction': True,
                  'native_qualification': False, 'model_turns': 0, 'acceptance_awards': 0}
        print(json.dumps(record, sort_keys=True), flush=True)
        if OPTIONS.evidence_directory is not None:
            target = OPTIONS.evidence_directory / (self._testMethodName + '.json')
            self.assertFalse(target.exists())
            target.write_text(json.dumps(record, sort_keys=True, indent=2) + '\n')
        self.assertTrue(unchanged and dependencies_unchanged)
        self.assertIs(type(peak), int)
        self.assertGreater(peak, 0)
        self.assertLessEqual(peak, 65536)

    def case(self):
        self.real = F.RealHelperIntegration('runTest')
        self.real.setUp()
        self.addCleanup(self.real.doCleanups)
        self.C, self.H = self.real.owner, self.real.helper
        self.context, self.subject = self.real.context, self.real.fixture
        self.errors = (self.C.RotationError, self.C.CustodyError, self.H.RotationError, OSError)

    def published(self):
        self.case()
        result = self.real.rotate()
        self.assertEqual(result['status'], 'ROTATED')
        with self.C._CUSTODY.git_scope(self.subject.repo, self.C.fixed_git(), self.C.git_environment()):
            joined = self.C.require_current_generation_join_v1(self.context)
            record, oid = self.C.read_epoch(self.context, joined['pointer']['continuity_epoch'], require_rotation=True)
        self.assertEqual(joined['receipt_token'], result['receipt_token'])
        self.assertEqual(oid, joined['epoch_oid'])
        self.prepared = record['prepared']
        return result

    def snapshot(self):
        return {'refs': self.subject.git('for-each-ref', '--format=%(refname) %(objectname)'),
                'objects': self.subject.git('count-objects', '-v'),
                'files': {path.relative_to(self.subject.run_root).as_posix():
                          [sha(path.read_bytes()), stat.S_IMODE(path.stat().st_mode)]
                          for path in self.subject.run_root.rglob('*')
                          if path.is_file() and not path.is_symlink()}}

    def read(self):
        return self.C.archive_retention_guards(self.context, self.prepared)

    def closed(self):
        self.assertIsNone(self.C._CURRENT_JOIN_REF_SCOPE_V1.get())
        self.assertIsNone(self.H._GENERATION_REF_SCOPE_V1.get())
        self.assertIsNone(self.C._CUSTODY._GIT_SCOPE.get())

    def refused(self, operation, label, regex=None):
        before = self.snapshot()
        with self.assertRaisesRegex(self.errors, regex or '.') as caught:
            operation()
        self.assertEqual(self.snapshot(), before)
        self.closed()
        self.events.append({'control': label, 'actual_refusal': str(caught.exception),
                            'no_file_ref_or_object_effect': True})

    @contextlib.contextmanager
    def changed_blob(self, oid):
        path = self.subject.repo / '.git/objects' / oid[:2] / oid[2:]
        raw, mode = path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
        header, body = zlib.decompress(raw).split(b'\0', 1)
        changed = zlib.compress(header + b'\0' + body[:-1] + bytes([body[-1] ^ 1]))
        path.chmod(0o600)
        path.write_bytes(changed)
        path.chmod(mode)
        try:
            yield {'object_oid': oid, 'before_sha256': sha(raw), 'changed_sha256': sha(changed)}
        finally:
            path.chmod(0o600)
            path.write_bytes(raw)
            path.chmod(mode)

    def test_actual_writer_keeps_six_distinct_retention_fences_and_five_cas_boundaries(self):
        self.case()
        C, H = self.C, self.H
        active, calls, selections, rcs_selections, populations, transactions = [], [], [], [], [], []
        archive, census, rcs, update = C.archive_retention_guards, C._current_join_ref_census_v1, H._generation_refs_v1, C.update_refs

        def retention(context, prepared):
            number = len(calls) + 1
            caller = sys._getframe(1).f_code.co_name
            active.append(number)
            try:
                result = archive(context, prepared)
            finally:
                active.pop()
            self.assertIsNone(C._CURRENT_JOIN_REF_SCOPE_V1.get())
            self.assertIsNone(H._GENERATION_REF_SCOPE_V1.get())
            calls.append({'number': number, 'caller': caller, 'guards': result})
            return result

        def owner_refs(repo, names):
            if active:
                selected = C._CURRENT_JOIN_REF_SCOPE_V1.get()
                self.assertIsNotNone(selected)
                selections.append(selected)
                self.assertEqual(repo, self.subject.repo)
                populations.append({'fence': active[-1], 'owner': 'CLAIM', 'names': list(names)})
            return census(repo, names)

        def archive_refs(repo, names, selected):
            if active:
                if not any(selected is old for old in rcs_selections):
                    rcs_selections.append(selected)
                populations.append({'fence': active[-1], 'owner': 'RCS', 'names': list(names)})
            return rcs(repo, names, selected)

        def cas(context, updates, guards, **kwargs):
            self.assertFalse(active)
            self.assertIsNone(C._CURRENT_JOIN_REF_SCOPE_V1.get())
            self.assertIsNone(H._GENERATION_REF_SCOPE_V1.get())
            self.assertTrue(calls)
            self.assertTrue(all(guards.get(name) == oid for name, oid in calls[-1]['guards'].items()))
            result = update(context, updates, guards, **kwargs)
            transactions.append({'after_retention_fence': len(calls), 'updates': updates, 'guards': guards})
            return result

        with mock.patch.object(C, 'archive_retention_guards', retention), \
             mock.patch.object(C, '_current_join_ref_census_v1', owner_refs), \
             mock.patch.object(H, '_generation_refs_v1', archive_refs), \
             mock.patch.object(C, 'update_refs', cas):
            result = self.real.rotate()
        self.assertEqual(result['status'], 'ROTATED')
        self.assertEqual([row['caller'] for row in calls],
                         ['validate_prepared', 'allocate_epoch'] + ['transition_guards'] * 4)
        self.assertEqual([row['after_retention_fence'] for row in transactions], [2, 3, 4, 5, 6])
        self.assertEqual(len(selections), 6)
        self.assertEqual(len({id(selected) for selected in selections}), 6)
        self.assertEqual(len(rcs_selections), 6)
        self.assertTrue(all(selected[3].fd is None and selected[3].directory.closed for selected in selections))
        self.assertEqual([len([row for row in populations if row['fence'] == number and row['owner'] == 'RCS'])
                          for number in range(1, 7)], [3] * 6)
        self.closed()
        before = self.snapshot()
        joined = C.require_current_generation_join_v1(self.context)
        self.assertEqual(joined['receipt_token'], result['receipt_token'])
        self.assertEqual(self.snapshot(), before)
        self.events.append({'actual_byte_policy_writer': True, 'native_window_not_measured': True,
                            'result': result, 'six_fresh_retention_calls': calls,
                            'five_actual_expected_old_transactions': transactions, 'ref_populations': populations,
                            'six_distinct_claim_and_rcs_scopes_closed': True})

    def test_full_or_companion_repeats_all_old_object_and_token_reads(self):
        T = load('_dg18_writer_retention_token_fixture', HERE / 'dg18_token_count_companion_test.py')
        try:
            subject, prepared, _, _ = T.TokenCountCompanion.generation(self)
        except unittest.SkipTest as exc:
            self.fail('required real tokenizer dependency is unavailable: ' + str(exc))
        H = T.M
        before = T.TokenCountCompanion.snapshot(subject)
        arguments = (subject['repo'], prepared['controller'], prepared['archive_ref'], prepared['archive_manifest_sha256'])
        with T.TokenCountCompanion.observe(self) as baseline, \
             mock.patch.object(H, '_generation_refs_v1', side_effect=AssertionError('old public archive path must be unchanged')):
            expected = H.archive_retention_guards(*arguments)
        selections, populations, reads = [], [], []
        actual = H._generation_refs_v1

        def observed(repo, names, selected):
            if not any(selected is old for old in selections):
                selections.append(selected)
            populations.append(list(names))
            return actual(repo, names, selected)

        for _ in range(2):
            start = len(populations)
            with T.TokenCountCompanion.observe(self) as observation, \
                 mock.patch.object(H, '_generation_refs_v1', observed):
                result = H.read_archive_retention_for_publication_v1(*arguments)
            self.assertEqual(result, expected)
            self.assertEqual(observation, baseline)
            self.assertEqual([len(row['counts']) for row in observation['counts']], [2])
            self.assertEqual(observation['derivations'], [])
            self.assertEqual(observation['equivalence_calls'], 0)
            self.assertGreater(len(observation['fresh_blobs']), 0)
            self.assertEqual(len(populations[start:]), 3)
            self.assertEqual(populations[start + 1], [])
            self.assertIsNone(H._GENERATION_REF_SCOPE_V1.get())
            self.assertIsNone(H._CUSTODY._GIT_SCOPE.get())
            reads.append({'observation': observation, 'ref_populations': populations[start:]})
        self.assertEqual(len(selections), 2)
        self.assertIsNot(selections[0], selections[1])
        self.assertEqual(T.TokenCountCompanion.snapshot(subject), before)
        self.events.append({'declared_constructed_historical_native_input_and_lease': True,
                            'old_public_result': expected, 'old_public_read': baseline,
                            'two_independent_complete_reads': reads, 'all_old_object_and_token_reads_equal': True,
                            'no_effect_and_no_cross_call_scope': True})

    def test_strict_companion_and_final_owner_ref_fence_refuse_without_effect(self):
        self.published()
        C, H = self.C, self.H
        expected = self.read()
        before = self.snapshot()
        reader = H.read_archive_retention_for_publication_v1
        with mock.patch.object(H, 'read_archive_retention_for_publication_v1', None):
            self.refused(self.read, 'missing fixed companion; no old public fallback', 'lacks the publication retention companion')
        bad = [None, [], {}, {'foreign': '0' * 40},
               dict(expected, **{self.prepared['archive_ref']: '0' * 40}),
               dict(expected, **{'refs/heads/foreign': self.prepared['archive_manifest_oid']})]
        for index, value in enumerate(bad):
            with mock.patch.object(H, 'read_archive_retention_for_publication_v1', return_value=value):
                self.refused(self.read, 'explicit malformed helper return ' + str(index), 'retention census')
        member = next(name for name in expected if '/objects/' in name)
        old = expected[member]
        changed_state = []

        def drift(*args):
            answer = reader(*args)
            self.subject.git('update-ref', '-d', member, old)
            changed_state.append(self.snapshot())
            return answer

        try:
            with mock.patch.object(H, 'read_archive_retention_for_publication_v1', drift):
                with self.assertRaises(self.errors) as caught:
                    self.read()
            self.assertEqual(len(changed_state), 1)
            self.assertEqual(self.snapshot(), changed_state[0])
            self.closed()
            self.events.append({'control': 'actual ref deleted after complete RCS read before fresh CLAIM census',
                                'ref': member, 'actual_refusal': str(caught.exception),
                                'no_product_effect_after_explicit_mutation': True})
        finally:
            self.subject.git('update-ref', member, old, '0' * 40)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.read(), expected)

    def test_actual_ref_blob_source_and_scope_failures_close_each_read(self):
        self.published()
        C, H = self.C, self.H
        expected = self.read()
        before = self.snapshot()
        root = self.prepared['archive_ref']
        member = next(name for name in expected if '/objects/' in name)
        for name in (root, member):
            old = expected[name]
            self.subject.git('update-ref', '-d', name, old)
            try:
                self.refused(self.read, 'actual required ref deleted between complete reads: ' + name)
            finally:
                self.subject.git('update-ref', name, old, '0' * 40)
        for oid in dict.fromkeys((expected[root], expected[member])):
            with self.changed_blob(oid) as change:
                self.refused(self.read, 'actual immutable Git object body changed: ' + oid)
                self.events.append({'declared_object_mutation': change})
        self.assertEqual(self.snapshot(), before)
        custody = self.subject.scripts / 'canonical_custody.py'
        original, mode = custody.read_bytes(), stat.S_IMODE(custody.stat().st_mode)
        custody.chmod(0o644)
        custody.write_bytes(original + b'\n# constructed pre-capture source drift\n')
        custody.chmod(mode)
        try:
            self.refused(self.read, 'actual admitted custody source changed before new reader entry', 'custody source differs')
        finally:
            custody.chmod(0o644)
            custody.write_bytes(original)
            custody.chmod(mode)
        actual = H.read_archive_retention_for_publication_v1
        held = []

        def source_drift(*args):
            selection = C._CURRENT_JOIN_REF_SCOPE_V1.get()
            self.assertIsNotNone(selection)
            held.append(selection[3])
            answer = actual(*args)
            custody.chmod(0o644)
            custody.write_bytes(original + b'\n# constructed held source drift\n')
            custody.chmod(mode)
            return answer

        try:
            with mock.patch.object(H, 'read_archive_retention_for_publication_v1', source_drift):
                self.refused(self.read, 'actual held custody source changed during standalone retention')
        finally:
            custody.chmod(0o644)
            custody.write_bytes(original)
            custody.chmod(mode)
        self.assertTrue(held and all(item.fd is None and item.directory.closed for item in held))
        with mock.patch.object(H, 'read_archive_retention_for_publication_v1', side_effect=H.RotationError('declared helper exception')):
            self.refused(self.read, 'helper exception cannot leave a selected owner scope', 'declared helper exception')
        actual_census = H._generation_refs_v1
        changed = []

        def foreign_scope(repo, names, selected):
            if names and not changed:
                token = H._GENERATION_REF_SCOPE_V1.set(None)
                try:
                    changed.append(True)
                    return actual_census(repo, names, selected)
                finally:
                    H._GENERATION_REF_SCOPE_V1.reset(token)
            return actual_census(repo, names, selected)

        with mock.patch.object(H, '_generation_refs_v1', foreign_scope):
            self.refused(self.read, 'explicit private RCS selection mismatch refuses before any fallback', 'escaped its actual generation custody')
        self.assertEqual(changed, [True])
        self.closed()
        self.assertEqual(self.read(), expected)
        self.assertEqual(self.snapshot(), before)
        self.events.append({'fresh_restored_read_passed': True, 'all_scope_and_held_source_handles_closed': True})


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0], *UNIT_ARGS])
