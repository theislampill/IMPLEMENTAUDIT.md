#!/usr/bin/env python3
"""Constructed CAP checkpoint composition: no native events or authority credit.

Real HSB init/bind/rebind, CAP store reads/writes/locks, immutable receipt writes,
source scans/prefix hashes, frozen export validation and historical receiving run.
Only the live provider/process custody, route currentness and already accepted
native JOIN acquisition are seams; they are named below, never called native proof.
"""
from __future__ import annotations
import argparse
import ast
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest import mock

sys.dont_write_bytecode = True
PARSER = argparse.ArgumentParser(add_help=False)
PARSER.add_argument('--repo-root', required=True, type=Path)
PARSER.add_argument('--pending-source', type=Path)
PARSER.add_argument('--scratch-parent', type=Path)
OPTIONS, UNIT_ARGS = PARSER.parse_known_args()
REPO = OPTIONS.repo_root.resolve(strict=True)
PENDING_SOURCE = (OPTIONS.pending_source or REPO / 'source-peers/native-runtime/skills/implementaudit/scripts/compaction-audit-pending.py').resolve(strict=True)
FIXTURES = REPO / 'fixtures/operational-evidence/native-episode-controls'


def local_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SUPPORT = local_module('native_test_support', FIXTURES / 'native_test_support.py')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class NativeCheckpointComposition(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='constructed-checkpoints-', dir=OPTIONS.scratch_parent)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        SUPPORT.configure(REPO, self.root)
        _, self.scripts = SUPPORT.canonical_unbound_fixture(self.root / 'product')
        (self.scripts / 'route-transaction.py').write_bytes(SUPPORT.bounded_bytes(SUPPORT.source_path('route-transaction.py')))
        (self.scripts / 'compaction-audit-pending.py').write_bytes(PENDING_SOURCE.read_bytes())
        self.pending = local_module('_checkpoint_pending_' + self.id().split('.')[-1], self.scripts / 'compaction-audit-pending.py')
        self.P = self.pending
        self.store = self.root / 'host-store'
        self.repo = self.root / 'repo'
        self.run = self.repo / 'runs' / 'constructed'
        self.common = self.repo / 'git-common'
        self.run.mkdir(parents=True)
        self.common.mkdir()
        self.sessions = self.root / 'native-sessions'
        self.sessions.mkdir()
        self.session = '11111111-1111-1111-1111-111111111111'
        self.child = '22222222-2222-2222-2222-222222222222'
        self.source = self.sessions / ('rollout-' + self.session + '.jsonl')
        self.child_source = self.sessions / ('rollout-' + self.child + '.jsonl')
        self.child_source.write_bytes(b'{"constructed":"child-byte-custody-only"}\n')
        self.row_count = 0
        self.append('session_meta', {'id': self.session, 'session_id': self.session, 'cli_version': '0.153.4'})
        self.owner_id = 'constructed-independent-host-store-owner'
        self.receipt = 'refs/implementaudit/continuity-receipts/fixture-controller/G0001@' + 'd' * 40
        self.args = types.SimpleNamespace(store=str(self.store), owner_id=self.owner_id, host_id='codex',
            host_session_id=self.session, controller_id='fixture-controller', claim_id='e' * 32,
            explicit_run_root=str(self.run), repository_identity=str(self.repo),
            git_common_directory_identity=str(self.common), worktree_identity=str(self.repo),
            activation_event_id='constructed-B0', activation_receipt='constructed-activation',
            continuity_generation='G0001', continuity_receipt=self.receipt)
        with contextlib.redirect_stdout(io.StringIO()):
            self.P.CORE.command_init(self.args)
            self.P.CORE.command_bind(self.args)
        self.binding = self.P.attribution(self.store, self.session, self.owner_id)
        self.current = {'controller_id': self.args.controller_id, 'repository_identity': str(self.repo),
            'explicit_run_root': str(self.run), 'claim_id': self.args.claim_id,
            'continuity_receipt': self.receipt, 'continuity_generation': 'G0001',
            'controller_record_oid': 'b' * 40, 'boundary_kind': 'host-reported-compaction',
            'boundary_event_id': 'constructed-B0', 'next_action': 'retain-constructed-operands'}
        self.selection_pin = {'path': str(self.root / 'selection.json'), 'bytes': 1, 'sha256': '1' * 64}
        self.capture_pin = {'path': str(self.root / 'capture.json'), 'bytes': 1, 'sha256': '2' * 64}
        self.selected = {'profile_id': 'codex-app-server-0.153.4-owned-stdio-candidate-v1',
            'root_source': str(self.source), 'root_thread_id': self.session,
            'producer_capture_pin': self.capture_pin,
            'pending_owner': {'store': str(self.store), 'session_id': self.session, 'owner_id': self.owner_id},
            'episode_owner': {'module_pin': {}, 'repository': str(self.repo), 'controller': self.args.controller_id}}
        self.live = {'schema': 'implementaudit.owned-stdio-live-acquisition.v1',
            'producer_process': {'pid': 100, 'creation_filetime': 1, 'image': 'constructed-producer'},
            'host_process': {'pid': 101, 'creation_filetime': 2, 'image': 'constructed-native-host'},
            'connection_id': 'constructed-live-connection'}
        self.episode = None
        self.export = None
        self.provider_exit_error = False
        self.provider_calls = 0
        self.current_calls = 0
        self.provider = types.SimpleNamespace(OWNED_STDIO_PROFILE=self.selected['profile_id'],
            selected_source_pin_v1=lambda: copy.deepcopy(self.selection_pin),
            _np_selection=lambda: copy.deepcopy(self.selected),
            _np_runtime=lambda *args: (copy.deepcopy(self.selected), types.SimpleNamespace(held_file=self.held_file), None, None, None),
            _np_module=lambda *args: types.SimpleNamespace(current_controller=self.read_current),
            _as_provider_guard_v1=self.provider_guard,
            _as_capture_v1=lambda *args: copy.deepcopy(self.live),
            _np_episode=lambda *args: copy.deepcopy(self.episode))
        patches = [mock.patch.object(self.P.OBSERVATION, '_nonprotected_source_owner', return_value=self.provider),
                   mock.patch.object(self.P, 'scan_source', side_effect=lambda path, prefix=None, **kw:
                                     self.P._scan_source_unheld(path, prefix)),
                   mock.patch.object(self.P, 'read_selected_accepted_episode_v1', side_effect=self.read_export)]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        self.code = self.P.nonprotected_code_identity()
        observed = self.P._scan_source_unheld(self.source)
        state = self.P.blank(self.session)
        state['source'] = {'path': str(self.source), 'task_id': self.session, 'session_id': self.session,
            'sessions_root': str(self.sessions), 'physical': observed['physical'],
            'session_meta_sha256': observed['metadata_sha256'], 'prefix_bytes': observed['bytes'],
            'prefix_sha256': observed['sha256'], 'provenance': 'HOST_STORE_OWNER_REGISTERED_PHYSICAL_NATIVE_SESSION_PREFIX',
            'native_producer_runtime_equivalence': 'UNVERIFIED'}
        self.P.refresh(state)
        self.P.save(self.store, state)
        self.export_fixture = local_module('_checkpoint_export_fixture_' + self.id().split('.')[-1], FIXTURES / 'test_episode_export.py').FrozenExportTests()
        self.export_fixture.setUp()

    def append(self, kind, payload):
        row = {'timestamp': '2026-12-07T12:00:%02dZ' % self.row_count,
               'ordinal': self.row_count, 'type': kind, 'payload': payload}
        with self.source.open('ab') as stream:
            stream.write(self.P.canonical(row) + b'\n' if hasattr(self, 'P') else json.dumps(row, sort_keys=True, separators=(',', ':')).encode() + b'\n')
        self.row_count += 1

    def read_current(self, *args):
        self.current_calls += 1
        return copy.deepcopy(self.current)

    def read_export(self):
        if self.export is None:
            return self.P._episode_export_unavailable('SELECTED_ASSIGNMENT_ABSENT')
        return copy.deepcopy(self.export)

    @contextlib.contextmanager
    def held_file(self, path, **kwargs):
        with Path(path).open('rb') as stream:
            yield stream

    @contextlib.contextmanager
    def provider_guard(self, runtime):
        self.provider_calls += 1
        yield
        if self.provider_exit_error:
            raise self.P.Refusal('CONSTRUCTED_PROVIDER_EXIT_REFUSAL')

    def state(self):
        return self.P.load(self.store, self.session)

    def save(self, state):
        self.P.save(self.store, state)

    def boundary(self, name, *, refresh=True):
        self.append('compacted', {'message': 'constructed compaction ' + name})
        self.append('turn_context', {'turn_id': 'constructed-resume-' + name})
        if refresh:
            state = self.state()
            self.P.refresh(state)
            self.save(state)
        return sorted((x for x in self.state()['observations'].values() if x['kind'] == 'COMPLETED_RESUMED_BOUNDARY'),
                      key=lambda item: item['proof']['resume']['offset'])[-1] if refresh else None

    def open_episode(self):
        value = self.export_fixture.available()
        value['owner']['canonical_route'].update(route_state='OPEN', controller_id=self.args.controller_id,
            controller_record_oid=self.current['controller_record_oid'],
            ref='refs/implementaudit/route-decisions/' + self.args.controller_id)
        scope = value['owner']['host_and_scope']
        scope.update(host_session_id=self.session, controller_id=self.args.controller_id,
                     claim_id=self.args.claim_id, continuity_generation='G0001', continuity_receipt=self.receipt,
                     explicit_run_root=str(self.run))
        self.episode = {'schema': 'implementaudit.r0033-current-episode-binding.v1',
            'canonical_route_currentness': 'VALIDATED_AT_READ', 'authority_ceiling': 'NONE',
            'host_and_scope': scope, 'opening_digest': value['owner']['canonical_opening_digest'],
            'route_current': value['owner']['canonical_route']}

    def joined_export(self, *, satisfied=False):
        state = self.state()
        complete = sorted((x for x in state['observations'].values() if x['kind'] == 'COMPLETED_RESUMED_BOUNDARY'),
                          key=lambda item: item['proof']['resume']['offset'])
        c = self.P._native_checkpoint_scope_v1(complete[0])
        complete[0]['consumed_version'] = complete[0]['version']
        state['assignments'].setdefault(self.child, {'scope': [c], 'constructed': 'accepted-JOIN acquisition seam',
            'native_lifecycle': 'NOT_CLAIMED', 'reservation_request': {'child_id': self.child},
            'observations': {}, 'return': {'status': 'SUCCEEDED', 'return_digest': 'a' * 64},
            'join': {'status': 'JOINED_EVIDENCE_ONLY', 'covered': [c]}})
        self.save(state)
        state = self.state()
        value = self.export_fixture.available()
        value['owner']['code_pins'] = self.P.nonprotected_code_identity()
        value['owner']['canonical_route'] = copy.deepcopy(self.episode['route_current'])
        if satisfied:
            value['owner']['canonical_route']['route_state'] = 'SATISFIED'
        self.episode['route_current'] = copy.deepcopy(value['owner']['canonical_route'])
        value['owner']['host_and_scope'] = copy.deepcopy(self.episode['host_and_scope'])
        parent = {'thread_id': self.session, 'agent_path': '/root'}
        child = {'thread_id': self.child, 'parent_thread_id': self.session, 'agent_path': '/root/fixture'}
        value['episode'].update(parent_identity=parent, actual_child_identity=child, covered_boundary_versions=[c])
        value['pending'] = {'revision': state['revision'], 'observations': self.P._native_checkpoint_rows_v1(state),
                            'assignment_scope': [c], 'covered_scope': [c], 'pending_scope': self.P.outstanding(state)}
        value['lifecycle']['join']['covered'] = [c]
        value['occurrences'].update(actual_child_identity=child, covered_boundary_versions=[c])
        paths = {'parent': str(self.source), 'child': str(self.child_source)}
        physical = {'parent': state['source']['physical'],
                    'child': self.P.OBSERVATION.identity(self.child_source.stat())}
        for role in ('parent', 'child'):
            cut = value['custody']['source_cutoffs'][role]
            cut.update(path=paths[role], physical=physical[role])
        cut = value['custody']['source_cutoffs']['compaction_cutoff']
        cut.update(path=str(self.source), task_id=self.session, session_id=self.session,
                   sessions_root=str(self.sessions), physical=physical['parent'])
        held = value['custody']['source_cutoffs']['hold_history']
        held.update(path=str(self.child_source), physical=physical['child'])
        value['occurrences']['source_cutoff'] = held
        for row in value['occurrences']['occurrences']:
            for pin in row['records'].values():
                pin.update(path=str(self.child_source), physical=physical['child'])
        document = self.root / 'constructed-custody.json'
        document.write_bytes(b'{"constructed":"frozen-document-custody-only"}\n')
        pin = {'path': str(document), 'bytes': document.stat().st_size, 'sha256': sha(document.read_bytes())}
        for key in ('candidate', 'qualification', 'episode', 'attestation'):
            value['custody'][key] = dict(pin)
        value['episode']['Q_digest'] = value['episode']['E_digest'] = pin['sha256']
        self.export_fixture.reseal(value)
        self.P.OBSERVATION.validate_frozen_episode_export_v1(value)
        self.export = value

    def capture(self, stage):
        return self.P.capture_selected_native_checkpoint_v1(stage)

    def through(self, stage='K3', *, extra_pending=False):
        self.capture('W0')
        self.boundary('C')
        self.open_episode()
        self.capture('K1')
        if stage == 'K1':
            return
        self.joined_export()
        self.capture('K2')
        if stage == 'K2':
            return
        self.boundary('D')
        if extra_pending:
            state = self.state()
            self.P.add_observation(state, 'unresolved-owned-signal', 'UNRESOLVED_RESUME_OBSERVATION',
                                   {'constructed': 'retained unknown, not a second completed D'})
            self.save(state)
        self.joined_export(satisfied=True)
        self.capture('K3')

    def path(self, stage):
        return self.P._native_checkpoint_path_v1(self.store, self.session, stage)

    def all_records(self):
        return self.P.read_retained_native_checkpoints_v1(self.store, self.session, self.owner_id)

    def test_real_store_full_capture_and_frozen_receiving_preserve_all_pending(self):
        self.through(extra_pending=True)
        result = self.all_records()
        self.assertEqual(result['status'], 'HISTORICAL_MECHANICAL_OPERANDS')
        self.assertEqual([r['checkpoint'] for r in result['records']], ['W0', 'K1', 'K2', 'K3'])
        self.assertEqual(result['governor_context_evidence'], 'UNPROVED')
        last = result['records'][-1]
        self.assertEqual(last['export'], self.export)
        self.assertIn('unresolved-owned-signal', {r['id'] for r in last['export']['pending']['pending_scope']})
        for boundary in last['boundaries']:
            self.assertEqual(boundary['source_sha256'], sha(self.source.read_bytes()[:boundary['source_bytes']]))
            self.assertIsNone(boundary['compaction_turn'])
        self.assertLess(result['records'][0]['source_cutoff']['prefix_bytes'], last['boundaries'][0]['proof']['markers'][0]['offset'] + 1)
        self.assertTrue((self.store / '.writer.lock').is_file())
        self.assertEqual(self.state()['observations'], self.P._native_checkpoint_pending_v1(last)['observations'])

    def test_real_hsb_rebind_then_historical_receive_uses_no_live_owner_and_rewrites_nothing(self):
        self.through()
        before = {p: p.read_bytes() for p in self.path('W0').parent.iterdir()}
        args = copy.copy(self.args)
        args.expected_generation, args.reason = 'G0001', 'constructed-genuine-owner-transition-seam'
        args.continuity_generation = 'G0002'
        args.continuity_receipt = self.receipt.replace('G0001', 'G0002').replace('d' * 40, 'f' * 40)
        with contextlib.redirect_stdout(io.StringIO()):
            self.P.CORE.command_rebind(args)
        self.source.unlink()
        forbidden = AssertionError('historical receiver must not acquire current/native/source state')
        with mock.patch.object(self.P, 'attribution', side_effect=forbidden), \
             mock.patch.object(self.P, 'scan_source', side_effect=forbidden), \
             mock.patch.object(self.P, 'nonprotected_code_identity', side_effect=forbidden), \
             mock.patch.object(self.P, 'read_selected_accepted_episode_v1', side_effect=forbidden):
            result = self.P.operate(self.store, self.session, self.owner_id, 'read-retained-checkpoints', None)
        self.assertEqual(result['records'][-1]['current_controller']['continuity_generation'], 'G0001')
        self.assertEqual({p: p.read_bytes() for p in before}, before)
        self.assertEqual(result['current_route_authority'], 'NONE')

    def test_exact_retry_is_historical_readback_without_new_capture_or_write(self):
        first = self.capture('W0')
        self.boundary('C')
        old = self.path('W0').read_bytes()
        counts = (self.current_calls, self.provider_calls)
        with mock.patch.object(self.P, 'scan_source', side_effect=AssertionError('retry cannot rescan')):
            retry = self.capture('W0')
        self.assertEqual(retry['status'], 'ALREADY_RETAINED_HISTORICAL')
        self.assertEqual(retry['pin'], first['pin'])
        self.assertEqual(counts, (self.current_calls, self.provider_calls))
        self.assertEqual(self.path('W0').read_bytes(), old)

    def test_caller_fields_and_stage_aliases_refuse_without_write(self):
        for request in ({'checkpoint': 'W0', 'observed_wall_ns': 1}, {'checkpoint': 'W0', 'export': {}},
                        {'checkpoint': 'W0', 'governor_context_evidence': 'PROVED'}, {'checkpoint': '../W0'},
                        {'checkpoint': True}, {'checkpoint': 'K3', 'D': 'caller-choice'}):
            with self.subTest(request=request), self.assertRaises(ValueError):
                self.P.operate(self.store, self.session, self.owner_id, 'capture-checkpoint', request)
        self.assertFalse(self.path('W0').exists())

    def test_foreign_cli_owner_pointer_refuses_before_capture(self):
        with self.assertRaisesRegex(ValueError, 'FIXED_OWNER_MISMATCH'):
            self.P.operate(self.store, self.session, 'foreign-owner', 'capture-checkpoint', {'checkpoint': 'W0'})
        self.assertFalse(self.path('W0').exists())

    def test_stage_gap_and_post_c_w0_refuse(self):
        with self.assertRaisesRegex(ValueError, 'CHECKPOINT_ABSENT'):
            self.capture('K2')
        self.boundary('C')
        with self.assertRaisesRegex(ValueError, 'CHECKPOINT_STAGE_BOUNDARIES'):
            self.capture('W0')
        self.assertFalse(self.path('W0').exists())

    def test_uncertain_partial_existing_record_is_never_overwritten(self):
        path = self.path('W0')
        path.parent.mkdir(parents=True)
        path.write_bytes(b'{"incomplete":')
        before = path.read_bytes()
        with self.assertRaises(ValueError):
            self.capture('W0')
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(self.provider_calls, 0)

    def test_provider_exit_refusal_precedes_immutable_receipt_write(self):
        self.provider_exit_error = True
        before = self.P.state_path(self.store, self.session).read_bytes()
        with self.assertRaisesRegex(ValueError, 'CONSTRUCTED_PROVIDER_EXIT_REFUSAL'):
            self.capture('W0')
        self.assertFalse(self.path('W0').exists())
        self.assertEqual(self.P.state_path(self.store, self.session).read_bytes(), before)

    def test_live_process_custody_required_closed_capture_refuses(self):
        self.live['schema'] = 'implementaudit.owned-stdio-source-acquisition.v1'
        with self.assertRaisesRegex(ValueError, 'LIVE_PROCESS_CUSTODY_REQUIRED'):
            self.capture('W0')
        self.assertFalse(self.path('W0').exists())

    def test_unbound_selection_refuses_before_runtime(self):
        self.provider.selected_source_pin_v1 = lambda: None
        with self.assertRaisesRegex(ValueError, 'FIXED_SELECTION_UNBOUND'):
            self.capture('W0')
        self.assertEqual(self.provider_calls, 0)

    def test_conflicting_selection_retry_cannot_replace_original(self):
        self.capture('W0')
        before = self.path('W0').read_bytes()
        self.selection_pin['sha256'] = '9' * 64
        with self.assertRaisesRegex(ValueError, 'RETRY_SELECTION_OR_CODE_CHANGED'):
            self.capture('W0')
        self.assertEqual(self.path('W0').read_bytes(), before)

    def test_changed_owner_code_retry_refuses_without_rewriting_original(self):
        self.capture('W0')
        before = self.path('W0').read_bytes()
        with (self.scripts / 'compaction-audit-pending.py').open('ab') as stream:
            stream.write(b'\n# constructed changed current owner code\n')
        with self.assertRaisesRegex(ValueError, 'CHECKPOINT_EXECUTING_OWNER_CHANGED'):
            self.capture('W0')
        self.assertEqual(self.path('W0').read_bytes(), before)

    def test_same_thread_restarted_producer_does_not_extend_original_clock_domain(self):
        self.capture('W0')
        self.boundary('C')
        self.open_episode()
        self.live['producer_process']['creation_filetime'] += 1
        with self.assertRaisesRegex(ValueError, 'ORIGINAL_WITNESS_CHANGED'):
            self.capture('K1')
        self.assertFalse(self.path('K1').exists())

    def test_current_receipt_change_cannot_reanchor_the_original_witness(self):
        self.capture('W0')
        self.boundary('C')
        self.open_episode()
        self.current['continuity_receipt'] = self.receipt.replace('d' * 40, 'f' * 40)
        with self.assertRaisesRegex(ValueError, 'H0_CURRENTNESS_BINDING'):
            self.capture('K1')
        self.assertFalse(self.path('K1').exists())

    def test_changed_registered_prefix_refuses_before_record(self):
        self.capture('W0')
        self.boundary('C')
        self.open_episode()
        raw = self.source.read_bytes()
        self.source.write_bytes(raw.replace(b'constructed compaction C', b'constructed compaction X'))
        with self.assertRaisesRegex(ValueError, 'SOURCE_PREFIX_OR_PHYSICAL_ID_CHANGED'):
            self.capture('K1')
        self.assertFalse(self.path('K1').exists())

    def test_unregistered_later_d_is_not_silently_refreshed(self):
        self.through('K2')
        state_before = self.P.state_path(self.store, self.session).read_bytes()
        self.boundary('D', refresh=False)
        with self.assertRaisesRegex(ValueError, 'SOURCE_REFRESH_REQUIRED'):
            self.capture('K3')
        self.assertEqual(self.P.state_path(self.store, self.session).read_bytes(), state_before)
        self.assertFalse(self.path('K3').exists())

    def test_additional_completed_boundary_refuses_instead_of_selecting_convenient_d(self):
        self.through('K2')
        self.boundary('D')
        self.boundary('E')
        self.joined_export(satisfied=True)
        with self.assertRaisesRegex(ValueError, 'STAGE_BOUNDARIES'):
            self.capture('K3')
        self.assertFalse(self.path('K3').exists())

    def test_d_consumption_before_capture_refuses(self):
        self.through('K2')
        self.boundary('D')
        state = self.state()
        for item in state['observations'].values():
            item['consumed_version'] = item['version']
        self.save(state)
        self.joined_export(satisfied=True)
        with self.assertRaisesRegex(ValueError, 'K3_LATER_D_PENDING'):
            self.capture('K3')
        self.assertFalse(self.path('K3').exists())

    def test_owner_export_omitting_other_pending_row_refuses(self):
        self.through('K2')
        self.boundary('D')
        state = self.state()
        self.P.add_observation(state, 'unknown-owned-signal', 'UNRESOLVED_RESUME_OBSERVATION', {'constructed': True})
        self.save(state)
        self.joined_export(satisfied=True)
        self.export['pending']['observations'] = [r for r in self.export['pending']['observations'] if r['id'] != 'unknown-owned-signal']
        self.export['pending']['pending_scope'] = [r for r in self.export['pending']['pending_scope'] if r['id'] != 'unknown-owned-signal']
        self.export_fixture.reseal(self.export)
        with self.assertRaisesRegex(ValueError, 'EXPORT_COMPLETE_PENDING_BINDING'):
            self.capture('K3')
        self.assertFalse(self.path('K3').exists())

    def test_custody_document_change_refuses_before_record(self):
        self.through('K1')
        self.joined_export()
        Path(self.export['custody']['episode']['path']).write_bytes(b'changed')
        with self.assertRaises(ValueError):
            self.capture('K2')
        self.assertFalse(self.path('K2').exists())

    def test_route_change_on_closing_read_refuses_before_record(self):
        self.through('K1')
        self.joined_export()
        original = self.P.read_selected_accepted_episode_v1
        count = 0
        def changing():
            nonlocal count
            count += 1
            result = original()
            if count > 1:
                result['export_digest'] = '0' * 64
            return result
        with mock.patch.object(self.P, 'read_selected_accepted_episode_v1', side_effect=changing):
            with self.assertRaisesRegex(ValueError, 'ROUTE_OR_EXPORT_CHANGED'):
                self.capture('K2')
        self.assertFalse(self.path('K2').exists())

    def test_record_ceiling_refuses_without_truncation_or_partial_write(self):
        state = self.state()
        self.P.add_observation(state, 'large-unknown', 'UNRESOLVED_RESUME_OBSERVATION',
                               {'retained_bytes': 'x' * (2 * 1024 * 1024)})
        self.save(state)
        before = self.P.state_path(self.store, self.session).read_bytes()
        with self.assertRaisesRegex(ValueError, 'RECORD_BYTE_BOUND'):
            self.capture('W0')
        self.assertFalse(self.path('W0').exists())
        self.assertEqual(self.P.state_path(self.store, self.session).read_bytes(), before)

    def test_corrupt_predecessor_bytes_refuse_historical_receiving(self):
        self.through()
        record = json.loads(self.path('K1').read_bytes())
        record['observed_wall_ns'] += 1
        body = {k: v for k, v in record.items() if k != 'checkpoint_digest'}
        record['checkpoint_digest'] = self.P.digest(self.P.canonical(body))
        self.path('K1').write_text(json.dumps(record, sort_keys=True, indent=2) + '\n')
        with self.assertRaisesRegex(ValueError, 'PREDECESSOR_BYTES_CHANGED'):
            self.all_records()

    def test_hardlink_checkpoint_is_refused(self):
        self.capture('W0')
        os.link(self.path('W0'), self.root / 'hardlink-W0.json')
        with self.assertRaises(ValueError):
            self.capture('W0')

    def test_live_selected_export_reader_is_byte_unchanged(self):
        def function_bytes(raw):
            source = raw.decode()
            nodes = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)
                     and n.name == 'read_selected_accepted_episode_v1']
            self.assertEqual(len(nodes), 1)
            node = nodes[0]
            return ''.join(source.splitlines(keepends=True)[node.lineno - 1:node.end_lineno]).encode()
        original = (REPO / 'source-peers/native-runtime/skills/implementaudit/scripts/compaction-audit-pending.py').read_bytes()
        self.assertEqual(function_bytes(original), function_bytes(PENDING_SOURCE.read_bytes()))


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0], *UNIT_ARGS], verbosity=2)
