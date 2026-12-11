#!/usr/bin/env python3
"""Real Git/owner controls for the legacy resume publication exclusion.

Use a constructed task; no native process, event or acceptance is claimed.
Public competing processes are real. Only the named before/after-CAS hooks
inject timing, pair mutation, native invalidation, or a lost Git reply.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
import unittest
from unittest import mock

sys.dont_write_bytecode = True
P = argparse.ArgumentParser(add_help=False)
P.add_argument('--repo-root', type=Path, default=Path(__file__).resolve().parents[2])
OPTIONS, REST = P.parse_known_args()
ROOT = OPTIONS.repo_root.resolve(strict=True)
spec = importlib.util.spec_from_file_location('_legacy_resume_existing_fixture',
    ROOT / 'fixtures/canonical-state-rotation/typed_publication_test.py')
F = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = F
spec.loader.exec_module(F)


class LegacyResumeLease(F.RealGitCase):
    def resume(self, *, epoch='G0001', boundary='new-session', extra=()):
        return self.subject.claim('--resume-controller', F.CONTROLLER,
            '--boundary', boundary, '--epoch', epoch, *extra)

    def receipt(self, epoch='G0001'):
        return 'refs/implementaudit/continuity-receipts/' + F.CONTROLLER + '/' + epoch

    def test_public_legacy_receipt_keeps_exact_v2_wire_alias_and_no_compiler_requirement(self):
        s = self.subject
        s.admission_path.unlink()  # Legacy continuity must not acquire compiler admission.
        before = s.snapshot()
        actual = self.resume(epoch='e1')
        self.assertEqual(actual.returncode, 0, actual.stderr.decode())
        token = actual.stdout.decode().strip()
        ref, oid = token.split('@')
        self.assertEqual(ref, self.receipt())
        head, tree = s.git('rev-parse', 'HEAD'), s.git('rev-parse', 'HEAD^{tree}')
        # Expected original shell wire, including its no-invalidation sentinel.
        expected = ('\t'.join(('implementaudit.continuity-receipt.v2', F.CONTROLLER,
            s.ref('refs/implementaudit/controllers/' + F.CONTROLLER), s.claim_id, head, tree,
            hashlib.sha256((s.run/'STATE.md').read_bytes()).hexdigest(),
            hashlib.sha256((s.run/'ROADMAP.md').read_bytes()).hexdigest(),
            'none', 'new-session', 'G0001', F.NEXT_ACTION)) + '\n').encode()
        self.assertEqual(F.command(['git', 'cat-file', 'blob', oid], s.repo).stdout, expected)
        self.assertEqual(s.snapshot()[1], before[1])
        for args in (('--verify-resume-receipt', token), ('--require-current-continuity', F.CONTROLLER)):
            received = s.claim(*args)
            self.assertEqual(received.returncode, 0, received.stderr.decode())
        after = s.snapshot()
        again = self.resume(epoch='e1')
        self.assertNotEqual(again.returncode, 0)  # Original expected-zero retry behavior.
        self.assertEqual(s.snapshot(), after)

    def test_public_legacy_cannot_enter_while_typed_lease_is_held_before_intent(self):
        s, owner = self.subject, self.subject.owner()
        before = s.snapshot()
        with self.inside(), owner.rotation_lease(owner.discover(F.CONTROLLER)):
            self.assertIsNone(s.ref('refs/implementaudit/typed-pair-publications/' + F.CONTROLLER + '/G0001'))
            refused = self.resume()
        self.assertNotEqual(refused.returncode, 0, 'legacy writer bypassed the actual publication lease')
        self.assertEqual(s.snapshot(), before)
        self.assertEqual(self.resume().returncode, 0)  # Actual release, not permanent denial.

    def test_legacy_holds_shared_lease_through_actual_receipt_cas(self):
        s, owner = self.subject, self.subject.owner()
        facts, _, prepared = s.prepared(s.initial_facts())
        update = owner.update_refs
        observations = []
        def before_cas(context, updates, guards, **kwargs):
            competing = s.publish(facts, prepared['manifest_sha256'])
            observations.append(competing)
            self.assertNotEqual(competing.returncode, 0)
            self.assertIn(b'PUBLICATION_LEASE_HELD', competing.stderr)
            return update(context, updates, guards, **kwargs)
        with self.inside(), mock.patch.object(owner, 'update_refs', side_effect=before_cas):
            published = owner.resume_legacy_continuity_v1(owner.discover(F.CONTROLLER), 'new-session', 'e1')
        self.assertEqual(len(observations), 1)
        self.assertEqual(published['receipt_token'], self.receipt() + '@' + s.ref(self.receipt()))
        self.assertIsNone(s.ref('refs/implementaudit/typed-pair-publications/' + F.CONTROLLER + '/G0001'))

    def test_new_actual_invalidation_preempts_legacy_cas_without_receipt(self):
        s, owner = self.subject, self.subject.owner()
        update = owner.update_refs
        rows = []
        def before_cas(context, updates, guards, **kwargs):
            invalidated = s.claim('--invalidate-continuity', F.CONTROLLER,
                '--boundary', 'inferred-context-gap', '--event', 'constructed-competing-boundary')
            self.assertEqual(invalidated.returncode, 0, invalidated.stderr.decode())
            rows.append(invalidated.stdout)
            return update(context, updates, guards, **kwargs)
        with self.inside(), mock.patch.object(owner, 'update_refs', side_effect=before_cas):
            with self.assertRaises(owner.CASFailure):
                owner.resume_legacy_continuity_v1(owner.discover(F.CONTROLLER), 'new-session', 'G0001')
        self.assertEqual(len(rows), 1)
        self.assertIsNone(s.ref(self.receipt()))
        self.assertTrue(s.ref('refs/implementaudit/continuity-invalidations/' + F.CONTROLLER))

    def test_lost_git_reply_uses_exact_actual_receipt_readback(self):
        s, owner = self.subject, self.subject.owner()
        process = owner.git_process
        lost = []
        def effect_then_abnormal(repo, *args, **kwargs):
            result = process(repo, *args, **kwargs)
            if args[:2] == ('update-ref', '--stdin'):
                self.assertEqual(result.returncode, 0)
                lost.append(True)
                return subprocess.CompletedProcess(result.args, 23, result.stdout, b'constructed lost reply')
            return result
        with self.inside(), mock.patch.object(owner, 'git_process', side_effect=effect_then_abnormal):
            published = owner.resume_legacy_continuity_v1(owner.discover(F.CONTROLLER), 'new-session', 'G0001')
        self.assertEqual(lost, [True])
        self.assertEqual(s.ref(self.receipt()), published['receipt_token'].split('@')[1])
        checked = s.claim('--verify-resume-receipt', published['receipt_token'])
        self.assertEqual(checked.returncode, 0, checked.stderr.decode())

    def test_failed_git_before_effect_never_reports_receipt(self):
        s, owner = self.subject, self.subject.owner()
        process = owner.git_process
        def no_effect(repo, *args, **kwargs):
            if args[:2] == ('update-ref', '--stdin'):
                return subprocess.CompletedProcess(args, 23, b'', b'constructed no effect')
            return process(repo, *args, **kwargs)
        before = s.snapshot()
        with self.inside(), mock.patch.object(owner, 'git_process', side_effect=no_effect):
            with self.assertRaises(owner.CASFailure):
                owner.resume_legacy_continuity_v1(owner.discover(F.CONTROLLER), 'new-session', 'G0001')
        self.assertEqual(s.snapshot(), before)

    def test_changed_pair_is_detected_or_blocked_before_receipt_effect(self):
        s, owner = self.subject, self.subject.owner()
        update = owner.update_refs
        attempts = []
        def changed_pair(context, updates, guards, **kwargs):
            try:
                with (s.run/'STATE.md').open('ab') as stream:
                    stream.write(b'\nconstructed concurrent direct edit\n')
            except PermissionError:
                attempts.append('KERNEL_BLOCKED')
                raise owner.CustodyError('constructed mutation blocked by held Windows file')
            else:
                attempts.append('MUTATED')
            return update(context, updates, guards, **kwargs)
        with self.inside(), mock.patch.object(owner, 'update_refs', side_effect=changed_pair):
            with self.assertRaises(owner.CustodyError):
                owner.resume_legacy_continuity_v1(owner.discover(F.CONTROLLER), 'new-session', 'G0001')
        self.assertEqual(len(attempts), 1)
        self.assertIsNone(s.ref(self.receipt()))

    def test_migrated_tokens_and_invalid_epochs_never_enter_legacy_effect(self):
        before = self.subject.snapshot()
        for epoch in ('G0000', 'G10000', 'g0001', 'e0', 'e65536', 'e0001'):
            with self.subTest(epoch=epoch):
                self.assertNotEqual(self.resume(epoch=epoch).returncode, 0)
                self.assertEqual(self.subject.snapshot(), before)
        for key in ('--expected-pointer', '--expected-invalidation'):
            with self.subTest(token=key):
                result = self.resume(extra=(key, 'none'))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b'migrated resume tokens', result.stderr)
                self.assertEqual(self.subject.snapshot(), before)


def tearDownModule():
    F.tearDownModule()


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0], *REST], verbosity=2)
