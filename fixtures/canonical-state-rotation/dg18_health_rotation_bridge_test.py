#!/usr/bin/env python3
"""Actual health/preparation/CLAIMED/archive/CAS/receiving composition.

Native observations, selected completion, host process/Event identities and
the private maintenance entitlement are explicitly constructed. Existing
canonical publication, source/template admission, native request/issuer and
v5 validators, token counting, leases, Git retention/CAS, archive/recovery,
CAP HSB/spend/receiving and resource ceilings execute. No native/model launch
or acceptance is claimed. The producer and fresh exec consumer have separate
raw RSS measurements; no inherited-fixture peak is subtracted.
"""
from __future__ import annotations
import argparse
import contextlib
import copy
import datetime
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
import types
import unittest

sys.dont_write_bytecode = True
parser = argparse.ArgumentParser(add_help=False)
parser.add_argument('--repo-root', type=Path, required=True)
parser.add_argument('--claim-fixture', type=Path)
parser.add_argument('--tokenizer-encoding', type=Path,
                    default=Path(os.environ['R0039_TOKENIZER_ENCODING']) if 'R0039_TOKENIZER_ENCODING' in os.environ else None)
parser.add_argument('--evidence-directory', type=Path)
parser.add_argument('--isolated-child', action='store_true')
OPTIONS, REST = parser.parse_known_args()
ROOT = OPTIONS.repo_root.resolve(strict=True)
CONSUMER_PATH = Path(__file__).with_name('dg18_health_rotation_consumer.py')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


H = load('_dg18_bridge_minimal_consumer', CONSUMER_PATH)
_LAUNCHER_MOD = load('_dg18_bridge_launcher', Path(__file__).with_name('owner_operation_child.py'))
LAUNCHER = _LAUNCHER_MOD.FreshExecLauncher() if os.name == 'posix' else None
PRODUCER_LAUNCHER = _LAUNCHER_MOD.FreshExecLauncher() if os.name == 'posix' else None
saved = sys.argv
sys.argv = [sys.argv[0], '--repo-root', str(ROOT)]
try:
    F = load('_dg18_bridge_existing_claim_fixture', OPTIONS.claim_fixture or
             ROOT / 'fixtures/canonical-state-rotation/dg18_claim_maintenance_test.py')
finally:
    sys.argv = saved


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


@unittest.skipUnless(sys.platform == 'linux' and hasattr(os, 'fork'),
                     'Constructed Linux process/file-signal composition; other platforms are not qualified')
class BridgeComposition(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(OPTIONS.tokenizer_encoding, 'Exact offline tokenizer encoding is required')
        self.encoding = OPTIONS.tokenizer_encoding.resolve(strict=True)
        self.assertEqual((self.encoding.stat().st_size, sha(self.encoding.read_bytes())),
            (1681126, '223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7'))
        self.case = F.ClaimMaintenance(
            'test_current_window_native_token_route_reaches_actual_custody_boundary_without_effect')
        self.case.archive_trigger = True
        self.case.configure_selected_profile = self.configure_selected_profile
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.cap, self.subject = self.case.cap, self.case.subject
        self.P = self.cap.P
        self.children = []
        self.preparation = None
        self.child_sequence = 0
        self.observed_calls = []
        self.out = self.cap.root / 'bridge-controls'
        self.out.mkdir(mode=0o700)

    def configure_selected_profile(self, subject, selected):
        cap = subject.cap
        # Constructed bridge fixture uses the recognized historical v2 route
        # (0.166.0) rather than claiming authentic 0.174.0 release-image provenance.
        selected['cli_version'] = '0.166.0'
        selected['native_version'] = 'codex-cli 0.166.0'
        selected['window_activation']['host']['version'] = '0.166.0'
        selected['window_activation']['tokenizer'] = {
            'name': 'cl100k_base', 'implementation': 'tiktoken', 'version': '0.13.0',
            'encoding_sha256': sha(self.encoding.read_bytes())}
        home = Path(cap.selection_pin['path']).parent
        shutil.copy2(self.encoding, home / 'cl100k_base.tiktoken')
        # Construct a lawful chronology, never an actual release observation.
        stamp = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=3)
        release_path = home / 'selected-stable-release.json'
        release = json.loads(release_path.read_bytes())
        release['utc'] = stamp.isoformat()
        release['release'] = 'https://github.com/openai/codex/releases/tag/rust-v0.166.0'
        release['stable'] = '0.166.0'
        release['observed'] = ['codex-cli 0.166.0'] * 4
        release_raw = json.dumps(release, indent=2).encode('ascii')
        release_path.write_bytes(release_raw)
        selected['window_activation']['release_evidence_sha256'] = sha(release_raw)
        origin = datetime.datetime(1601, 1, 1, tzinfo=datetime.timezone.utc)
        elapsed = stamp - origin
        ticks = ((elapsed.days * 86400 + elapsed.seconds) * 1000000 + elapsed.microseconds) * 10
        image = selected['native_executable']['path']
        event_root = cap.root / 'constructed-file-signals'
        event_root.mkdir(mode=0o700)
        self.nominations = {'image': image, 'producer': {'pid': 100,
            'creation_filetime': ticks - 10000000, 'image': image},
            'host': {'pid': 101, 'creation_filetime': ticks + 10000000, 'image': image},
            'executor_birth_base': ticks + 10000001, 'event_root': str(event_root)}
        cap.live.update(producer_process=copy.deepcopy(self.nominations['producer']),
                        host_process=copy.deepcopy(self.nominations['host']))
        identity = selected['rotation_input_owner']
        template = ROOT / 'source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py'
        decision = dict(schema='implementaudit.window-issuer-entitlement.v2',
            effect='ISSUE_FOR_CURRENT_ACCEPTED_PREPARATION_ONLY', issuer=identity['issuer'],
            activation_sha256=sha(F.F.canonical(selected['window_activation'])),
            source_contract_sha256=identity['source_contract_sha256'],
            template_sha256=sha(template.read_bytes()),
            consumer_sha256=sha((subject.subject.scripts / 'claim-run-rotation.py').read_bytes()),
            **{key: identity[key] for key in ('repo', 'controller', 'claim_id', 'run_root_identity')})
        raw = F.F.canonical(decision)
        (home / 'window-issuer-decision.json').write_bytes(raw)
        identity['owner_decision_locator'] = 'sha256:' + sha(raw)

    def prepare_bridge(self):
        self.owner, self.context, self.R1 = self.case.publish_native_and_rebind_actual_b1()
        self.source = self.owner._NATIVE_PRIVATE_OWNER_V1
        H.install_process_and_event_nominations(self.owner, self.nominations, producer=True)
        self.preparation = types.SimpleNamespace(reservation_id=None)
        self.runtime = self.cap.provider._np_runtime()
        helper = self.runtime[3]
        self.completion = None
        helper.read_dg18_health_completion_v1 = lambda *args: copy.deepcopy(self.completion)
        self.cap.provider.read_prepared_dg18_health_completion_v1 = self.source.read_prepared_dg18_health_completion_v1
        self.cap.provider._prepared_rotation_producer_v1 = self.source._prepared_rotation_producer_v1
        self.cap.provider._np_runtime = lambda *args: self.runtime
        self.episode = copy.deepcopy(self.cap.episode)
        self.episode['binding_digest'] = 'sha256:' + sha(self.owner.canonical(self.episode))
        self.source._np_episode = lambda *args: copy.deepcopy(self.episode)
        return {'status': 'INERT_REGISTERED_NO_INPUT_OR_CURRENTNESS'}

    def produce_health(self):
        """Actual one-shot producer/issuer and fixed v5 READY publication."""
        owner, context, preparation, source = self.owner, self.context, self.preparation, self.source
        with self.case.native.inside():
            accepted = preparation.wait_request()
            nomination = owner._issue_prepared_window_v2(preparation, self.episode['binding_digest'][7:])
            binding = dict(nomination, turn_id='constructed-bridge-health-turn')
            native = owner.projection_helper().native_inputs_module_v1()
            state = native.WindowStateV2(binding)
            # Ensure the real receipt clocks are strictly later than request.
            while time.time_ns() // 1000000 <= preparation.accepted_at[0]:
                time.sleep(.001)
            usage = {'inputTokens': 450000, 'outputTokens': 5, 'totalTokens': 450005,
                     'cachedInputTokens': 0, 'cacheWriteInputTokens': 0, 'reasoningOutputTokens': 0}
            state.observe({'method': 'rawResponse/completed', 'params': {
                'threadId': binding['thread_id'], 'turnId': binding['turn_id'],
                'responseId': 'resp_constructed_bridge_health', 'usage': usage}})
            state.observe({'method': 'thread/tokenUsage/updated', 'params': {
                'threadId': binding['thread_id'], 'turnId': binding['turn_id'],
                'tokenUsage': {'last': dict(usage), 'total': dict(usage), 'modelContextWindow': 475000}}})
            state.observe({'method': 'turn/completed', 'params': {
                'threadId': binding['thread_id'],
                'turn': {'id': binding['turn_id'], 'status': 'completed', 'items': []}}})
            grant = owner.decode_json(preparation._window_issued)
            reservation = source.OwnedStdioRotationReservationV1(self.runtime, state, self.host, owner, context, grant)
            records = self.cap.all_records()
            wire = self.P.canonical({'id': 61, 'method': 'turn/start', 'params': {
                'threadId': self.cap.session, 'model': binding['host']['model'],
                'input': [{'type': 'text', 'text': 'constructed bounded health request'}]}})
            # Actual durable spend and READY/proof share the original HSB scope.
            with self.P.hold_selected_dg18_health_request_v1(deadline=time.monotonic() + 20):
                spent = self.P.spend_selected_dg18_health_once_v1(wire,
                    operation_id=self.case.operation['operation_id'],
                    selection_sha256=self.cap.selection_pin['sha256'], lifetime=records['records'][0]['lifetime'])
                self.completion = {'schema': 'implementaudit.dg18-owned-health-completion.v1',
                    'operation_id': self.case.operation['operation_id'], 'selection_sha256': self.cap.selection_pin['sha256'],
                    'k3_pin': records['pins'][-1], 'lifetime': records['records'][0]['lifetime'],
                    'request': spent['health_spend']['request'], 'thread_id': self.cap.session,
                    'turn_id': binding['turn_id'], 'start_reply': {'id': 61, 'result': {'turn': {'id': binding['turn_id']}}},
                    'terminal': copy.deepcopy(state._terminal_receipt), 'closing_read_sha256': 'a' * 64,
                    'closing_read_ordinal': 7, 'raw_epoch': 8, 'authority_ceiling': 'NONE'}
                reservation.publish_ready()
                proved = self.P.record_selected_dg18_health_proved_v1(self.runtime, self.producer,
                    self.source, owner, preparation, deadline=time.monotonic() + 15)
            self.reservation = reservation
            return {'request': accepted, 'health': proved, 'ready_oid': owner.read_ref(
                context['repo'], owner.native_input_revision_refs_v1(context)['source']),
                'context_health_bp': state._health(), 'source_tokens': binding['source_tokens'],
                'source_bytes': binding['source_bytes'], 'reservation_id': preparation.reservation_id}

    def child_packet(self, mode):
        paths = [self.subject.scripts / name for name in (
            'claim-run-rotation.py', 'rotate-canonical-state.py', 'canonical_hot_projection.py',
            'canonical_rotation_inputs.py', 'canonical_custody.py', 'compaction-audit-pending.py',
            'compaction-source-owner-codex-app.py', 'bounded_source_owner.py', 'host-session-binding.py')]
        return {'mode': mode, 'repo': str(self.subject.repo), 'controller': F.F.CONTROLLER,
                'tokenizer_encoding': str(self.encoding), 'nominations': self.nominations,
                'source_files': [H.descriptor(path) for path in paths]}

    def assert_raw_peak(self, record):
        # Linux ru_maxrss is KiB. The original common ceiling is unchanged;
        # validate the actual complete process peak, without any subtraction.
        peak = record.get('raw_peak_rss_kib')
        self.assertIs(type(peak), int, record)
        self.assertGreater(peak, 0, record)
        self.assertLessEqual(peak, 65536, record)

    def child_operation(self, mode, *, expected_error=None, **values):
        self.child_sequence += 1
        stem = self.out / ('%02d-' % self.child_sequence + mode.lower())
        packet_path, result_path, log_path = (stem.with_suffix(suffix) for suffix in ('.input.json', '.result.json', '.log'))
        packet = self.child_packet(mode)
        packet.update(values)
        packet_path.write_text(json.dumps(packet, sort_keys=True, indent=2) + '\n')
        argv = [sys.executable, '-B', str(CONSUMER_PATH), '--packet', str(packet_path),
                '--result', str(result_path)]
        if LAUNCHER is not None:
            returncode = LAUNCHER.run(argv, log_path=log_path, timeout=60)['returncode']
        else:
            with log_path.open('xb') as log:
                returncode = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, timeout=60).returncode
        self.assertTrue(result_path.is_file(), log_path.read_text())
        record = json.loads(result_path.read_bytes())
        self.children.append(record)
        self.assert_raw_peak(record)
        if expected_error is not None:
            self.assertEqual(returncode, 1, record)
            self.assertIn(expected_error, record.get('error', ''), record)
            return record
        self.assertEqual(returncode, 0, record.get('error', record))
        return record['result']

    def rotate(self, *, interrupted=False):
        """Parallel fresh-exec actual producer and fresh-exec consumer; no peak subtraction."""
        producer_packet_path = self.out / 'producer.input.json'
        producer_result = self.out / 'producer-result.json'
        producer_log = self.out / 'producer.log'
        registered_path = self.out / 'producer-registered.json'
        consumer_done = self.out / 'consumer-done'
        records = self.cap.all_records()
        packet = self.child_packet('produce-health')
        packet.update(
            episode=copy.deepcopy(self.episode),
            live=copy.deepcopy(self.cap.live),
            operation_id=self.case.operation['operation_id'],
            selection_sha256=self.cap.selection_pin['sha256'],
            session=self.cap.session,
            k3_pin=records['pins'][-1],
            lifetime=records['records'][0]['lifetime'],
            registered_path=str(registered_path),
            consumer_done_path=str(consumer_done),
        )
        producer_packet_path.write_text(json.dumps(packet, sort_keys=True, indent=2) + '\n')
        argv = [sys.executable, '-B', str(CONSUMER_PATH), '--packet', str(producer_packet_path),
                '--result', str(producer_result)]
        producer_rc = [None]
        def run_producer():
            if PRODUCER_LAUNCHER is not None:
                producer_rc[0] = PRODUCER_LAUNCHER.run(argv, log_path=producer_log, timeout=90)['returncode']
            else:
                with producer_log.open('xb') as log:
                    producer_rc[0] = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, timeout=90).returncode
        thread = threading.Thread(target=run_producer, daemon=True)
        thread.start()
        deadline = time.monotonic() + 30
        while not registered_path.exists() and thread.is_alive():
            if time.monotonic() >= deadline:
                break
            time.sleep(.01)
        if registered_path.exists():
            self.preparation.reservation_id = json.loads(registered_path.read_bytes())['reservation_id']
        error = None
        try:
            value = self.child_operation('rotate-after-pointer-cut',
                expected_error='NATIVE_EFFECT_OUTCOME_UNKNOWN_RECONCILIATION_REQUIRED') if interrupted else self.child_operation('rotate')
        except BaseException as exc:
            error = exc
        finally:
            consumer_done.touch()
            thread.join(timeout=95)
        self.assertTrue(producer_result.is_file(), producer_log.read_text() if producer_log.is_file() else 'missing producer result')
        self.produced = json.loads(producer_result.read_bytes())
        status = producer_rc[0]
        if error is None:
            try:
                self.assert_raw_peak(self.produced)
            except BaseException as exc:
                error = exc
        if error is not None:
            self.retain_failure(error)
            raise error
        self.assertEqual(status, 0, self.produced.get('error', self.produced))
        if interrupted:
            self.assertEqual(value['interruption']['scope'], 'CONSTRUCTED_REPLY_LOSS_AFTER_REAL_POINTER_CAS')
            self.assertIn('CONSTRUCTED_LOST_REPLY_AFTER_ACTUAL_POINTER_CAS', value['error'])
        else:
            self.assertEqual(value['status'], 'ROTATED')
        self.assertEqual(self.produced['result']['context_health_bp'], 527)
        return value

    def retain_failure(self, error):
        """Keep an interrupted real canonical state; do not infer or repair JOIN."""
        if OPTIONS.evidence_directory is None:
            return
        # tarfile is deliberately imported only after failure, never in the
        # measured producer or clean consumer resource envelope.
        import tarfile
        directory = OPTIONS.evidence_directory
        directory.mkdir(parents=True, exist_ok=True)
        archive = directory / 'failed-composition.tar'
        if archive.exists():
            return
        with tarfile.open(archive, 'x') as stream:
            stream.add(self.subject.repo, arcname='canonical-subject')
            stream.add(self.cap.root, arcname='native-store-and-controls')
        result = self.subject.claim('--resolve-canonical-generation', F.F.CONTROLLER)
        record = {'error': str(error), 'archive': H.descriptor(archive),
            'public_resolve': {'returncode': result.returncode, 'stdout': result.stdout.decode(errors='replace'),
                               'stderr': result.stderr.decode(errors='replace')},
            'refs': self.subject.git('for-each-ref', '--format=%(refname) %(objectname)'),
            'children': self.children, 'producer': getattr(self, 'produced', None), 'native_qualification': False}
        (directory / 'failed-composition.json').write_text(json.dumps(record, sort_keys=True, indent=2) + '\n')

    def complete_bridge(self):
        try:
            return self._complete_bridge()
        except BaseException as error:
            self.retain_failure(error)
            raise

    def _complete_bridge(self):
        self.prepare_bridge()
        self.R2 = self.rotate()
        cold = self.subject.claim('--resolve-canonical-generation', F.F.CONTROLLER)
        self.assertEqual(cold.returncode, 0, cold.stderr.decode())
        current = json.loads(cold.stdout)
        self.assertEqual(current['receipt_token'], self.R2['receipt_token'])
        args = copy.copy(self.cap.args)
        args.expected_generation, args.reason = 'G0002', 'constructed-actual-R2-bridge-binding'
        args.continuity_generation, args.continuity_receipt = 'G0003', self.R2['receipt_token']
        with contextlib.redirect_stdout(io.StringIO()):
            self.P.CORE.command_rebind(args)
        rotated = self.child_operation('ROTATED')
        received = self.child_operation('RECEIVED')
        self.assertEqual(rotated['status'], 'MECHANICAL_ROTATED_RECORDED')
        self.assertEqual(received['status'], 'MECHANICAL_RECEIVED_RECORDED')
        operation = self.cap.state()['dg18_maintenance']
        self.assertEqual([cell['kind'] for cell in operation['effects']],
            ['B1_BOUND', 'HEALTH_PROVED', 'ROTATION_SPENT', 'ROTATED', 'RECEIVED'])
        self.assertEqual((operation['state'], operation['authority_ceiling']), ('D_HELD', 'NONE'))
        spent = self.P._dg18_effect_cell_v1(operation, 'ROTATION_SPENT')
        claimed_oid = spent['operands']['claimed_oid']
        self.assertEqual(json.loads(self.subject.git('cat-file', 'blob', claimed_oid))['phase'], 'CLAIMED')
        self.assertFalse(received['D_consumed'])
        return {'claim_owner': self.owner, 'context': self.context, 'R1': self.R1, 'R2': self.R2,
            'cap': self.cap, 'pending_owner': self.P, 'source_owner': self.source, 'subject': self.subject,
            'claim_case': self.case, 'current_read': current, 'received': received,
            'consumed': self.P._dg18_effect_cell_v1(operation, 'ROTATION_SPENT'),
            'claimed_oid': claimed_oid, 'preparation': self.preparation}

    def test_actual_native_health_rotation_and_receiving_bridge(self):
        try:
            result = self.complete_bridge()
            operation = self.cap.state()['dg18_maintenance']
            pending, before = self.case.pending_path.read_bytes(), self.subject.snapshot()
            objects = self.subject.git('count-objects', '-v')
            readbacks = [self.child_operation(stage) for stage in ('ROTATED', 'RECEIVED')]
            self.assertTrue(all(row['status'] == 'RETAINED_MECHANICAL_RECEIVING_NO_EFFECT' for row in readbacks))
            self.assertEqual(self.case.pending_path.read_bytes(), pending)
            self.assertEqual(self.subject.snapshot(), before)
            self.assertEqual(self.subject.git('count-objects', '-v'), objects)
            value = {'schema': 'dg18.actual-canonical-health-rotation-bridge.v1',
                'scope': 'ACTUAL_CANONICAL_CAP_COMPOSITION_WITH_DECLARED_NATIVE_NOMINATIONS',
                'R1': result['R1'], 'R2': result['R2'], 'claimed_oid': result['claimed_oid'],
                'received': result['received'], 'children': self.children, 'producer': self.produced,
                'fresh_process_exact_readbacks': readbacks,
                'effect_kinds': [cell['kind'] for cell in operation['effects']],
                'D_pending': True, 'authority_ceiling': 'NONE', 'native_qualification': False,
                'native_processes_started': 0, 'model_turns': 0, 'canonical_result_nominated': False,
                'fixture': H.descriptor(Path(__file__).resolve()), 'consumer': H.descriptor(CONSUMER_PATH),
                'source_files': self.child_packet('ROTATED')['source_files']}
            print(json.dumps(value, sort_keys=True), flush=True)
            if OPTIONS.evidence_directory is not None:
                OPTIONS.evidence_directory.mkdir(parents=True, exist_ok=True)
                (OPTIONS.evidence_directory / 'bridge-result.json').write_text(
                    json.dumps(value, sort_keys=True, indent=2) + '\n')
        except BaseException as error:
            self.retain_failure(error)
            raise

    def test_native_pointer_interruption_recovers_without_replaying_spent_window(self):
        try:
            self.prepare_bridge()
            failed = self.rotate(interrupted=True)
            operation = self.cap.state()['dg18_maintenance']
            spent = self.P._dg18_effect_cell_v1(operation, 'ROTATION_SPENT')
            self.assertIsNotNone(spent)
            source_ref = self.owner.native_input_revision_refs_v1(self.context)['source']
            claimed_oid = self.subject.ref(source_ref)
            self.assertEqual(claimed_oid, spent['operands']['claimed_oid'])
            self.assertEqual(json.loads(self.subject.git('cat-file', 'blob', claimed_oid))['phase'], 'CLAIMED')
            pending_before = self.case.pending_path.read_bytes()
            incomplete = self.subject.claim('--resolve-canonical-generation', F.F.CONTROLLER)
            self.assertNotEqual(incomplete.returncode, 0)
            recovered = self.child_operation('recover')
            self.assertEqual(recovered['status'], 'RECOVERED_PRIOR')
            current = self.subject.claim('--resolve-canonical-generation', F.F.CONTROLLER)
            self.assertEqual(current.returncode, 0, current.stderr.decode())
            self.assertEqual(json.loads(current.stdout)['receipt_token'], recovered['receipt_token'])
            self.assertEqual(self.subject.ref(source_ref), claimed_oid)
            self.assertEqual(self.case.pending_path.read_bytes(), pending_before)
            resolved = self.child_operation('reconcile', reservation_id=self.preparation.reservation_id)
            self.assertEqual(resolved['status'], 'EXACT_CANONICAL_JOIN_VERIFIED')
            self.assertEqual(resolved['receipt_token'], recovered['receipt_token'])
            closed_oid = self.subject.ref(source_ref)
            closed = json.loads(self.subject.git('cat-file', 'blob', closed_oid))
            self.assertEqual(closed['phase'], 'CLOSED')
            self.assertEqual(closed['transaction_id'], json.loads(self.subject.git('cat-file', 'blob', claimed_oid))['transaction_id'])
            before, objects = self.subject.snapshot(), self.subject.git('count-objects', '-v')
            replay = self.child_operation('rotate', expected_error='native preparation source, profile, code or record differs')
            self.assertEqual(self.subject.snapshot(), before)
            self.assertEqual(self.subject.git('count-objects', '-v'), objects)
            self.assertEqual(self.case.pending_path.read_bytes(), pending_before)
            self.assertEqual(self.subject.ref(source_ref), closed_oid)
            value = {'schema': 'dg18.actual-native-interruption-recovery.v1',
                'scope': 'REAL_NATIVE_INPUT_OWNER_WITH_CONSTRUCTED_NATIVE_OBSERVATIONS',
                'failed': failed, 'recovered': recovered, 'reconciled': resolved,
                'claimed_oid': claimed_oid, 'closed_oid': closed_oid,
                'replay': replay, 'children': self.children, 'producer': self.produced,
                'health_and_rotation_spends_preserved': True, 'no_fresh_window_or_READY': True,
                'D_pending': True, 'authority_ceiling': 'NONE', 'native_qualification': False,
                'fixture': H.descriptor(Path(__file__).resolve()), 'consumer': H.descriptor(CONSUMER_PATH),
                'source_files': self.child_packet('recover')['source_files']}
            print(json.dumps(value, sort_keys=True), flush=True)
            if OPTIONS.evidence_directory is not None:
                OPTIONS.evidence_directory.mkdir(parents=True, exist_ok=True)
                (OPTIONS.evidence_directory / 'recovery-result.json').write_text(
                    json.dumps(value, sort_keys=True, indent=2) + '\n')
        except BaseException as error:
            self.retain_failure(error)
            raise

    def check_original_r7_timeout_retains_cell_and_exact_readback(self):
        """Historical R7 deadline diagnostic, excluded from final default bank.

        The strict positive still requires first receiving below its ceiling.
        This diagnostic is only for the exact demonstrated R7 timeout and
        must refuse when the corrected source no longer produces that failure.
        """
        try:
            self.prepare_bridge()
            rotated = self.rotate()
            args = copy.copy(self.cap.args)
            args.expected_generation, args.reason = 'G0002', 'constructed-R7-timeout-R2-binding'
            args.continuity_generation, args.continuity_receipt = 'G0003', rotated['receipt_token']
            with contextlib.redirect_stdout(io.StringIO()):
                self.P.CORE.command_rebind(args)
            failed = self.child_operation('ROTATED', expected_error='MAINTENANCE_OWNER_HELPER_DEADLINE_EXPIRED')
            operation = self.cap.state()['dg18_maintenance']
            cell = self.P._dg18_effect_cell_v1(operation, 'ROTATED')
            self.assertIsNotNone(cell)
            self.assertEqual(cell['operands']['receipt_token'], rotated['receipt_token'])
            pending, before = self.case.pending_path.read_bytes(), self.subject.snapshot()
            objects = self.subject.git('count-objects', '-v')
            readback = self.child_operation('ROTATED')
            self.assertEqual(readback['status'], 'RETAINED_MECHANICAL_RECEIVING_NO_EFFECT')
            self.assertEqual(readback['milestone'], cell)
            self.assertEqual(self.case.pending_path.read_bytes(), pending)
            self.assertEqual(self.subject.snapshot(), before)
            self.assertEqual(self.subject.git('count-objects', '-v'), objects)
            value = {'schema': 'dg18.actual-receiving-timeout-readback.v1',
                'scope': 'R7_HELPER_DEADLINE_FAILURE_RECONCILED_BY_ACTUAL_RETAINED_READ',
                'failed': failed, 'readback': readback, 'R2': rotated, 'children': self.children,
                'durable_cell_unchanged': True, 'strict_first_receiving_pass': False,
                'authority_ceiling': 'NONE', 'native_qualification': False,
                'fixture': H.descriptor(Path(__file__).resolve()), 'consumer': H.descriptor(CONSUMER_PATH)}
            print(json.dumps(value, sort_keys=True), flush=True)
            if OPTIONS.evidence_directory is not None:
                OPTIONS.evidence_directory.mkdir(parents=True, exist_ok=True)
                (OPTIONS.evidence_directory / 'timeout-readback-result.json').write_text(
                    json.dumps(value, sort_keys=True, indent=2) + '\n')
        except BaseException as error:
            self.retain_failure(error)
            raise


if __name__ == '__main__':
    methods = ('test_actual_native_health_rotation_and_receiving_bridge',
               'test_native_pointer_interruption_recovers_without_replaying_spent_window')
    explicit = any(arg.startswith('BridgeComposition.') for arg in REST)
    if not OPTIONS.isolated_child and not explicit:
        assert set(unittest.defaultTestLoader.getTestCaseNames(BridgeComposition)) == set(methods)
        failed = 0
        for method in methods:
            command = [sys.executable, '-B', str(Path(__file__).resolve()), '--repo-root', str(ROOT),
                       '--tokenizer-encoding', str(OPTIONS.tokenizer_encoding), '--isolated-child']
            if OPTIONS.claim_fixture is not None:
                command += ['--claim-fixture', str(OPTIONS.claim_fixture)]
            if OPTIONS.evidence_directory is not None:
                command += ['--evidence-directory', str(OPTIONS.evidence_directory / method)]
            result = subprocess.run([*command, 'BridgeComposition.' + method, '-v'], check=False)
            failed += result.returncode != 0
        print(json.dumps({'scope': 'HEALTH_ROTATION_BRIDGE_FRESH_PROCESSES_NO_PEAK_SUBTRACTION',
                          'methods': len(methods), 'failed_processes': failed}, sort_keys=True), flush=True)
        raise SystemExit(1 if failed else 0)
    unittest.main(argv=[sys.argv[0], *REST])
