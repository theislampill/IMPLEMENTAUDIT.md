#!/usr/bin/env python3
"""Mechanical CAP HEALTH_PROVED/ROTATED/RECEIVED on actual store and Git bytes.

This reuses the closed current-window receiver fixture: its private selection,
inert image, process identities and clocks are constructed, while its actual
v5 activation/grant/preparation/window/image validators run. The capture fixture
also constructs native/provider/current-route/C-JOIN observations. This bank
adds a named selected-completion nomination seam and canonical generation JOIN
view seam; neither is authentic sender, Windows, grant, rotation or governor
evidence. Git blobs/refs/anchors, CAP HSB lock/checkpoints/spend/cells, exact
native validators and a real separate receiving process execute unchanged.
Actual public CLAIM/rotation and real-pipe completion are separate banks.
"""
from __future__ import annotations
import argparse
import contextlib
import copy
import hashlib
import importlib.util
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import types
import unittest
from unittest import mock

sys.dont_write_bytecode = True
parser = argparse.ArgumentParser(add_help=False)
parser.add_argument('--repo-root', type=Path, required=True)
parser.add_argument('--pending-source', type=Path, required=True)
parser.add_argument('--host-binding-source', type=Path, required=True)
args, rest = parser.parse_known_args()
ROOT = args.repo_root.resolve(strict=True)
FIXTURES = ROOT / 'fixtures/operational-evidence/native-episode-controls'
PENDING = args.pending_source.resolve(strict=True)
HSB = args.host_binding_source.resolve(strict=True)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


saved = sys.argv
sys.argv = [sys.argv[0], '--repo-root', str(ROOT), '--pending-source', str(PENDING),
            '--capture-fixture', str(FIXTURES / 'test_native_checkpoint_retention.py')]
try:
    M = load('_dg18_receiving_prefix', FIXTURES / 'test_dg18_maintenance_prefix.py')
    V = load('_dg18_receiving_v5', ROOT / 'fixtures/canonical-state-rotation/native_window_v2_test.py')
finally:
    sys.argv = saved


@unittest.skipUnless(V.POSIX_DESCRIPTOR_SCOPE and hasattr(os, 'fork'),
    'Constructed retained-descriptor and real fork controls are POSIX only; Windows is not qualified')
class MechanicalMaintenanceReceiving(unittest.TestCase):
    def setUp(self):
        self.v = V.ActualV5Receiver('test_positive_READY_and_CLAIMED_traverse_actual_v5_owner')
        self.v.setUp()
        self.addCleanup(self.v.doCleanups)
        materialize = M.C.SUPPORT.canonical_unbound_fixture
        def actual_hsb(*values, **kw):
            root, scripts = materialize(*values, **kw)
            (scripts / 'host-session-binding.py').write_bytes(HSB.read_bytes())
            return root, scripts
        with mock.patch.object(M.C.SUPPORT, 'canonical_unbound_fixture', side_effect=actual_hsb):
            self.prefix = M.MechanicalMaintenancePrefix(
                'test_real_three_stage_owner_prefix_preserves_every_pending_row_and_nonawarding_floor')
            self.prefix.setUp()
        self.addCleanup(self.prefix.doCleanups)
        self.cap, self.P = self.prefix.cap, self.prefix.P
        self.patch(self.P, '_dg18_arm_claim_latch_v1', side_effect=lambda *a, **k:contextlib.nullcontext())
        self.cap.live['producer_process'] = copy.deepcopy(self.v.processes[41])
        self.cap.live['host_process'] = copy.deepcopy(self.v.processes[42])
        self.cap.selected['window_activation'] = {'host':{'model':self.v.host['model']}}
        self.cap.provider.WINDOW_PROFILE_V2 = 'codex-app-server-stable-owned-stdio-window-v2'
        self.source_path = self.cap.scripts / 'compaction-source-owner-codex-app.py'
        # Fixed selected nomination seam, installed before W0 pins its exact
        # physical bytes. It does not stand in for actual BSO completion proof.
        self.source_path.write_text('import copy\n'
            'def _prepared_rotation_producer_v1(*args): return None\n'
            'def read_prepared_dg18_health_completion_v1(runtime,*args):\n'
            '    return copy.deepcopy(_completion)\n', encoding='utf-8')
        self.source = load('_dg18_selected_completion_' + str(id(self)), self.source_path)
        self.source._np_selection = self.cap.provider._np_selection
        self.source.selected_source_pin_v1 = self.cap.provider.selected_source_pin_v1
        self.cap.provider.read_prepared_dg18_health_completion_v1 = self.source.read_prepared_dg18_health_completion_v1
        self.cap.provider._prepared_rotation_producer_v1 = self.source._prepared_rotation_producer_v1
        def exact_pin(pin, maximum, custody):
            raw = Path(pin['path']).read_bytes()
            self.assertLessEqual(len(raw), maximum)
            self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()), (pin['bytes'], pin['sha256']))
            return raw
        self.cap.provider._np_read_pin = exact_pin
        # The reused v5 receiver freezes its measurement clock. Captures need
        # increasing points in that same declared constructed clock domain.
        capture_clock = itertools.count(V.MONO - 100_000_000, 1_000_000)
        with mock.patch.object(self.P.time,'monotonic_ns',side_effect=lambda:next(capture_clock)):
            self.prefix.complete()
        retained = self.cap.all_records()
        self.records, self.pins = retained['records'], retained['pins']
        self.align_window_thread()
        self.repo = self.v.tmp
        self.git('init', '-q')
        self.git('config', 'core.autocrlf', 'false')
        self.native_calls = []
        self.claim = types.SimpleNamespace(**vars(V.OWNER))
        self.claim.git = self.owner_git
        self.claim.read_ref = self.read_ref
        self.claim.read_refs = lambda repo, refs:{ref:self.read_ref(repo, ref) for ref in refs}
        self.claim.read_blob = lambda repo, oid:self.git('cat-file', 'blob', oid)
        self.claim.require_anchor = self.require_anchor
        def validate(*values, **kw):
            self.native_calls.append('CLAIMED' if kw.get('claimed') else 'READY')
            return V.OWNER._validate_native_revision_v1(*values, **kw)
        self.claim._validate_native_revision_v1 = validate
        self.claim.projection_helper = lambda:types.SimpleNamespace(
            native_inputs_module_v1=lambda:V.NATIVE,
            _native_subject=lambda predecessor:copy.deepcopy(predecessor['constructed_subject']))
        self.claim.require_current_generation_join_v1 = self.current_join
        self.claim.read_epoch = self.read_epoch
        parent = os.getpid()
        self.claim.native_process_identity_v1 = lambda pid:copy.deepcopy(self.v.processes[pid]) if pid in self.v.processes else {
            'pid':pid, 'creation_filetime':1000 + pid, 'image':str(self.v.image)}
        self.expected = {'claim_source_sha256':self.v.consumer, 'controller':self.v.context['controller'],
            'claim_id':self.v.context['claim_id'], 'explicit_run_root':str(self.cap.run)}
        self.patch(self.P, '_dg18_selected_claim_v1', return_value=(self.claim, self.expected))
        self.patch(self.P, '_dg18_claim_effect_owner_v1', side_effect=lambda *a, **k:contextlib.nullcontext(self.v.context))
        self.patch(self.P, '_dg18_require_denial_v1', return_value='CONSTRUCTED_CANONICAL_OWNER_LATCH_NOMINATION')
        self.refs = self.claim.native_input_revision_refs_v1(self.v.context)
        self.ready_oid = self.put(self.v.source)
        self.grant_oid = self.put(self.v.grant)
        self.set_ref(self.refs['source'], self.ready_oid)
        self.set_ref(self.refs['grant'], self.grant_oid)
        self.claimed = copy.deepcopy(self.v.source)
        self.claimed.update(phase='CLAIMED', executor=copy.deepcopy(self.v.processes[parent]),
            transaction_id='1'*32, ready_oid=self.ready_oid)
        wire = self.P.canonical({'id':61, 'method':'turn/start', 'params':{
            'threadId':self.cap.session, 'model':self.v.host['model'],
            'input':[{'type':'text', 'text':'constructed bounded health request'}]}})
        spent = self.P.spend_selected_dg18_health_once_v1(wire,
            operation_id=self.cap.state()['dg18_maintenance']['operation_id'],
            selection_sha256=self.cap.selection_pin['sha256'], lifetime=self.records[0]['lifetime'])
        self.source._completion = {'schema':'implementaudit.dg18-owned-health-completion.v1',
            'operation_id':self.cap.state()['dg18_maintenance']['operation_id'],
            'selection_sha256':self.cap.selection_pin['sha256'], 'k3_pin':self.pins[-1],
            'lifetime':self.records[0]['lifetime'], 'request':spent['health_spend']['request'],
            'thread_id':self.cap.session, 'turn_id':self.v.binding['turn_id'],
            'start_reply':{'id':61,'result':{'turn':{'id':self.v.binding['turn_id']}}},
            'terminal':copy.deepcopy(self.v.source['terminal_receipt']),
            'closing_read_sha256':'a'*64, 'closing_read_ordinal':7, 'raw_epoch':8, 'authority_ceiling':'NONE'}
        self.preparation = types.SimpleNamespace(request_oid=self.v.source['preparation']['request_oid'])

    def patch(self, target, name, **kw):
        patch = mock.patch.object(target, name, **kw)
        result = patch.start()
        self.addCleanup(patch.stop)
        return result

    def align_window_thread(self):
        v = self.v
        for held in v.held:
            held.close()
        thread = self.cap.session
        v.activation['thread_id'] = thread
        v.provider['root_thread_id'] = thread
        v.provider['window_activation'] = copy.deepcopy(v.activation)
        provider_raw = V.OWNER.canonical(v.provider)
        v.selected['provider_selection_sha256'] = V.sha(provider_raw)
        decision = V.OWNER.decode_json((v.tmp/'window-issuer-decision.json').read_bytes())
        decision['activation_sha256'] = V.sha(V.OWNER.canonical(v.activation))
        decision_raw = V.OWNER.canonical(decision)
        v.selected['owner_decision_locator'] = 'sha256:' + V.sha(decision_raw)
        (v.tmp/'provider.json').write_bytes(provider_raw)
        (v.tmp/'window-issuer-decision.json').write_bytes(decision_raw)
        v.grant.update(thread_id=thread, activation_sha256=decision['activation_sha256'],
            provider_selection_sha256=v.selected['provider_selection_sha256'],
            owner_decision_locator=v.selected['owner_decision_locator'])
        v.binding.update(thread_id=thread, activation_sha256=decision['activation_sha256'],
            grant_sha256=V.sha(V.OWNER.canonical(v.grant)))
        observation = V.NATIVE._RotationInputLease(v.complete_state()).observation
        v.source.update(binding=copy.deepcopy(v.binding),
            provider_selection_sha256=v.selected['provider_selection_sha256'],
            **{key:copy.deepcopy(observation[key]) for key in ('exact_usage','reported_window','cutoff_revision',
                'terminal_receipt','context_health_bp','authority_ceiling','health_semantics')})
        paths = [v.tmp/name for name in ('constructed-producer.py.txt','provider.json',
            'selected-stable-release.json','window-issuer-decision.json')]
        v.held = tuple(v.stack.enter_context(V.OWNER.PinnedFile(path,max_bytes=512*1024 if index==0 else 16384))
            for index,path in enumerate(paths))
        self.patch(V.OWNER, '_NATIVE_PRIVATE_PROFILE_V1', new=(v.tmp,v.selected,v.held))

    def git(self, *values, data=None, check=True):
        result = subprocess.run(['git','-C',str(self.repo),*values],input=data,stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,check=False)
        if check and result.returncode:
            raise AssertionError(result.stderr.decode(errors='replace'))
        return result.stdout

    def owner_git(self, repo, *values, **kw):
        return self.git(*values, data=kw.get('data'), check=kw.get('check',True))

    def put(self, value):
        raw = value if isinstance(value,bytes) else self.claim.canonical(value)
        return self.git('hash-object','-w','--stdin',data=raw).decode().strip()

    def set_ref(self, ref, oid):
        self.git('update-ref',ref,oid)

    def read_ref(self, repo, ref):
        raw = self.git('rev-parse','--verify',ref,check=False).decode().strip()
        return raw or None

    def anchor(self, oid):
        self.set_ref(self.claim.anchor_ref(self.v.context,oid),oid)

    def require_anchor(self, context, oid):
        if self.read_ref(self.repo,self.claim.anchor_ref(context,oid)) != oid:
            raise self.claim.RotationError('constructed Git retention anchor missing')

    def prove(self):
        return self.P.record_selected_dg18_health_proved_v1(self.cap.provider._np_runtime(),object(),
            self.source,self.claim,self.preparation)

    def spend(self, *, claimed=None):
        return self.P.spend_selected_dg18_rotation_once_v1(self.claim.canonical(claimed or self.claimed),
            claim_owner=self.claim,**self.expected,source_ref=self.refs['source'],
            expected_source_oid=self.ready_oid,grant_oid=self.grant_oid)

    def entitled(self):
        return mock.patch.object(self.P,'_dg18_require_effect_entitlement_v1',return_value=None)

    def current_join(self, context):
        oid = self.read_ref(self.repo,'refs/constructed/current-join')
        value = self.claim.decode_json(self.claim.read_blob(self.repo,oid))
        value['state_bytes'] = value['state_bytes'].encode()
        value['roadmap_bytes'] = value['roadmap_bytes'].encode()
        return value

    def read_epoch(self, context, epoch):
        oid = self.read_ref(self.repo,'refs/constructed/epoch/'+epoch)
        self.require_anchor(context,oid)
        return self.claim.decode_json(self.claim.read_blob(self.repo,oid)),oid

    def completed_rotation(self):
        self.prove()
        with self.entitled():
            self.spend()
        claimed_oid = self.put(self.claimed)
        self.anchor(claimed_oid)
        self.set_ref(self.refs['source'],claimed_oid)
        predecessor_ref,predecessor_oid = self.v.subject['receipt_token'].split('@')
        archive = {'native_input':{'observation':{**copy.deepcopy(self.v.binding),
            **{key:copy.deepcopy(self.v.source[key]) for key in ('exact_usage','reported_window','cutoff_revision')}}}}
        native = {'authority_ceiling':'NONE','values':{'export':{},'capture':{},'facts':{}},'owner_map':[]}
        for record,pin in zip(self.records,self.pins):
            native['values'][record['checkpoint']] = record
            native['owner_map'].append({'field':'/native_episode/'+record['checkpoint']+'/checkpoint',
                'source_sha256':pin['sha256']})
        protected = {'PRESERVED_PAYLOAD':{'native_episode':native}}
        archive_oid = self.put(archive)
        self.anchor(archive_oid)
        epoch = {'prepared':{'predecessor':{'receipt_ref':predecessor_ref,'receipt_oid':predecessor_oid,
            'constructed_subject':copy.deepcopy(self.v.subject)},'archive_manifest_oid':archive_oid},
            'transition':{'transition_kind':'rotation'}}
        epoch_oid = self.put(epoch)
        self.anchor(epoch_oid)
        self.set_ref('refs/constructed/epoch/G0002',epoch_oid)
        self.joined = {'pointer':{'continuity_epoch':'G0002','archive_manifest_sha256':V.sha(self.claim.canonical(archive)),
            'protected_manifest_sha256':V.sha(self.claim.canonical(protected)),'state_sha256':V.sha(b'constructed STATE\n'),
            'roadmap_sha256':V.sha(b'constructed ROADMAP\n')},'pointer_oid':'1'*40,'marker_oid':'2'*40,
            'epoch_oid':epoch_oid,'receipt_token':predecessor_ref.replace('G0001','G0002')+'@'+'3'*40,
            'archive_manifest':archive,'protected_manifest':protected,'state_bytes':'constructed STATE\n',
            'roadmap_bytes':'constructed ROADMAP\n'}
        self.save_join()

    def save_join(self):
        self.set_ref('refs/constructed/current-join',self.put(self.joined))

    def receive(self, stage='ROTATED'):
        return self.P.receive_selected_dg18_rotation_v1(stage,claim_owner=self.claim)

    def test_health_proof_actual_v5_receiver_exact_git_and_readback(self):
        result = self.prove()
        self.assertEqual(result['status'],'MECHANICAL_HEALTH_PROVED_RECORDED')
        self.assertEqual(self.native_calls,['READY'])
        raw = self.prefix.pending_bytes()
        again = self.prove()
        self.assertEqual(again['status'],'RETAINED_HEALTH_RESULT_READBACK_ONLY')
        self.assertEqual(raw,self.prefix.pending_bytes())
        self.assertEqual(result['milestone']['operands']['ready_oid'],self.ready_oid)

    def test_health_completion_wrong_turn_refuses_before_write(self):
        self.source._completion['turn_id'] = 'foreign-turn'
        before = self.prefix.pending_bytes()
        with self.assertRaisesRegex(self.P.Refusal,'HEALTH_READY_NOT_EXACT_SENT_TURN'):
            self.prove()
        self.assertEqual(before,self.prefix.pending_bytes())

    def test_actual_native_grant_substitution_refuses_before_write(self):
        changed = copy.deepcopy(self.v.grant)
        changed['consumer_sha256'] = '9'*64
        self.set_ref(self.refs['grant'],self.put(changed))
        before = self.prefix.pending_bytes()
        with self.assertRaises(self.claim.RotationError):
            self.prove()
        self.assertEqual(self.native_calls,['READY'])
        self.assertEqual(before,self.prefix.pending_bytes())

    def test_ready_absence_and_oversized_body_refuse_before_allocation(self):
        self.git('update-ref','-d',self.refs['source'])
        with self.assertRaisesRegex(self.P.Refusal,'HEALTH_READY_ABSENT'):
            self.prove()
        self.set_ref(self.refs['source'],self.put(b'x'*(1024*1024+1)))
        before = self.prefix.pending_bytes()
        with mock.patch.object(self.claim,'read_blob',side_effect=AssertionError('oversized body read')):
            with self.assertRaises(self.P.Refusal):
                self.prove()
        self.assertEqual(before,self.prefix.pending_bytes())

    def test_ready_ref_bookend_race_refuses_without_milestone(self):
        original = self.claim._validate_native_revision_v1
        def race(*values,**kw):
            result = original(*values,**kw)
            self.set_ref(self.refs['source'],self.put(b'changed ready ref'))
            return result
        before = self.prefix.pending_bytes()
        with mock.patch.object(self.claim,'_validate_native_revision_v1',side_effect=race):
            with self.assertRaisesRegex(self.P.Refusal,'CHANGED_DURING_RECEIVING'):
                self.prove()
        self.assertEqual(before,self.prefix.pending_bytes())

    def test_lost_completed_health_write_is_historical_status_only(self):
        save = self.P.save
        def lost(*values,**kw):
            save(*values,**kw)
            raise OSError('constructed complete write lost reply')
        with mock.patch.object(self.P,'save',side_effect=lost),self.assertRaises(OSError):
            self.prove()
        raw = self.prefix.pending_bytes()
        with mock.patch.object(self.P,'_dg18_selected_owner_context_v1',side_effect=AssertionError('no live reacquisition')):
            status = self.prefix.operate('status')
        self.assertIn('HEALTH_PROVED',[cell['kind'] for cell in status['operation']['effects']])
        self.assertEqual(raw,self.prefix.pending_bytes())

    def test_rotation_requires_exact_health_result_and_entitlement(self):
        before = self.prefix.pending_bytes()
        with self.entitled(),self.assertRaisesRegex(self.P.Refusal,'EXACT_HEALTH_RESULT_ABSENT'):
            self.spend()
        self.assertEqual(before,self.prefix.pending_bytes())
        self.prove()
        before = self.prefix.pending_bytes()
        with self.assertRaisesRegex(self.P.Refusal,'DG18_ROTATION_EFFECT_ENTITLEMENT_UNPROVED'):
            self.spend()
        self.assertEqual(before,self.prefix.pending_bytes())

    def test_rotation_first_spend_retry_and_conflicting_transaction(self):
        self.prove()
        with self.entitled():
            first = self.spend()
            self.assertEqual(first['status'],'FIRST_ROTATION_SPEND_RECORDED')
            raw = self.prefix.pending_bytes()
            self.assertEqual(self.spend()['status'],'ALREADY_SPENT_READBACK_ONLY')
            changed = copy.deepcopy(self.claimed)
            changed['transaction_id'] = '2'*32
            with self.assertRaises(self.P.Refusal):
                self.spend(claimed=changed)
        self.assertEqual(raw,self.prefix.pending_bytes())
        self.assertIn('CLAIMED',self.native_calls)

    def test_claimed_bytes_and_expected_old_are_not_caller_substitutable(self):
        self.prove()
        changed = copy.deepcopy(self.claimed)
        changed['binding']['source_bytes'] += 1
        before = self.prefix.pending_bytes()
        with self.entitled(),self.assertRaisesRegex(self.P.Refusal,'NOT_EXACT_READY'):
            self.spend(claimed=changed)
        self.set_ref(self.refs['source'],self.put(b'foreign ref'))
        with self.entitled(),self.assertRaisesRegex(self.P.Refusal,'EXPECTED_OLD_CHANGED'):
            self.spend()
        self.assertEqual(before,self.prefix.pending_bytes())

    def test_rotated_joins_claimed_archive_all_four_checkpoints_and_retry(self):
        self.completed_rotation()
        result = self.receive()
        self.assertEqual(result['status'],'MECHANICAL_ROTATED_RECORDED')
        self.assertFalse(result['D_consumed'])
        raw = self.prefix.pending_bytes()
        self.assertEqual(self.receive()['status'],'RETAINED_MECHANICAL_RECEIVING_NO_EFFECT')
        self.assertEqual(raw,self.prefix.pending_bytes())

    def test_changed_native_archive_or_retained_checkpoint_refuses(self):
        self.completed_rotation()
        original = copy.deepcopy(self.joined)
        before = self.prefix.pending_bytes()
        self.joined['archive_manifest']['native_input']['observation']['thread_id']='foreign'
        self.save_join()
        with self.assertRaisesRegex(self.P.Refusal,'NO_EXACT_NATIVE_OWNER_RESULT'):
            self.receive()
        self.joined = original
        self.joined['protected_manifest']['PRESERVED_PAYLOAD']['native_episode']['values']['K3']['checkpoint_digest']='f'*64
        self.save_join()
        with self.assertRaisesRegex(self.P.Refusal,'RETAINED_CHECKPOINT_CHANGED'):
            self.receive()
        self.assertEqual(before,self.prefix.pending_bytes())

    def test_second_current_join_change_refuses_rotated_write(self):
        self.completed_rotation()
        original = self.claim.require_current_generation_join_v1
        count = 0
        def change(context):
            nonlocal count
            value = original(context)
            count += 1
            if count == 2:
                value['marker_oid'] = '9'*40
            return value
        before = self.prefix.pending_bytes()
        with mock.patch.object(self.claim,'require_current_generation_join_v1',side_effect=change):
            with self.assertRaisesRegex(self.P.Refusal,'CURRENT_JOIN_CHANGED'):
                self.receive()
        self.assertEqual(before,self.prefix.pending_bytes())

    def test_same_executor_refuses_and_actual_cold_process_receives(self):
        self.completed_rotation()
        self.receive()
        before = self.prefix.pending_bytes()
        with self.assertRaisesRegex(self.P.Refusal,'RECEIVER_IS_ORIGINAL_EXECUTOR_OR_HOST'):
            self.receive('RECEIVED')
        self.assertEqual(before,self.prefix.pending_bytes())
        read_fd,write_fd = os.pipe()
        child = os.fork()
        if child == 0:
            os.close(read_fd)
            try:
                result = self.receive('RECEIVED')
                result = {'status':result['status'],'pid':result['milestone']['operands']['receiver_process']['pid'],
                    'D_consumed':result['D_consumed'],'authority_ceiling':result['authority_ceiling']}
                os.write(write_fd,json.dumps(result).encode())
                os._exit(0)
            except BaseException as exc:
                os.write(write_fd,json.dumps({'error':type(exc).__name__+': '+str(exc)}).encode())
                os._exit(1)
        os.close(write_fd)
        raw = os.read(read_fd,65536)
        os.close(read_fd)
        _,status = os.waitpid(child,0)
        self.assertEqual(status,0,raw)
        result = json.loads(raw)
        self.assertEqual(result['status'],'MECHANICAL_RECEIVED_RECORDED')
        self.assertEqual(result['pid'],child)
        self.assertFalse(result['D_consumed'])
        self.assertEqual(result['authority_ceiling'],'NONE')
        operation = self.cap.state()['dg18_maintenance']
        self.assertEqual(operation['effects'][-1]['operands']['receiver_process']['pid'],child)


if __name__ == '__main__':
    def pin(path):
        raw=Path(path).read_bytes()
        return {'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
    print(json.dumps({'scope':'CONSTRUCTED_OWNER_NOMINATIONS_ACTUAL_CAP_GIT_V5_VALIDATORS_AND_COLD_PROCESS',
        'native_model_requests':0,'pending':pin(PENDING),'hsb':pin(HSB),'fixture':pin(__file__),
        'window_fixture':pin(V.__file__),'prefix_fixture':pin(M.__file__),
        'claim':pin(ROOT/'skills/implementaudit/scripts/claim-run-rotation.py'),
        'methods':unittest.defaultTestLoader.getTestCaseNames(MechanicalMaintenanceReceiving)},sort_keys=True),flush=True)
    unittest.main(argv=[sys.argv[0],*rest])
