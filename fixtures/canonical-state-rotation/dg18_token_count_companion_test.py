#!/usr/bin/env python3
"""Real token/archive controls for one invocation's exact four-component census.

The existing native-OR fixture supplies explicitly constructed historical input
and a constructed lease. Actual Git, archives, projection/equivalence owners and
the pinned real tokenizer execute. No native event, authority or award is earned.
Each method uses a fresh Linux process and retains raw peak memory.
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
    'test_actual_four_component_count_repeats_and_default_ancestor_paths_match',
    'test_changed_later_tokenizer_object_still_refuses',
    'test_private_output_binding_types_and_population_refuse',
    'test_prepared_and_rehashed_native_input_refuse_without_output_or_effect',
    'test_retention_drift_and_later_immutable_read_refuse',
    'test_byte_and_token_only_calibrations_keep_the_existing_path',
)
if __name__ == '__main__' and not OPTIONS.isolated_child and not any(
        value.startswith('TokenCountCompanion.') for value in UNIT_ARGS):
    failed = 0
    for method in METHODS:
        argv = [sys.executable, '-B', str(Path(__file__).resolve()), '--repo-root', str(ROOT), '--isolated-child']
        if OPTIONS.evidence_directory is not None:
            argv += ['--evidence-directory', str(OPTIONS.evidence_directory)]
        if OPTIONS.tokenizer_encoding is not None:
            argv += ['--tokenizer-encoding', str(OPTIONS.tokenizer_encoding)]
        child = subprocess.run([*argv, 'TokenCountCompanion.' + method, '-v'], check=False, timeout=240)
        failed += child.returncode != 0
    print(json.dumps({'scope': 'DG18_TOKEN_COUNT_COMPANION_FRESH_PROCESSES_NO_PEAK_SUBTRACTION',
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
N = load('native_or_rotation_test', HERE / 'native_or_rotation_test.py')
M = A.M


@unittest.skipUnless(sys.platform == 'linux',
                     'Constructed Linux raw-KiB controls; other platforms are not qualified')
class TokenCountCompanion(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='dg18-token-companion-')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.events = []
        self.inputs = {name: pin(ROOT / 'skills/implementaudit/scripts' / name) for name in (
            'rotate-canonical-state.py', 'canonical_hot_projection.py',
            'canonical_rotation_inputs.py', 'canonical_custody.py')}
        self.dependencies = {name: pin(HERE / name) for name in (
            'archive_v2_test.py', 'protected_projection_v2_test.py', 'token_admission_test.py',
            'native_or_rotation_test.py', 'native_input_adapter_test.py', 'claim_transaction_test.py')}
        self.addCleanup(self.retain)

    def retain(self):
        unchanged = {name: pin(ROOT / 'skills/implementaudit/scripts' / name) for name in self.inputs} == self.inputs
        dependencies_unchanged = {name: pin(HERE / name) for name in self.dependencies} == self.dependencies
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        record = {'schema': 'dg18.same-read-token-count-control.v1', 'method': self._testMethodName,
                  'scope': 'ACTUAL_ARCHIVE_TOKENIZER_PROJECTION_AND_GIT_WITH_CONSTRUCTED_HISTORICAL_INPUT',
                  'sources': self.inputs, 'fixture': pin(Path(__file__)), 'dependencies': self.dependencies,
                  'source_unchanged': unchanged, 'dependencies_unchanged': dependencies_unchanged,
                  'events': self.events, 'raw_peak_rss_kib': peak, 'raw_peak_without_subtraction': True,
                  'native_qualification': False, 'model_turns': 0, 'acceptance_awards': 0}
        print(json.dumps(record, sort_keys=True), flush=True)
        if OPTIONS.evidence_directory is not None:
            OPTIONS.evidence_directory.mkdir(parents=True, exist_ok=True)
            target = OPTIONS.evidence_directory / (self._testMethodName + '.json')
            self.assertFalse(target.exists())
            target.write_text(json.dumps(record, sort_keys=True, indent=2) + '\n')
        self.assertTrue(unchanged and dependencies_unchanged)
        self.assertIs(type(peak), int)
        self.assertGreater(peak, 0)
        self.assertLessEqual(peak, 65536)

    def generation(self, calibration='full-or'):
        if calibration == 'full-or':
            case = N.NativeOrRotation('runTest')
            case.setUp()
            self.addCleanup(case.doCleanups)
            subject = case.subject()
            with case.observation(subject) as (lease, _):
                prepared = case.prepare(subject, lease)
            # The historical reader receives the original frozen preparation;
            # expiry of this explicitly constructed lease supplies no new grant.
            case.clock.return_value += 60000000000
        elif calibration == 'token':
            case = N.token_fixture.TokenAdmission('runTest')
            case.setUp()
            self.addCleanup(case.doCleanups)
            subject = case.subject('q ' * 38000)
            prepared = case.prepare(subject)
        else:
            self.assertEqual(calibration, 'byte')
            subject = A.make_subject(self.base / 'byte-repo')
            prepared = A.prepare(subject)
        transition = A.transition(subject, prepared)
        final = M.finalize_canonical_projection(subject['repo'], subject['run'], prepared, transition)
        return subject, prepared, final['pointer'], transition

    @staticmethod
    def snapshot(subject):
        return {'files': {path.relative_to(subject['run']).as_posix():
                    {'sha256': sha(path.read_bytes()), 'mode': stat.S_IMODE(path.stat().st_mode)}
                    for path in subject['run'].rglob('*') if path.is_file() and not path.is_symlink()},
                'refs': A.git(subject['repo'], 'for-each-ref', '--format=%(refname) %(objectname)').decode(),
                'objects': A.git(subject['repo'], 'count-objects', '-v').decode()}

    def read(self, subject, pointer):
        return M.read_canonical_generation_with_retention_v1(subject['repo'], subject['run'], pointer)

    def refused(self, subject, operation, regex=None):
        before = self.snapshot(subject)
        with self.assertRaisesRegex(M.RotationError, regex or '.') as caught:
            operation()
        self.assertEqual(self.snapshot(subject), before)
        self.events.append({'refusal': str(caught.exception), 'no_file_ref_or_object_effect': True})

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

    @contextlib.contextmanager
    def observe(self):
        counts, derivations, blobs, archive_outputs = [], [], [], []
        count = M.count_rotation_tokens_v1
        derive = M._derive
        blob = M._blob
        archive = M._verify_archive_one
        def measured(encoding, population):
            result = count(encoding, population)
            counts.append({'encoding_sha256': sha(encoding),
                           'components': [{'bytes': len(raw), 'sha256': sha(raw)} for raw in population],
                           'counts': result})
            return result
        def derived(*args, **kwargs):
            result = derive(*args, **kwargs)
            derivations.append({'draft': args[1] is None,
                                'state_sha256': sha(result['state_bytes']),
                                'roadmap_sha256': sha(result['roadmap_bytes'])})
            return result
        def read_blob(repo, oid):
            result = blob(repo, oid)
            blobs.append({'oid': oid, 'bytes': len(result), 'sha256': sha(result)})
            return result
        def read_archive(*args, **kwargs):
            output = kwargs.get('_draft_out')
            archive_outputs.append({'selected_output': output is not None,
                                    'fresh_empty': type(output) is dict and not output})
            return archive(*args, **kwargs)
        with mock.patch.object(M, 'count_rotation_tokens_v1', side_effect=measured), \
             mock.patch.object(M, '_derive', side_effect=derived), \
             mock.patch.object(M, '_blob', side_effect=read_blob), \
             mock.patch.object(M, '_verify_archive_one', side_effect=read_archive), \
             mock.patch.object(M._hot_projection_module, '_v2_verify',
                               wraps=M._hot_projection_module._v2_verify) as oracle:
            record = {'counts': counts, 'derivations': derivations, 'fresh_blobs': blobs,
                      'archive_outputs': archive_outputs}
            yield record
            record['equivalence_calls'] = oracle.call_count

    def test_actual_four_component_count_repeats_and_default_ancestor_paths_match(self):
        subject, prepared, pointer, _ = self.generation()
        before = self.snapshot(subject)
        with self.observe() as default:
            old_pair = M.read_canonical_generation(subject['repo'], subject['run'], pointer)
        self.assertEqual([len(row['counts']) for row in default['counts']], [2, 4])
        self.assertEqual([row['draft'] for row in default['derivations']], [True, False])
        self.assertEqual(default['equivalence_calls'], 2)
        self.assertFalse(any(row['selected_output'] for row in default['archive_outputs']))
        with self.observe() as archive:
            guards = M.archive_retention_guards(subject['repo'], prepared['controller'],
                        prepared['archive_ref'], prepared['archive_manifest_sha256'])
        self.assertEqual([len(row['counts']) for row in archive['counts']], [2])
        self.assertEqual(archive['derivations'], [])
        self.assertFalse(any(row['selected_output'] for row in archive['archive_outputs']))
        reads = []
        for _ in range(2):
            with self.observe() as current:
                result = self.read(subject, pointer)
            self.assertEqual(result, {'generation': old_pair, 'retention_guards': guards})
            self.assertEqual([len(row['counts']) for row in current['counts']], [4])
            self.assertEqual(current['counts'][0], default['counts'][1])
            self.assertEqual(current['counts'][0]['counts'][:2], default['counts'][0]['counts'])
            self.assertEqual(current['derivations'], default['derivations'])
            self.assertEqual(current['equivalence_calls'], 2)
            self.assertEqual(sum(row['oid'] == M.TOKENIZER_OID for row in current['fresh_blobs']), 4)
            self.assertEqual(current['archive_outputs'], [{'selected_output': True, 'fresh_empty': True}])
            reads.append(current)
        self.assertEqual(reads[0], reads[1])
        # Exercise the unchanged ancestor walk using only fields obtained from
        # actual archive/preimage and immutable successor owner outputs.
        manifest = M.verify_canonical_archive(subject['repo'], prepared['controller'],
                    prepared['archive_ref'], prepared['archive_manifest_sha256'])
        source = M._archive_preimage(subject['repo'], manifest)
        ancestor_scope = {'payload': source['payload'], 'protected_manifest': old_pair['protected_manifest'],
                          'current_continuity': {'projection_generation_id': pointer['projection_generation_id']}}
        with self.observe() as ancestor:
            retained = M._verify_retained_archives(subject['repo'], ancestor_scope)
        self.assertEqual(retained[prepared['archive_ref']], prepared['archive_manifest_oid'])
        self.assertEqual([len(row['counts']) for row in ancestor['counts']], [2])
        self.assertEqual(ancestor['derivations'], [])
        self.assertFalse(any(row['selected_output'] for row in ancestor['archive_outputs']))
        self.assertEqual(self.snapshot(subject), before)
        self.events.append({'default': default, 'public_archive': archive, 'independent_reads': reads,
                            'ancestor': ancestor, 'complete_pair_and_retention_equality': True,
                            'historical_constructed_lease_expired': True})

    def test_changed_later_tokenizer_object_still_refuses(self):
        subject, _, pointer, _ = self.generation()
        before = self.snapshot(subject)
        actual = M._checked_archive_draft_counts_v1
        injection = None
        fault_state = None
        attempts = []
        def changed_after_receiving(*args):
            nonlocal injection, fault_state
            result = actual(*args)
            injection = self.changed_body(subject, M.TOKENIZER_OID)
            injection.__enter__()
            fault_state = self.snapshot(subject)
            return result
        try:
            with self.observe() as observed:
                observed_blob = M._blob
                def attempted(repo, oid):
                    event = None
                    if oid == M.TOKENIZER_OID:
                        event = {'oid': oid, 'returned': False, 'raised': None}
                        attempts.append(event)
                    try:
                        result = observed_blob(repo, oid)
                        if event is not None:
                            event.update(returned=True, bytes=len(result), sha256=sha(result))
                        return result
                    except Exception as exc:
                        if event is not None:
                            event['raised'] = str(exc)
                        raise
                with mock.patch.object(M, '_blob', side_effect=attempted), \
                     mock.patch.object(M, '_checked_archive_draft_counts_v1', side_effect=changed_after_receiving):
                    with self.assertRaises(M.RotationError) as caught:
                        self.read(subject, pointer)
            self.assertEqual(str(caught.exception), 'Git object reader failed exact bounded readback')
            self.assertIsNotNone(fault_state)
            self.assertEqual(self.snapshot(subject), fault_state)
            self.assertEqual([len(row['counts']) for row in observed['counts']], [4])
            self.assertEqual(len(attempts), 4)
            self.assertEqual([row['returned'] for row in attempts], [True, True, True, False])
            self.assertEqual(attempts[-1]['raised'], str(caught.exception))
            self.assertEqual(sum(row['oid'] == M.TOKENIZER_OID for row in observed['fresh_blobs']), 3)
            self.events.append({'refusal': str(caught.exception), 'actual_later_object_body_changed': True,
                                'refusal_owner': 'canonical_custody exact object identity',
                                'RCS_encoding_guard_reached': False, 'encoding_attempts': attempts,
                                'only_declared_fault_changed': True, 'observed': observed})
        finally:
            if injection is not None:
                injection.__exit__(None, None, None)
        self.assertEqual(self.snapshot(subject), before)
        # Separately challenge RCS's retained length/SHA guard through an
        # explicitly substituted return after the real fourth object read.
        # This is a constructed return fault, not a second corrupt Git object.
        actual_blob = M._blob
        encoding_reads = []
        def substituted(repo, oid):
            result = actual_blob(repo, oid)
            if oid == M.TOKENIZER_OID:
                event = {'oid': oid, 'actual_bytes': len(result), 'actual_sha256': sha(result)}
                encoding_reads.append(event)
                if len(encoding_reads) == 4:
                    result = result[:-1] + bytes([result[-1] ^ 1])
                    event.update(substituted_bytes=len(result), substituted_sha256=sha(result))
            return result
        with mock.patch.object(M, '_blob', side_effect=substituted), \
             mock.patch.object(M, 'count_rotation_tokens_v1', wraps=M.count_rotation_tokens_v1) as count:
            self.refused(subject, lambda: self.read(subject, pointer), 'tokenizer encoding')
            self.assertEqual(count.call_count, 1)
            self.assertEqual(len(count.call_args.args[1]), 4)
        self.assertEqual(len(encoding_reads), 4)
        self.assertTrue(all(row['actual_sha256'] == M.TOKENIZER_SHA256 for row in encoding_reads))
        self.assertNotEqual(encoding_reads[-1]['substituted_sha256'], M.TOKENIZER_SHA256)
        self.events.append({'explicit_later_blob_return_substitution': True,
                            'actual_encoding_reads': encoding_reads, 'RCS_encoding_guard_reached': True})
        self.assertEqual(self.snapshot(subject), before)
        self.read(subject, pointer)

    def test_private_output_binding_types_and_population_refuse(self):
        subject, prepared, pointer, _ = self.generation()
        actual = M._archive_retention_evidence_v1
        mutations = (
            ('missing', lambda out: out.clear()),
            ('extra', lambda out: out.update(unrecognized=True)),
            ('archive', lambda out: out.update(archive_manifest_oid='f' * 40)),
            ('profile', lambda out: out.update(profile='unadmitted')),
            ('preimage', lambda out: out.update(source_state_sha256='f' * 64)),
            ('pointers', lambda out: out.update(pointers_sha256='f' * 64)),
            ('bytes', lambda out: out.update(state_bytes='not exact bytes')),
            ('body', lambda out: out.update(roadmap_bytes=out['roadmap_bytes'] + b'changed')),
            ('count-type', lambda out: out.update(counts=(True, *out['counts'][1:]))),
            ('count-population', lambda out: out.update(counts=out['counts'][:-1])),
        )
        for label, mutate in mutations:
            def altered(*args, **kwargs):
                result = actual(*args, **kwargs)
                self.assertIs(type(kwargs['_draft_out']), dict)
                mutate(kwargs['_draft_out'])
                return result
            with self.subTest(label=label), mock.patch.object(M, '_archive_retention_evidence_v1', side_effect=altered):
                # The output-size gate checks the exact byte type before draft hashes.
                reason = ('successor output requires exact byte components'
                          if label == 'bytes' else 'same-read archive draft')
                self.refused(subject, lambda: self.read(subject, pointer), reason)
        with mock.patch.object(M, '_blob', side_effect=AssertionError('untrusted output must refuse before reads')):
            for output in ([], {'caller_supplied_counts': (1, 2, 3, 4)}):
                with self.subTest(output=type(output).__name__), self.assertRaisesRegex(M.RotationError, 'fresh empty'):
                    M._verify_archive_one(subject['repo'], prepared['controller'], prepared['archive_ref'],
                        prepared['archive_manifest_sha256'], _draft_out=output)
        self.events.append({'malformed_owner_return_cases': [row[0] for row in mutations],
                            'supplied_nonempty_or_nonobject_output_refused_before_blob_reads': True})

    def test_prepared_and_rehashed_native_input_refuse_without_output_or_effect(self):
        subject, prepared, _, _ = self.generation()
        for label in ('native-input', 'source', 'measurement'):
            changed = copy.deepcopy(prepared)
            if label == 'native-input':
                changed['native_input']['observation']['source_tokens'] += 1
            elif label == 'source':
                changed['source_state_sha256'] = 'f' * 64
            else:
                changed['measurement']['live_tokens_before'] += 1
            actual = M._checked_archive_draft_counts_v1
            with self.subTest(label=label), mock.patch.object(M, '_checked_archive_draft_counts_v1', wraps=actual) as receiver:
                self.refused(subject, lambda: M._checked_prepared(
                    subject['repo'], subject['run'], changed, _retention_out={}))
                self.assertEqual(receiver.call_count, 1 if label == 'measurement' else 0)
        manifest = M.verify_canonical_archive(subject['repo'], prepared['controller'],
                    prepared['archive_ref'], prepared['archive_manifest_sha256'])
        manifest['native_input']['observation']['source_tokens'] += 1
        raw = M.canonical_bytes(manifest)
        changed_oid = A.git(subject['repo'], 'hash-object', '-w', '--stdin', data=raw).decode().strip()
        A.git(subject['repo'], 'update-ref', prepared['archive_ref'], changed_oid, prepared['archive_manifest_oid'])
        output = {}
        try:
            with self.observe() as observed:
                self.refused(subject, lambda: M._archive_retention_evidence_v1(subject['repo'],
                    prepared['controller'], prepared['archive_ref'], sha(raw), _draft_out=output))
            self.assertEqual(output, {})
            self.assertEqual([len(row['counts']) for row in observed['counts']], [4])
            self.assertEqual([row['draft'] for row in observed['derivations']], [True])
            self.events.append({'rehashed_archive_input_refused': True, 'no_partial_output_published': True,
                                'rejection_order': 'draft derives before unchanged native-input refusal',
                                'observed': observed})
        finally:
            A.git(subject['repo'], 'update-ref', prepared['archive_ref'], prepared['archive_manifest_oid'], changed_oid)

    def test_retention_drift_and_later_immutable_read_refuse(self):
        subject, prepared, pointer, _ = self.generation()
        expected = self.read(subject, pointer)
        manifest = expected['generation']['archive_manifest']
        member = next(row for row in manifest['entries'] if row['role'] == 'EVIDENCE')
        member_ref = M.ARCHIVE_PREFIX + '/' + prepared['controller'] + '/objects/' + member['blob_oid']
        actual = M._archive_retention_evidence_v1
        history = M._verify_retained_archives
        incomplete_state = None
        def changed_before_complete_guard(*args):
            nonlocal incomplete_state
            result = history(*args)
            A.git(subject['repo'], 'update-ref', '-d', member_ref, member['blob_oid'])
            incomplete_state = self.snapshot(subject)
            return result
        try:
            with mock.patch.object(M, '_verify_retained_archives', side_effect=changed_before_complete_guard), \
                 mock.patch.object(M, '_checked_archive_draft_counts_v1',
                                   wraps=M._checked_archive_draft_counts_v1) as receiver:
                with self.assertRaises(M.RotationError) as caught:
                    self.read(subject, pointer)
                self.assertEqual(str(caught.exception), 'ref unavailable or malformed: ' + member_ref)
                self.assertEqual(receiver.call_count, 0)
            self.assertIsNotNone(incomplete_state)
            self.assertEqual(self.snapshot(subject), incomplete_state)
            self.events.append({'refusal': str(caught.exception),
                                'no_count_output_consumed_after_retention_failure': True,
                                'refusal_owner': 'exact missing member anchor read',
                                'aggregate_retention_guard_reached': False,
                                'no_effect_beyond_declared_ref_fault': True})
        finally:
            A.git(subject['repo'], 'update-ref', member_ref, member['blob_oid'])
        for ref, oid, consumed in ((prepared['archive_ref'], prepared['archive_manifest_oid'], False),
                                    (member_ref, member['blob_oid'], True)):
            changed_state = None
            def changed_after_complete(*args, **kwargs):
                nonlocal changed_state
                result = actual(*args, **kwargs)
                A.git(subject['repo'], 'update-ref', '-d', ref, oid)
                changed_state = self.snapshot(subject)
                return result
            try:
                with self.subTest(ref=ref), \
                     mock.patch.object(M, '_archive_retention_evidence_v1', side_effect=changed_after_complete), \
                     mock.patch.object(M, '_checked_archive_draft_counts_v1',
                                       wraps=M._checked_archive_draft_counts_v1) as receiver:
                    with self.assertRaises(M.RotationError) as caught:
                        self.read(subject, pointer)
                    self.assertEqual(bool(receiver.call_count), consumed)
                self.assertEqual(self.snapshot(subject), changed_state)
                self.events.append({'changed_ref': ref, 'refusal': str(caught.exception),
                                    'count_output_consumed_before_final_guard_refusal': consumed,
                                    'no_effect_beyond_declared_ref_fault': True})
            finally:
                A.git(subject['repo'], 'update-ref', ref, oid)
        path = expected['generation']['state_path']
        raw, mode = path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
        try:
            path.chmod(0o600)
            path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
            path.chmod(mode)
            with mock.patch.object(M, 'count_rotation_tokens_v1', side_effect=AssertionError('immutable input must be read afresh')):
                self.refused(subject, lambda: self.read(subject, pointer), 'canonical generation hash mismatch')
        finally:
            path.chmod(0o600)
            path.write_bytes(raw)
            path.chmod(mode)
        self.assertEqual(self.read(subject, pointer), expected)

    def test_byte_and_token_only_calibrations_keep_the_existing_path(self):
        for calibration, sizes in (('byte', []), ('token', [4])):
            subject, prepared, pointer, _ = self.generation(calibration)
            before = self.snapshot(subject)
            with self.observe() as default:
                expected = M.read_canonical_generation(subject['repo'], subject['run'], pointer)
            with self.observe() as current, mock.patch.object(M, '_checked_archive_draft_counts_v1',
                    side_effect=AssertionError('non-OR calibration cannot consume paired evidence')):
                result = self.read(subject, pointer)
            self.assertEqual(result['generation'], expected)
            self.assertEqual([len(row['counts']) for row in default['counts']], sizes)
            self.assertEqual([len(row['counts']) for row in current['counts']], sizes)
            self.assertEqual(current['derivations'], default['derivations'])
            self.assertEqual(current['equivalence_calls'], 2)
            self.assertEqual(self.snapshot(subject), before)
            self.events.append({'calibration': calibration, 'default': default, 'companion': current,
                                'public_pair_equal': True, 'no_paired_evidence_consumed': True})


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0], *UNIT_ARGS])
