#!/usr/bin/env python3
"""CAP's later D audit/re-entry mechanics on the actual HSB store and locks.

The pre-existing capture fixture declares constructed native/process/provider
and accepted-C seams. This fixture additionally supplies constructed completed
rotation/receiving and canonical current-generation/route observations. They
are not native, cold-receiver or entitled-governor evidence. New CAP APIs, D-only
reservation/obligation/RETURN/JOIN writes, actual HSB rebind/locking, immutable
checkpoint retention and loss/readback behavior execute unchanged. Only the
private selected-owner entitlement check is replaced for positive tail cases.
The current 0.174 transport's unsupported child/tool refusal is not changed.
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
import sys
import types
import unittest
from unittest import mock

sys.dont_write_bytecode = True
parser = argparse.ArgumentParser(add_help=False)
parser.add_argument('--repo-root', type=Path, required=True)
parser.add_argument('--pending-source', type=Path, required=True)
parser.add_argument('--host-binding-source', type=Path)
args, rest = parser.parse_known_args()
ROOT = args.repo_root.resolve(strict=True)
FIXTURES = ROOT / 'fixtures/operational-evidence/native-episode-controls'
HSB = args.host_binding_source or ROOT / 'source-peers/native-runtime/skills/implementaudit/scripts/host-session-binding.py'
saved = sys.argv
sys.argv = [sys.argv[0], '--repo-root', str(ROOT), '--pending-source', str(args.pending_source.resolve()),
            '--capture-fixture', str(FIXTURES / 'test_native_checkpoint_retention.py')]
try:
    spec = importlib.util.spec_from_file_location('_dg18_audit_prefix', FIXTURES / 'test_dg18_maintenance_prefix.py')
    M = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = M
    spec.loader.exec_module(M)
finally:
    sys.argv = saved


class MaintenanceAuditTail(unittest.TestCase):
    constructed_terminal_discharge = True
    def setUp(self):
        fixture = M.C.SUPPORT.canonical_unbound_fixture
        def materialize(*values, **kw):
            root, scripts = fixture(*values, **kw)
            (scripts / 'host-session-binding.py').write_bytes(HSB.read_bytes())
            return root, scripts
        with mock.patch.object(M.C.SUPPORT, 'canonical_unbound_fixture', side_effect=materialize):
            self.prefix = M.MechanicalMaintenancePrefix(
                'test_real_three_stage_owner_prefix_preserves_every_pending_row_and_nonawarding_floor')
            self.prefix.setUp()
        self.addCleanup(self.prefix.doCleanups)
        self.cap, self.P = self.prefix.cap, self.prefix.P
        self.cap.selected['root_agent_path'] = '/root'
        self.cap.provider.WINDOW_PROFILE_V2 = 'codex-app-server-stable-owned-stdio-window-v2'
        self.cap.provider.selected_source_profile_v1 = lambda:self.cap.selected['profile_id']
        # The base historical fixture uses an unselected scanner. The actual
        # selected reservation path passes the exact CLI version and retains
        # timestamps/physical line identity needed by its freshness check.
        self.P.scan_source.side_effect = lambda path,prefix=None,**kw:self.P._scan_source_unheld(
            path,prefix,native_cli_version='0.153.4')
        self.patch(self.P, '_dg18_arm_claim_latch_v1', side_effect=lambda *a, **k:contextlib.nullcontext())
        self.prefix.complete()
        self.records = self.cap.all_records()['records']
        self.pins = self.cap.all_records()['pins']
        self.d = copy.deepcopy(self.records[-1]['boundaries'][1]['scope'])
        self.child = '33333333-3333-3333-3333-333333333333'
        self.route_state, self.route_exit_failure = 'OPEN', False
        self.receipt = self.cap.receipt.replace('G0001', 'G0003').replace('d'*40, '9'*40)
        options = copy.copy(self.cap.args)
        options.expected_generation, options.reason = 'G0001', 'constructed-accepted-rotation-owner-binding'
        options.continuity_generation, options.continuity_receipt = 'G0003', self.receipt
        with contextlib.redirect_stdout(io.StringIO()):
            self.P.CORE.command_rebind(options)
        binding = self.P.attribution(self.cap.store, self.cap.session, self.cap.owner_id)
        self.cap.current.update(continuity_generation='G0003', continuity_receipt=self.receipt)
        self.joined = {'receipt_token':self.receipt, 'pointer_oid':'1'*40, 'epoch_oid':'2'*40,
            'marker_oid':'3'*40, 'pointer':{'constructed':'completed canonical rotation observation'},
            'protected_manifest':{'constructed':'retained projection'}, 'archive_manifest':{'constructed':'retained archive'},
            'state_bytes':b'constructed current STATE observation\n', 'roadmap_bytes':b'constructed current ROADMAP observation\n'}
        self.canonical_owner = {'repo':self.cap.repo, 'controller':self.cap.args.controller_id,
            'claim_id':self.cap.args.claim_id, 'run_root':self.cap.run, 'run_root_identity':'runs/constructed'}
        self.expected = {'claim_source_sha256':'c'*64, 'controller':self.cap.args.controller_id,
            'claim_id':self.cap.args.claim_id, 'explicit_run_root':str(self.cap.run)}
        self.claim = types.SimpleNamespace(require_current_generation_join_v1=lambda _:copy.deepcopy(self.joined))
        self.claim.current_generation_observation_v1 = self.constructed_current_read
        self.claim.rotation_lease = lambda _:contextlib.nullcontext()
        # This bank's canonical JOIN is already an explicit nomination. The
        # new terminal Git artifact is nominated here too; the separate
        # discharge bank executes its real Git/retention/CAS and pure reader.
        if self.constructed_terminal_discharge and hasattr(self.P, '_dg18_publish_discharge_v1'):
            self.patch(self.P, '_dg18_prepare_discharge_v1', return_value=(b'constructed terminal nomination',
                {'blob_oid':'a'*40,'bytes':31,'sha256':'b'*64}))
            def terminal(*values,save_release):
                if save_release is not None:
                    save_release()
                return {'status':'DG18_MAINTENANCE_DISCHARGED','authority_ceiling':'NONE'}
            self.patch(self.P, '_dg18_publish_discharge_v1',side_effect=terminal)
        self.patch(self.P, '_dg18_selected_claim_v1', return_value=(self.claim, self.expected))
        # The composed D audit acquires its selected CLAIM through one fresh
        # runtime before the validator above. Like the other canonical seams of
        # this bank, that acquisition is an explicit nomination; the actual
        # acquisition/refusal predicates are test_dg18_d_runtime_scope's.
        claim_raw = b'CONSTRUCTED NOMINATED CLAIM SOURCE\n'
        self.cap.selected['producer_dependencies'] = {'claim-run-rotation.py': {
            'path':str(self.cap.repo/'claim-run-rotation.py'), 'bytes':len(claim_raw),
            'sha256':hashlib.sha256(claim_raw).hexdigest()}}
        nominated_runtime = self.cap.provider._np_runtime
        def runtime(*values):
            values = list(nominated_runtime(*values))
            values[0] = copy.deepcopy(self.cap.selected)
            values[3] = types.SimpleNamespace(load_live_claim_v1=lambda pin, read:self.claim)
            return tuple(values)
        self.cap.provider._np_runtime = runtime
        self.patch(self.P, '_dg18_claim_effect_owner_v1', side_effect=lambda *a, **k:contextlib.nullcontext(self.canonical_owner))
        self.patch(self.P, '_dg18_require_denial_v1', return_value='constructed-existing-canonical-latch')
        self.route = types.SimpleNamespace(current_controller=self.cap.read_current,
            current_route_observation_v1=self.route_read)
        # Preserve this bank's existing explicit canonical/route nominations.
        # The separate actual-owner witness and actual public-route controls
        # qualify the production current-read/lifetime composition. No product
        # fallback accepts these fixture objects or their supplied mappings.
        self.patch(self.P, '_dg18_d_current_route_v1', side_effect=self.constructed_current_route)
        self.cap.provider._np_module = lambda *a:self.route
        self.opening = {'opening_digest':'sha256:'+'7'*64, 'open_record_oid':'8'*40,
            'open_record_identity':'sha256:'+'8'*64, 'logical_task':'D-audit', 'selected_child_role':'audit-state',
            'host_and_scope':{'controller_id':self.cap.args.controller_id,'claim_id':self.cap.args.claim_id,
                'explicit_run_root':str(self.cap.run), 'host_session_id':self.cap.session,
                'continuity_receipt':self.receipt, 'host_binding_generation':binding['binding_generation']}}
        self.policy = {'descriptor':{'authenticating_source_owner':{'constructed':'source-bound native acquisition'}},
                       'policy_digest':'4'*64}
        self.patch(self.P.OBSERVATION, 'fixed_policy', return_value=self.policy)
        self.patch(self.P.OBSERVATION, 'fresh_child_boundary', side_effect=lambda context:context['fresh_child_boundary'])
        self.patch(self.P.OBSERVATION, 'bind_nonprotected_sources', side_effect=lambda *a:self.source_binding())
        self.actual_result = None
        self.patch(self.P.OBSERVATION, 'actual_result', side_effect=lambda *a, **k:copy.deepcopy(self.actual_result))
        self.accepted = {'constructed':'exact native D result accepted by fixed governor seam'}
        self.patch(self.P.OBSERVATION, 'acceptance', return_value=self.accepted)
        self.acquisition = {'profile':{}, 'origin_validated':True, 'episode_record_bound':True,
            'episode':{'constructed':'native D source acquisition seam'}, 'terminal_effect_release_qualified':True}
        self.patch(self.P.OBSERVATION, 'acquire_episode', side_effect=lambda *a, **k:copy.deepcopy(self.acquisition))
        self.seed_receiving()

    def patch(self, target, name, **kw):
        patch = mock.patch.object(target, name, **kw)
        result = patch.start()
        self.addCleanup(patch.stop)
        return result

    @contextlib.contextmanager
    def constructed_current_read(self, owner):
        joined = self.claim.require_current_generation_join_v1(owner)
        current = self.cap.read_current(owner['repo'], owner['controller'])
        active = True
        class Read:
            def joined_generation_v1(inner):
                self.P.require(active, 'CONSTRUCTED_CURRENT_READ_CLOSED')
                return copy.deepcopy(joined)
            def current_controller_bytes_v1(inner):
                self.P.require(active, 'CONSTRUCTED_CURRENT_READ_CLOSED')
                return self.P.canonical(current)
        try:
            yield Read()
        finally:
            active = False

    @contextlib.contextmanager
    def constructed_current_route(self, claim, owner, route, read):
        joined = read.joined_generation_v1()
        current = json.loads(read.current_controller_bytes_v1())
        with self.route_read(owner['repo'], owner['controller']) as view:
            yield view
            # Retain this fixture's prior closing-current and all-nine-field
            # JOIN refusal observations despite the new production API shape.
            self.P.require(self.cap.read_current(owner['repo'], owner['controller']) == current,
                           'MAINTENANCE_D_AUDIT_OWNERS_CHANGED_DURING_READ')
            again = claim.require_current_generation_join_v1(owner)
            self.P.require(all(again[key] == joined[key] for key in ('pointer', 'pointer_oid', 'marker_oid', 'epoch_oid',
                'receipt_token', 'protected_manifest', 'archive_manifest', 'state_bytes', 'roadmap_bytes')),
                'MAINTENANCE_D_AUDIT_REENTRY_CHANGED')

    @contextlib.contextmanager
    def route_read(self, *_):
        class View:
            def scope_bytes(inner):
                return self.P.canonical({'route':{'decision':'REQUIRED', 'route_state':self.route_state,
                    'record_oid':('5' if self.route_state == 'OPEN' else '6')*40},
                    'satisfaction':None if self.route_state != 'SATISFIED' else 'sha256:'+'a'*64})
            def opening_bytes(inner):
                return self.P.canonical(self.opening)
        before = copy.deepcopy((self.opening,self.route_state))
        yield View()
        if self.route_exit_failure or before != (self.opening,self.route_state):
            raise self.P.Refusal('CONSTRUCTED_STRICT_ROUTE_CLOSING_REFUSAL')

    def seed_receiving(self):
        """Explicit prior-milestone seam, never called actual native receiving."""
        expected = {
            'ROTATION_SPENT':{'claim_sha256','source_ref','ready_oid','grant_oid','claimed_oid','claimed_sha256',
                'claimed_bytes','reservation_id','transaction_id','executor_sha256'},
            'ROTATED':{'claim_sha256','receipt_token','pointer_oid','marker_oid','epoch_oid','archive_manifest_oid',
                'archive_manifest_sha256','protected_manifest_sha256','state_sha256','roadmap_sha256',
                'predecessor_receipt','rotation_spend_digest'},
            'RECEIVED':{'claim_sha256','receipt_token','pointer_oid','epoch_oid','rotated_digest','receiver_process',
                'protected_manifest_sha256','archive_manifest_sha256','state_sha256','roadmap_sha256'}}
        with self.P.CORE.writer_lock(self.cap.store):
            for kind, keys in expected.items():
                state = self.cap.state()
                values = {key:'constructed-prior-owner-observation' for key in keys}
                values.update({key:self.joined[key] for key in ('receipt_token','pointer_oid','epoch_oid') if key in keys})
                if kind == 'ROTATED':
                    values['predecessor_receipt'] = self.cap.receipt.replace('G0001','G0002')
                self.P._dg18_save_effect_v1(self.P._dg18_selected_owner_context_v1(),state,self.prefix.pending_bytes(),
                    state['dg18_maintenance'],self.pins,kind,values)

    def source_binding(self):
        state = self.cap.state()
        source = state['source']
        return {'profile_id':self.cap.selected['profile_id'], '_source_profile_code_pins':self.P.nonprotected_code_identity(),
            'parent_identity':{'thread_id':self.cap.session,'agent_path':'/root'},
            'actual_child_identity':{'thread_id':self.child,'agent_path':'/root/D-audit'},
            'canonical_episode_binding':copy.deepcopy(self.opening), 'fresh_child_boundary':{'constructed':True},
            'parent':{'path':str(self.cap.source),'physical':source['physical'],'metadata':{'sha256':source['session_meta_sha256']}},
            'open':{'path':str(self.cap.source),'locator':{'offset':source['prefix_bytes']+100,'bytes':20},
                    'timestamp':'2026-12-31T00:00:00Z'}}

    def entitled(self):
        return mock.patch.object(self.P,'_dg18_require_effect_entitlement_v1',return_value=None)

    def open_audit(self):
        return self.P.advance_selected_dg18_d_audit_v1('AUDIT_READY')

    def reserve(self, *, scope=None, child=None):
        return self.P.operate(self.cap.store,self.cap.session,self.cap.owner_id,'reserve',{
            'child_id':child or self.child, 'scope':copy.deepcopy(scope or [self.d]), 'bounded_purpose':'constructed D-only audit',
            'observation_source':{key:{} for key in ('open','spawn_call','spawn_output','child_activation','parent_turn_start')}})

    def call(self, action, request):
        return self.P.operate(self.cap.store,self.cap.session,self.cap.owner_id,action,request)

    def return_and_join(self):
        observed = self.call('observe-child',{'child_id':self.child})
        identifier = observed['observation_id']
        state = self.cap.state()
        state['assignments'][self.child]['prepared'][identifier] = {'observation':state['assignments'][self.child]['observations'][identifier]}
        self.cap.save(state)
        self.actual_result = {'status':'SUCCEEDED','observation_id':identifier,'return_digest':'d'*64,
                              'evidence':{'constructed':'actual-result native seam'}}
        self.call('return',{'child_id':self.child,'observation_id':identifier,'result_evidence':{'constructed':True}})
        request = {'child_id':self.child,'return_digest':'d'*64,'acceptance':{'constructed':'intent'}}
        joined = self.call('join',request)
        exported = copy.deepcopy(self.cap.export)
        exported['owner']['canonical_opening_digest'] = self.opening['opening_digest']
        exported['episode']['actual_child_identity']['thread_id'] = self.child
        exported['episode']['covered_boundary_versions'] = [self.d]
        exported['episode']['result_digest'] = 'd'*64
        exported['episode']['acceptance_digest'] = self.P.digest(self.P.canonical(self.accepted))
        exported['lifecycle']['join'].update(covered=[self.d],pending_consumed=True)
        self.cap.export = exported
        return joined, request

    def test_no_entitlement_does_not_authorize_audit(self):
        before = self.prefix.pending_bytes()
        with self.assertRaisesRegex(self.P.Refusal,'DG18_D_AUDIT_EFFECT_ENTITLEMENT_UNPROVED'):
            self.open_audit()
        self.assertEqual(self.prefix.pending_bytes(),before)
        with self.assertRaises(self.P.Refusal):
            self.reserve()
        self.assertEqual(self.prefix.pending_bytes(),before)

    def test_missing_cold_receiving_refuses_even_constructed_entitlement(self):
        state = self.cap.state()
        operation = state['dg18_maintenance']
        operation['effects'] = [row for row in operation['effects'] if row['kind'] != 'RECEIVED']
        state['dg18_maintenance'] = self.P._dg18_maintenance_seal_v1(operation)
        self.cap.save(state)
        before = self.prefix.pending_bytes()
        with self.entitled(),self.assertRaisesRegex(self.P.Refusal,'REQUIRES_COLD_RECEIVING'):
            self.open_audit()
        self.assertEqual(self.prefix.pending_bytes(),before)

    def test_actual_store_exact_d_audit_join_and_current_reentry_release(self):
        original = copy.deepcopy(self.cap.state()['observations'])
        with self.entitled():
            result = self.open_audit()
            self.assertEqual(result['status'],'D_AUDIT_ONLY')
            self.reserve()
            joined, request = self.return_and_join()
            self.assertEqual(joined['covered'],[self.d])
            with self.assertRaisesRegex(self.P.Refusal,'REENTRY_NOT_SATISFIED'):
                self.P.advance_selected_dg18_d_audit_v1('RELEASED')
            self.route_state = 'SATISFIED'
            release = self.P.advance_selected_dg18_d_audit_v1('RELEASED')
            self.assertEqual(release['status'],'D_RELEASED_MECHANICAL_ONLY')
            before = self.prefix.pending_bytes()
            self.assertEqual(self.call('join',request),joined)
            self.assertEqual(self.P.advance_selected_dg18_d_audit_v1('RELEASED')['status'],'RETAINED_D_AUDIT_NO_EFFECT')
            self.assertEqual(self.prefix.pending_bytes(),before)
            read = self.P.read_selected_dg18_d_audit_v1()
        self.assertEqual(read['status'],'D_RELEASED_MECHANICAL_ONLY')
        self.assertEqual(read['ordinary_effect_entitlement'],'NONE')
        self.assertEqual(read['D_audit_scope'],[self.d])
        self.assertEqual(read['audit_child_thread_id'],self.child)
        for key,value in original.items():
            if key != self.d['id']:
                self.assertEqual(self.cap.state()['observations'][key],value)
        self.assertIn('unresolved-maintenance-signal',{row['id'] for row in read['pending_scope']})

    def test_route_satisfied_alone_never_releases_unjoined_d(self):
        with self.entitled():
            self.open_audit()
            self.route_state = 'SATISFIED'
            before = self.prefix.pending_bytes()
            with self.assertRaisesRegex(self.P.Refusal,'ACCEPTED_JOIN_REQUIRED'):
                self.P.advance_selected_dg18_d_audit_v1('RELEASED')
            self.assertEqual(self.prefix.pending_bytes(),before)

    def test_changed_or_foreign_opening_and_child_fail_before_reservation(self):
        with self.entitled():
            self.open_audit()
            before = self.prefix.pending_bytes()
            with self.assertRaisesRegex(self.P.Refusal,'NONPROTECTED_RESERVED_ACTUAL_CHILD_DIFFERS'):
                self.reserve(child='44444444-4444-4444-4444-444444444444')
            self.assertEqual(self.prefix.pending_bytes(),before)
            self.opening['opening_digest'] = 'sha256:'+'e'*64
            with self.assertRaisesRegex(self.P.Refusal,'OPENING_CHANGED'):
                self.reserve()
            self.assertEqual(self.prefix.pending_bytes(),before)

    def test_changed_canonical_generation_refuses_before_audit_or_release(self):
        with self.entitled():
            self.open_audit()
            self.reserve()
            self.return_and_join()
            self.route_state = 'SATISFIED'
            self.joined['pointer_oid'] = 'f'*40
            before = self.prefix.pending_bytes()
            with self.assertRaisesRegex(self.P.Refusal,'RECEIVED_GENERATION_CHANGED'):
                self.P.advance_selected_dg18_d_audit_v1('RELEASED')
            self.assertEqual(self.prefix.pending_bytes(),before)

    def test_audit_scope_cannot_sweep_unrelated_pending(self):
        with self.entitled():
            self.open_audit()
            before = self.prefix.pending_bytes()
            extra = next(row for row in self.P.outstanding(self.cap.state()) if row['id'] != self.d['id'])
            with self.assertRaises(self.P.Refusal):
                self.reserve(scope=[self.d,extra])
            self.assertEqual(self.prefix.pending_bytes(),before)

    def test_strict_route_exit_refusal_does_not_record_audit_ready(self):
        self.route_exit_failure = True
        before = self.prefix.pending_bytes()
        with self.entitled(),self.assertRaisesRegex(self.P.Refusal,'STRICT_ROUTE_CLOSING_REFUSAL'):
            self.open_audit()
        self.assertEqual(self.prefix.pending_bytes(),before)

    def test_complete_audit_ready_write_lost_reply_is_exact_readback(self):
        save = self.P.save
        def lost(*a):
            save(*a)
            raise OSError('constructed completed audit-ready write; reply lost')
        with self.entitled(),mock.patch.object(self.P,'save',side_effect=lost):
            with self.assertRaisesRegex(OSError,'reply lost'):
                self.open_audit()
        before = self.prefix.pending_bytes()
        with mock.patch.object(self.P,'save',side_effect=AssertionError('no second write')):
            self.assertEqual(self.open_audit()['status'],'RETAINED_D_AUDIT_NO_EFFECT')
        self.assertEqual(self.prefix.pending_bytes(),before)

    def test_two_actual_hsb_writers_record_one_audit_open(self):
        with self.entitled(),ThreadPoolExecutor(max_workers=2) as workers:
            results = list(workers.map(lambda _:self.open_audit(),range(2)))
        self.assertEqual({row['status'] for row in results},{'D_AUDIT_ONLY','RETAINED_D_AUDIT_NO_EFFECT'})
        self.assertEqual([row['kind'] for row in self.cap.state()['dg18_maintenance']['effects']].count('AUDIT_READY'),1)

    def test_stopped_after_audit_ready_remains_denied_and_history_readable(self):
        with self.entitled():
            self.open_audit()
        self.prefix.operate('stop')
        before = self.prefix.pending_bytes()
        with self.entitled(),self.assertRaisesRegex(self.P.Refusal,'HELD_OPERATION_REQUIRED'):
            self.reserve()
        self.assertEqual(self.prefix.pending_bytes(),before)
        self.assertEqual(self.prefix.operate('status')['operation']['state'],'STOPPED')

    def test_release_lost_reply_uses_status_without_replaying_any_effect(self):
        with self.entitled():
            self.open_audit();self.reserve();self.return_and_join();self.route_state='SATISFIED'
            save = self.P.save
            def lost(*a):
                save(*a)
                raise OSError('constructed completed release write; reply lost')
            with mock.patch.object(self.P,'save',side_effect=lost),self.assertRaisesRegex(OSError,'reply lost'):
                self.P.advance_selected_dg18_d_audit_v1('RELEASED')
        before = self.prefix.pending_bytes()
        self.cap.source.unlink()
        with mock.patch.object(self.P,'_dg18_selected_owner_context_v1',side_effect=AssertionError('historical status only')):
            operation = self.prefix.operate('status')['operation']
        self.assertIsNotNone(self.P._dg18_effect_cell_v1(operation,'RELEASED'))
        self.assertEqual(self.prefix.pending_bytes(),before)


if __name__ == '__main__':
    print(json.dumps({'scope':'CONSTRUCTED_NATIVE_CANONICAL_OBSERVATIONS_ACTUAL_CAP_HSB_D_AUDIT_MECHANICS',
        'pending_source':{'path':str(args.pending_source.resolve()),'bytes':args.pending_source.stat().st_size,
                          'sha256':hashlib.sha256(args.pending_source.read_bytes()).hexdigest()},
        'host_binding_source':{'path':str(HSB.resolve()),'sha256':hashlib.sha256(HSB.read_bytes()).hexdigest()},
        'native_model_requests':0},sort_keys=True),flush=True)
    unittest.main(argv=[sys.argv[0],*rest])
