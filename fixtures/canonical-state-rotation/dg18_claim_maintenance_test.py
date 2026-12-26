#!/usr/bin/env python3
"""Actual CLAIM/CAP denial, intent and recovery composition controls.

The retained native-checkpoint fixture supplies explicitly constructed
provider/process/current-route/JOIN observations. Actual fixed source capture,
compiler admission, HSB storage, CLAIM leases, Git retention/CAS and T2--T5
remain active. Replacing the private CAP entitlement refusal in a named test
qualifies mechanical composition only; it grants no native or B1 authority.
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
import types
import unittest
from unittest import mock

sys.dont_write_bytecode = True
CHILD_PATH = Path(__file__).with_name('owner_operation_child.py')
_CHILD_SPEC = importlib.util.spec_from_file_location('_owner_operation_child', CHILD_PATH)
CHILD = importlib.util.module_from_spec(_CHILD_SPEC)
_CHILD_SPEC.loader.exec_module(CHILD)
LAUNCHER = CHILD.FreshExecLauncher() if os.name == 'posix' else None
PARSER = argparse.ArgumentParser(add_help=False)
PARSER.add_argument('--repo-root', type=Path, required=True)
PARSER.add_argument('--evidence-directory', type=Path)
PARSER.add_argument('--isolated-child', action='store_true')
OPTIONS, UNIT_ARGS = PARSER.parse_known_args()
ROOT = OPTIONS.repo_root.resolve(strict=True)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


saved = sys.argv
sys.argv = [sys.argv[0], '--repo-root', str(ROOT)]
try:
    P = load('_dg18_existing_publication_composition',
             ROOT / 'fixtures/canonical-state-rotation/native_checkpoint_publication_test.py')
finally:
    sys.argv = saved
F = P.F


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(path):
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha(path.read_bytes())}


class PauseAtW0(Exception):
    """Constructed fixture stop before any maintenance ARM effect."""


class ClaimMaintenance(unittest.TestCase):
    def setUp(self):
        self.pause_at_w0 = self._testMethodName in {
            'test_pending_unrelated_t2_prevents_actual_arm',
            'test_latch_first_crash_exact_arm_retry_preserves_same_denial',
            'test_orphan_denial_refuses_present_owner_before_publication'}
        self.current_window = 'current_window' in self._testMethodName
        self.native = P.NativeCheckpointPublication(
            'test_public_cli_derives_publishes_and_cold_reads_all_seven_exact_artifacts')
        self.native.maintenance_prefix = True
        self.addCleanup(self.native.doCleanups)
        original_bind = self.native.bind_constructed_owner
        original_maintenance = self.native.maintenance

        def bind(subject):
            original_bind()
            cap, repo = subject.cap, subject.subject
            # The actual selected CLAIM and helper now live in the very
            # subject whose CAS is being exercised. Keep the old fixture's
            # three explicitly declared native acquisition seams only.
            for source in cap.scripts.iterdir():
                target = repo.scripts / source.name
                if source.is_file() and not target.exists():
                    shutil.copy2(source, target)
            # CAP's fixed code closure includes its native HSB and four core
            # documents; the original typed-only fixture does not copy them.
            # Materialize their exact existing bytes, not a synthetic identity.
            shutil.copy2(cap.scripts / 'host-session-binding.py', repo.scripts / 'host-session-binding.py')
            for name in P.C.SUPPORT.CORE_FILES:
                target = repo.repo / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(cap.scripts.parents[2] / name, target)
            selected = copy.deepcopy(cap.selected)
            selected['runtime_helpers'] = {name: pin(repo.scripts / name)
                                           for name in selected['runtime_helpers']}
            selected['producer_dependencies']['claim-run-rotation.py'] = pin(repo.scripts / 'claim-run-rotation.py')
            selected['producer_dependencies']['bounded_source_owner.py'] = pin(repo.scripts / 'bounded_source_owner.py')
            selected['episode_owner']['module_pin'] = pin(repo.scripts / 'route-transaction.py')
            if self.current_window:
                # Reuse the current v2 fixture's explicit inert-image/release
                # readback construction, never an authentic release query or
                # Windows process. Actual source shape/release guards execute.
                release = {'utc': datetime.datetime(2026, 12, 4, tzinfo=datetime.timezone.utc).isoformat(),
                    'scope': 'FRESH_CODEX_CLI_SELECTION_ONLY_NO_HOST_OR_ROTATION_GRANT',
                    'release': 'https://github.com/openai/codex/releases/tag/rust-v0.174.0',
                    'stable': '0.174.0', 'windows_path': selected['native_executable']['path'],
                    'sha256': selected['native_executable']['sha256'],
                    'observed': ['codex-cli 0.174.0'] * 4, 'controls': 'older and prerelease refused'}
                release_raw = json.dumps(release, indent=2).encode('ascii')
                (Path(cap.selection_pin['path']).parent / 'selected-stable-release.json').write_bytes(release_raw)
                identity = selected['rotation_input_owner']
                selected.update(schema='implementaudit.codex-owned-stdio-provider-selection.v2',
                    profile_id='codex-app-server-stable-owned-stdio-window-v2',
                    cli_version='0.174.0', native_version='codex-cli 0.174.0')
                selected['window_activation'] = {'schema': 'implementaudit.selected-native-window.v2',
                    'issuer': identity['issuer'], 'thread_id': cap.session,
                    'host': {'name': 'codex', 'version': '0.174.0',
                        'binary_sha256': selected['native_executable']['sha256'],
                        'effective_config_sha256': '8' * 64, 'model': 'constructed-no-model-dispatch'},
                    'budget_policy': {'id': 'R2-NATIVE-REMAINING-WINDOW', 'maximum_age_ms': 30000},
                    'tokenizer': {'name': 'CONSTRUCTED_NO_TOKENIZER_CALL', 'implementation': 'fixture',
                        'version': '1', 'encoding_sha256': 'a' * 64}, 'channel': 'app-server',
                    'semantic_contract_sha256': identity['source_contract_sha256'],
                    'release_evidence_sha256': sha(release_raw),
                    **{key: identity[key] for key in ('controller', 'claim_id', 'run_root_identity')}}
            configure = getattr(self, 'configure_selected_profile', None)
            if configure is not None:
                configure(subject, selected)
            provider = Path(cap.selection_pin['path'])
            provider.write_bytes(F.canonical(selected))
            cap.selection_pin, cap.selected = pin(provider), selected
            template = (ROOT / 'source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py').read_bytes()
            marker = b'OWNED_STDIO_SELECTION_PIN = None'
            self.assertEqual(template.count(marker), 1)
            raw = template.replace(marker, b'OWNED_STDIO_SELECTION_PIN = ' + repr(cap.selection_pin).encode())
            for target in (repo.scripts / 'compaction-source-owner-codex-app.py',
                           cap.scripts / 'compaction-source-owner-codex-app.py'):
                target.write_bytes(raw)
            self.source = load('_dg18_subject_source_' + repo.repo.name,
                               repo.scripts / 'compaction-source-owner-codex-app.py')
            self.assertEqual(self.source._np_selection(), selected)
            self.custody = types.SimpleNamespace(held_file=cap.held_file)
            helper = self.source._np_module(selected['runtime_helpers']['bounded_source_owner.py'],
                                             'bounded_source_owner.py', self.custody)
            cap.provider._np_read_pin = self.source._np_read_pin
            cap.provider._np_runtime = lambda *args: (copy.deepcopy(cap.selected), self.custody, None, helper, None)
            cap.provider.WINDOW_PROFILE_V2 = self.source.WINDOW_PROFILE_V2

        def maintenance(subject, action, request=None):
            if self.pause_at_w0 and action == 'arm':
                raise PauseAtW0()
            with subject.inside():
                return original_maintenance(action, request)

        self.native.bind_constructed_owner = types.MethodType(bind, self.native)
        self.native.maintenance = types.MethodType(maintenance, self.native)
        if (getattr(self, 'archive_trigger', False)
                or self._testMethodName == 'test_actual_byte_subject_keeps_native_receiving_unproved'
                or self._testMethodName.startswith('test_fresh_')
                or self._testMethodName == 'test_triggered_byte_rotation_refuses_absent_owner_before_archive'):
            def published_initial(subject):
                history = {'STATE': [F.history_record('history-1',
                    'Constructed archive trigger; no native eligibility credit. ' * 3300)], 'ROADMAP': []}
                _, subject.initial_output, _, subject.initial = subject.subject.publish_initial(
                    subject.subject.initial_facts(history=history))
                return subject.initial
            self.native.published_initial = types.MethodType(published_initial, self.native)
        try:
            self.native.setUp()
        except PauseAtW0:
            self.assertTrue(self.pause_at_w0)
        self.cap, self.subject = self.native.cap, self.native.subject
        self.pending_path = self.cap.P.state_path(self.cap.store, self.cap.session)
        self.denial_ref = 'refs/implementaudit/dg18-maintenance-denials/' + F.CONTROLLER
        self.denial_oid = self.subject.ref(self.denial_ref)
        if self.pause_at_w0:
            self.assertIsNone(self.denial_oid)
            self.assertIsNone(self.cap.state().get('dg18_maintenance'))
            self.operation = {'operation_id': None}
            return
        self.assertIsNotNone(self.denial_oid)
        self.operation = self.cap.state()['dg18_maintenance']
        self.assertEqual((self.operation['state'], self.operation['authority_ceiling']), ('D_HELD', 'NONE'))
        self.assertEqual(json.loads(self.subject.git('cat-file', 'blob', self.denial_oid))['operation_id'],
                         self.operation['operation_id'])

    def plain_prepared(self):
        facts = copy.deepcopy(self.native.facts)
        del facts['native_episode']
        return self.subject.prepared(facts)

    def fresh_maintenance_operation(self, mode, *, entitlement=False, **values):
        """Run one actual CLAIM/CAP maintenance operation in a fresh interpreter.

        Excludes fixture-harness residency while preserving every operational
        owner, CAP provider seam, custody guard and the frozen 64 MiB bound.
        """
        import tempfile
        scripts = self.subject.scripts
        source_names = ('claim-run-rotation.py', 'rotate-canonical-state.py',
                        'canonical_hot_projection.py', 'canonical_typed_pair.py',
                        'compile-work-graph.py', 'compaction-source-owner-codex-app.py',
                        'bounded_source_owner.py', 'compaction-audit-pending.py',
                        'host-session-binding.py')
        packet = {
            'mode': mode,
            'repo': str(self.subject.repo),
            'scripts': str(scripts),
            'controller': F.CONTROLLER,
            'module_name': 'typed_claim_' + self.subject.repo.name.replace('-', '_'),
            'entitlement': entitlement,
            'scanner_cli_version': getattr(self, 'scanner_cli_version', None),
            'episode': copy.deepcopy(self.cap.episode),
            'source_files': [CHILD.descriptor(scripts / name) for name in source_names
                             if (scripts / name).is_file()],
            **values,
        }
        with tempfile.TemporaryDirectory(prefix='maint-op-') as directory:
            packet_path, result_path = Path(directory) / 'packet.json', Path(directory) / 'result.json'
            packet_path.write_text(json.dumps(packet, sort_keys=True))
            argv = [sys.executable, '-B', str(CHILD_PATH), '--packet', str(packet_path),
                    '--result', str(result_path)]
            if LAUNCHER is not None:
                run_info = LAUNCHER.run(argv, timeout=120)
                stderr_text = run_info['stderr']
            else:
                run = subprocess.run(argv, capture_output=True, timeout=120)
                stderr_text = run.stderr.decode(errors='replace')
            self.assertTrue(result_path.is_file(), stderr_text)
            record = json.loads(result_path.read_bytes())
        print(json.dumps({
            'scope': 'FRESH_EXEC_MAINTENANCE_OPERATION_NO_PEAK_SUBTRACTION',
            'operation': mode,
            'raw_child_peak_rss_kib': record['raw_peak_rss_kib'],
            'returncode': record['returncode'],
        }, sort_keys=True), flush=True)
        self.assertEqual(record['returncode'], 0, record.get('error', record))
        self.assertLessEqual(record['raw_peak_rss_kib'], 65536, record)
        return record['value']

    def publish_native_and_rebind_actual_b1(self, *, need_owner=True):
        """Actual owner publication, with only its named B1 entitlement seam."""
        facts, _, prepared = self.native.prepared()
        op = self.fresh_maintenance_operation('maintenance-publish', entitlement=True,
                                              facts=str(facts), manifest_sha256=prepared['manifest_sha256'])
        self.assertEqual(op['status'], 'OK', op)
        published = op['result']
        self.assertEqual(published['status'], 'PUBLISHED')
        owner, context = self.owner(entitlement=True) if need_owner else (None, None)
        args = copy.copy(self.cap.args)
        args.expected_generation, args.reason = 'G0001', 'constructed-owner-admitted-R1-binding'
        args.continuity_generation, args.continuity_receipt = 'G0002', published['receipt_token']
        with contextlib.redirect_stdout(io.StringIO()):
            self.cap.P.CORE.command_rebind(args)
        if need_owner:
            self.cap.provider._np_module = self.source._np_module
        return owner, context, published

    def publish_and_rotate_actual_byte_subject(self):
        """Expose actual R1/R2 owners to a receiving control in this live fixture.

        Set archive_trigger=True before setUp. The constructed history selects
        the existing byte route. No READY, grant, native observation or CAP
        ROTATED/RECEIVED evidence is fabricated by this helper.
        """
        owner, context, r1 = self.publish_native_and_rebind_actual_b1()
        before = {name: (self.subject.run / name).read_bytes()
                  for name in ('STATE.md', 'ROADMAP.md')}
        self.assertGreater(sum(map(len, before.values())), 131072)
        pending = self.pending_path.read_bytes()
        r2 = self.rotate_in_operation_process(owner, context)
        self.assertEqual(r2['status'], 'ROTATED')
        cold = self.subject.claim('--resolve-canonical-generation', F.CONTROLLER)
        self.assertEqual(cold.returncode, 0, cold.stderr.decode())
        current = json.loads(cold.stdout)
        args = copy.copy(self.cap.args)
        args.expected_generation, args.reason = 'G0002', 'constructed-owner-admitted-R2-binding'
        args.continuity_generation, args.continuity_receipt = 'G0003', r2['receipt_token']
        with contextlib.redirect_stdout(io.StringIO()):
            self.cap.P.CORE.command_rebind(args)
        self.assertEqual(self.pending_path.read_bytes(), pending)
        self.assertEqual(current['receipt_token'], r2['receipt_token'])
        return {'claim_owner': owner, 'context': context, 'R1': r1, 'R2': r2,
                'current_read': current, 'cap': self.cap, 'pending_owner': self.cap.P,
                'source_owner': self.source, 'subject': self.subject,
                'scope': 'ACTUAL_BYTE_ROTATION_WITH_DECLARED_CAP_ENTITLEMENT_NO_NATIVE_GRANT'}

    def rotate_in_operation_process(self, owner, context, *, native_input=False,
                                    tokenizer_encoding=None, calibration=None):
        op = self.fresh_maintenance_operation(
            'maintenance-rotate', entitlement=True,
            owner_map=str(self.subject.run / 'owner-map.json'),
            tokenizer_encoding=str(tokenizer_encoding) if tokenizer_encoding else None,
            native_input=native_input)
        self.assertEqual(op['status'], 'OK', op)
        return op['result']

    def in_operation_process(self, operation, label):
        """Run the actual owner separately from completed fixture construction.

        A POSIX fork preserves the exact loaded owners and disclosed observation
        seams. Real files, refs, locks and every product resource guard remain
        active. Report raw parent and child peaks; never subtract either one.
        """
        if not hasattr(os, 'fork'):
            return operation()
        import gc
        import resource
        import select
        import signal
        import time
        import traceback
        gc.collect()
        parent_peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        read_fd, write_fd = os.pipe()
        child = os.fork()
        if child == 0:
            os.close(read_fd)
            code = 0
            try:
                packet = {'result': operation()}
            except BaseException:
                code = 1
                packet = {'error': traceback.format_exc()}
            packet['raw_child_peak_rss_kib'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            raw = json.dumps(packet, sort_keys=True).encode()
            try:
                if len(raw) > 256 * 1024:
                    os._exit(2)
                while raw:
                    count = os.write(write_fd, raw)
                    if count <= 0:
                        os._exit(3)
                    raw = raw[count:]
            finally:
                os.close(write_fd)
            os._exit(code)
        os.close(write_fd)
        data = bytearray()
        deadline = time.monotonic() + 45
        try:
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not select.select([read_fd], [], [], remaining)[0]:
                    raise AssertionError('constructed rotation child exceeded its bounded receiver wait')
                chunk = os.read(read_fd, 65536)
                if not chunk:
                    break
                data.extend(chunk)
                self.assertLessEqual(len(data), 256 * 1024)
        except BaseException:
            os.kill(child, signal.SIGKILL)
            raise
        finally:
            os.close(read_fd)
            _, status = os.waitpid(child, 0)
        packet = json.loads(data)
        print(json.dumps({'scope': 'ACTUAL_OWNER_IN_SEPARATE_POSIX_PROCESS_NO_PEAK_SUBTRACTION',
            'operation': label,
            'raw_parent_fixture_peak_rss_kib': parent_peak,
            'raw_child_peak_rss_kib': packet['raw_child_peak_rss_kib'],
            'child_wait_status': status}, sort_keys=True), flush=True)
        self.assertEqual(status, 0, packet.get('error', packet))
        return packet['result']

    def test_actual_byte_subject_keeps_native_receiving_unproved(self):
        result = self.publish_and_rotate_actual_byte_subject()
        operation = self.cap.state()['dg18_maintenance']
        self.assertEqual([cell['kind'] for cell in operation['effects']], ['B1_BOUND'])
        self.assertEqual(operation['state'], 'D_HELD')
        self.assertEqual(operation['authority_ceiling'], 'NONE')
        self.retain({'scope': result['scope'], 'R1': result['R1'], 'R2': result['R2'],
                     'actual_cold_read_receipt': result['current_read']['receipt_token'],
                     'native_preparation_or_READY_fabricated': False,
                     'CAP_ROTATED_or_RECEIVED_fabricated': False, 'D_remains_held': True})

    def _fresh_preflight(self, operation):
        op = self.fresh_maintenance_operation(
            'maintenance-preflight', entitlement=False,
            store=str(self.cap.store), session=self.cap.session,
            owner_id=self.cap.owner_id, operation='maintenance-' + operation,
            live=copy.deepcopy(self.cap.live))
        if op['status'] == 'OK':
            return op['result']
        if op['exc_type'] in ('ValueError', 'Refusal'):
            raise ValueError(op['exc_text'])
        raise RuntimeError(op['exc_type'] + ': ' + op['exc_text'])

    def test_actual_bound_post_d_preflight_receives_lineage(self):
        self.native.published_and_rebound_preflight = lambda: self.publish_native_and_rebind_actual_b1(need_owner=False)[2]
        self.native.maintenance = self._fresh_preflight
        self.native.check_post_d_preflight_receives_actual_typed_lineage_without_manufacturing_missing_authority()

    def test_actual_bound_post_d_preflight_refuses_changed_predecessor(self):
        self.native.published_and_rebound_preflight = lambda: self.publish_native_and_rebind_actual_b1(need_owner=False)[2]
        self.native.maintenance = self._fresh_preflight
        self.native.check_post_d_preflight_refuses_changed_actual_publication_predecessor()

    def retire_optional_owner(self, owner):
        for held in reversed(owner._NATIVE_PRIVATE_PROFILE_V1[2]):
            held.close()
        owner._NATIVE_PRIVATE_PROFILE_V1 = None
        (self.subject.scripts / 'compaction-source-owner-codex-app.py').unlink()

    def test_fresh_native_resume_under_hold_refuses_before_prepare(self):
        actual = self.publish_and_rotate_actual_byte_subject()
        invalidated = self.subject.claim('--invalidate-continuity', F.CONTROLLER,
            '--boundary', 'new-session', '--event', 'constructed-later-D-held-native-resume')
        self.assertEqual(invalidated.returncode, 0, invalidated.stderr.decode())
        self.retire_optional_owner(actual['claim_owner'])
        before, pending = self.subject.snapshot(), self.pending_path.read_bytes()
        objects = self.subject.git('count-objects', '-v')
        result = self.subject.claim('--resume-controller', F.CONTROLLER,
            '--boundary', 'new-session', '--epoch', 'G0004',
            '--expected-pointer', actual['R2']['pointer_token'],
            '--expected-invalidation', invalidated.stdout.decode().strip())
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'DG18_MAINTENANCE_OWNER_ABSENT_OR_HISTORICAL', result.stderr)
        self.assertEqual(self.subject.snapshot(), before)
        self.assertEqual(self.subject.git('count-objects', '-v'), objects)
        self.assertEqual(self.pending_path.read_bytes(), pending)
        self.assertEqual(self.subject.ref(self.denial_ref), self.denial_oid)
        self.retain({'actual_R2': actual['R2'], 'native_resume_refusal': result.stderr.decode(),
                     'first_effect_prevented': True, 'canonical_snapshot_unchanged': True,
                     'git_object_census_unchanged': True, 'pending_bytes_unchanged': True})

    def test_fresh_c02_under_hold_refuses_before_prepare(self):
        actual = self.publish_and_rotate_actual_byte_subject()
        op = self.fresh_maintenance_operation(
            'maintenance-c02', entitlement=False,
            fixture_dir=str(ROOT / 'fixtures/canonical-state-rotation'),
            root=str(ROOT),
            pending_path=str(self.pending_path))
        self.assertEqual(op['status'], 'REFUSED', op)
        self.assertRegex(op['exc_text'], '^DG18_MAINTENANCE_OWNER_ABSENT_OR_HISTORICAL$')
        self.assertTrue(op['refs_unchanged'])
        self.assertTrue(op['objects_unchanged'])
        self.assertTrue(op['pending_unchanged'])
        self.retain({'actual_R2': actual['R2'], 'C02_append_record_oid': op['correction_oid'],
                     'constructed_C02_source_and_issuer_leases': True, 'DG18_entitlement_supplied': False,
                     'fresh_correction_refusal': op['exc_text'], 'first_effect_prevented': True,
                     'canonical_snapshot_unchanged': True, 'git_object_census_unchanged': True,
                     'pending_bytes_unchanged': True})

    def owner(self, *, entitlement=False):
        """Real selected file/module capture; only named native/entitlement seams."""
        owner = self.subject.owner()
        with self.native.inside():
            context = owner.discover(F.CONTROLLER)
            owner._native_selection_v1(context)
        source = owner._NATIVE_PRIVATE_OWNER_V1
        self.assertIsNotNone(source)
        source.selected_custody_v1 = lambda selected: self.custody
        real_module = source._np_module

        def load_module(selected, basename, custody=None):
            module = real_module(selected, basename, custody)
            if basename == 'compaction-audit-pending.py':
                # Same three native observation seams as the original retained
                # CAP fixture. Source bytes/hash, fixed path and live Git owner
                # checks have already executed and remain unchanged.
                module.OBSERVATION._nonprotected_source_owner = lambda code: self.cap.provider
                module.scan_source = lambda path, prefix=None, **kwargs: module._scan_source_unheld(path, prefix)
                module.read_selected_accepted_episode_v1 = self.cap.read_export
                if entitlement:
                    module._dg18_require_effect_entitlement_v1 = lambda *args: None
            return module

        source._np_module = load_module
        self.addCleanup(lambda: [held.close() for held in reversed(owner._NATIVE_PRIVATE_PROFILE_V1[2])]
                        if owner._NATIVE_PRIVATE_PROFILE_V1 is not None else None)
        return owner, context

    def retain(self, value):
        value.update(scope='CONSTRUCTED_NATIVE_OBSERVATIONS_REAL_CLAIM_CAP_CAS_NO_NATIVE_ENTITLEMENT',
                     method=self.id().split('.')[-1], profile=self.cap.selected['profile_id'],
                     denial_ref=self.denial_ref, denial_oid=self.denial_oid,
                     operation_id=self.operation['operation_id'],
                     fixture=pin(Path(__file__)),
                     source_files={str(path.relative_to(ROOT)):pin(path) for path in (
                         ROOT/'skills/implementaudit/scripts/claim-run-rotation.py',
                         ROOT/'skills/implementaudit/scripts/rotate-canonical-state.py',
                         ROOT/'source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py',
                         ROOT/'source-peers/native-runtime/skills/implementaudit/scripts/compaction-audit-pending.py')})
        print(json.dumps(value, sort_keys=True), flush=True)
        if OPTIONS.evidence_directory is not None:
            OPTIONS.evidence_directory.mkdir(parents=True, exist_ok=True)
            path = OPTIONS.evidence_directory / (value['method'] + '.json')
            self.assertFalse(path.exists())
            path.write_bytes((json.dumps(value, sort_keys=True, indent=2)+'\n').encode())

    def test_active_d_missing_owner_refuses_before_any_publication_effect(self):
        facts, _, prepared = self.plain_prepared()
        (self.subject.scripts / 'compaction-source-owner-codex-app.py').unlink()
        before, pending = self.subject.snapshot(), self.pending_path.read_bytes()
        result = self.subject.publish(facts, prepared['manifest_sha256'])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'DG18_MAINTENANCE_OWNER_ABSENT_OR_HISTORICAL', result.stderr)
        self.assertEqual(self.subject.snapshot(), before)
        self.assertEqual(self.pending_path.read_bytes(), pending)
        self.retain({'publication_returncode': result.returncode,
                     'refusal': result.stderr.decode(), 'canonical_snapshot_unchanged': True,
                     'pending_bytes_unchanged': True})

    def test_active_d_unselected_owner_refuses_before_any_publication_effect(self):
        facts, _, prepared = self.plain_prepared()
        (self.subject.scripts / 'compaction-source-owner-codex-app.py').write_bytes(
            (ROOT / 'source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py').read_bytes())
        before, pending = self.subject.snapshot(), self.pending_path.read_bytes()
        result = self.subject.publish(facts, prepared['manifest_sha256'])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'DG18_MAINTENANCE_OWNER_ABSENT_OR_HISTORICAL', result.stderr)
        self.assertEqual(self.subject.snapshot(), before)
        self.assertEqual(self.pending_path.read_bytes(), pending)
        self.retain({'publication_returncode': result.returncode,
                     'refusal': result.stderr.decode(), 'canonical_snapshot_unchanged': True,
                     'pending_bytes_unchanged': True})

    def test_current_window_missing_owner_refuses_same_controller_effect(self):
        self.assertEqual(self.cap.selected['cli_version'], '0.174.0')
        owner, context = self.owner()
        self.assertEqual(owner._native_selection_v1(context)['source_owner'], 'codex-owned-stdio-window-v2')
        for held in reversed(owner._NATIVE_PRIVATE_PROFILE_V1[2]):
            held.close()
        owner._NATIVE_PRIVATE_PROFILE_V1 = None
        self.test_active_d_missing_owner_refuses_before_any_publication_effect()

    def test_current_window_unselected_owner_refuses_same_controller_effect(self):
        self.assertEqual(self.cap.selected['cli_version'], '0.174.0')
        owner, context = self.owner()
        self.assertEqual(owner._native_selection_v1(context)['source_owner'], 'codex-owned-stdio-window-v2')
        for held in reversed(owner._NATIVE_PRIVATE_PROFILE_V1[2]):
            held.close()
        owner._NATIVE_PRIVATE_PROFILE_V1 = None
        self.test_active_d_unselected_owner_refuses_before_any_publication_effect()

    def test_present_owner_fixed_b1_entitlement_refuses_before_effect(self):
        facts, _, prepared = self.plain_prepared()
        before, pending = self.subject.snapshot(), self.pending_path.read_bytes()
        op = self.fresh_maintenance_operation('maintenance-publish', entitlement=False,
                                              facts=str(facts), manifest_sha256=prepared['manifest_sha256'])
        self.assertEqual(op['status'], 'EXC', op)
        self.assertRegex(op['exc_text'], 'DG18_B1_EFFECT_ENTITLEMENT_UNPROVED')
        self.assertEqual(self.subject.snapshot(), before)
        self.assertEqual(self.pending_path.read_bytes(), pending)
        self.retain({'fixed_entitlement_refusal': 'DG18_B1_EFFECT_ENTITLEMENT_UNPROVED',
                     'canonical_snapshot_unchanged': True, 'pending_bytes_unchanged': True})

    def test_bound_t2_recovery_survives_owner_retirement_without_new_binding(self):
        facts, output, prepared = self.plain_prepared()
        op = self.fresh_maintenance_operation('maintenance-publish', entitlement=True,
                                              facts=str(facts), manifest_sha256=prepared['manifest_sha256'],
                                              fault='after-first-t3', pending_path=str(self.pending_path))
        self.assertEqual(op['status'], 'EXC', op)
        self.assertEqual(op['exc_type'], 'RuntimeError', op)
        self.assertRegex(op['exc_text'], 'CONSTRUCTED_INTERRUPTION_AFTER_FIRST_T3_WRITE')
        first_effect, writes = op['first_effect'], op['writes']
        self.assertEqual(len(writes), 1)
        intent_ref = 'refs/implementaudit/typed-pair-publications/' + F.CONTROLLER + '/' + prepared['target_epoch']
        intent_oid = self.subject.ref(intent_ref)
        self.assertEqual(intent_oid, first_effect[0]['operands']['intent_oid'])
        self.assertIsNone(self.subject.ref('refs/implementaudit/continuity-receipts/' + F.CONTROLLER + '/' + prepared['target_epoch']))
        pending = self.pending_path.read_bytes()
        operation = self.cap.state()['dg18_maintenance']
        self.assertEqual([cell['kind'] for cell in operation['effects']], ['B1_BOUND'])
        # Retire both optional live sources. The matching retained intent and
        # current independent compiler admission own this historical retry.
        (self.subject.scripts / 'compaction-source-owner-codex-app.py').unlink()
        retired = self.cap.store.with_name('retired-maintenance-store')
        self.cap.store.rename(retired)
        result = self.subject.publish(facts, prepared['manifest_sha256'])
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(json.loads(result.stdout)['status'], 'PUBLISHED')
        for name in ('STATE.md', 'ROADMAP.md', 'owner-map.json', 'WORK_GRAPH.json'):
            self.assertEqual((self.subject.run / name).read_bytes(), (output / name).read_bytes())
        retained_pending = retired / self.pending_path.relative_to(self.cap.store)
        self.assertEqual(retained_pending.read_bytes(), pending)
        landed_before = self.subject.snapshot()
        again = self.subject.publish(facts, prepared['manifest_sha256'])
        self.assertEqual(again.returncode, 0, again.stderr.decode())
        self.assertEqual(json.loads(again.stdout)['status'], 'EXACT_RETRY_NO_EFFECT')
        self.assertEqual(self.subject.snapshot(), landed_before)
        self.assertEqual(retained_pending.read_bytes(), pending)
        self.retain({'entitlement_seam': 'private CAP _dg18_require_effect_entitlement_v1 only',
                     'binding_before_first_claim_blob': True, 'interrupted_t3_member': writes[0],
                     'intent_ref': intent_ref, 'intent_oid': intent_oid,
                     'b1_binding_digest': first_effect[0]['record_digest'],
                     'fresh_process_recovery': json.loads(result.stdout),
                     'fresh_process_landed_retry': json.loads(again.stdout),
                     'retired_cap_pending_bytes_unchanged': True})

    def actual_arm(self):
        with self.native.inside():
            return self.cap.P.operate(self.cap.store, self.cap.session, self.cap.owner_id, 'maintenance-arm', None)

    def interrupt_arm_before_cap_save(self):
        original = self.cap.P.save
        def interrupted(store, state):
            if state.get('dg18_maintenance') is not None:
                self.assertIsNotNone(self.subject.ref(self.denial_ref))
                raise RuntimeError('CONSTRUCTED_AFTER_DENIAL_CAS_BEFORE_CAP_ARM_SAVE')
            return original(store, state)
        with mock.patch.object(self.cap.P, 'save', side_effect=interrupted), \
                self.assertRaisesRegex(RuntimeError, 'CONSTRUCTED_AFTER_DENIAL_CAS_BEFORE_CAP_ARM_SAVE'):
            self.actual_arm()
        self.denial_oid = self.subject.ref(self.denial_ref)
        self.assertIsNotNone(self.denial_oid)
        self.assertIsNone(self.cap.state().get('dg18_maintenance'))
        return self.denial_oid

    def test_latch_first_crash_exact_arm_retry_preserves_same_denial(self):
        before = self.pending_path.read_bytes()
        denial = self.interrupt_arm_before_cap_save()
        self.assertEqual(self.pending_path.read_bytes(), before)
        first = self.actual_arm()
        self.operation = self.cap.state()['dg18_maintenance']
        self.assertEqual((first['status'], self.operation['state']), ('MECHANICAL_MAINTENANCE_RECORDED', 'ARMED'))
        self.assertEqual(self.subject.ref(self.denial_ref), denial)
        pending, snapshot = self.pending_path.read_bytes(), self.subject.snapshot()
        again = self.actual_arm()
        self.assertEqual(again['status'], 'EXACT_RETRY_HISTORICAL_NO_EFFECT')
        self.assertEqual(self.pending_path.read_bytes(), pending)
        self.assertEqual(self.subject.snapshot(), snapshot)
        self.retain({'crash_boundary': 'actual CLAIM denial CAS before CAP ARM save',
                     'exact_orphan_reconciliation_preserves_denial': True,
                     'exact_arm_retry_no_effect': True})

    def test_orphan_denial_refuses_present_owner_before_publication(self):
        self.interrupt_arm_before_cap_save()
        self.native.invalidate(boundary='handoff-resume', event='constructed-after-orphan-B1')
        self.native.facts = self.native.update_facts(boundary='handoff-resume', native_episode='DERIVE')
        facts, _, prepared = self.plain_prepared()
        before, pending = self.subject.snapshot(), self.pending_path.read_bytes()
        op = self.fresh_maintenance_operation('maintenance-publish', entitlement=True,
                                              facts=str(facts), manifest_sha256=prepared['manifest_sha256'])
        self.assertEqual(op['status'], 'EXC', op)
        self.assertRegex(op['exc_text'], 'MAINTENANCE_CANONICAL_DENIAL_ORPHAN')
        self.assertEqual(self.subject.snapshot(), before)
        self.assertEqual(self.pending_path.read_bytes(), pending)
        self.retain({'crash_boundary': 'actual CLAIM denial CAS before CAP ARM save',
                     'positive_cap_absence_refused': 'MAINTENANCE_CANONICAL_DENIAL_ORPHAN',
                     'canonical_snapshot_unchanged': True, 'pending_bytes_unchanged': True})

    def test_unlatched_active_operation_never_becomes_portable_absence(self):
        facts, _, prepared = self.plain_prepared()
        self.subject.git('update-ref', '-d', self.denial_ref, self.denial_oid)
        before, pending = self.subject.snapshot(), self.pending_path.read_bytes()
        objects = self.subject.git('count-objects', '-v')
        op = self.fresh_maintenance_operation('maintenance-publish', entitlement=False,
                                              facts=str(facts), manifest_sha256=prepared['manifest_sha256'])
        self.assertEqual(op['status'], 'EXC', op)
        self.assertRegex(op['exc_text'], 'MAINTENANCE_CANONICAL_DENIAL_ABSENT')
        self.assertEqual(self.subject.snapshot(), before)
        self.assertEqual(self.subject.git('count-objects', '-v'), objects)
        self.assertEqual(self.pending_path.read_bytes(), pending)
        self.retain({'constructed_mutation': 'remove exact denial ref after actual D hold',
                     'portable_absence_refusal': op['exc_text'],
                     'canonical_snapshot_unchanged': True, 'git_object_census_unchanged': True,
                     'pending_bytes_unchanged': True})

    def test_pending_unrelated_t2_prevents_actual_arm(self):
        self.native.invalidate(boundary='handoff-resume', event='constructed-pending-before-ARM-B1')
        self.native.facts = self.native.update_facts(boundary='handoff-resume', native_episode='DERIVE')
        facts, _, prepared = self.plain_prepared()
        before_files = self.subject.snapshot()[1]
        op = self.fresh_maintenance_operation('maintenance-publish', entitlement=False,
                                              facts=str(facts), manifest_sha256=prepared['manifest_sha256'],
                                              fault='after-t2-before-t3')
        self.assertEqual(op['status'], 'EXC', op)
        self.assertEqual(op['exc_type'], 'RuntimeError', op)
        self.assertRegex(op['exc_text'], 'CONSTRUCTED_AFTER_T2_BEFORE_T3')
        intent_ref = 'refs/implementaudit/typed-pair-publications/' + F.CONTROLLER + '/' + prepared['target_epoch']
        self.assertIsNotNone(self.subject.ref(intent_ref))
        self.assertEqual(self.subject.snapshot()[1], before_files)
        before, pending = self.subject.snapshot(), self.pending_path.read_bytes()
        current = self.subject.claim('--require-current-continuity', F.CONTROLLER)
        self.assertNotEqual(current.returncode, 0)
        calls = []
        def trace(frame, event, arg):
            if (event == 'call' and frame.f_code.co_filename == str(self.subject.scripts / 'claim-run-rotation.py')
                    and frame.f_code.co_name == 'owner_call'):
                calls.append(frame.f_locals['args'])
        previous = sys.getprofile()
        sys.setprofile(trace)
        try:
            with self.assertRaisesRegex(Exception, '^claim-run predecessor/custody verification refused$') as refused:
                self.actual_arm()
        finally:
            sys.setprofile(previous)
        self.assertEqual(calls, [('--current-controller', F.CONTROLLER),
                                 ('--require-current-continuity', F.CONTROLLER)])
        self.assertEqual(self.subject.snapshot(), before)
        self.assertEqual(self.pending_path.read_bytes(), pending)
        self.assertIsNone(self.subject.ref(self.denial_ref))
        self.assertIsNone(self.cap.state().get('dg18_maintenance'))
        self.retain({'actual_pending_intent_ref': intent_ref,
                     'actual_pending_intent_oid': self.subject.ref(intent_ref),
                     'arm_refusal': str(refused.exception),
                     'actual_currentness_refusal': current.stderr.decode(),
                     'actual_arm_owner_calls': calls,
                     'denial_and_arm_not_written': True, 'pending_bytes_unchanged': True})

    def test_triggered_byte_rotation_refuses_absent_owner_before_archive(self):
        facts, _, prepared = self.plain_prepared()
        op = self.fresh_maintenance_operation('maintenance-publish', entitlement=True,
                                              facts=str(facts), manifest_sha256=prepared['manifest_sha256'])
        self.assertEqual(op['status'], 'OK', op)
        first = op['result']
        self.assertEqual(first['status'], 'PUBLISHED')
        self.assertGreater(sum((self.subject.run / name).stat().st_size for name in ('STATE.md', 'ROADMAP.md')), 131072)
        (self.subject.scripts / 'compaction-source-owner-codex-app.py').unlink()
        before, pending = self.subject.snapshot(), self.pending_path.read_bytes()
        objects = self.subject.git('count-objects', '-v')
        result = self.subject.claim('--rotate-canonical-state', F.CONTROLLER,
                                    '--owner-map', self.subject.run / 'owner-map.json')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'DG18_MAINTENANCE_OWNER_ABSENT_OR_HISTORICAL', result.stderr)
        self.assertEqual(self.subject.snapshot(), before)
        self.assertEqual(self.subject.git('count-objects', '-v'), objects)
        self.assertEqual(self.pending_path.read_bytes(), pending)
        self.retain({'trigger': 'actual existing byte ceiling, constructed archival history',
                     'rotation_returncode': result.returncode, 'refusal': result.stderr.decode(),
                     'canonical_snapshot_unchanged': True, 'git_object_census_unchanged': True,
                     'pending_bytes_unchanged': True})

    def test_current_window_native_token_route_reaches_actual_custody_boundary_without_effect(self):
        encoding = os.environ.get('R0039_TOKENIZER_ENCODING')
        if not encoding:
            self.skipTest('exact offline encoding required for the native/token boundary control')
        if os.name == 'nt':
            self.skipTest('this control receives the actual POSIX refusal; Windows qualification uses the native bank')
        facts, _, prepared = self.plain_prepared()
        op_pub = self.fresh_maintenance_operation('maintenance-publish', entitlement=True,
                                                  facts=str(facts), manifest_sha256=prepared['manifest_sha256'])
        self.assertEqual(op_pub['status'], 'OK', op_pub)
        self.assertEqual(op_pub['result']['status'], 'PUBLISHED')
        before, pending = self.subject.snapshot(), self.pending_path.read_bytes()
        objects = self.subject.git('count-objects', '-v')
        op_rot = self.fresh_maintenance_operation(
            'maintenance-rotate', entitlement=True,
            owner_map=str(self.subject.run / 'owner-map.json'),
            tokenizer_encoding=str(encoding), native_input=True,
            window_calibration=True, trace_window_custody=True)
        self.assertEqual(op_rot['status'], 'EXC', op_rot)
        self.assertEqual(op_rot['exc_type'], 'OSError', op_rot)
        self.assertRegex(op_rot['exc_text'], '^custody requires a canonical absolute local-drive path$')
        calls = op_rot['calls']
        self.assertTrue(all(count > 0 for count in calls.values()), calls)
        self.assertIsNotNone(op_rot['kernel_err'])
        self.assertEqual(op_rot['kernel_err']['type'], 'OSError')
        self.assertRegex(op_rot['kernel_err']['text'], '^Windows custody requires the actual Windows kernel$')
        self.assertEqual(self.subject.snapshot(), before)
        self.assertEqual(self.subject.git('count-objects', '-v'), objects)
        self.assertEqual(self.pending_path.read_bytes(), pending)
        self.retain({'real_tokenizer_and_current_window_policy_selected': True,
                     'actual_path_custody_refusal': op_rot['exc_text'],
                     'actual_kernel_refusal': op_rot['kernel_err']['text'],
                     'effect_status': 'REFUSED_BEFORE_NATIVE_PREPARATION_READY_CLAIM_OR_ARCHIVE',
                     'canonical_snapshot_unchanged': True, 'git_object_census_unchanged': True,
                     'pending_bytes_unchanged': True,
                     'source_call_counts': calls,
                     'executing_code_sources': op_rot['sources']})

    def test_active_d_legacy_resume_refuses_new_receipt_after_authored_input(self):
        _, output, prepared = self.plain_prepared()
        for name in ('STATE.md', 'ROADMAP.md', 'WORK_GRAPH.json', 'owner-map.json'):
            shutil.copyfile(output / name, self.subject.run / name)
        # The legacy writer has no compiler requirement. Retiring the optional
        # source cannot erase the actual CLAIM-owned denial either.
        (self.subject.scripts / 'compaction-source-owner-codex-app.py').unlink()
        before, pending = self.subject.snapshot(), self.pending_path.read_bytes()
        objects = self.subject.git('count-objects', '-v')
        result = self.subject.claim('--resume-controller', F.CONTROLLER,
            '--boundary', 'handoff-resume', '--epoch', prepared['target_epoch'])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'DG18_MAINTENANCE_OWNER_ABSENT_OR_HISTORICAL', result.stderr)
        self.assertIsNone(self.subject.ref('refs/implementaudit/continuity-receipts/' + F.CONTROLLER + '/' + prepared['target_epoch']))
        self.assertEqual(self.subject.snapshot(), before)
        self.assertEqual(self.subject.git('count-objects', '-v'), objects)
        self.assertEqual(self.pending_path.read_bytes(), pending)
        self.retain({'authored_input': 'four exact files from actual read-only typed PREPARE',
                     'legacy_returncode': result.returncode, 'legacy_refusal': result.stderr.decode(),
                     'canonical_snapshot_unchanged': True, 'git_object_census_unchanged': True,
                     'pending_bytes_unchanged': True})


def tearDownModule():
    F.tearDownModule()


if __name__ == '__main__':
    methods = (
        'test_active_d_legacy_resume_refuses_new_receipt_after_authored_input',
        'test_active_d_missing_owner_refuses_before_any_publication_effect',
        'test_active_d_unselected_owner_refuses_before_any_publication_effect',
        'test_actual_bound_post_d_preflight_receives_lineage',
        'test_actual_bound_post_d_preflight_refuses_changed_predecessor',
        'test_actual_byte_subject_keeps_native_receiving_unproved',
        'test_bound_t2_recovery_survives_owner_retirement_without_new_binding',
        'test_current_window_missing_owner_refuses_same_controller_effect',
        'test_current_window_native_token_route_reaches_actual_custody_boundary_without_effect',
        'test_current_window_unselected_owner_refuses_same_controller_effect',
        'test_fresh_c02_under_hold_refuses_before_prepare',
        'test_fresh_native_resume_under_hold_refuses_before_prepare',
        'test_latch_first_crash_exact_arm_retry_preserves_same_denial',
        'test_orphan_denial_refuses_present_owner_before_publication',
        'test_pending_unrelated_t2_prevents_actual_arm',
        'test_present_owner_fixed_b1_entitlement_refuses_before_effect',
        'test_triggered_byte_rotation_refuses_absent_owner_before_archive',
        'test_unlatched_active_operation_never_becomes_portable_absence')
    explicit = any(arg.startswith('ClaimMaintenance.') for arg in UNIT_ARGS)
    if not OPTIONS.isolated_child and not explicit:
        assert set(unittest.defaultTestLoader.getTestCaseNames(ClaimMaintenance)) == set(methods)
        failed = 0
        for method in methods:
            argv = [sys.executable, '-B', str(Path(__file__).resolve()),
                    '--repo-root', str(ROOT), '--isolated-child']
            if OPTIONS.evidence_directory is not None:
                argv += ['--evidence-directory', str(OPTIONS.evidence_directory)]
            result = subprocess.run([*argv, 'ClaimMaintenance.' + method, '-v'], check=False)
            failed += result.returncode != 0
        print(json.dumps({'scope': 'CLAIM_MAINTENANCE_FRESH_PROCESSES_NO_PEAK_SUBTRACTION',
                          'methods': len(methods), 'failed_processes': failed}, sort_keys=True), flush=True)
        raise SystemExit(1 if failed else 0)
    unittest.main(argv=[sys.argv[0], *UNIT_ARGS], verbosity=2)
