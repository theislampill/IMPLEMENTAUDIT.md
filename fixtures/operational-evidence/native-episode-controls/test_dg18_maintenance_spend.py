#!/usr/bin/env python3
"""Actual CAP durable reservation/HSB tests with constructed native witnesses.

The reused fixture names its process/provider/current-route/accepted-JOIN seams.
These are real owner-store/lock/source-scan/readback controls; they send no RPC.
The separate sole-sender suite tests coupling to an emulated physical pipe.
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
import threading
import unittest
from unittest import mock

sys.dont_write_bytecode = True
parser = argparse.ArgumentParser(add_help=False)
parser.add_argument('--repo-root', type=Path, required=True)
parser.add_argument('--pending-source', type=Path, required=True)
parser.add_argument('--hold-fixture', type=Path)
args, rest = parser.parse_known_args()
ROOT = args.repo_root.resolve(strict=True)
FIXTURES = ROOT / 'fixtures/operational-evidence/native-episode-controls'
saved = sys.argv
sys.argv = [sys.argv[0], '--repo-root', str(ROOT), '--pending-source', str(args.pending_source.resolve()),
            '--capture-fixture', str(FIXTURES / 'test_native_checkpoint_retention.py')]
try:
    spec = importlib.util.spec_from_file_location('_dg18_spend_prefix_controls', FIXTURES / 'test_dg18_maintenance_prefix.py')
    M = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = M
    spec.loader.exec_module(M)
finally:
    sys.argv = saved


class DurableMaintenanceSpend(unittest.TestCase):
    def setUp(self):
        self.prefix = M.MechanicalMaintenancePrefix(
            'test_real_three_stage_owner_prefix_preserves_every_pending_row_and_nonawarding_floor')
        self.prefix.setUp()
        self.addCleanup(self.prefix.doCleanups)
        self.cap, self.P = self.prefix.cap, self.prefix.P
        self.cap.selected['window_activation'] = {'host': {'model': 'constructed-owned-health-model'}}
        self.cap.provider.WINDOW_PROFILE_V2 = 'codex-app-server-stable-owned-stdio-window-v2'
        self.cap.provider.FRESH_CANARY_PROFILE = 'codex-app-server-0.166.0-linux-fresh-canary-v1'
        self.cap.provider.selected_source_profile_v1 = lambda:self.cap.provider.FRESH_CANARY_PROFILE

    def wire(self, *, identifier=41, text='constructed health intent, never sent'):
        return (json.dumps({'method':'turn/start', 'id':identifier, 'params':{
            'model':self.cap.selected['window_activation']['host']['model'], 'threadId':self.cap.session,
            'input':[{'type':'text','text':text}]}}, separators=(',',':'))+'\n').encode()

    def complete(self):
        self.prefix.complete()
        return self.P.read_selected_dg18_maintenance_hold_v1()

    def spend(self, binding, raw=None, **changed):
        expected = {key:binding[key] for key in ('operation_id','selection_sha256','lifetime')}
        expected.update(changed)
        return self.P.spend_selected_dg18_health_once_v1(raw or self.wire(), **expected)

    def test_positive_absence_and_first_c_do_not_claim_a_d_hold(self):
        self.assertEqual(self.P.read_selected_dg18_maintenance_hold_v1()['status'], 'NO_DG18_MAINTENANCE_HOLD')
        self.prefix.arm()
        self.assertEqual(self.P.read_selected_dg18_maintenance_hold_v1()['status'], 'NO_DG18_MAINTENANCE_HOLD')
        self.cap.boundary('C')
        self.assertEqual(self.P.read_selected_dg18_maintenance_hold_v1()['status'], 'NO_DG18_MAINTENANCE_HOLD')

    def test_refreshed_second_boundary_without_k3_is_never_absence(self):
        self.prefix.arm()
        self.prefix.joined_capture()
        self.prefix.operate('advance', {'state':'C_JOINED'})
        self.cap.boundary('D', refresh=False)
        before = self.prefix.pending_bytes()
        with self.assertRaisesRegex(self.P.Refusal, 'CAPTURE_INCOMPLETE_OR_STOPPED'):
            self.P.read_selected_dg18_maintenance_hold_v1()
        self.assertEqual(self.prefix.pending_bytes(), before)

    def test_incomplete_second_boundary_refuses_without_inventing_d(self):
        self.prefix.arm()
        self.prefix.joined_capture()
        self.prefix.operate('advance', {'state':'C_JOINED'})
        self.cap.append('compacted', {'message':'constructed second marker without a resume'})
        before = self.prefix.pending_bytes()
        with self.assertRaisesRegex(self.P.Refusal, 'SOURCE_UNRESOLVED'):
            self.P.read_selected_dg18_maintenance_hold_v1()
        self.assertEqual(self.prefix.pending_bytes(), before)

    def test_ambiguous_second_marker_group_is_not_positive_absence(self):
        self.prefix.arm()
        self.prefix.joined_capture()
        self.prefix.operate('advance', {'state':'C_JOINED'})
        self.cap.append('compacted', {'message':'constructed later marker one'})
        self.cap.append('compacted', {'message':'constructed later marker two'})
        self.cap.append('turn_context', {'turn_id':'constructed ambiguous resume'})
        before=self.prefix.pending_bytes()
        with self.assertRaisesRegex(self.P.Refusal,'MAINTENANCE_HOLD_SOURCE_UNRESOLVED'):
            self.P.read_selected_dg18_maintenance_hold_v1()
        self.assertEqual(self.prefix.pending_bytes(),before)

    def test_hold_keeps_original_r0_and_actual_rebound_r1_separate(self):
        original = self.complete()
        options = copy.copy(self.cap.args)
        options.expected_generation, options.reason = 'G0001', 'constructed-actual-R1-rebind'
        options.continuity_generation = 'G0002'
        options.continuity_receipt = self.cap.receipt.replace('G0001','G0002').replace('d'*40,'f'*40)
        with contextlib.redirect_stdout(io.StringIO()):
            self.P.CORE.command_rebind(options)
        self.cap.current.update(continuity_generation='G0002', continuity_receipt=options.continuity_receipt)
        current = self.P.read_selected_dg18_maintenance_hold_v1()
        self.assertEqual(current['original_current_controller'], original['current_controller'])
        self.assertEqual(current['current_controller']['continuity_receipt'], options.continuity_receipt)
        self.assertNotEqual(current['original_binding'], current['current_binding'])
        self.assertEqual(current['effect_entitlement'], 'NONE')

    def test_first_spend_is_durable_unknown_and_keeps_d_pending(self):
        held = self.complete()
        self.assertEqual(held['accepted_child_thread_id'], self.cap.child)
        before = copy.deepcopy(self.cap.state())
        raw = self.wire(text='UNIQUE_PROMPT_CONTENT_IS_NOT_RETAINED_IN_CAP')
        result = self.spend(held, raw)
        self.assertEqual(result['status'], 'FIRST_SPEND_RECORDED')
        spent = result['health_spend']
        self.assertEqual(spent['disposition'], 'SPENT_BEFORE_QUEUE')
        self.assertEqual(spent['delivery'], 'UNKNOWN')
        self.assertEqual(spent['request']['wire_sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual(spent['request']['wire_bytes'], len(raw))
        self.assertEqual(spent['request']['rpc_id'], 41)
        self.assertNotIn(b'UNIQUE_PROMPT_CONTENT_IS_NOT_RETAINED_IN_CAP', self.prefix.pending_bytes())
        state = self.cap.state()
        self.assertEqual(state['revision'], before['revision'] + 1)
        self.assertEqual(state['observations'], before['observations'])
        self.assertEqual(state['assignments'], before['assignments'])
        self.assertEqual(state['dg18_maintenance']['state'], 'D_HELD')
        self.assertEqual(state['dg18_maintenance']['schema'], self.P.DG18_MAINTENANCE_SCHEMA_V2)
        self.assertEqual(self.P.read_selected_dg18_maintenance_hold_v1()['health_spend'], spent)
        print(json.dumps({'scope':'MECHANICAL_CAP_SPEND_NO_NATIVE_SEND','spend_bytes':len(self.P.canonical(spent)),
                          'pending_increment_bytes':len(self.prefix.pending_bytes())-len((json.dumps(before,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode())},sort_keys=True))

    def test_exact_retry_is_readback_without_write_or_provider_reacquisition(self):
        held = self.complete()
        first = self.spend(held)
        before = self.prefix.pending_bytes()
        with mock.patch.object(self.P.CORE,'atomic_json',side_effect=AssertionError('no second write')), \
                mock.patch.object(self.cap.provider,'_as_provider_guard_v1',side_effect=AssertionError('no new live read')):
            retry = self.spend(held)
        self.assertEqual(retry['status'], 'ALREADY_SPENT_READBACK_ONLY')
        self.assertEqual(retry['health_spend'], first['health_spend'])
        self.assertEqual(retry['effect_entitlement'], 'NONE')
        self.assertEqual(self.prefix.pending_bytes(), before)

    def test_changed_rpc_or_payload_is_not_a_second_reservation(self):
        held = self.complete()
        self.spend(held)
        before = self.prefix.pending_bytes()
        for raw in (self.wire(identifier=42),self.wire(text='changed intent')):
            with self.subTest(raw=raw), self.assertRaisesRegex(self.P.Refusal,'ALREADY_SPENT_CONFLICT'):
                self.spend(held,raw)
        self.assertEqual(self.prefix.pending_bytes(),before)

    def test_expected_identity_and_actual_lifetime_are_both_checked_before_write(self):
        held = self.complete()
        before = self.prefix.pending_bytes()
        for changed in ({'operation_id':'sha256:'+'f'*64}, {'selection_sha256':'f'*64},
                        {'lifetime':{**held['lifetime'],'connection_id':'foreign'}}):
            with self.subTest(changed=changed), self.assertRaises(self.P.Refusal):
                self.spend(held,**changed)
        self.cap.live['connection_id']='replaced-live-process-connection'
        with self.assertRaisesRegex(self.P.Refusal,'ORIGINAL_LIVE_LIFETIME_CHANGED'):
            self.spend(held)
        self.assertEqual(self.prefix.pending_bytes(),before)

    def test_provider_exit_refusal_precedes_durable_spend(self):
        held = self.complete()
        before = self.prefix.pending_bytes()
        self.cap.provider_exit_error=True
        with self.assertRaisesRegex(self.P.Refusal,'PROVIDER_EXIT_REFUSAL'):
            self.spend(held)
        self.assertEqual(self.prefix.pending_bytes(),before)

    def test_complete_write_lost_reply_is_spent_after_restart(self):
        held = self.complete()
        atomic=self.P.CORE.atomic_json
        def uncertain(path,value):
            atomic(path,value)
            raise OSError('constructed complete spend write, reply lost')
        with mock.patch.object(self.P.CORE,'atomic_json',side_effect=uncertain):
            with self.assertRaisesRegex(OSError,'reply lost'):
                self.spend(held)
        raw=self.prefix.pending_bytes()
        self.cap.source.unlink()
        with mock.patch.object(self.P.CORE,'atomic_json',side_effect=AssertionError('no retry write')):
            self.assertEqual(self.spend(held)['status'],'ALREADY_SPENT_READBACK_ONLY')
        result=subprocess.run([sys.executable,'-B',str(self.cap.scripts/'compaction-audit-pending.py'),
            '--store',str(self.cap.store),'--session',self.cap.session,'--owner-id',self.cap.owner_id,
            'maintenance-status'],input=b'',capture_output=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual(json.loads(result.stdout)['operation']['health_spend']['delivery'],'UNKNOWN')
        self.assertEqual(self.prefix.pending_bytes(),raw)

    def test_failed_write_before_landing_never_records_a_spend(self):
        held=self.complete(); before=self.prefix.pending_bytes()
        with mock.patch.object(self.P.CORE,'atomic_json',side_effect=OSError('before write')):
            with self.assertRaisesRegex(OSError,'before write'):
                self.spend(held)
        self.assertEqual(self.prefix.pending_bytes(),before)
        self.assertNotIn('health_spend',self.cap.state()['dg18_maintenance'])

    def test_real_hsb_lock_allows_only_one_first_spend_result(self):
        held=self.complete(); revision=self.cap.state()['revision']
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda _:self.spend(held),range(2)))
        self.assertEqual(sorted(result['status'] for result in results),
                         ['ALREADY_SPENT_READBACK_ONLY','FIRST_SPEND_RECORDED'])
        self.assertEqual(self.cap.state()['revision'],revision+1)

    def test_nonboundary_append_is_allowed_without_rewriting_original_k3(self):
        held=self.complete(); k3=Path(held['k3_pin']['path']).read_bytes()
        self.spend(held)
        state=self.prefix.pending_bytes()
        self.cap.append('event_msg',{'type':'ordinary-output','message':'constructed nonboundary append'})
        after=self.P.read_selected_dg18_maintenance_hold_v1()
        self.assertEqual(after['D'],held['D'])
        self.assertIsNotNone(after['health_spend'])
        self.assertEqual(self.prefix.pending_bytes(),state)
        self.assertEqual(Path(held['k3_pin']['path']).read_bytes(),k3)

    def test_new_physical_boundary_closes_read_without_dropping_any_pending(self):
        held=self.complete(); self.spend(held); before=self.prefix.pending_bytes()
        self.cap.boundary('E',refresh=False)
        with self.assertRaisesRegex(self.P.Refusal,'PENDING_CENSUS_CHANGED'):
            self.P.read_selected_dg18_maintenance_hold_v1()
        self.assertEqual(self.prefix.pending_bytes(),before)
        self.P.operate(self.cap.store,self.cap.session,self.cap.owner_id,'resume',None)
        state=self.cap.state()
        self.assertIn(held['D'],self.P.outstanding(state))
        self.assertEqual(len([row for row in self.P.outstanding(state) if row['kind']=='COMPLETED_RESUMED_BOUNDARY']),2)

    def test_stop_retains_spend_and_denies_live_binding(self):
        held=self.complete(); first=self.spend(held)
        self.prefix.operate('stop')
        with self.assertRaisesRegex(self.P.Refusal,'CAPTURE_INCOMPLETE_OR_STOPPED'):
            self.P.read_selected_dg18_maintenance_hold_v1()
        self.assertEqual(self.spend(held)['status'],'ALREADY_SPENT_READBACK_ONLY')
        self.assertEqual(self.prefix.operate('status')['operation']['health_spend'],first['health_spend'])

    def test_malformed_foreign_and_oversized_requests_refuse_before_write(self):
        held=self.complete(); before=self.prefix.pending_bytes()
        original=json.loads(self.wire())
        values=[]
        for key,value in (('id',True),('method','thread/compact/start')):
            changed=copy.deepcopy(original);changed[key]=value;values.append(json.dumps(changed).encode())
        for key,value in (('threadId','foreign'),('model','foreign'),('input',[{'type':'text','text':'x'*4097}])):
            changed=copy.deepcopy(original);changed['params'][key]=value;values.append(json.dumps(changed).encode())
        values.extend([b'{"id":1,"id":2}',b'x'*(256*1024+1)])
        for raw in values:
            with self.subTest(bytes=len(raw)),self.assertRaises((self.P.Refusal,ValueError)):
                self.spend(held,raw)
        self.assertEqual(self.prefix.pending_bytes(),before)

    def test_stripped_spend_and_mutated_nested_record_cannot_reissue(self):
        held=self.complete();self.spend(held); original=self.cap.state()
        for mode in ('mutate','strip','downgrade'):
            state=copy.deepcopy(original); operation=state['dg18_maintenance']
            if mode=='mutate':operation['health_spend']['request']['rpc_id']+=1
            else:
                del operation['health_spend']
                if mode=='downgrade':operation['schema']=self.P.DG18_MAINTENANCE_SCHEMA_V1
            operation['record_digest']=self.P.digest(self.P.canonical({k:v for k,v in operation.items() if k!='record_digest'}))
            # Deliberate owner-store corruption, not a newly trusted authority.
            self.P.CORE.atomic_json(self.P.state_path(self.cap.store,self.cap.session),state)
            before=self.prefix.pending_bytes()
            with self.subTest(mode=mode),self.assertRaises(self.P.Refusal):self.spend(held)
            self.assertEqual(self.prefix.pending_bytes(),before)

    def test_existing_first_c_join_exact_retry_after_d_preserves_d(self):
        # Reuse the actual CAP first-C writer control, then repeat its existing
        # accepted acquisition after the later physical D is observed.
        path=args.hold_fixture or FIXTURES/'test_dg18_maintenance_hold.py'
        prior_argv=sys.argv
        sys.argv=[sys.argv[0],'--repo-root',str(ROOT),'--pending-source',str(args.pending_source.resolve())]
        try:
            spec=importlib.util.spec_from_file_location('_dg18_spend_c_join_compatibility',path)
            hold=importlib.util.module_from_spec(spec);sys.modules[spec.name]=hold;spec.loader.exec_module(hold)
        finally:sys.argv=prior_argv
        control=hold.PersistentMaintenanceHold('test_first_c_join_still_uses_existing_consumption_owner')
        control.setUp();self.addCleanup(control.doCleanups)
        control.test_first_c_join_still_uses_existing_consumption_owner()
        P,cap=control.P,control.cap
        d=cap.boundary('D')
        before=control.prefix.pending_bytes()
        assignment=cap.state()['assignments'][control.new_child]
        actual={k:v for k,v in assignment['return'].items() if k not in {'child_id',*P.CEILING}}
        with mock.patch.object(P.OBSERVATION,'actual_result',return_value=actual), \
                mock.patch.object(P.OBSERVATION,'acceptance',return_value=assignment['accepted']), \
                mock.patch.object(P.OBSERVATION,'fixed_policy',return_value=assignment['policy']), \
                mock.patch.object(P.OBSERVATION,'acquire_episode',return_value=assignment['join']['acquisition']):
            repeated=control.call('join',{'child_id':control.new_child,'return_digest':'a'*64,
                                         'acceptance':{'constructed':'acceptance intent'}})
        self.assertEqual(repeated,assignment['join'])
        self.assertEqual(control.prefix.pending_bytes(),before)
        self.assertIn(P._native_checkpoint_scope_v1(d),P.outstanding(cap.state()))

    def test_owned_request_scope_reuses_actual_lock_and_closes_cross_thread_access(self):
        held=self.complete()
        with self.P.hold_selected_dg18_health_request_v1() as scope:
            self.assertEqual(scope.read_hold_v1(),self.P.read_selected_dg18_maintenance_hold_v1())
            with ThreadPoolExecutor(max_workers=1) as pool:
                future=pool.submit(scope.read_hold_v1)
                with self.assertRaisesRegex(self.P.Refusal,'SCOPE_CLOSED_OR_FOREIGN'):future.result(timeout=5)
            with self.assertRaisesRegex(self.P.Refusal,'SCOPE_ALREADY_HELD'):
                with self.P.hold_selected_dg18_health_request_v1():self.fail('nested scope entered')
            first=scope.spend_once_v1(self.wire(),**{k:held[k] for k in ('operation_id','selection_sha256','lifetime')})
            self.assertEqual(first['status'],'FIRST_SPEND_RECORDED')
            self.assertEqual(self.spend(held)['status'],'ALREADY_SPENT_READBACK_ONLY')
        with self.assertRaisesRegex(self.P.Refusal,'SCOPE_CLOSED_OR_FOREIGN'):scope.read_hold_v1()

    def test_owned_request_scope_excludes_real_hsb_rebind_until_completion(self):
        held=self.complete();started=threading.Event();done=threading.Event()
        options=copy.copy(self.cap.args)
        options.expected_generation,options.reason='G0001','constructed-scope-contender'
        options.continuity_generation='G0002'
        options.continuity_receipt=self.cap.receipt.replace('G0001','G0002').replace('d'*40,'f'*40)
        errors=[]
        def rebind():
            started.set()
            try:
                with contextlib.redirect_stdout(io.StringIO()):self.P.CORE.command_rebind(options)
            except BaseException as exc:errors.append(exc)
            finally:done.set()
        worker=None
        try:
            with self.P.hold_selected_dg18_health_request_v1() as scope:
                worker=threading.Thread(target=rebind);worker.start()
                self.assertTrue(started.wait(5))
                self.assertFalse(done.wait(.05),'normal writer escaped the actual request lock')
                self.assertEqual(scope.spend_once_v1(self.wire(),**{k:held[k] for k in
                    ('operation_id','selection_sha256','lifetime')})['status'],'FIRST_SPEND_RECORDED')
                self.assertFalse(done.is_set())
                self.assertEqual(scope.read_hold_v1()['current_binding'],held['current_binding'])
        finally:
            if worker is not None:worker.join(5)
        self.assertTrue(done.is_set());self.assertEqual(errors,[])
        self.assertEqual(self.P.attribution(self.cap.store,self.cap.session,self.cap.owner_id)['applicable_continuity_generation'],'G0002')

    def test_request_body_uncertainty_releases_lock_but_never_unspends(self):
        held=self.complete()
        with self.assertRaisesRegex(RuntimeError,'constructed queue uncertainty'):
            with self.P.hold_selected_dg18_health_request_v1() as scope:
                scope.spend_once_v1(self.wire(),**{k:held[k] for k in ('operation_id','selection_sha256','lifetime')})
                raise RuntimeError('constructed queue uncertainty')
        with self.P.CORE.writer_lock(self.cap.store):
            self.assertEqual(self.cap.state()['dg18_maintenance']['health_spend']['delivery'],'UNKNOWN')
        with self.P.hold_selected_dg18_health_request_v1() as second:
            self.assertEqual(second.spend_once_v1(self.wire(),**{k:held[k] for k in
                ('operation_id','selection_sha256','lifetime')})['status'],'ALREADY_SPENT_READBACK_ONLY')

    def test_profile_probe_has_positive_legacy_absence_without_route_or_provider(self):
        self.cap.selected['profile_id']=self.cap.provider.FRESH_CANARY_PROFILE
        with mock.patch.object(self.cap,'read_current',side_effect=AssertionError('current route not needed')), \
                mock.patch.object(self.cap.provider,'_as_provider_guard_v1',side_effect=AssertionError('provider not needed')):
            value=self.P.read_selected_dg18_operation_profile_v1()
        self.assertEqual(value['status'],'NO_DG18_MAINTENANCE_HOLD')
        self.assertEqual(value['authority_ceiling'],'NONE')

    def test_profile_probe_denies_same_store_selection_substitution_and_needs_no_r1(self):
        held=self.complete();before=self.prefix.pending_bytes()
        with mock.patch.object(self.cap.provider,'_np_module',side_effect=AssertionError('valid R1 unavailable')):
            value=self.P.read_selected_dg18_operation_profile_v1()
        self.assertEqual(value['status'],'DG18_MAINTENANCE_D_DENIAL')
        self.assertEqual(value['operation_id'],held['operation_id'])
        self.cap.selected['profile_id']=self.cap.provider.FRESH_CANARY_PROFILE
        self.cap.selection_pin['sha256']='e'*64
        with self.assertRaisesRegex(self.P.Refusal,'ORIGINAL_SOURCE_SELECTION_CHANGED'):
            self.P.read_selected_dg18_operation_profile_v1()
        self.assertEqual(self.prefix.pending_bytes(),before)


if __name__=='__main__':
    unittest.main(argv=[sys.argv[0],*rest],verbosity=2)
