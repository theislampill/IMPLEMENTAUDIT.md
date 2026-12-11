#!/usr/bin/env python3
"""CAP pending holds through actual HSB custody; constructed native witnesses.

No native event, governor continuity, grant or model execution is claimed. The
existing checkpoint fixture declares its live provider/accepted-JOIN seams.
Logical reservations below use the existing non-awarding fresh-canary profile
through that same constructed selected-provider seam. CAP reads, writes, locks,
checkpoint chain validation and mutation refusal are the actual owner code.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor, TimeoutError
import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import threading
import unittest
from unittest import mock

sys.dont_write_bytecode = True
parser = argparse.ArgumentParser(add_help=False)
parser.add_argument('--repo-root', type=Path, required=True)
parser.add_argument('--pending-source', type=Path, required=True)
args, rest = parser.parse_known_args()
ROOT = args.repo_root.resolve(strict=True)
FIXTURES = ROOT / 'fixtures/operational-evidence/native-episode-controls'
saved = sys.argv
sys.argv = [sys.argv[0], '--repo-root', str(ROOT), '--pending-source', str(args.pending_source.resolve()),
            '--capture-fixture', str(FIXTURES / 'test_native_checkpoint_retention.py')]
try:
    spec = importlib.util.spec_from_file_location('_dg18_hold_prefix_controls', FIXTURES / 'test_dg18_maintenance_prefix.py')
    M = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = M
    spec.loader.exec_module(M)
finally:
    sys.argv = saved


class PersistentMaintenanceHold(unittest.TestCase):
    def setUp(self):
        self.prefix = M.MechanicalMaintenancePrefix(
            'test_real_three_stage_owner_prefix_preserves_every_pending_row_and_nonawarding_floor')
        self.prefix.setUp()
        self.addCleanup(self.prefix.doCleanups)
        self.cap, self.P = self.prefix.cap, self.prefix.P
        self.cap.provider.FRESH_CANARY_PROFILE = 'codex-app-server-0.166.0-linux-fresh-canary-v1'
        self.cap.provider.selected_source_profile_v1 = lambda: self.cap.provider.FRESH_CANARY_PROFILE
        self.new_child = '33333333-3333-3333-3333-333333333333'

    def call(self, action, request=None):
        return self.P.operate(self.cap.store, self.cap.session, self.cap.owner_id, action, request)

    def reserve(self):
        return self.call('reserve', {'child_id': self.new_child})

    def before_k3(self):
        self.prefix.arm()
        self.prefix.joined_capture()
        self.prefix.operate('advance', {'state': 'C_JOINED'})
        self.cap.boundary('D')

    def k3_without_advance(self):
        self.before_k3()
        self.cap.joined_export(satisfied=True)
        return self.cap.capture('K3')

    def refused_without_write(self, callback, reason='MAINTENANCE_D_SCOPE_HELD'):
        before = self.prefix.pending_bytes()
        with self.assertRaisesRegex(self.P.Refusal, reason):
            callback()
        self.assertEqual(self.prefix.pending_bytes(), before)

    def test_held_d_cannot_be_reserved(self):
        self.prefix.complete()
        self.refused_without_write(self.reserve)

    def test_k3_before_d_held_transition_already_protects_d(self):
        self.k3_without_advance()
        self.assertEqual(self.cap.state()['dg18_maintenance']['state'], 'C_JOINED')
        self.refused_without_write(self.reserve)

    def test_refreshed_d_before_k3_already_protects_d(self):
        self.before_k3()
        self.refused_without_write(self.reserve)

    def test_stopped_operation_does_not_release_d(self):
        self.prefix.complete()
        self.prefix.operate('stop')
        self.refused_without_write(self.reserve)
        self.assertEqual(self.prefix.operate('status')['operation']['state'], 'STOPPED')

    def test_legacy_capture_without_maintenance_keeps_existing_reservation(self):
        self.cap.capture('W0')
        self.prefix.joined_capture()
        self.cap.boundary('D')
        self.cap.joined_export(satisfied=True)
        self.cap.capture('K3')
        result = self.reserve()
        self.assertTrue(any(item['kind'] == 'COMPLETED_RESUMED_BOUNDARY' for item in result['assignment']['scope']))
        self.assertEqual(result['authority'], 'NONE')

    def test_first_c_reservation_is_unchanged(self):
        self.prefix.arm()
        boundary = self.cap.boundary('C')
        result = self.reserve()
        self.assertEqual(result['assignment']['scope'], [self.P._native_checkpoint_scope_v1(boundary)])
        self.assertEqual(result['authority'], 'NONE')

    def test_first_c_join_still_uses_existing_consumption_owner(self):
        self.prefix.arm()
        boundary = self.cap.boundary('C')
        self.reserve()
        observed = self.call('observe-child', {'child_id': self.new_child})
        identifier = observed['observation_id']
        state = self.cap.state()
        assignment = state['assignments'][self.new_child]
        assignment['observation_source'] = {'profile_id': 'constructed-accepted-native-JOIN'}
        assignment['prepared'] = {identifier: {'observation': assignment['observations'][identifier]}}
        actual = {'status': 'SUCCEEDED', 'observation_id': identifier, 'return_digest': 'a' * 64,
                  'evidence': {'constructed': 'existing accepted-native-result seam'}}
        assignment['return'] = {'child_id': self.new_child, **actual, **self.P.CEILING}
        policy = {'descriptor': {'authenticating_source_owner': None}}
        assignment['policy'] = policy
        self.cap.save(state)
        # Only native acceptance/acquisition are seams. Actual CAP checks the
        # stored scope/cutoff/pins, consumes C and writes the durable JOIN.
        with mock.patch.object(self.P.OBSERVATION, 'actual_result', return_value=actual) as read_result, \
                mock.patch.object(self.P.OBSERVATION, 'acceptance', return_value={'constructed': 'accepted'}), \
                mock.patch.object(self.P.OBSERVATION, 'fixed_policy', return_value=policy), \
                mock.patch.object(self.P.OBSERVATION, 'acquire_episode', return_value={
                    'profile': {}, 'origin_validated': True, 'episode_record_bound': True,
                    'episode': {'constructed': 'accepted acquisition seam'}}) as acquire:
            joined = self.call('join', {'child_id': self.new_child, 'return_digest': 'a' * 64,
                                      'acceptance': {'constructed': 'acceptance intent'}})
        self.assertEqual(joined['status'], 'JOINED_EVIDENCE_ONLY')
        self.assertEqual(joined['covered'], [self.P._native_checkpoint_scope_v1(boundary)])
        self.assertEqual(self.cap.state()['observations'][boundary['id']]['consumed_version'], boundary['version'])
        self.assertEqual(self.cap.state()['dg18_maintenance']['state'], 'ARMED')
        read_result.assert_called_once()
        acquire.assert_called_once()

    def test_removed_operation_metadata_is_not_a_legacy_escape(self):
        self.prefix.complete()
        state = self.cap.state()
        del state['dg18_maintenance']
        self.cap.save(state)
        self.refused_without_write(self.reserve, 'MAINTENANCE_HOLD_RECORD_MISSING')

    def test_missing_k3_or_changed_chain_is_not_a_release(self):
        self.prefix.complete()
        k3 = self.P._native_checkpoint_path_v1(self.cap.store, self.cap.session, 'K3')
        raw = k3.read_bytes()
        k3.unlink()
        self.refused_without_write(self.reserve, 'CHECKPOINT_ABSENT_OR_BYTE_BOUND')
        k3.write_bytes(raw)
        record = json.loads(raw)
        record['previous_checkpoint_sha256'] = 'f' * 64
        record['checkpoint_digest'] = self.P.digest(self.P.canonical({k:v for k,v in record.items() if k != 'checkpoint_digest'}))
        k3.write_text(json.dumps(record))
        self.refused_without_write(self.reserve, 'CHECKPOINT_PREDECESSOR_BYTES_CHANGED')

    def test_source_or_d_scope_rewrite_fails_closed(self):
        self.prefix.complete()
        state = self.cap.state()
        d = sorted((x for x in state['observations'].values() if x['kind'] == 'COMPLETED_RESUMED_BOUNDARY'),
                   key=lambda x:x['proof']['resume']['offset'])[1]
        d['proof']['resume']['timestamp'] = 'changed-after-K3'
        self.cap.save(state)
        self.cap.source.unlink()  # Retired source cannot repair the mutated pending row.
        self.refused_without_write(self.reserve, 'MAINTENANCE_HELD_D_CHANGED')

    def test_unrelated_obligations_and_new_resume_observation_survive(self):
        self.prefix.complete()
        before = copy.deepcopy(self.cap.state()['observations'])
        result = self.call('resume')
        after = self.cap.state()
        for identifier, item in before.items():
            self.assertEqual(after['observations'][identifier], item)
        self.assertGreater(len(after['observations']), len(before))
        self.assertTrue(result['audit_state_required'])
        self.refused_without_write(self.reserve)

    def unrelated_assignment_before_d(self):
        self.prefix.arm()
        self.prefix.joined_capture()
        self.prefix.operate('advance', {'state': 'C_JOINED'})
        state = self.cap.state()
        self.P.add_observation(state, 'unrelated-before-D', 'UNRESOLVED_SIGNAL', {'constructed': True})
        self.cap.save(state)
        self.reserve()
        self.cap.boundary('D')
        self.cap.joined_export(satisfied=True)
        self.cap.capture('K3')
        return self.cap.state()['assignments'][self.new_child]

    def test_observation_expansion_cannot_sweep_d_into_prior_assignment(self):
        self.unrelated_assignment_before_d()
        self.refused_without_write(lambda:self.call('observe-child', {'child_id': self.new_child}))

    def test_prepare_expansion_refuses_before_obligation_write(self):
        self.unrelated_assignment_before_d()
        state = self.cap.state()
        state['assignments'][self.new_child]['observation_source'] = {'profile_id': 'constructed-source-shape'}
        self.cap.save(state)
        with mock.patch.object(self.P.CORE, 'atomic_json', side_effect=AssertionError('must refuse before any obligation write')):
            self.refused_without_write(lambda:self.call('observe-child', {'child_id': self.new_child, 'phase': 'prepare'}))

    def test_join_refuses_before_native_result_or_acquisition(self):
        self.prefix.complete()
        state = self.cap.state()
        d = next(item for item in self.P.outstanding(state) if item['kind'] == 'COMPLETED_RESUMED_BOUNDARY')
        state['assignments'][self.new_child] = {'child_id': self.new_child, 'scope': [d], 'code': self.P.nonprotected_code_identity(),
            'observations': {}, 'return': None, 'join': None, 'reservation_request': {'child_id': self.new_child}}
        self.cap.save(state)
        with mock.patch.object(self.P.OBSERVATION, 'actual_result', side_effect=AssertionError('no native acquisition')), \
                mock.patch.object(self.P.OBSERVATION, 'acquire_episode', side_effect=AssertionError('no native acquisition')):
            self.refused_without_write(lambda:self.call('join', {'child_id': self.new_child}), 'MAINTENANCE_HELD_D_ASSIGNED')

    def test_k3_complete_write_lost_reply_still_holds_d(self):
        self.before_k3()
        self.cap.joined_export(satisfied=True)
        create = self.P.CORE.atomic_create_json
        def uncertain(path, record):
            create(path, record)
            raise OSError('constructed complete K3 write, reply lost')
        with mock.patch.object(self.P.CORE, 'atomic_create_json', side_effect=uncertain):
            with self.assertRaisesRegex(OSError, 'reply lost'):
                self.cap.capture('K3')
        self.refused_without_write(self.reserve)
        self.assertEqual(self.call('read-retained-checkpoints')['authority_ceiling'], 'NONE')

    def test_actual_writer_lock_closes_k3_reservation_race(self):
        self.before_k3()
        self.cap.joined_export(satisfied=True)
        entered, release = threading.Event(), threading.Event()
        create = self.P.CORE.atomic_create_json
        def paused(path, record):
            entered.set()
            if not release.wait(10):
                raise AssertionError('test release was not delivered')
            return create(path, record)
        with ThreadPoolExecutor(max_workers=2) as pool, mock.patch.object(self.P.CORE, 'atomic_create_json', side_effect=paused):
            capture = pool.submit(self.cap.capture, 'K3')
            self.assertTrue(entered.wait(10))
            reservation = pool.submit(self.reserve)
            try:
                with self.assertRaises(TimeoutError):
                    reservation.result(timeout=0.05)
            finally:
                release.set()
            self.assertEqual(capture.result()['checkpoint'], 'K3')
            with self.assertRaisesRegex(self.P.Refusal, 'MAINTENANCE_D_SCOPE_HELD'):
                reservation.result()
        self.assertNotIn(self.new_child, self.cap.state()['assignments'])

    def test_fresh_cli_restart_preserves_hold_and_historical_read(self):
        self.prefix.complete()
        self.prefix.operate('stop')
        self.cap.source.unlink()
        base = [sys.executable, '-B', str(self.cap.scripts / 'compaction-audit-pending.py'),
                '--store', str(self.cap.store), '--session', self.cap.session, '--owner-id', self.cap.owner_id]
        before = self.prefix.pending_bytes()
        result = subprocess.run([*base, 'reserve'], input=self.P.canonical({'child_id': self.new_child}), capture_output=True)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)['reason'], 'MAINTENANCE_D_SCOPE_HELD')
        self.assertEqual(self.prefix.pending_bytes(), before)
        for action in ('maintenance-status', 'read-retained-checkpoints'):
            result = subprocess.run([*base, action], input=b'', capture_output=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(json.loads(result.stdout)['authority_ceiling'], 'NONE')


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0], *rest], verbosity=2)
