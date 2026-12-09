#!/usr/bin/env python3
"""Actual CAP/HSB pre-D interval reads with declared native/CLAIM nominations.

No audit/model grant is issued. This reuses the capture bank's explicit native,
provider, route and accepted-C observations and nominates canonical CLAIM/R0
and its denial latch. CAP records, strict-reader close, HSB writer exclusion,
physical-prefix custody and deadline behavior execute unchanged.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
import contextlib
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import threading
import time
import types
import unittest
from unittest import mock

sys.dont_write_bytecode=True
parser=argparse.ArgumentParser(add_help=False)
parser.add_argument('--repo-root',type=Path,required=True)
parser.add_argument('--pending-source',type=Path,required=True)
parser.add_argument('--host-binding-source',type=Path,required=True)
args,rest=parser.parse_known_args();ROOT=args.repo_root.resolve(strict=True)
controls=ROOT/'fixtures/operational-evidence/native-episode-controls'
saved=sys.argv
sys.argv=[sys.argv[0],'--repo-root',str(ROOT),'--pending-source',str(args.pending_source.resolve()),
          '--capture-fixture',str(controls/'test_native_checkpoint_retention.py')]
try:
    spec=importlib.util.spec_from_file_location('_dg18_pre_d_prefix',controls/'test_dg18_maintenance_prefix.py')
    M=importlib.util.module_from_spec(spec);sys.modules[spec.name]=M;spec.loader.exec_module(M)
finally:sys.argv=saved


class PreDMechanicalLifecycle(unittest.TestCase):
    def setUp(self):
        materialize=M.C.SUPPORT.canonical_unbound_fixture
        def hsb(*a,**kw):
            root,scripts=materialize(*a,**kw)
            (scripts/'host-session-binding.py').write_bytes(args.host_binding_source.read_bytes())
            return root,scripts
        with mock.patch.object(M.C.SUPPORT,'canonical_unbound_fixture',side_effect=hsb):
            self.prefix=M.MechanicalMaintenancePrefix('test_real_three_stage_owner_prefix_preserves_every_pending_row_and_nonawarding_floor')
            self.prefix.setUp()
        self.addCleanup(self.prefix.doCleanups)
        self.cap,self.P=self.prefix.cap,self.prefix.P
        self.patch(self.P,'_dg18_arm_claim_latch_v1',side_effect=lambda *a,**kw:contextlib.nullcontext())
        self.context={'repo':self.cap.repo,'controller':self.cap.args.controller_id,'claim_id':self.cap.args.claim_id,
                      'run_root':self.cap.run,'run_root_identity':'runs/constructed'}
        self.expected={'claim_source_sha256':'c'*64,'controller':self.cap.args.controller_id,'claim_id':self.cap.args.claim_id,
                       'explicit_run_root':str(self.cap.run)}
        self.claim=types.SimpleNamespace(resolve_predecessor=lambda _:dict(zip(('receipt_ref','receipt_oid'),self.cap.current['continuity_receipt'].split('@'))))
        self.patch(self.P,'_dg18_selected_claim_v1',return_value=(self.claim,self.expected))
        self.patch(self.P,'_dg18_claim_effect_owner_v1',side_effect=lambda *a,**kw:contextlib.nullcontext(self.context))
        self.patch(self.P,'_dg18_require_denial_v1',return_value='CONSTRUCTED_ORIGINAL_LATCH_NOMINATION')
        self.route_exit_failure=False
        self.route=types.SimpleNamespace(current_controller=self.cap.read_current,current_route_observation_v1=self.route_view)
        self.cap.provider._np_module=lambda *a:self.route
    def patch(self,target,name,**kw):
        patch=mock.patch.object(target,name,**kw);value=patch.start();self.addCleanup(patch.stop);return value
    @contextlib.contextmanager
    def route_view(self,*a):
        case=self
        class View:
            def scope_bytes(self):return case.P.canonical({'route':copy.deepcopy(case.cap.episode['route_current']),'satisfaction':None})
            def opening_bytes(self):return case.P.canonical({'opening_digest':case.cap.episode['opening_digest'],
                'host_and_scope':case.cap.episode['host_and_scope'],'selected_child_role':'audit-state'})
        yield View()
        if self.route_exit_failure:raise self.P.Refusal('CONSTRUCTED_STRICT_C_ROUTE_CLOSE_REFUSAL')
    def read(self,**kw):return self.P.read_selected_dg18_pre_d_lifecycle_v1(**kw)
    def held(self,**kw):return self.P.hold_selected_dg18_pre_d_lifecycle_v1(**kw)
    def armed(self):return self.prefix.arm()
    def c_pending(self):
        self.cap.boundary('C');self.cap.open_episode();self.cap.capture('K1')
    def c_joined(self):
        self.c_pending();self.cap.joined_export();self.cap.capture('K2')
        self.prefix.operate('advance',{'state':'C_JOINED'})

    def test_actual_armed_and_c_pending_reads_remain_nonaccepting(self):
        self.armed();before=self.prefix.pending_bytes();value=self.read()
        self.assertEqual(value['status'],'PRE_C_ARMED');self.assertIsNone(value['C'])
        self.assertEqual(value['original_binding'],value['current_binding'])
        self.assertEqual((value['authority_ceiling'],value['effect_entitlement']),('NONE','NONE'))
        self.assertEqual(before,self.prefix.pending_bytes())
        self.c_pending();before=self.prefix.pending_bytes();value=self.read()
        self.assertEqual(value['status'],'C_AUDIT_PENDING');self.assertEqual(value['current_route']['route_state'],'OPEN')
        self.assertIsNone(value['accepted_child_thread_id']);self.assertIsNone(value['actual_child_identity'])
        self.assertEqual(before,self.prefix.pending_bytes())
    def test_actual_c_joined_uses_original_retained_closure(self):
        self.armed();self.c_joined();before=self.prefix.pending_bytes();value=self.read()
        self.assertEqual(value['status'],'C_JOINED');self.assertEqual(value['accepted_child_thread_id'],self.cap.child)
        self.assertIsNotNone(value['accepted_c_closure_sha256']);self.assertEqual(before,self.prefix.pending_bytes())
        self.assertEqual(value['current_route']['route_state'],'OPEN')
        self.cap.episode['route_current']['route_state']='SATISFIED'
        self.assertEqual(self.read()['status'],'C_JOINED')
        self.cap.export['episode']['result_digest']='f'*64
        with self.assertRaisesRegex(self.P.Refusal,'ACCEPTED_C_CHANGED'):self.read()
    def test_unarmed_stopped_d_and_partial_second_boundary_refuse(self):
        with self.assertRaises(self.P.Refusal):self.read()
        self.armed();self.c_joined()
        self.cap.append('compacted',{'message':'second compaction, not resumed'})
        with self.assertRaises(self.P.Refusal):self.read()
        self.cap.append('turn_context',{'turn_id':'D'})
        with self.assertRaises(self.P.Refusal):self.read()
        state=self.cap.state();self.P.refresh(state);self.cap.save(state)
        self.prefix.operate('stop')
        with self.assertRaises(self.P.Refusal):self.read()
    def test_new_c_bytes_close_original_request_but_cannot_authorize_next_send(self):
        self.armed();before=self.prefix.pending_bytes()
        deadline=time.monotonic()+8
        with self.held(deadline=deadline) as scope:
            self.assertEqual(scope.deadline,deadline)
            self.assertEqual(scope.read_lifecycle_v1()['status'],'PRE_C_ARMED')
            self.cap.boundary('C',refresh=False)
        self.assertEqual(before,self.prefix.pending_bytes())
        with self.assertRaises(self.P.Refusal):self.read()
        state=self.cap.state();self.P.refresh(state);self.cap.save(state)
        self.cap.open_episode();self.cap.capture('K1')
        self.assertEqual(self.read()['status'],'C_AUDIT_PENDING')
    def test_second_boundary_bytes_close_but_never_reenter_pre_d(self):
        self.armed();self.c_joined();before=self.prefix.pending_bytes()
        with self.held(deadline=time.monotonic()+8):self.cap.boundary('D',refresh=False)
        self.assertEqual(before,self.prefix.pending_bytes())
        with self.assertRaises(self.P.Refusal):self.read()
    def test_hsb_writer_is_excluded_until_actual_request_scope_exits(self):
        self.armed();started=threading.Event();entered=threading.Event()
        def contender():
            started.set()
            with self.P.CORE.writer_lock(self.cap.store,deadline=time.monotonic()+2):entered.set()
        with ThreadPoolExecutor(max_workers=1) as pool:
            with self.held(deadline=time.monotonic()+8):
                task=pool.submit(contender);self.assertTrue(started.wait(1));self.assertFalse(entered.wait(.04))
            task.result(timeout=2)
        self.assertTrue(entered.is_set())
    def test_original_source_rewrite_and_lifetime_changes_refuse_close(self):
        self.armed()
        original=self.cap.source.read_bytes()
        with self.assertRaisesRegex(self.P.Refusal,'ORIGINAL_PREFIX_CHANGED'):
            with self.held(deadline=time.monotonic()+8):
                self.cap.source.write_bytes(original.replace(b'session_meta',b'session_meto'))
        self.cap.source.write_bytes(original)
        with self.assertRaisesRegex(self.P.Refusal,'HELD_LIFETIME_OR_R0_CHANGED'):
            with self.held(deadline=time.monotonic()+8):self.cap.live['connection_id']='foreign'
    def test_route_closing_failure_and_expired_deadline_do_not_return_binding(self):
        self.armed();self.c_pending();self.route_exit_failure=True
        with self.assertRaisesRegex(self.P.Refusal,'STRICT_C_ROUTE_CLOSE_REFUSAL'):self.read()
        with mock.patch.object(self.P,'_dg18_selected_owner_context_v1',side_effect=AssertionError('no expired selection')):
            with self.assertRaisesRegex(self.P.Refusal,'DEADLINE_EXPIRED'):self.read(deadline=time.monotonic()-1)


if __name__=='__main__':
    def pin(path):
        raw=Path(path).read_bytes();return {'path':str(Path(path).resolve()),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
    print(json.dumps({'scope':'ACTUAL_CAP_HSB_PRE_D_INTERVAL_WITH_CONSTRUCTED_NATIVE_AND_CANONICAL_NOMINATIONS',
        'sources':[pin(p) for p in (args.pending_source,args.host_binding_source,__file__)],
        'methods':unittest.defaultTestLoader.getTestCaseNames(PreDMechanicalLifecycle),'native_model_requests':0},sort_keys=True),flush=True)
    unittest.main(argv=[sys.argv[0],*rest])
