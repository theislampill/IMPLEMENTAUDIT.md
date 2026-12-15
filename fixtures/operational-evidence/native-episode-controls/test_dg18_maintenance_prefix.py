#!/usr/bin/env python3
"""Real HSB/CAP mechanical maintenance-prefix controls; no native permission.

The reused capture fixture explicitly constructs only process/provider, current
route and accepted-JOIN observations. These controls execute actual owner store,
locks, immutable captures, durable pending updates and fresh-process readback.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock

sys.dont_write_bytecode = True
parser = argparse.ArgumentParser(add_help=False)
parser.add_argument('--repo-root', type=Path, required=True)
parser.add_argument('--pending-source', type=Path, required=True)
parser.add_argument('--capture-fixture', type=Path)
args, rest = parser.parse_known_args()
ROOT = args.repo_root.resolve(strict=True)
fixture = args.capture_fixture or Path(__file__).with_name('test_native_checkpoint_retention.py')
saved = sys.argv
sys.argv = [sys.argv[0], '--repo-root', str(ROOT), '--pending-source', str(args.pending_source.resolve())]
try:
    spec = importlib.util.spec_from_file_location('_dg18_existing_capture_controls', fixture)
    C = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = C
    spec.loader.exec_module(C)
finally:
    sys.argv = saved


class MechanicalMaintenancePrefix(unittest.TestCase):
    def setUp(self):
        self.cap = C.NativeCheckpointComposition('test_real_store_full_capture_and_frozen_receiving_preserve_all_pending')
        self.cap.setUp()
        self.addCleanup(self.cap.doCleanups)
        self.P = self.cap.P

    def operate(self, action, request=None):
        c = self.cap
        return self.P.operate(c.store, c.session, c.owner_id, 'maintenance-' + action, request)

    def pending_bytes(self):
        return self.P.state_path(self.cap.store, self.cap.session).read_bytes()

    def arm(self):
        self.cap.capture('W0')
        return self.operate('arm')

    def joined_capture(self):
        self.cap.boundary('C')
        self.cap.open_episode()
        self.cap.capture('K1')
        self.cap.joined_export()
        self.cap.capture('K2')

    def held_capture(self):
        self.cap.boundary('D')
        state = self.cap.state()
        self.P.add_observation(state, 'unresolved-maintenance-signal', 'UNRESOLVED_SIGNAL',
                               {'constructed': 'never silently omitted or consumed'})
        self.cap.save(state)
        self.cap.joined_export(satisfied=True)
        self.cap.capture('K3')

    def complete(self):
        self.arm()
        self.joined_capture()
        self.operate('advance', {'state': 'C_JOINED'})
        self.held_capture()
        return self.operate('advance', {'state': 'D_HELD'})

    def test_real_three_stage_owner_prefix_preserves_every_pending_row_and_nonawarding_floor(self):
        armed = self.arm()['operation']
        self.assertEqual(armed['state'], 'ARMED')
        self.joined_capture()
        before = self.cap.state()
        joined = self.operate('advance', {'state': 'C_JOINED'})['operation']
        after = self.cap.state()
        self.assertEqual(after['observations'], before['observations'])
        self.assertEqual(after['assignments'], before['assignments'])
        self.assertEqual(after['revision'], before['revision'] + 1)
        self.held_capture()
        before = self.cap.state()
        held = self.operate('advance', {'state': 'D_HELD'})['operation']
        after = self.cap.state()
        self.assertEqual(after['observations'], before['observations'])
        self.assertEqual(after['assignments'], before['assignments'])
        self.assertEqual([row['state'] for row in held['history']], ['ARMED', 'C_JOINED', 'D_HELD'])
        self.assertEqual(armed['operation_id'], joined['operation_id'])
        self.assertEqual(armed['operation_id'], held['operation_id'])
        self.assertEqual(held['history'][-1]['pending_scope'], self.P.outstanding(before))
        self.assertIn('unresolved-maintenance-signal', {row['id'] for row in held['history'][-1]['pending_scope']})
        self.assertEqual(held['effect_entitlement'], 'NONE')
        self.assertEqual(held['interval_guard'], 'NOT_IMPLEMENTED')
        self.assertEqual(held['governor_context_evidence'], 'UNPROVED')
        self.assertEqual(held['delegated_cause'], 'UNPROVED')
        self.assertLess(len(self.P.canonical(held)), self.P.DG18_MAINTENANCE_MAX_V1)
        retained = self.cap.all_records()
        self.assertEqual(retained['records'][-1]['source_state_sha256'], held['history'][-1]['pending_state_sha256'])
        self.assertTrue(all(pin['bytes'] < 1024 * 1024 for pin in retained['pins']))
        print(json.dumps({'scope': 'CONSTRUCTED_REAL_CAP_MECHANICAL_MAINTENANCE_NO_EFFECT_AUTHORITY',
            'operation_bytes': len(self.P.canonical(held)), 'checkpoint_bytes': {r['checkpoint']: pin['bytes']
                for r, pin in zip(retained['records'], retained['pins'])}}, sort_keys=True))

    def test_same_operation_retry_never_rewrites_or_reacquires_live_facts(self):
        self.complete()
        before = self.pending_bytes()
        counts = (self.cap.provider_calls, self.cap.current_calls)
        with mock.patch.object(self.P, '_dg18_maintenance_live_bookends_v1', side_effect=AssertionError('no new live observation')):
            for action, request in (('arm', None), ('advance', {'state': 'C_JOINED'}), ('advance', {'state': 'D_HELD'})):
                self.assertEqual(self.operate(action, request)['status'], 'EXACT_RETRY_HISTORICAL_NO_EFFECT')
        self.assertEqual(self.pending_bytes(), before)
        self.assertEqual((self.cap.provider_calls, self.cap.current_calls), counts)

    def test_real_hsb_lock_serializes_two_arm_writers_to_one_transition(self):
        self.cap.capture('W0')
        revision = self.cap.state()['revision']
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: self.operate('arm'), range(2)))
        self.assertEqual({value['status'] for value in results},
                         {'MECHANICAL_MAINTENANCE_RECORDED', 'EXACT_RETRY_HISTORICAL_NO_EFFECT'})
        state = self.cap.state()
        self.assertEqual(state['revision'], revision + 1)
        self.assertEqual(len(state['dg18_maintenance']['history']), 1)

    def test_late_arm_after_actual_constructed_c_or_k1_is_refused(self):
        self.cap.capture('W0')
        self.cap.boundary('C')
        before = self.pending_bytes()
        with self.assertRaisesRegex(self.P.Refusal, 'MAINTENANCE_CAPTURE_NOT_CURRENT_PENDING_STATE'):
            self.operate('arm')
        self.assertEqual(self.pending_bytes(), before)
        self.cap.open_episode()
        self.cap.capture('K1')
        before = self.pending_bytes()
        with self.assertRaisesRegex(self.P.Refusal, 'MAINTENANCE_LATE_TRANSITION'):
            self.operate('arm')
        self.assertEqual(self.pending_bytes(), before)

    def test_jump_to_d_or_retroactive_c_join_after_k3_is_refused(self):
        self.arm()
        with self.assertRaisesRegex(self.P.Refusal, 'MAINTENANCE_SEQUENCE'):
            self.operate('advance', {'state': 'D_HELD'})
        self.joined_capture()
        self.held_capture()
        before = self.pending_bytes()
        with self.assertRaisesRegex(self.P.Refusal, 'MAINTENANCE_LATE_TRANSITION'):
            self.operate('advance', {'state': 'C_JOINED'})
        self.assertEqual(self.pending_bytes(), before)

    def test_changed_or_forked_original_checkpoint_refuses_exact_retry(self):
        self.arm()
        before = self.pending_bytes()
        path = self.cap.path('W0')
        path.write_bytes(path.read_bytes() + b' ')
        with self.assertRaisesRegex(self.P.Refusal, 'MAINTENANCE_ORIGINAL_WITNESS_CHANGED'):
            self.operate('arm')
        self.assertEqual(self.pending_bytes(), before)

    def test_changed_fixed_selection_refuses_retry_without_effect(self):
        self.arm()
        before = self.pending_bytes()
        self.cap.selection_pin['sha256'] = 'f' * 64
        with self.assertRaisesRegex(self.P.Refusal, 'MAINTENANCE_RETRY_SELECTION_OR_CODE_CHANGED'):
            self.operate('arm')
        self.assertEqual(self.pending_bytes(), before)

    def test_changed_currentness_or_live_lifetime_refuses_new_transition(self):
        self.arm()
        self.joined_capture()
        before = self.pending_bytes()
        old = copy.deepcopy(self.cap.current)
        self.cap.current['continuity_receipt'] = self.cap.current['continuity_receipt'].replace('d' * 40, 'f' * 40)
        with self.assertRaisesRegex(self.P.Refusal, 'MAINTENANCE_ORIGINAL_OWNERS_CHANGED'):
            self.operate('advance', {'state': 'C_JOINED'})
        self.cap.current = old
        self.cap.live['connection_id'] = 'a-new-native-connection-cannot-replace-the-original'
        with self.assertRaisesRegex(self.P.Refusal, 'MAINTENANCE_ORIGINAL_LIVE_LIFETIME_CHANGED'):
            self.operate('advance', {'state': 'C_JOINED'})
        self.assertEqual(self.pending_bytes(), before)

    def test_every_later_effect_state_and_caller_proof_are_refused_before_write(self):
        self.arm()
        before = self.pending_bytes()
        for target in ('B1_SPENT', 'HEALTH_READY', 'HEALTH_SPENT', 'HEALTH_PROVED', 'ROTATION_SPENT',
                       'ROTATED', 'RECEIVED', 'RELEASED'):
            with self.subTest(state=target), self.assertRaisesRegex(self.P.Refusal, 'EFFECT_TRANSITION_NOT_ADMITTED'):
                self.operate('advance', {'state': target})
        for request in ({'state': 'C_JOINED', 'governor_context_evidence': 'PROVED'},
                        {'state': 'D_HELD', 'pending': []}, {'state': True}):
            with self.subTest(request=request), self.assertRaisesRegex(self.P.Refusal, 'INTENT_ONLY'):
                self.operate('advance', request)
        self.assertEqual(self.pending_bytes(), before)

    def test_stop_is_sticky_and_idempotent_and_preserves_pending(self):
        self.complete()
        before = self.cap.state()
        stopped = self.operate('stop')['operation']
        self.assertEqual(stopped['state'], 'STOPPED')
        self.assertEqual(self.cap.state()['observations'], before['observations'])
        raw = self.pending_bytes()
        self.assertEqual(self.operate('stop')['status'], 'EXACT_RETRY_HISTORICAL_NO_EFFECT')
        for action, request in (('arm', None), ('advance', {'state': 'D_HELD'})):
            with self.assertRaisesRegex(self.P.Refusal, 'MAINTENANCE_STOPPED'):
                self.operate(action, request)
        self.assertEqual(self.pending_bytes(), raw)

    def test_write_failure_before_effect_preserves_old_state_and_allows_one_local_retry(self):
        self.cap.capture('W0')
        before = self.pending_bytes()
        with mock.patch.object(self.P.CORE, 'atomic_json', side_effect=OSError('constructed write failure')):
            with self.assertRaises(OSError):
                self.operate('arm')
        self.assertEqual(self.pending_bytes(), before)
        self.assertEqual(self.operate('arm')['operation']['state'], 'ARMED')

    def test_complete_write_lost_reply_is_readback_only_not_second_transition(self):
        self.cap.capture('W0')
        atomic = self.P.CORE.atomic_json
        def uncertain(path, value):
            atomic(path, value)
            raise OSError('constructed complete write, reply lost')
        with mock.patch.object(self.P.CORE, 'atomic_json', side_effect=uncertain):
            with self.assertRaises(OSError):
                self.operate('arm')
        raw = self.pending_bytes()
        with mock.patch.object(self.P.CORE, 'atomic_json', side_effect=AssertionError('no second write')):
            self.assertEqual(self.operate('status')['operation']['state'], 'ARMED')
            self.assertEqual(self.operate('arm')['status'], 'EXACT_RETRY_HISTORICAL_NO_EFFECT')
        self.assertEqual(self.pending_bytes(), raw)

    def test_fresh_cli_historical_read_after_real_hsb_rebind_and_source_retirement(self):
        self.complete()
        before = self.pending_bytes()
        args = copy.copy(self.cap.args)
        args.expected_generation, args.reason = 'G0001', 'constructed-post-maintenance-historical-read'
        args.continuity_generation = 'G0002'
        args.continuity_receipt = self.cap.receipt.replace('G0001', 'G0002').replace('d' * 40, 'f' * 40)
        with contextlib.redirect_stdout(io.StringIO()):
            self.P.CORE.command_rebind(args)
        self.cap.source.unlink()
        base = [sys.executable, '-B', str(self.cap.scripts / 'compaction-audit-pending.py'),
                '--store', str(self.cap.store), '--session', self.cap.session, '--owner-id', self.cap.owner_id]
        for action in ('maintenance-status', 'read-retained-checkpoints'):
            result = subprocess.run([*base, action], input=b'', capture_output=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr.decode() + result.stdout.decode())
            value = json.loads(result.stdout)
            self.assertEqual(value['authority_ceiling'], 'NONE')
            self.assertEqual(value['current_route_authority'], 'NONE')
        self.assertEqual(self.pending_bytes(), before)


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0], *rest], verbosity=2)
