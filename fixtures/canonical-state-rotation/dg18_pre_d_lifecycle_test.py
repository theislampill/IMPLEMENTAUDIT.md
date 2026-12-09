#!/usr/bin/env python3
"""Constructed 0.174 lifecycle observation and original-pipe controls.

No Codex/model is launched. Adapter cases exercise the actual source ledger
and pinned lifecycle validator. Composed cases retain the existing declared
native process/provider/current-route/accepted-JOIN fixture seams, while the
actual CAP store, HSB lock, checkpoint chain, fixed source entry, sole pipes and
post-D transfer execute. Neither interval entry nor these controls grant
native task/child entitlement or genuine C/D observation credit.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import queue
import sys
import time
import types
import unittest
from unittest import mock

sys.dont_write_bytecode = True
parser = argparse.ArgumentParser(add_help=False)
parser.add_argument('--repo-root', type=Path, required=True)
parser.add_argument('--overlay', type=Path, required=True)
parser.add_argument('--sender-overlay', type=Path)
parser.add_argument('--pending-source', type=Path)
parser.add_argument('--host-binding-source', type=Path)
args, rest = parser.parse_known_args()
ROOT, OVERLAY = args.repo_root.resolve(strict=True), args.overlay.resolve(strict=True)
SENDER_OVERLAY = (args.sender_overlay or ROOT).resolve(strict=True)
CSO = 'source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py'
BSO = 'source-peers/native-runtime/skills/implementaudit/scripts/bounded_source_owner.py'


def selected(relative):
    for root in (OVERLAY, SENDER_OVERLAY, ROOT):
        if (root / relative).is_file():
            return root / relative
    raise FileNotFoundError(relative)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SOURCE = load('_actual_pred_source', selected(CSO))
HELPER = load('_actual_pred_helper', selected(BSO))
THREAD, TURN, CHILD = 'constructed-parent', 'constructed-turn', 'constructed-first-c-child'


def turn(identity=TURN, status='inProgress', items=None):
    return {'id': identity, 'rootTurnId': identity, 'status': status, 'items': items or []}


def event(method, item=None, *, thread=THREAD, turn_id=TURN, complete=False, **extra):
    params = {'threadId': thread, 'turnId': turn_id, **extra}
    if item is not None:
        params['item'] = copy.deepcopy(item)
        if method in ('item/started', 'item/completed'):
            params['completedAtMs' if complete else 'startedAtMs'] = 2000 if complete else 1000
            if complete:
                params['contentTokenCount'] = None
    return {'method': method, 'params': params}


def command(identity='command-1', status='inProgress'):
    return {'type': 'commandExecution', 'id': identity, 'status': status,
            'command': 'read constructed task', 'commandActions': [{'type': 'read',
                'command': 'read constructed task', 'name': 'task', 'path': '/constructed/task'}],
            'cwd': '/constructed', 'source': 'agent', 'aggregatedOutput': None,
            'durationMs': None, 'exitCode': None, 'processId': None, 'pluginId': None, 'scriptPath': None}


def collab(identity='collab-1', status='inProgress', *, tool='spawnAgent', child_status='running'):
    return {'type': 'collabAgentToolCall', 'id': identity, 'status': status, 'tool': tool,
            'senderThreadId': THREAD, 'receiverThreadIds': [CHILD],
            'agentsStates': {CHILD: {'status': child_status, 'message': None}},
            'model': None, 'prompt': None, 'reasoningEffort': None}


def ledger(*, lifecycle=True):
    value = SOURCE.OwnedStdioQuiescenceV1(queue.Queue(),
        observation_profile=SOURCE.OWNED_STDIO_OBSERVATION_0174)
    value.before_send({'id': 1, 'method': 'initialize', 'params': {}})
    value.after_record({'id': 1, 'result': {}})
    value.before_send({'method': 'initialized'})
    value.before_send({'id': 2, 'method': 'thread/start', 'params': {}})
    value.after_record({'id': 2, 'result': {'thread': {'id': THREAD}}})
    if lifecycle:
        # A declared adapter-only seam. The separate pipe composition uses the
        # actual fixed-source entry and CAP W0 binding instead of this flag.
        value._lifecycle = True
        value._failure = 'NONACCEPTING_LIFECYCLE_INTERVAL'
        value._lifecycle_validator = getattr(HELPER, 'validate_lifecycle_item_0174_v1',
                                             HELPER.validate_lifecycle_item_v1)
    value.before_send({'id': 3, 'method': 'turn/start', 'params': {'threadId': THREAD}})
    value.after_record({'id': 3, 'result': {'turn': turn()}})
    return value


class LifecycleDialect(unittest.TestCase):
    def test_received_command_and_real_child_return_shapes_reconcile_actual_ledger(self):
        value = ledger()
        messages = [event('item/started', command()),
                    event('item/completed', command(status='completed'), complete=True),
                    event('rawResponseItem/completed', {'type': 'function_call', 'id': None,
                        'call_id': 'spawn-call', 'name': 'spawn_agent', 'namespace': 'functions',
                        'arguments': '{}', 'status': 'completed', 'encrypted_content': None,
                        'encrypted_function_args': None}),
                    event('item/started', collab()),
                    event('item/completed', collab(status='completed'), complete=True),
                    event('rawResponseItem/completed', {'type': 'function_call_output', 'id': None,
                        'call_id': 'spawn-call', 'name': 'spawn_agent', 'namespace': 'functions',
                        'output': '{"constructed_child":"returned"}'}),
                    event('item/started', collab('wait-1', tool='wait')),
                    event('item/completed', collab('wait-1', 'completed', tool='wait',
                          child_status='completed'), complete=True)]
        original = copy.deepcopy(messages)
        for message in messages:
            value.after_record(message)
        self.assertEqual(messages, original, 'wire objects must remain unchanged')
        self.assertEqual(value._children, {CHILD})
        self.assertEqual(value._items, {})
        value.after_record({'method': 'turn/completed', 'params': {'threadId': THREAD,
            'turn': turn(status='completed', items=[collab('wait-1', 'completed', tool='wait', child_status='completed')])}})
        value.before_send({'id': 4, 'method': 'thread/read', 'params': {'threadId': THREAD}})
        value.after_record({'id': 4, 'result': {'thread': {'id': THREAD}}})
        with self.assertRaises(SOURCE.QuiescenceRefusal):
            value.acquire()
        self.assertEqual(value._failure, 'NONACCEPTING_LIFECYCLE_INTERVAL')

    def test_ordinary_health_ledger_keeps_child_and_tool_refusal(self):
        for item in (command(), collab()):
            with self.subTest(kind=item['type']):
                value = ledger(lifecycle=False)
                with self.assertRaisesRegex(SOURCE.QuiescenceRefusal, 'TOOL_OR_UNKNOWN_ITEM'):
                    value.after_record(event('item/started', item))

    def test_terminal_summary_cannot_substitute_for_actual_item_completion(self):
        value = ledger()
        value.after_record(event('item/started', collab()))
        with self.assertRaisesRegex(SOURCE.QuiescenceRefusal, 'TURN_TERMINAL_WITH_PENDING_OR_UNKNOWN_WORK'):
            value.after_record({'method': 'turn/completed', 'params': {'threadId': THREAD,
                'turn': turn(status='completed', items=[collab(status='completed')])}})

    def test_mcp_hooks_unknown_tools_and_foreign_child_scope_stay_refused(self):
        cases = [event('item/started', dict(command(), type='mcpToolCall')),
                 event('item/started', dict(collab(), senderThreadId='foreign-root')),
                 event('item/started', dict(collab(), tool='unreceivedTool')),
                 event('item/started', dict(collab(), agentsStates={CHILD: {'status': 'unknown'}})),
                 event('item/started', dict(command(), commandActions=[{'type': 'read', 'command': 'x'}])),
                 {'method': 'hook/started', 'params': {'threadId': THREAD, 'turnId': TURN, 'run': {}}}]
        for message in cases:
            with self.subTest(message=message):
                value = ledger()
                with self.assertRaises(SOURCE.QuiescenceRefusal):
                    value.after_record(message)
                with self.assertRaises(SOURCE.QuiescenceRefusal):
                    value.before_send({'id': 4, 'method': 'thread/read', 'params': {'threadId': THREAD}})

    def test_raw_calls_remain_independently_paired_and_replays_refuse(self):
        call = {'type': 'function_call', 'call_id': 'raw-1', 'name': 'spawn_agent', 'arguments': '{}',
                'status': 'completed', 'encrypted_content': None, 'encrypted_function_args': ['opaque']}
        output = {'type': 'function_call_output', 'call_id': 'raw-1', 'output': 'constructed return'}
        value = ledger()
        value.after_record(event('rawResponseItem/completed', call))
        self.assertIn(('raw', 'raw-1'), value._items)
        value.after_record(event('rawResponseItem/completed', output))
        self.assertNotIn(('raw', 'raw-1'), value._items)
        with self.assertRaisesRegex(SOURCE.QuiescenceRefusal, 'UNMATCHED_OR_DUPLICATE_RAW_TOOL_OUTPUT'):
            value.after_record(event('rawResponseItem/completed', output))

    def test_bad_raw_metadata_and_nonterminal_typed_completion_refuse(self):
        cases = [event('rawResponseItem/completed', {'type': 'function_call', 'call_id': 'raw-1',
                    'name': 'spawn_agent', 'arguments': '{}', 'encrypted_function_args': [1]}),
                 event('rawResponseItem/completed', {'type': 'function_call', 'call_id': 'raw-1',
                    'name': 'spawn_agent', 'arguments': '{}',
                    'internal_chat_message_metadata_passthrough': {'turn_id': 'foreign'}}),
                 event('item/completed', command(), complete=True)]
        for message in cases:
            with self.subTest(message=message):
                with self.assertRaises(SOURCE.QuiescenceRefusal):
                    ledger().after_record(message)


SENDER = None


def sender_fixture():
    global SENDER
    if SENDER is None:
        if args.pending_source is None or args.host_binding_source is None:
            raise RuntimeError('composed controls require exact --pending-source and --host-binding-source')
        saved = sys.argv
        sys.argv = [sys.argv[0], '--repo-root', str(ROOT), '--overlay', str(SENDER_OVERLAY),
                    '--pending-source', str(args.pending_source.resolve(strict=True)),
                    '--host-binding-source', str(args.host_binding_source.resolve(strict=True)),
                    '--source-owner-source', str(selected(CSO)), '--constructed-claim-latch']
        try:
            SENDER = load('_pred_actual_sender_fixture', selected('fixtures/canonical-state-rotation/dg18_maintenance_sender_test.py'))
        finally:
            sys.argv = saved
    return SENDER


class PreDOriginalPipe(unittest.TestCase):
    @contextlib.contextmanager
    def composed(self, *, mode='positive'):
        fixture = sender_fixture()
        sender = fixture.MaintenanceSender('test_actual_d_held_pipe_spend_window_and_completion_join_the_same_rpc_and_turn')
        self.addCleanup(sender.doCleanups)
        peer_path = selected('fixtures/canonical-state-rotation/dg18_pre_d_pipe_peer.py')
        versioned = selected('fixtures/canonical-state-rotation/dg18_versioned_pipe_peer.py')
        peer = '''
import json,runpy,sys
from pathlib import Path
wire,advance,stimuli,mode=sys.argv[1:5]
rollout=sys.argv[5]
thread=json.loads(Path(stimuli).read_bytes())[-1]['params']['threadId']
sys.argv=[PEER,wire,str(Path(wire).with_name('replies.jsonl')),VERSIONED,thread,
          '22222222-2222-2222-2222-222222222222',rollout,mode]
runpy.run_path(PEER,run_name='__main__')
'''.replace('PEER', repr(str(peer_path))).replace('VERSIONED', repr(str(versioned)))
        with mock.patch.object(fixture, 'selected', side_effect=selected), mock.patch.object(fixture, 'PEER', peer), \
                sender.composed(hold=False, bind=False, mode=mode) as (prefix, helper, producer, wire, params, view):
            cap, source, runtime = prefix.cap, sender.actual_source, sender.actual_runtime
            self.sender, self.prefix, self.helper, self.producer = sender, prefix, helper, producer
            self.source, self.runtime, self.wire, self.params, self.view = source, runtime, wire, params, view
            self.genuine_pipe, self.genuine_process = (producer.loop._input, producer.loop._output), producer.process
            actual_loader = source._np_module
            def selected_module(pin, basename, custody=None):
                module = actual_loader(pin, basename, custody)
                if basename == 'bounded_source_owner.py':
                    # The fixed source loads actual held helper bytes. This is
                    # the existing declared CAP-selection fixture seam only;
                    # a caller-supplied runtime helper is never invoked.
                    module._load_dg18_pending_owner_v1 = lambda *a: cap.P
                return module
            original_receipt = cap.receipt
            claim = types.SimpleNamespace(resolve_predecessor=lambda context: {
                'receipt_ref': cap.current['continuity_receipt'].split('@')[0],
                'receipt_oid': cap.current['continuity_receipt'].split('@')[1]})
            canonical = {'repo': cap.repo, 'controller': cap.args.controller_id}
            @contextlib.contextmanager
            def canonical_owner(*a, **kw):
                yield canonical
            @contextlib.contextmanager
            def current_route(*a):
                episode = copy.deepcopy(cap.episode)
                if episode is None:
                    raise cap.P.Refusal('CONSTRUCTED_C_ROUTE_ABSENT')
                opening = {'opening_digest': episode['opening_digest'],
                    'host_and_scope': episode['host_and_scope'], 'selected_child_role': 'audit-state'}
                scope = {'route': dict(episode['route_current'], decision='REQUIRED')}
                yield types.SimpleNamespace(scope_bytes=lambda: cap.P.canonical(scope),
                    opening_bytes=lambda: cap.P.canonical(opening))
                if cap.episode != episode:
                    raise cap.P.Refusal('CONSTRUCTED_C_ROUTE_CHANGED_AT_CLOSE')
            route = types.SimpleNamespace(current_controller=cap.read_current,
                                           current_route_observation_v1=current_route)
            with mock.patch.object(source, '_np_module', side_effect=selected_module), \
                    mock.patch.object(cap.P, '_dg18_selected_claim_v1', return_value=(claim, {})), \
                    mock.patch.object(cap.P, '_dg18_claim_effect_owner_v1', side_effect=canonical_owner), \
                    mock.patch.object(cap.P, '_dg18_require_denial_v1', return_value=None), \
                    mock.patch.object(cap.provider, '_np_module', return_value=route):
                yield self

    def enter(self):
        return self.source.enter_owned_dg18_pre_d_lifecycle_v1(
            self.runtime, self.producer, deadline=time.monotonic() + 5)

    def send(self, phase):
        params = copy.deepcopy(self.params)
        params['input'] = [{'type': 'text', 'text': phase}]
        reply = self.producer.loop.call('turn/start', params, time.monotonic() + 5)
        self.producer.loop.wait_terminal(reply['turn']['id'], time.monotonic() + 5)
        return reply['turn']['id']

    def c_pending(self):
        self.send('ordinary-C')
        self.prefix.cap.boundary('C')
        self.prefix.cap.open_episode()
        self.prefix.cap.capture('K1')

    def c_joined(self):
        self.c_pending()
        self.send('C-only-audit')
        self.prefix.cap.joined_export(satisfied=True)
        self.prefix.cap.capture('K2')
        self.prefix.operate('advance', {'state': 'C_JOINED'})

    def test_actual_c_tool_return_d_hold_and_health_transfer_preserve_original_pipe_and_census(self):
        with self.composed():
            self.prefix.arm()
            report = self.enter()
            self.assertEqual(report['status'], 'NONACCEPTING_LIFECYCLE_OBSERVER_INSTALLED')
            self.assertEqual(report['effect_entitlement'], 'NONE')
            original = self.producer.loop.ledger
            self.c_joined()
            self.assertEqual(original._children, {self.prefix.cap.child})
            self.send('ordinary-D')
            self.prefix.held_capture()
            self.prefix.operate('advance', {'state': 'D_HELD'})
            pending_before = copy.deepcopy(self.prefix.cap.state())
            retained = self.helper.prepare_dg18_post_d_interval_v1(
                self.runtime, self.producer, self.source, deadline=time.monotonic() + 5)
            loop = self.producer.loop
            self.assertIs(loop.process, self.genuine_process)
            self.assertEqual((loop._input, loop._output), self.genuine_pipe)
            self.assertIs(loop._retired_intervals[-1][0], original)
            self.assertEqual(original._children, {self.prefix.cap.child})
            self.assertEqual(original._failure, 'NONACCEPTING_LIFECYCLE_INTERVAL')
            self.assertIsNone(loop._failure)
            self.assertEqual(loop.ledger._children, set())
            self.assertFalse(loop.ledger._lifecycle)
            self.assertEqual(self.prefix.cap.state(), pending_before)
            self.helper.bind_dg18_maintenance_health_v1(self.runtime, self.producer, self.source, self.params)
            native = load('_pred_actual_window', ROOT / 'skills/implementaudit/scripts/canonical_rotation_inputs.py')
            nomination = self.sender.OBS.binding() if hasattr(self.sender, 'OBS') else sender_fixture().OBS.binding()
            nomination.pop('turn_id')
            config = {key: value for key, value in loop._actual_start[1].items() if key != 'thread'}
            nomination['host']['effective_config_sha256'] = loop.window_config_digest_v2(config, self.producer.claim.canonical)
            loop.verify_selected_window_v2(self.params, nomination, str(self.prefix.cap.source), self.producer.claim.canonical)
            loop.arm_next_rotation_observation_v1(self.params, nomination, native.WindowStateV2)
            journal = self.sender.journal(self.view)
            self.sender.send_and_read(self.producer, self.params, journal)
            journal.close('CONSTRUCTED_PRE_D_C_THROUGH_HEALTH')
            loop.rotation_observation_fence_v1(loop.native_state).verify()
            self.assertEqual(loop.native_state._snapshot['usage']['totalTokens'], 450005)
            self.assertEqual(loop._wire.hexdigest(), hashlib.sha256(self.wire.with_name('replies.jsonl').read_bytes()).hexdigest())
            old_census = loop._retired_intervals[-1][1]
            self.assertEqual(old_census['terminal_release'], self.prefix.cap.export['lifecycle']['source_terminal_release'])
            self.assertEqual(old_census['current_pending_scope'], self.prefix.P.outstanding(pending_before))
            self.assertEqual(self.prefix.cap.state()['dg18_maintenance']['health_spend']['request']['rpc_id'],
                             json.loads(self.wire.read_bytes().splitlines()[-2])['id'])

    def test_source_entry_requires_w0_and_cannot_be_reentered_or_use_caller_helper(self):
        with self.composed():
            before = self.wire.read_bytes()
            with self.assertRaises(self.prefix.P.Refusal):
                self.enter()
            self.assertEqual(self.wire.read_bytes(), before)
            self.prefix.arm()
            evil = types.SimpleNamespace(enter_dg18_pre_d_lifecycle_v1=lambda *a, **kw: self.fail('caller helper used'))
            runtime = tuple(evil if index == 3 else value for index, value in enumerate(self.runtime))
            self.source.enter_owned_dg18_pre_d_lifecycle_v1(runtime, self.producer, deadline=time.monotonic() + 5)
            with self.assertRaisesRegex(ValueError, 'ALREADY_ENTERED_OR_HELD'):
                self.enter()
            self.assertEqual(self.wire.read_bytes(), before)

    def test_pre_c_child_and_second_c_child_refuse_actual_pipe(self):
        for mode, phase in (('positive', 'early-child'), ('second-child', 'C-only-audit')):
            with self.subTest(mode=mode), self.composed(mode=mode):
                self.prefix.arm()
                self.enter()
                if phase == 'C-only-audit':
                    self.c_pending()
                with self.assertRaises(ValueError):
                    self.send(phase)
                self.assertIsNotNone(self.producer.loop._failure)
                self.assertIsNone(self.producer._dg18_gate)

    def test_actual_ledger_profile_mismatch_before_or_during_owner_read_refuses_without_wire(self):
        for when in ('before-entry', 'after-held-read'):
            with self.subTest(when=when), self.composed():
                self.prefix.arm()
                before, pending = self.wire.read_bytes(), self.prefix.pending_bytes()
                ledger = self.producer.loop.ledger
                original_hold = self.prefix.P.hold_selected_dg18_pre_d_lifecycle_v1
                @contextlib.contextmanager
                def changed_after_read(*a, **kw):
                    with original_hold(*a, **kw) as actual:
                        def read():
                            result = actual.read_lifecycle_v1()
                            ledger._observation_profile = None
                            return result
                        yield types.SimpleNamespace(deadline=actual.deadline, read_lifecycle_v1=read)
                if when == 'before-entry':
                    ledger._observation_profile = None
                    scope = contextlib.nullcontext()
                else:
                    scope = mock.patch.object(self.prefix.P, 'hold_selected_dg18_pre_d_lifecycle_v1',
                                              side_effect=changed_after_read)
                with scope, self.assertRaisesRegex(ValueError, 'LEDGER_OBSERVATION_PROFILE_CHANGED'):
                    self.enter()
                self.assertEqual(self.wire.read_bytes(), before)
                self.assertEqual(self.prefix.pending_bytes(), pending)
                self.assertIs(self.producer.loop.ledger, ledger)
                self.assertFalse(ledger._lifecycle)
                self.assertIsNone(self.producer._dg18_pre_d)
                self.assertIsNone(self.producer._dg18_gate)

    def test_new_tool_after_compaction_refuses_without_resetting_hard_failure(self):
        with self.composed(mode='tool-after-boundary'):
            self.prefix.arm()
            self.enter()
            with self.assertRaises(ValueError):
                self.send('ordinary-C')
            failure = self.producer.loop._failure
            self.assertIsNotNone(failure)
            with self.assertRaises(ValueError):
                self.helper.transfer_live_interval_v1(self.runtime, self.producer, self.source,
                                                     None, after_d=True, deadline=time.monotonic() + 5)
            self.assertIs(self.producer.loop._failure, failure)
            self.assertEqual(self.producer.loop._retired_intervals, [])

    def test_manual_compaction_and_unreconciled_wire_boundary_cannot_start_new_work(self):
        with self.composed():
            self.prefix.arm()
            self.enter()
            before = self.wire.read_bytes()
            with self.assertRaisesRegex(ValueError, 'UNSUPPORTED_OR_MANUAL_COMPACTION'):
                self.producer.loop.call('thread/compact/start', {'threadId': self.params['threadId']},
                                        time.monotonic() + 5)
            self.assertEqual(self.wire.read_bytes(), before)
        with self.composed():
            self.prefix.arm()
            self.enter()
            self.send('ordinary-C')
            before = self.wire.read_bytes()
            with self.assertRaisesRegex(ValueError, 'BOUNDARY_REQUIRES_OWNER_RECONCILIATION'):
                self.send('C-only-audit')
            self.assertEqual(self.wire.read_bytes(), before)


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0], *rest], verbosity=2)
