#!/usr/bin/env python3
"""Constructed CAP/sole-sender controls; no native execution or effect authority.

The actual HSB/CAP store, checkpoint chain, durable maintenance operation,
bounded source factory, sole pipe reader/writer and health journal execute.
The existing checkpoint fixture supplies declared process/provider/current-route
and prior JOIN observations. A Python pipe peer supplies protocol responses; it
does not launch Codex or a model. Positive sender mechanics replace only the
private selected-owner entitlement check, never a public authorization input.
The physical registered transcript retains the earlier constructed ordinal/
resume grammar; this bank does not qualify authentic0.174 rollout bytes. The
optional explicit claim-latch seam covers only this unbound owner fixture; real
canonical denial/publication compositions must execute the actual CLAIM owner.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

sys.dont_write_bytecode = True
PARSER = argparse.ArgumentParser(add_help=False)
PARSER.add_argument('--repo-root', required=True, type=Path)
PARSER.add_argument('--overlay', type=Path)
PARSER.add_argument('--pending-source', type=Path)
PARSER.add_argument('--host-binding-source', type=Path)
PARSER.add_argument('--source-owner-source', type=Path)
PARSER.add_argument('--constructed-claim-latch', action='store_true')
OPTIONS, UNIT_ARGS = PARSER.parse_known_args()
ROOT = OPTIONS.repo_root.resolve(strict=True)
OVERLAY = OPTIONS.overlay.resolve(strict=True) if OPTIONS.overlay else None
PREFIX = 'source-peers/native-runtime/prospective-or/'
HELPER = 'source-peers/native-runtime/skills/implementaudit/scripts/bounded_source_owner.py'
CAP = 'source-peers/native-runtime/skills/implementaudit/scripts/compaction-audit-pending.py'
# Each retained historical route's exact provider schema (the real CSO refuses a mislabeled selection).
HISTORICAL_SCHEMAS = {
    'codex-app-server-0.153.4-owned-stdio-candidate-v1': 'implementaudit.codex-owned-stdio-provider-selection.v1',
    'codex-app-server-0.166.0-linux-fresh-canary-v1': 'implementaudit.codex-fresh-canary-provider-selection.v1',
    'codex-app-server-0.166.0-linux-prior-mechanical-v1': 'implementaudit.codex0166-mechanical-selection.v1'}


def selected(relative):
    if OPTIONS.source_owner_source and relative == PREFIX + 'compaction-source-owner-codex-app.py':
        return OPTIONS.source_owner_source.resolve(strict=True)
    path = OVERLAY / relative if OVERLAY else ROOT / relative
    return path if path.is_file() else ROOT / relative


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def descriptor(path):
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


HEALTH = load('_dg18_sender_actual_health', selected('scripts/native-health-entry.py'))
OBS = load('_dg18_sender_actual_pipe_fixture', ROOT / 'fixtures/canonical-state-rotation/native_observation_0174_test.py')
saved = sys.argv
sys.argv = [sys.argv[0], '--repo-root', str(ROOT), '--pending-source', str(OPTIONS.pending_source or ROOT / CAP),
            '--capture-fixture', str(ROOT / 'fixtures/operational-evidence/native-episode-controls/test_native_checkpoint_retention.py')]
try:
    M = load('_dg18_sender_actual_cap_fixture', ROOT / 'fixtures/operational-evidence/native-episode-controls/test_dg18_maintenance_prefix.py')
finally:
    sys.argv = saved


PEER = r'''
import json, sys, threading, time
from pathlib import Path
wire = Path(sys.argv[1])
advance = Path(sys.argv[2])
mode = sys.argv[4]
frames = json.loads(Path(sys.argv[3]).read_text())
thread = frames[-1]['params']['threadId']
output = threading.Lock()
def send(value):
    with output:
        print(json.dumps(value, separators=(',', ':')), flush=True)
def unsolicited():
    while not advance.exists():
        time.sleep(.001)
    with output:
        sys.stdout.write('{')
        sys.stdout.flush()
threading.Thread(target=unsolicited, daemon=True).start()
for line in sys.stdin:
    request = json.loads(line)
    with wire.open('ab') as stream:
        stream.write(line.encode())
        stream.flush()
    method = request['method']
    if method == 'initialized':
        continue
    result = {}
    if method in ('thread/start', 'thread/resume', 'thread/read'):
        result = {'thread': {'id': thread, 'path': sys.argv[5]}}
    if method == 'turn/start':
        if mode == 'lost-reply':
            continue
        if mode == 'reply-after-five-seconds':
            time.sleep(5.15)
        identity = 'constructed-health-' + str(request['id'])
        turn = {'id': identity, 'rootTurnId': identity, 'status': 'inProgress', 'items': []}
        send({'method': 'turn/started', 'params': {'threadId': thread, 'turn': turn}})
        result = {'turn': turn}
    send({'id': request['id'], 'result': result})
    if method == 'turn/start':
        send({'method': 'turn/completed', 'params': {'threadId': thread,
              'turn': dict(turn, status='completed')}})
'''


class MaintenanceSender(unittest.TestCase):
    @contextlib.contextmanager
    def composed(self, *, enable_entitlement_seam=True, bind=True, mode='positive', hold=True,
                 historical_profile=None, versioned_peer=False):
        prefix = M.MechanicalMaintenancePrefix('test_real_three_stage_owner_prefix_preserves_every_pending_row_and_nonawarding_floor')
        original_bytes = M.C.SUPPORT.bounded_bytes
        def supplied_owner(path):
            return (OPTIONS.host_binding_source.read_bytes()
                    if OPTIONS.host_binding_source and Path(path).name == 'host-session-binding.py'
                    else original_bytes(path))
        with mock.patch.object(M.C.SUPPORT, 'bounded_bytes', side_effect=supplied_owner):
            prefix.setUp()
        self.addCleanup(prefix.doCleanups)
        cap = prefix.cap
        if OPTIONS.constructed_claim_latch:
            require_arm = mock.patch.object(cap.P, '_dg18_arm_claim_latch_v1',
                side_effect=lambda *args, **kwargs: contextlib.nullcontext())
            require_arm.start()
            self.addCleanup(require_arm.stop)
            # This fixture's repo has no canonical controller. The separate
            # real CLI bank must receive both the actual latch and orphans.
            selected_claim = mock.patch.object(cap.P, '_dg18_selected_claim_v1', return_value=(None, {}))
            checked_absence = mock.patch.object(cap.P, '_dg18_checked_effect_absence_v1', return_value=None)
            for patch in (selected_claim, checked_absence):
                patch.start()
                self.addCleanup(patch.stop)
        self.last_prefix = prefix
        with tempfile.TemporaryDirectory(prefix='constructed-dg18-sender-') as directory:
            view = Path(directory)
            for relative in (PREFIX + 'compaction-source-owner-codex-app.py', PREFIX + 'owned_stdio_loop.py',
                             PREFIX + 'owned_stdio_or_start.py', HELPER):
                target = view / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(selected(relative), target)
            case = OBS.ComposedOwner('test_actual_factory_transfer_and_window_health_reach_same_pipe_fence')
            peer = PEER
            if versioned_peer:
                peer_path = Path(__file__).with_name('dg18_versioned_pipe_peer.py').resolve(strict=True)
                config = {'model':'CONSTRUCTED-NO-MODEL-DISPATCH', 'modelProvider':'constructed',
                    'cwd':str(cap.repo), 'sandbox':{'type':'readOnly'}, 'approvalPolicy':'never',
                    'approvalsReviewer':'user', 'reasoningEffort':'high'}
                usage = {'inputTokens':450000, 'outputTokens':5, 'totalTokens':450005,
                    'cachedInputTokens':0, 'cacheWriteInputTokens':0, 'reasoningOutputTokens':0}
                peer = """
import json,runpy,sys
from pathlib import Path
wire=Path(sys.argv[1]);stimuli=Path(sys.argv[3]);rollout=sys.argv[5]
thread=json.loads(stimuli.read_bytes())[-1]['params']['threadId']
config=stimuli.with_name('effective-config.json');config.write_text(json.dumps(CONFIG))
usage=stimuli.with_name('exact-usage.json');usage.write_text(json.dumps(USAGE))
sys.argv=[PEER,'--thread',thread,'--rollout',rollout,'--config',str(config),'--usage',str(usage),
          '--window','475000','--requests',str(wire),'--sent',str(wire.with_name('replies.jsonl'))]
runpy.run_path(PEER,run_name='__main__')
""".replace('CONFIG',repr(config)).replace('USAGE',repr(usage)).replace('PEER',repr(str(peer_path)))
            with mock.patch.object(OBS, 'ROOT', view), mock.patch.object(OBS, 'BASE', ROOT), \
                    mock.patch.object(OBS, 'CHILD', peer.replace('sys.argv[5]', repr(str(cap.source)))), \
                    mock.patch.object(OBS, 'THREAD', cap.session), \
                    case.composed(mode=mode) as (source, helper, producer, wire, advance):
                # Same explicit acquisition/lifetime seam as the existing CAP
                # composition, now joined to the actual Python transport.
                cap.live['producer_process'] = copy.deepcopy(producer.producer_identity)
                cap.live['host_process'] = copy.deepcopy(producer.process_identity)
                cap.live.update(native_version='codex-cli 0.174.0',
                    native_executable_sha256='943ad74573ce3d54e8d052600ce1a43e2aeeba8b9622743915ec4505c94409c4')
                # The real CSO classifies by the selection's schema too: the retained 0.174 window is v2.
                cap.selected.update(schema='implementaudit.codex-owned-stdio-provider-selection.v2',
                    profile_id=source.WINDOW_PROFILE_V2, cli_version='0.174.0',
                    native_version='codex-cli 0.174.0',
                    native_executable={'bytes': 377832240, 'sha256': cap.live['native_executable_sha256']},
                    runtime_helpers={'bounded_source_owner.py': copy.deepcopy(producer.pins['helper'])},
                    window_activation={'host': {'model': 'CONSTRUCTED-NO-MODEL-DISPATCH'}})
                cap.provider.WINDOW_PROFILE_V2 = source.WINDOW_PROFILE_V2
                if historical_profile is not None:
                    profile, version = historical_profile
                    cap.selected.update(schema=HISTORICAL_SCHEMAS[profile], profile_id=profile, cli_version=version,
                                        native_version='codex-cli ' + version)
                    cap.live['native_version'] = cap.selected['native_version']
                if hold:
                    prefix.complete()
                producer._sealed = copy.deepcopy(cap.live)
                runtime = (copy.deepcopy(cap.selected), None, None, helper, None)
                producer._dg18_runtime = runtime
                self.actual_runtime, self.actual_source, self.advance = runtime, source, advance
                params = {'threadId': cap.session, 'model': 'CONSTRUCTED-NO-MODEL-DISPATCH',
                          'input': [{'type': 'text', 'text': 'constructed one-shot transport control'}]}
                with contextlib.ExitStack() as stack:
                    stack.enter_context(mock.patch.object(source, '_np_selection', side_effect=lambda: copy.deepcopy(cap.selected)))
                    stack.enter_context(mock.patch.object(source, 'selected_source_pin_v1', side_effect=lambda: copy.deepcopy(cap.selection_pin)))
                    stack.enter_context(mock.patch.object(source, 'OWNED_STDIO_SELECTION_PIN', copy.deepcopy(cap.selection_pin)))
                    stack.enter_context(mock.patch.object(source, '_as_capture_v1', side_effect=lambda *args: copy.deepcopy(cap.live)))
                    stack.enter_context(mock.patch.object(source, '_as_provider_guard_v1', side_effect=cap.provider_guard))
                    binder = getattr(helper, 'bind_dg18_maintenance_health_v1', None)
                    if callable(binder):
                        # Exact-owner loading is separately checked by product
                        # controls after pin closure. The CAP implementation,
                        # locks, pending bytes and immutable chain are real here.
                        stack.enter_context(mock.patch.object(helper, '_load_dg18_pending_owner_v1', return_value=cap.P))
                        if enable_entitlement_seam:
                            stack.enter_context(mock.patch.object(helper, '_require_dg18_health_effect_binding_v1', return_value=None))
                            if hasattr(helper, '_require_dg18_post_d_transfer_binding_v1'):
                                stack.enter_context(mock.patch.object(helper, '_require_dg18_post_d_transfer_binding_v1', return_value=None))
                    try:
                        if callable(binder) and bind:
                            helper.prepare_dg18_post_d_interval_v1(runtime, producer, source, deadline=time.monotonic() + 5)
                            binder(runtime, producer, source, params)
                        yield prefix, helper, producer, wire, params, view
                    finally:
                        self.last_requests = [json.loads(line) for line in wire.read_bytes().splitlines()]

    def journal(self, view, suffix='one'):
        journal = HEALTH.EffectJournalV1(view / ('journal-' + suffix + '.jsonl'))
        journal.intend('TURN_START', self.last_prefix.cap.state()['dg18_maintenance']['operation_id'])
        return journal

    def send_and_read(self, producer, params, journal):
        turn = HEALTH.send_turn_once_v1(producer.loop, params, time.monotonic() + 5,
                                       journal, scope=HEALTH.SCOPE_FULL)
        HEALTH.await_terminal_v1(producer.loop, params['threadId'], turn, time.monotonic() + 5, journal)
        return turn

    def wire_turns(self, wire):
        return [json.loads(line) for line in wire.read_bytes().splitlines()
                if json.loads(line)['method'] == 'turn/start']

    def test_actual_d_held_pipe_spend_window_and_completion_join_the_same_rpc_and_turn(self):
        with self.composed(versioned_peer=True) as (prefix, helper, producer, wire, params, view):
            native = load('_dg18_sender_actual_full_window', ROOT/'skills/implementaudit/scripts/canonical_rotation_inputs.py')
            loop, gate = producer.loop, producer._dg18_gate
            same_process, same_pipes = loop.process, (loop._input,loop._output)
            nomination = OBS.binding()
            del nomination['turn_id']
            config = {key:value for key,value in loop._actual_start[1].items() if key!='thread'}
            nomination['host']['effective_config_sha256'] = loop.window_config_digest_v2(config, producer.claim.canonical)
            loop.verify_selected_window_v2(params, nomination, str(prefix.cap.source), producer.claim.canonical)
            loop.arm_next_rotation_observation_v1(params, nomination, native.WindowStateV2)
            journal = self.journal(view)
            turn = self.send_and_read(producer, params, journal)
            journal.close('CONSTRUCTED_CONTROL')
            state = loop.native_state
            fence = loop.rotation_observation_fence_v1(state)
            fence.verify()
            completion = helper.read_dg18_health_completion_v1(self.actual_runtime, producer, self.actual_source)
            actual = prefix.cap.state()['dg18_maintenance']['health_spend']
            request_raw = next(raw for raw in wire.read_bytes().splitlines(keepends=True)
                               if json.loads(raw)['method']=='turn/start')
            request = json.loads(request_raw)
            self.assertEqual(actual['request']['rpc_id'],request['id'])
            self.assertEqual(actual['request']['wire_sha256'],hashlib.sha256(request_raw).hexdigest())
            self.assertEqual(completion['request'],actual['request'])
            self.assertEqual(completion['turn_id'],turn)
            self.assertEqual(turn,'constructed-health-'+str(request['id']))
            self.assertEqual(state._binding['turn_id'],turn)
            self.assertEqual(state._snapshot['usage']['totalTokens'],450005)
            self.assertEqual(state._reported_window['model_context_window'],475000)
            self.assertEqual(state._health(),527)
            self.assertIs(loop.process,same_process)
            self.assertEqual((loop._input,loop._output),same_pipes)
            self.assertIs(loop._dg18_maintenance,gate)
            self.assertEqual(len(self.wire_turns(wire)),1)
            self.assertEqual(loop._wire.hexdigest(),hashlib.sha256(wire.with_name('replies.jsonl').read_bytes()).hexdigest())
            self.assertEqual(prefix.cap.state()['dg18_maintenance']['state'],'D_HELD')
            self.assertIn(gate.held['D'],prefix.cap.P.outstanding(prefix.cap.state()))
            print(json.dumps({'scope':'CONSTRUCTED_OBSERVATION_NOMINATION_REAL_CAP_PIPE_WINDOW_COMPLETION',
                'native_qualification':False,'preparation_or_READY_fabricated':False,
                'rpc_id':request['id'],'turn_id':turn,'wire_sha256':actual['request']['wire_sha256'],
                'completion_sha256':hashlib.sha256(producer.claim.canonical(completion)).hexdigest(),
                'usage':state._snapshot['usage'],'reported_window':475000,'health_bp':527,
                'D_remains_pending':True,'same_process_and_pipes':True,'authority_ceiling':'NONE'}))

    def audit_view_seam(self, producer, *, released=False):
        """Explicit CAP result seam for this sender consumer, not a stored grant.

        Actual CAP route/RECEIVED/JOIN production is tested in its own bank.
        This local fixture has no canonical task and cannot supply that proof.
        """
        gate = producer._dg18_gate
        value = copy.deepcopy(gate.held)
        receipt = 'refs/implementaudit/continuity-receipts/constructed-audit/G0003@' + '9' * 40
        value.update(status='D_RELEASED_MECHANICAL_ONLY' if released else 'D_AUDIT_ONLY',
            ordinary_effect_entitlement='NONE', health_spend=copy.deepcopy(gate.spend),
            receipt_token=receipt, pointer_oid='7'*40, epoch_oid='8'*40,
            rotation_predecessor_receipt=gate.held['current_controller']['continuity_receipt'],
            received_digest='a'*64, opening_digest='sha256:'+'b'*64, audit_ready_digest='c'*64,
            D_audit_scope=[copy.deepcopy(gate.held['D'])], D_consumed=released,
            release_digest='d'*64 if released else None,
            release={'constructed_owner_view': True} if released else None,
            audit_child_thread_id='constructed-D-child', audit_child_identity={'thread_id':'constructed-D-child'})
        value['current_controller']['continuity_receipt'] = receipt
        value['current_binding']['applicable_continuity_receipt'] = receipt
        value['current_route'] = {'decision': 'REQUIRED', 'route_state': 'SATISFIED' if released else 'OPEN'}
        value['opening'] = {'schema':'implementaudit.r0033-current-episode-binding.v1',
            'opening_digest':value['opening_digest'], 'selected_child_role':'audit-state',
            'host_and_scope':{'continuity_receipt':receipt}}
        value['pending_scope'] = [row for row in value['pending_scope'] if not released or row != value['D']]
        return value

    def test_explicit_audit_and_join_receiving_keeps_the_same_sender_and_denies_ordinary_wire(self):
        with self.composed() as (prefix, helper, producer, wire, params, view):
            journal = self.journal(view)
            self.send_and_read(producer, params, journal)
            journal.close('CONSTRUCTED_CONTROL')
            gate = producer._dg18_gate
            before = wire.read_bytes()
            report = self.audit_view_seam(producer)
            with mock.patch.object(prefix.cap.P, 'read_selected_dg18_d_audit_v1', create=True,
                                   side_effect=lambda **kwargs: copy.deepcopy(report)):
                actual = helper.receive_dg18_post_acceptance_audit_v1(
                    self.actual_runtime, producer, self.actual_source, deadline=time.monotonic()+5)
                self.assertEqual(actual['status'], 'D_AUDIT_ONLY')
                self.assertIs(producer.dg18_maintenance_gate_v1(deadline=time.monotonic()+5), gate)
                report = self.audit_view_seam(producer, released=True)
                actual = helper.receive_dg18_post_acceptance_audit_v1(
                    self.actual_runtime, producer, self.actual_source, deadline=time.monotonic()+5)
                self.assertEqual(actual['status'], 'D_RELEASED_MECHANICAL_ONLY')
                self.assertIs(producer.loop._dg18_maintenance, gate)
                with self.assertRaisesRegex(ValueError, 'DG18_ORDINARY_OR_CHILD_REQUEST_WITHHELD'):
                    producer.loop.call('thread/start', {'experimentalRawEvents':True}, time.monotonic()+5)
            self.assertEqual(wire.read_bytes(), before)

    def test_audit_receiver_refuses_changed_original_scope_lineage_pending_or_unjoined_release(self):
        for change in ('D', 'predecessor', 'pending', 'released-without-join', 'absence'):
            with self.subTest(change=change), self.composed() as (prefix, helper, producer, wire, params, view):
                journal = self.journal(view)
                self.send_and_read(producer, params, journal)
                journal.close('CONSTRUCTED_CONTROL')
                report = self.audit_view_seam(producer, released=change=='released-without-join')
                if change=='D': report['D'] = {'id':'foreign','version':1}
                elif change=='predecessor': report['rotation_predecessor_receipt'] = 'unrelated'
                elif change=='pending': report['pending_scope'] = []
                elif change=='released-without-join': report['D_consumed'] = False
                else: report['status'] = 'NO_DG18_MAINTENANCE_HOLD'
                before = wire.read_bytes()
                with mock.patch.object(prefix.cap.P, 'read_selected_dg18_d_audit_v1', create=True, return_value=report):
                    with self.assertRaisesRegex(ValueError, 'DG18_POST_ACCEPTANCE_'):
                        helper.receive_dg18_post_acceptance_audit_v1(
                            self.actual_runtime, producer, self.actual_source, deadline=time.monotonic()+5)
                self.assertIsNone(producer._dg18_gate.audit_binding)
                self.assertEqual(wire.read_bytes(), before)

    def test_audit_receiver_rechecks_the_actual_raw_ingress_fence(self):
        with self.composed() as (prefix, helper, producer, wire, params, view):
            journal = self.journal(view)
            self.send_and_read(producer, params, journal)
            journal.close('CONSTRUCTED_CONTROL')
            report = self.audit_view_seam(producer)
            def advancing(**kwargs):
                self.advance.touch()
                with producer.loop._condition:
                    self.assertTrue(producer.loop._condition.wait_for(lambda:producer.loop._failure is not None, timeout=3))
                return report
            before = wire.read_bytes()
            with mock.patch.object(prefix.cap.P, 'read_selected_dg18_d_audit_v1', create=True, side_effect=advancing):
                with self.assertRaises(ValueError):
                    helper.receive_dg18_post_acceptance_audit_v1(
                        self.actual_runtime, producer, self.actual_source, deadline=time.monotonic()+5)
            self.assertIsNone(producer._dg18_gate.audit_binding)
            self.assertEqual(wire.read_bytes(), before)

    def test_audit_receiver_does_not_accept_a_new_opening_or_revert_a_received_release(self):
        with self.composed() as (prefix, helper, producer, wire, params, view):
            journal = self.journal(view)
            self.send_and_read(producer, params, journal)
            journal.close('CONSTRUCTED_CONTROL')
            report = self.audit_view_seam(producer, released=True)
            with mock.patch.object(prefix.cap.P, 'read_selected_dg18_d_audit_v1', create=True,
                                   side_effect=lambda **kwargs:copy.deepcopy(report)):
                helper.receive_dg18_post_acceptance_audit_v1(
                    self.actual_runtime, producer, self.actual_source, deadline=time.monotonic()+5)
                retained = copy.deepcopy(producer._dg18_gate.audit_binding)
                report = self.audit_view_seam(producer)
                with self.assertRaisesRegex(ValueError, 'DG18_POST_ACCEPTANCE_RETIRED_OR_REPLACED_AUDIT'):
                    helper.receive_dg18_post_acceptance_audit_v1(
                        self.actual_runtime, producer, self.actual_source, deadline=time.monotonic()+5)
                self.assertEqual(producer._dg18_gate.audit_binding, retained)
                report = self.audit_view_seam(producer, released=True)
                report['opening_digest'] = report['opening']['opening_digest'] = 'sha256:'+'e'*64
                with self.assertRaisesRegex(ValueError, 'DG18_POST_ACCEPTANCE_RETIRED_OR_REPLACED_AUDIT'):
                    helper.receive_dg18_post_acceptance_audit_v1(
                        self.actual_runtime, producer, self.actual_source, deadline=time.monotonic()+5)
                self.assertEqual(producer._dg18_gate.audit_binding, retained)

    def test_fresh_journal_cannot_send_a_second_health_turn_for_the_same_held_operation(self):
        with self.composed() as (prefix, helper, producer, wire, params, view):
            cap = prefix.cap
            operation = cap.state()['dg18_maintenance']['operation_id']
            before = {key: copy.deepcopy(cap.state()[key]) for key in ('observations', 'assignments')}
            outcomes = []
            for ordinal in range(2):
                journal = HEALTH.EffectJournalV1(view / ('fresh-journal-' + str(ordinal) + '.jsonl'))
                journal.intend('TURN_START', operation)
                try:
                    turn = HEALTH.send_turn_once_v1(producer.loop, params, time.monotonic() + 5,
                                                   journal, scope=HEALTH.SCOPE_FULL)
                    HEALTH.await_terminal_v1(producer.loop, cap.session, turn, time.monotonic() + 5, journal)
                    outcomes.append({'result': 'SENT', 'turn_id': turn})
                except Exception as exc:
                    outcomes.append({'result': 'REFUSED', 'error': str(exc)})
                finally:
                    journal.close('CONSTRUCTED_CONTROL')
            requests = [json.loads(line) for line in wire.read_bytes().splitlines()]
            health = [item for item in requests if item['method'] == 'turn/start']
            state = cap.state()
            print(json.dumps({'scope': 'CONSTRUCTED_REAL_CAP_AND_OWNED_PIPES_NO_NATIVE_AUTHORITY',
                'operation_id': operation, 'outcomes': outcomes, 'health_wire_requests': health,
                'held_state': state['dg18_maintenance']['state'],
                'pending_scope_unchanged': all(state[key] == value for key, value in before.items()),
                'sources': [descriptor(selected(path)) for path in (
                    PREFIX + 'owned_stdio_loop.py', HELPER, 'scripts/native-health-entry.py')],
                'cap_source': descriptor(OPTIONS.pending_source or ROOT / CAP)}, sort_keys=True))
            self.assertEqual(outcomes[0]['result'], 'SENT')
            self.assertEqual(outcomes[1]['result'], 'REFUSED',
                             'a fresh local journal must not recreate the operation health send')
            self.assertEqual(len(health), 1)
            self.assertTrue(all(state[key] == value for key, value in before.items()))

    def test_direct_loop_call_cannot_skip_selected_cap_hold(self):
        with self.composed(bind=False) as (prefix, helper, producer, wire, params, view):
            before = prefix.pending_bytes()
            with self.assertRaisesRegex(ValueError, 'DG18_HEALTH_SEND_NOT_BOUND_OR_ALREADY_SPENT'):
                producer.loop.call('turn/start', params, time.monotonic() + 5)
            self.assertEqual(self.wire_turns(wire), [])
            self.assertEqual(prefix.pending_bytes(), before)

    def test_separate_selected_helper_load_accepts_only_the_same_executable_factory_body(self):
        with self.composed(bind=False) as (prefix, helper, producer, wire, params, view):
            prepare = getattr(helper, 'prepare_dg18_post_d_interval_v1', None)
            if callable(prepare):
                prepare(self.actual_runtime, producer, self.actual_source, deadline=time.monotonic() + 5)
            receiving = load('_dg18_separate_selected_helper_' + str(id(producer)), Path(helper.__file__))
            self.assertIsNot(type(producer), receiving.OwnedStdioLiveProducerV1)
            with mock.patch.object(receiving, '_require_dg18_health_effect_binding_v1', return_value=None):
                gate = receiving.bind_dg18_maintenance_health_v1(
                    self.actual_runtime, producer, self.actual_source, params)
            self.assertIs(gate, producer.loop._dg18_maintenance)
            journal = self.journal(view)
            self.send_and_read(producer, params, journal)
            journal.close('CONSTRUCTED_CONTROL')
            if hasattr(receiving, 'read_dg18_health_completion_v1'):
                completion = receiving.read_dg18_health_completion_v1(
                    self.actual_runtime, producer, self.actual_source)
                self.assertEqual(completion['request']['rpc_id'], self.wire_turns(wire)[0]['id'])
                self.assertEqual(completion['turn_id'], completion['start_reply']['result']['turn']['id'])

    def test_same_class_name_with_changed_executable_body_cannot_adopt_producer(self):
        with self.composed(bind=False) as (prefix, helper, producer, wire, params, view):
            receiving = load('_dg18_changed_body_receiver_' + str(id(producer)), Path(helper.__file__))
            calls = []
            def foreign_check(value):
                calls.append(value)
            with mock.patch.object(type(producer), 'check', foreign_check), \
                    self.assertRaisesRegex(ValueError, 'ORIGINAL_SELECTED_PRODUCER_REQUIRED'):
                receiving.bind_dg18_maintenance_health_v1(self.actual_runtime, producer, self.actual_source, params)
            self.assertEqual(calls, [])
            self.assertEqual(self.wire_turns(wire), [])

    def test_first_selector_lock_wait_uses_existing_request_deadline(self):
        with self.composed(bind=False) as (prefix, helper, producer, wire, params, view):
            acquired, release = threading.Event(), threading.Event()
            errors = []
            def holder():
                try:
                    with prefix.P.CORE.writer_lock(prefix.cap.store):
                        acquired.set()
                        release.wait(3)
                except BaseException as exc:
                    errors.append(repr(exc))
            thread = threading.Thread(target=holder)
            thread.start()
            try:
                self.assertTrue(acquired.wait(1))
                before = time.monotonic()
                with self.assertRaises(Exception):
                    producer.loop.call('turn/start', params, before + .15)
                elapsed = time.monotonic() - before
                self.assertLess(elapsed, .8, 'the first CAP read must not start a fresh5s wait')
            finally:
                release.set()
                thread.join(2)
            self.assertFalse(thread.is_alive())
            self.assertEqual(errors, [])
            self.assertEqual(self.wire_turns(wire), [])
            self.assertNotIn('health_spend', prefix.cap.state()['dg18_maintenance'])

    def test_expired_request_never_enters_selector_or_owner_lock(self):
        with self.composed(bind=False) as (prefix, helper, producer, wire, params, view):
            with mock.patch.object(producer, 'dg18_maintenance_gate_v1', wraps=producer.dg18_maintenance_gate_v1) as select, \
                    self.assertRaises(TimeoutError):
                producer.loop.call('turn/start', params, time.monotonic() - 1)
            select.assert_not_called()
            self.assertEqual(self.wire_turns(wire), [])

    def test_acquisition_wait_bound_does_not_shorten_admitted_native_reply_window(self):
        with self.composed(mode='reply-after-five-seconds') as (prefix, helper, producer, wire, params, view):
            journal = self.journal(view)
            start = time.monotonic()
            turn = HEALTH.send_turn_once_v1(producer.loop, params, start + 8, journal, scope=HEALTH.SCOPE_FULL)
            elapsed = time.monotonic() - start
            self.assertGreater(elapsed, 5)
            self.assertLess(elapsed, 8)
            self.assertEqual(turn, 'constructed-health-' + str(self.wire_turns(wire)[0]['id']))
            HEALTH.await_terminal_v1(producer.loop, params['threadId'], turn, time.monotonic() + 2, journal)
            journal.close('CONSTRUCTED_CONTROL')
            self.assertEqual(len(self.wire_turns(wire)), 1)

    def test_cap_absence_cannot_hide_canonical_orphan_denial_from_sender(self):
        with self.composed(bind=False, hold=False) as (prefix, helper, producer, wire, params, view):
            self.assertTrue(OPTIONS.constructed_claim_latch,
                            'this probe explicitly replaces the isolated fixture canonical-owner observation')
            with mock.patch.object(prefix.P, '_dg18_checked_effect_absence_v1',
                                   side_effect=ValueError('constructed actual-owner ORPHAN_DENIAL')) as probe, \
                    self.assertRaisesRegex(ValueError, 'ORPHAN_DENIAL'):
                producer.loop.call('turn/start', params, time.monotonic() + 2)
            probe.assert_called_once()
            self.assertEqual(self.wire_turns(wire), [])

    def test_post_d_transfer_keeps_actual_process_queue_initialization_and_full_census(self):
        with self.composed(bind=False) as (prefix, helper, producer, wire, params, view):
            loop = producer.loop
            old, process, queue = loop.ledger, loop.process, loop.messages
            pipes, initialize = (process.stdin, process.stdout), copy.deepcopy(loop._actual_initialize)
            before = prefix.pending_bytes()
            retained = helper.prepare_dg18_post_d_interval_v1(
                self.actual_runtime, producer, self.actual_source, deadline=time.monotonic() + 5)
            self.assertIs(loop.process, process)
            self.assertEqual((process.stdin, process.stdout), pipes)
            self.assertIs(loop.messages, queue)
            self.assertEqual(loop._actual_initialize, initialize)
            self.assertIsNot(loop.ledger, old)
            self.assertIs(loop._retired_intervals[-1][0], old)
            chain = prefix.P.read_retained_native_checkpoints_v1(prefix.cap.store, prefix.cap.session, prefix.cap.owner_id)
            self.assertEqual(retained['pending'], chain['records'][-1]['export']['pending'])
            self.assertEqual(retained['k3_pin'], chain['pins'][-1])
            self.assertEqual(prefix.pending_bytes(), before)
            self.assertEqual(loop._transfer_stage, 'POST_D_RESUMED')
            self.assertEqual(producer._dg18_gate.phase, 'POST_D_READY')
            self.assertEqual(self.wire_turns(wire), [])
            before_wire = wire.read_bytes()
            with self.assertRaisesRegex(ValueError, 'TRANSFER_REPLAY_OR_UNFINISHED_LIFECYCLE'):
                helper.prepare_dg18_post_d_interval_v1(
                    self.actual_runtime, producer, self.actual_source, deadline=time.monotonic() + 5)
            self.assertEqual(wire.read_bytes(), before_wire)

    def test_actual_selected_source_wrapper_forwards_post_d_case_and_deadline(self):
        with self.composed(bind=False) as (prefix, helper, producer, wire, params, view):
            self.assertIsNotNone(OPTIONS.source_owner_source,
                                 'explicit composed prospective source-owner bytes required')
            deadline = time.monotonic() + 5
            with mock.patch.object(helper, 'transfer_live_interval_v1',
                                   wraps=helper.transfer_live_interval_v1) as transfer:
                retained = self.actual_source.transfer_owned_stdio_interval_v1(
                    self.actual_runtime, producer, after_c5=False, after_d=True, deadline=deadline)
            self.assertEqual(transfer.call_args.kwargs, {'after_d': True, 'deadline': deadline})
            self.assertEqual(retained['operation_id'], prefix.cap.state()['dg18_maintenance']['operation_id'])
            self.assertEqual(producer._dg18_gate.phase, 'POST_D_NEEDS_RESUME')
            self.assertEqual(self.wire_turns(wire), [])
            with self.assertRaisesRegex(ValueError, 'LIVE_INTERVAL_FIXED_SELECTION_REQUIRED'):
                self.actual_source.transfer_owned_stdio_interval_v1(
                    self.actual_runtime, producer, after_c5=True, after_d=True, deadline=deadline)

    def test_post_d_transfer_cannot_reset_a_hard_ledger_failure(self):
        with self.composed(bind=False) as (prefix, helper, producer, wire, params, view):
            old = producer.loop.ledger
            with self.assertRaises(self.actual_source.QuiescenceRefusal):
                old._deny('constructed actual sticky ledger refusal')
            with self.assertRaisesRegex(ValueError, 'TRANSFER_REPLAY_OR_UNFINISHED_LIFECYCLE'):
                helper.prepare_dg18_post_d_interval_v1(
                    self.actual_runtime, producer, self.actual_source, deadline=time.monotonic() + 5)
            self.assertIs(producer.loop.ledger, old)
            self.assertEqual(producer.loop._retired_intervals, [])
            self.assertEqual(self.wire_turns(wire), [])

    def test_first_raw_byte_during_post_d_owner_check_prevents_transfer(self):
        with self.composed(bind=False) as (prefix, helper, producer, wire, params, view):
            old, epoch = producer.loop.ledger, producer.loop._raw_epoch
            def ingress(*args):
                self.advance.write_bytes(b'partial while selected owner is checked')
                end = time.monotonic() + 2
                while producer.loop._raw_epoch == epoch and time.monotonic() < end:
                    time.sleep(.001)
                self.assertGreater(producer.loop._raw_epoch, epoch)
            with mock.patch.object(helper, '_require_dg18_post_d_transfer_binding_v1', side_effect=ingress), \
                    self.assertRaises(ValueError):
                helper.prepare_dg18_post_d_interval_v1(
                    self.actual_runtime, producer, self.actual_source, deadline=time.monotonic() + 5)
            self.assertIs(producer.loop.ledger, old)
            self.assertEqual(producer.loop._retired_intervals, [])
            self.assertIsNotNone(producer.loop._failure)
            self.assertEqual(self.wire_turns(wire), [])

    def test_mutable_caller_intent_cannot_change_after_the_owner_check(self):
        with self.composed(bind=False) as (prefix, helper, producer, wire, params, view):
            helper.prepare_dg18_post_d_interval_v1(self.actual_runtime, producer, self.actual_source,
                                                 deadline=time.monotonic() + 5)
            first = copy.deepcopy(params)
            checked = []
            reads = []
            actual = prefix.P.read_selected_dg18_maintenance_hold_v1
            def owner_read(**kwargs):
                value = actual(**kwargs)
                reads.append(value['status'])
                if len(reads) == 2:
                    params['input'][0]['text'] = 'mutated while the later CAP owner read was in progress'
                return value
            def entitled(pending, runtime, held, intent):
                checked.append(copy.deepcopy(intent))
            with mock.patch.object(prefix.P, 'read_selected_dg18_maintenance_hold_v1', side_effect=owner_read), \
                    mock.patch.object(helper, '_require_dg18_health_effect_binding_v1', side_effect=entitled):
                gate = helper.bind_dg18_maintenance_health_v1(self.actual_runtime, producer, self.actual_source, params)
            self.assertNotEqual(params, first)
            self.assertEqual(checked, [first])
            self.assertEqual(gate.params, first, 'the armed sender intent must be the exact earlier checked snapshot')
            journal = self.journal(view)
            self.send_and_read(producer, first, journal)
            journal.close('CONSTRUCTED_CONTROL')
            self.assertEqual(self.wire_turns(wire)[0]['params'], first)

    def test_actual_missing_entitlement_refuses_before_spend_or_queue(self):
        with self.assertRaisesRegex(ValueError, 'POST_D_|DG18_HEALTH_EFFECT_ENTITLEMENT_UNPROVED'):
            with self.composed(enable_entitlement_seam=False):
                self.fail('the actual missing selected-owner operands must not bind')
        self.assertFalse(any(row['method'] == 'turn/start' for row in self.last_requests))
        self.assertNotIn('health_spend', self.last_prefix.cap.state()['dg18_maintenance'])

    def test_cap_spend_binds_exact_actual_rpc_wire_outside_ingress_lock(self):
        with self.composed() as (prefix, helper, producer, wire, params, view):
            P = prefix.P
            actual = P.spend_selected_dg18_health_once_v1
            captured = []
            def inspect(raw, **expected):
                self.assertFalse(producer.loop._state_lock._is_owned())
                captured.append(raw)
                return actual(raw, **expected)
            journal = self.journal(view)
            with mock.patch.object(P, 'spend_selected_dg18_health_once_v1', side_effect=inspect):
                self.send_and_read(producer, params, journal)
            journal.close('CONSTRUCTED_CONTROL')
            self.assertEqual(len(captured), 1)
            request = json.loads(captured[0])
            self.assertEqual(request, self.wire_turns(wire)[0])
            self.assertEqual(request['id'], 6)
            spend = prefix.cap.state()['dg18_maintenance']['health_spend']
            self.assertEqual(spend['request']['wire_sha256'], hashlib.sha256(captured[0]).hexdigest())
            self.assertEqual(spend['request']['wire_bytes'], len(captured[0]))
            self.assertEqual(spend['delivery'], 'UNKNOWN')
            self.assertEqual(spend['authority_ceiling'], 'NONE')
            producer._dg18_gate.verify_interval_v1()

    def test_actual_partial_raw_ingress_after_durable_spend_prevents_queue(self):
        with self.composed() as (prefix, helper, producer, wire, params, view):
            actual = prefix.P.spend_selected_dg18_health_once_v1
            epoch = producer.loop._raw_epoch
            def ingress(raw, **expected):
                result = actual(raw, **expected)
                self.advance.write_bytes(b'partial raw ingress')
                end = time.monotonic() + 2
                while producer.loop._raw_epoch == epoch and time.monotonic() < end:
                    time.sleep(.001)
                self.assertGreater(producer.loop._raw_epoch, epoch)
                return result
            journal = self.journal(view)
            with mock.patch.object(prefix.P, 'spend_selected_dg18_health_once_v1', side_effect=ingress), \
                    self.assertRaises(HEALTH.EntryStop):
                self.send_and_read(producer, params, journal)
            journal.close('CONSTRUCTED_CONTROL')
            self.assertEqual(self.wire_turns(wire), [])
            self.assertIsNotNone(producer.loop._failure)
            self.assertEqual(prefix.cap.state()['dg18_maintenance']['health_spend']['delivery'], 'UNKNOWN')

    def test_failed_cap_fsync_never_queues_and_original_loop_stays_closed(self):
        with self.composed() as (prefix, helper, producer, wire, params, view):
            actual_save = prefix.P.save
            def fail_save(*args):
                with mock.patch.object(prefix.P.os, 'fsync', side_effect=OSError('constructed CAP fsync fault')):
                    return actual_save(*args)
            journal = self.journal(view)
            with mock.patch.object(prefix.P, 'save', side_effect=fail_save), self.assertRaises(HEALTH.EntryStop):
                self.send_and_read(producer, params, journal)
            journal.close('CONSTRUCTED_CONTROL')
            second = self.journal(view, 'fresh-after-fsync-fault')
            with self.assertRaises(HEALTH.EntryStop):
                self.send_and_read(producer, params, second)
            second.close('CONSTRUCTED_CONTROL')
            self.assertEqual(self.wire_turns(wire), [])
            self.assertNotIn('health_spend', prefix.cap.state()['dg18_maintenance'])

    def test_sealed_current_capture_cannot_remove_selected_owner_to_skip_hold(self):
        with self.composed(bind=False) as (prefix, helper, producer, wire, params, view):
            with mock.patch.object(self.actual_source, 'selected_source_pin_v1', return_value=None), \
                    self.assertRaisesRegex(ValueError, 'SEALED_CURRENT_CAPTURE_REQUIRES_FIXED_SELECTION'):
                producer.loop.call('turn/start', params, time.monotonic() + 2)
            self.assertEqual(self.wire_turns(wire), [])
            self.assertNotIn('health_spend', prefix.cap.state()['dg18_maintenance'])

    def test_historical_profiles_require_actual_positive_operation_absence(self):
        profiles = [('codex-app-server-0.153.4-owned-stdio-candidate-v1', '0.153.4'),
                    ('codex-app-server-0.166.0-linux-fresh-canary-v1', '0.166.0')]
        for profile in profiles:
            with self.subTest(profile=profile), self.composed(bind=False, hold=False,
                    historical_profile=profile) as (prefix, helper, producer, wire, params, view):
                actual = prefix.P.read_selected_dg18_operation_profile_v1
                with mock.patch.object(prefix.P, 'read_selected_dg18_operation_profile_v1', wraps=actual) as probe, \
                        mock.patch.object(prefix.P, 'read_selected_dg18_maintenance_hold_v1',
                                          side_effect=AssertionError('legacy absence must not require current R1')):
                    result = producer.loop.call('thread/read', {'threadId': params['threadId']}, time.monotonic() + 2)
                self.assertEqual(result['thread']['id'], params['threadId'])
                self.assertGreaterEqual(probe.call_count, 1)
                self.assertEqual(self.wire_turns(wire), [])

    def test_valid_historical_profile_cannot_hide_original_operation_in_same_store(self):
        with self.composed(bind=False) as (prefix, helper, producer, wire, params, view):
            cap = prefix.cap
            cap.selected.update(schema=HISTORICAL_SCHEMAS['codex-app-server-0.153.4-owned-stdio-candidate-v1'],
                                profile_id='codex-app-server-0.153.4-owned-stdio-candidate-v1',
                                cli_version='0.153.4', native_version='codex-cli 0.153.4')
            cap.selection_pin['sha256'] = 'e' * 64
            cap.live['native_version'] = cap.selected['native_version']
            producer._sealed = copy.deepcopy(cap.live)
            producer._dg18_runtime = (copy.deepcopy(cap.selected), *producer._dg18_runtime[1:])
            with self.assertRaisesRegex(ValueError, 'ORIGINAL_SOURCE_SELECTION_CHANGED'):
                producer.loop.call('turn/start', params, time.monotonic() + 2)
            self.assertEqual(self.wire_turns(wire), [])
            self.assertNotIn('health_spend', cap.state()['dg18_maintenance'])

    def test_completed_cap_write_lost_reply_is_readback_only_without_wire(self):
        with self.composed() as (prefix, helper, producer, wire, params, view):
            actual = prefix.P.spend_selected_dg18_health_once_v1
            captured = []
            def lose_reply(raw, **expected):
                captured.append((raw, expected))
                actual(raw, **expected)
                raise OSError('constructed completed CAP write, reply lost')
            journal = self.journal(view)
            with mock.patch.object(prefix.P, 'spend_selected_dg18_health_once_v1', side_effect=lose_reply), \
                    self.assertRaises(HEALTH.EntryStop):
                self.send_and_read(producer, params, journal)
            journal.close('CONSTRUCTED_CONTROL')
            before = prefix.pending_bytes()
            retry = actual(captured[0][0], **captured[0][1])
            self.assertEqual(retry['status'], 'ALREADY_SPENT_READBACK_ONLY')
            self.assertEqual(prefix.pending_bytes(), before)
            self.assertEqual(self.wire_turns(wire), [])
            self.assertEqual(retry['health_spend']['delivery'], 'UNKNOWN')

    def test_actual_lost_native_reply_keeps_durable_unknown_and_never_resends(self):
        with self.composed(mode='lost-reply') as (prefix, helper, producer, wire, params, view):
            journal = self.journal(view)
            with self.assertRaises(HEALTH.EntryStop) as stopped:
                HEALTH.send_turn_once_v1(producer.loop, params, time.monotonic() + .3,
                                        journal, scope=HEALTH.SCOPE_FULL)
            self.assertTrue(stopped.exception.unknown)
            first = journal.close('CONSTRUCTED_CONTROL')
            self.assertEqual(first['effects']['TURN_START'], 'UNKNOWN')
            second = self.journal(view, 'fresh-after-native-lost-reply')
            with self.assertRaises(HEALTH.EntryStop):
                HEALTH.send_turn_once_v1(producer.loop, params, time.monotonic() + 1,
                                        second, scope=HEALTH.SCOPE_FULL)
            second.close('CONSTRUCTED_CONTROL')
            self.assertEqual(len(self.wire_turns(wire)), 1)
            self.assertEqual(prefix.cap.state()['dg18_maintenance']['health_spend']['delivery'], 'UNKNOWN')

    def test_changed_current_receipt_after_spend_cannot_pass_the_queue_bookend(self):
        with self.composed() as (prefix, helper, producer, wire, params, view):
            actual = prefix.P.spend_selected_dg18_health_once_v1
            def rebind(raw, **expected):
                result = actual(raw, **expected)
                # The HSB owner is now held through the physical request.
                # This declared current-controller observation seam models an
                # independent canonical receipt advancing before effect.
                prefix.cap.current.update(continuity_generation='G0002', continuity_receipt=
                    'refs/implementaudit/continuity-receipts/fixture-controller/G0002@' + '9' * 40)
                return result
            journal = self.journal(view)
            with mock.patch.object(prefix.P, 'spend_selected_dg18_health_once_v1', side_effect=rebind), \
                    self.assertRaises(HEALTH.EntryStop):
                self.send_and_read(producer, params, journal)
            journal.close('CONSTRUCTED_CONTROL')
            self.assertEqual(self.wire_turns(wire), [])
            self.assertEqual(prefix.cap.state()['dg18_maintenance']['health_spend']['delivery'], 'UNKNOWN')

    def test_actual_hsb_writer_cannot_rebind_between_last_owner_read_and_queue(self):
        with self.composed() as (prefix, helper, producer, wire, params, view):
            gate = producer._dg18_gate
            actual_check, actual_queue, actual_write = producer.check, gate.queue_v1, producer.loop._input.write
            started, finished = threading.Event(), threading.Event()
            errors, queue_observations, write_observations, writers = [], [], [], []
            def rebind():
                started.set()
                try:
                    options = copy.deepcopy(prefix.cap.args)
                    options.expected_generation, options.reason = 'G0001', 'constructed-last-read-race'
                    options.continuity_generation = 'G0002'
                    options.continuity_receipt = 'refs/implementaudit/continuity-receipts/fixture-controller/G0002@' + '8' * 40
                    with contextlib.redirect_stdout(io.StringIO()):
                        prefix.P.CORE.command_rebind(options)
                    prefix.cap.current.update(continuity_generation='G0002', continuity_receipt=options.continuity_receipt)
                except BaseException as exc:
                    errors.append(repr(exc))
                finally:
                    finished.set()
            def last_check():
                actual_check()
                if gate.phase == 'SPENDING' and gate.spend is not None and not writers:
                    writer = threading.Thread(target=rebind, daemon=True)
                    writers.append(writer)
                    writer.start()
                    self.assertTrue(started.wait(1))
                    # The current implementation lets the actual owner finish
                    # here. A held existing-store lease must keep it waiting.
                    finished.wait(.2)
            def queue(request, raw):
                queue_observations.append(finished.is_set())
                return actual_queue(request, raw)
            def physical_write(raw):
                write_observations.append(finished.is_set())
                return actual_write(raw)
            journal = self.journal(view)
            with mock.patch.object(producer, 'check', side_effect=last_check), \
                    mock.patch.object(gate, 'queue_v1', side_effect=queue), \
                    mock.patch.object(producer.loop._input, 'write', side_effect=physical_write):
                HEALTH.send_turn_once_v1(producer.loop, params, time.monotonic() + 5,
                                        journal, scope=HEALTH.SCOPE_FULL)
            journal.close('CONSTRUCTED_CONTROL')
            for writer in writers:
                writer.join(2)
                self.assertFalse(writer.is_alive(), 'the actual HSB writer must eventually be released')
            self.assertEqual(errors, [])
            self.assertEqual(len(writers), 1)
            self.assertEqual(queue_observations, [False],
                             'an actual HSB rebind completed after the last read but before queue')
            self.assertEqual(write_observations, [False],
                             'an actual HSB rebind completed before the physical pipe write')
            self.assertEqual(len(self.wire_turns(wire)), 1)

    def test_preexisting_foreign_child_is_not_adopted_into_the_fence(self):
        with self.composed(bind=False) as (prefix, helper, producer, wire, params, view):
            with producer.loop._state_lock:
                producer.loop.ledger._children.add('a-foreign-existing-child')
            with self.assertRaisesRegex(ValueError, 'DG18_UNRECONCILED_NATIVE_CHILD'):
                helper.bind_dg18_maintenance_health_v1(self.actual_runtime, producer, self.actual_source, params)
            self.assertEqual(self.wire_turns(wire), [])
            self.assertNotIn('health_spend', prefix.cap.state()['dg18_maintenance'])

    def test_guard_survives_health_and_withholds_ordinary_requests(self):
        with self.composed() as (prefix, helper, producer, wire, params, view):
            journal = self.journal(view)
            self.send_and_read(producer, params, journal)
            journal.close('CONSTRUCTED_CONTROL')
            gate = producer._dg18_gate
            gate.verify_interval_v1()
            with self.assertRaisesRegex(ValueError, 'DG18_POST_D_EXACT_WARM_RESUME_REQUIRED'):
                producer.loop.call('thread/resume', {'threadId': params['threadId']}, time.monotonic() + 5)
            self.assertIs(producer.loop._dg18_maintenance, gate)
            self.assertEqual(len(self.wire_turns(wire)), 1)
            self.assertEqual(prefix.cap.state()['dg18_maintenance']['state'], 'D_HELD')

    def test_raw_byte_after_closing_read_invalidates_the_retained_interval(self):
        with self.composed() as (prefix, helper, producer, wire, params, view):
            journal = self.journal(view)
            self.send_and_read(producer, params, journal)
            journal.close('CONSTRUCTED_CONTROL')
            producer._dg18_gate.verify_interval_v1()
            epoch = producer.loop._raw_epoch
            self.advance.write_bytes(b'partial after closing fence')
            end = time.monotonic() + 2
            while producer.loop._raw_epoch == epoch and time.monotonic() < end:
                time.sleep(.001)
            self.assertGreater(producer.loop._raw_epoch, epoch)
            with self.assertRaises(ValueError):
                producer._dg18_gate.verify_interval_v1()
            self.assertEqual(len(self.wire_turns(wire)), 1)
            self.assertEqual(prefix.cap.state()['dg18_maintenance']['health_spend']['delivery'], 'UNKNOWN')


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0], *UNIT_ARGS], verbosity=2)
