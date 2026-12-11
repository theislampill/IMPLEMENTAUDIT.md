"""Disposable positive, veto and read-only controls for supported non-progress routes."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import receiving_test as receiving
import claim_transaction_test as transaction
import c02_publication_test as correction


def enroll(case, subject, receipt):
    directory = Path(case.enterContext(tempfile.TemporaryDirectory())).resolve()
    receiver = receiving.create(directory, subject.context, 'health', receipt)
    return receiver, receiver.enroll()


def release(receiver, pending):
    decision = receiver.receive(pending)
    key = receiving.permit(receiver, decision, 'use-health')
    receiver.inspect(receiver.dispatch(decision, key)['record'])


class Routes(unittest.TestCase):
    def subject(self, fixture):
        subject = fixture()
        self.addCleanup(subject.doCleanups)
        subject.setUp()
        return subject

    def test_independent_resume_and_protective_invalidation(self):
        s = self.subject(transaction.RealHelperIntegration)
        rotated = s.rotate()
        r, pending = enroll(self, s, rotated['receipt_token'])
        # A peer's receiving head is an independent, permanently pending fixture.
        peer = s.owner.receiving_ref(dict(s.context, controller='peer'))
        peer_oid = s.owner.write_blob(s.context, s.owner.canonical(dict(phase='pending')))
        s.owner.git(r.repo, 'update-ref', peer, peer_oid, '0'*40)
        event = s.fixture.claim('--invalidate-continuity', transaction.CONTROLLER,
                                '--boundary', 'new-session', '--event', 'protective-during-receiving')
        self.assertEqual(event.returncode, 0, event.stderr)
        args = ('--resume-controller', transaction.CONTROLLER, '--boundary', 'new-session', '--epoch',
                'G0003', '--expected-pointer', rotated['pointer_token'], '--expected-invalidation', event.stdout.decode().strip())
        stopped = s.fixture.claim(*args)
        self.assertIn(b'RECEIVING_REQUIRED', stopped.stderr)
        self.assertIsNone(s.owner.read_ref(r.repo, s.owner.receipt_ref(s.context, 'G0003')))
        # The invalidation preempted the appointed health cut; preserve that hold.
        with self.assertRaises(receiving.gate.Hold):
            r.receive(pending)
        self.assertEqual(s.owner.read_ref(r.repo, peer), peer_oid)

    def test_clean_resume_with_peer_hold(self):
        s = self.subject(transaction.RealHelperIntegration)
        rotated = s.rotate()
        r, pending = enroll(self, s, rotated['receipt_token'])
        release(r, pending)
        peer = s.owner.receiving_ref(dict(s.context, controller='peer'))
        oid = s.owner.write_blob(s.context, s.owner.canonical(dict(phase='attempt')))
        s.owner.git(r.repo, 'update-ref', peer, oid, '0'*40)
        event = s.fixture.claim('--invalidate-continuity', transaction.CONTROLLER,
                                '--boundary', 'new-session', '--event', 'independently-observed-boundary')
        self.assertEqual(event.returncode, 0, event.stderr)
        result = s.fixture.claim('--resume-controller', transaction.CONTROLLER,'--boundary','new-session',
                                 '--epoch','G0003','--expected-pointer',rotated['pointer_token'],
                                 '--expected-invalidation',event.stdout.decode().strip())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(s.owner.require_current_generation_join_v1(s.context)['receipt_token'],
                         result.stdout.decode().strip())
        self.assertEqual(s.owner.read_ref(r.repo, peer), oid)

    def test_effectful_recovery_hold(self):
        s = self.subject(transaction.RealHelperIntegration)
        original = s.helper.read_canonical_generation
        def interrupt(repo, root, pointer, *args, **kwargs):
            selected = s.owner.read_ref(repo, s.context['pointer_ref'])
            if selected and selected == s.owner._typed_blob_oid(s.owner.canonical(pointer)):
                raise KeyboardInterrupt()
            return original(repo, root, pointer, *args, **kwargs)
        with patch.object(s.helper, 'read_canonical_generation', interrupt), self.assertRaises(KeyboardInterrupt):
            s.rotate()
        ref = s.owner.receipt_ref(s.context, 'G0001')
        r, pending = enroll(self, s, ref+'@'+s.owner.read_ref(s.fixture.repo, ref))
        before = s.owner.git(r.repo, 'show-ref')
        with self.assertRaisesRegex(s.owner.TypedPublicationRefusal, 'RECEIVING_REQUIRED'):
            s.owner.recover_rotation_v1(s.context)
        self.assertEqual(before, s.owner.git(r.repo,'show-ref'))
        release(r, pending)
        result=s.owner.recover_rotation_v1(s.context)
        self.assertEqual(result['status'],'RECOVERED_PRIOR')
        self.assertEqual(s.owner.require_current_generation_join_v1(s.context)['receipt_token'],result['receipt_token'])

    def test_clean_c02_apply(self):
        s = self.subject(correction.FreshCorrection)
        ref = s.owner.receipt_ref(s.context, 'G0002')
        r, pending = enroll(self, s, ref+'@'+s.owner.read_ref(s.fixture.repo,ref))
        release(r, pending)
        s.fresh_grant()
        with s.fixture_owner():
            result=s.transition()
            self.assertEqual(result['status'],'CORRECTED_FRESH')
            self.assertEqual(s.transition()['status'],'ALREADY_CORRECTED')


if __name__ == '__main__':
    unittest.main(verbosity=2)
