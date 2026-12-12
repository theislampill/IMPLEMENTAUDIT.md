#!/usr/bin/env python3
"""Real terminal maintenance discharge followed by public canonical continuation.

The bridge supplies actual health spend, READY/CLAIMED, archive/CAS and CAP
receiving. The real public route owners produce OPEN/RETURNED/SATISFIED from
explicitly constructed child/governor data. Only the existing fixture's later
D/native/result/acceptance observations remain nominated. Canonical generation,
route semantics, retained proof, writer guards and public fresh/retry paths
are never mocked. No native process, entitled governor or award is claimed.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
PARSER = argparse.ArgumentParser(add_help=False)
PARSER.add_argument('--repo-root', type=Path, required=True)
PARSER.add_argument('--bridge-fixture', type=Path)
PARSER.add_argument('--route-producer', type=Path)
PARSER.add_argument('--tokenizer-encoding', type=Path)
PARSER.add_argument('--evidence-directory', type=Path)
PARSER.add_argument('--retain-failed-subjects', action='store_true')
PARSER.add_argument('--isolated-child', action='store_true')
OPTIONS, UNIT_ARGS = PARSER.parse_known_args()
ROOT = OPTIONS.repo_root.resolve(strict=True)
BRIDGE = (OPTIONS.bridge_fixture or Path(__file__).with_name('dg18_health_rotation_bridge_test.py')).resolve(strict=True)
ROUTE_PRODUCER = (OPTIONS.route_producer or Path(__file__).with_name('dg18_actual_route_producer.py')).resolve(strict=True)
ENCODING = OPTIONS.tokenizer_encoding or (Path(os.environ['R0039_TOKENIZER_ENCODING'])
                                         if os.environ.get('R0039_TOKENIZER_ENCODING') else None)
METHODS = (
    'test_public_native_continuation_and_exact_retry_after_native_store_retirement',
    'test_resealed_governor_promotion_refuses_before_fresh_public_effect',
)

# Dispatch before importing the large constructed fixture. A fresh process
# observes its own unadjusted peak; no inherited fixture peak is subtracted.
if __name__ == '__main__' and not OPTIONS.isolated_child and not any(
        value.startswith('PublicDischarge.') for value in UNIT_ARGS):
    failures = 0
    for method in METHODS:
        argv = [sys.executable, '-B', str(Path(__file__).resolve()), '--repo-root', str(ROOT),
                '--bridge-fixture', str(BRIDGE), '--route-producer', str(ROUTE_PRODUCER), '--isolated-child']
        if ENCODING is not None:
            argv += ['--tokenizer-encoding', str(ENCODING)]
        if OPTIONS.evidence_directory is not None:
            argv += ['--evidence-directory', str(OPTIONS.evidence_directory)]
        if OPTIONS.retain_failed_subjects:
            argv += ['--retain-failed-subjects']
        # Keep the complete caller and every real import in the measured child.
        # On Linux return large temporary compiler allocations to the OS promptly.
        # The kernel high-water mark includes startup and all transient allocations.
        environment = os.environ.copy()
        if sys.platform.startswith('linux'):
            environment.update(PYTHONMALLOC='malloc', MALLOC_MMAP_THRESHOLD_='65536',
                               MALLOC_TRIM_THRESHOLD_='65536')
        result = subprocess.run([*argv, 'PublicDischarge.' + method, '-v'], check=False, env=environment)
        failures += result.returncode != 0
    print(json.dumps({'scope': 'CLAIM_DISCHARGE_FRESH_PROCESSES_NO_PEAK_SUBTRACTION',
                      'methods': len(METHODS), 'failed_processes': failures}, sort_keys=True), flush=True)
    raise SystemExit(1 if failures else 0)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(path):
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': sha(raw)}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


saved = sys.argv
sys.argv = [str(BRIDGE), '--repo-root', str(ROOT)]
if ENCODING is not None:
    sys.argv += ['--tokenizer-encoding', str(ENCODING)]
try:
    B = load('_dg18_actual_health_rotation_bridge_for_discharge', BRIDGE)
finally:
    sys.argv = saved
RP = load('_dg18_actual_public_route_producer_for_discharge', ROUTE_PRODUCER)


class PublicDischarge(unittest.TestCase):
    def setUp(self):
        if ENCODING is None:
            self.skipTest('exact offline tokenizer encoding required')
        if not sys.platform.startswith('linux') or not hasattr(os, 'fork'):
            self.skipTest('constructed composed fixture uses POSIX process separation; Windows qualification is separate')
        if OPTIONS.evidence_directory is not None:
            B.OPTIONS.evidence_directory = OPTIONS.evidence_directory / self._testMethodName
        self.terminal_children = []
        manifest_name = 'source-peers/native-runtime/SOURCE_MANIFEST.json'
        manifest = RP.decode((ROOT / manifest_name).read_bytes())
        obligations = [row for row in manifest['files'] if row['materialized_path'] ==
                       'skills/implementaudit/references/route-obligations.md']
        self.assertEqual(len(obligations), 1)
        companion_names = [manifest_name, obligations[0]['path'],
            'skills/implementaudit/scripts/resolve-internal-skill.py',
            *('skills/' + child + '/SKILL.md' for child in
              ('audit-state', 'audit-assess', 'audit-implement', 'audit-andon'))]
        self.companion_sources = {name: RP.descriptor(ROOT / name) for name in companion_names}
        self.route_companions = []
        self.bridge = B.BridgeComposition('test_actual_native_health_rotation_and_receiving_bridge')
        # Capture the old D observation fixture's timestamp-bearing shape from
        # W0 onward. Never retrofit or rewrite an already retained checkpoint.
        configure = self.bridge.configure_selected_profile
        def versioned_capture(subject, selected):
            configure(subject, selected)
            self.route_companions.append(RP.materialize_companions(ROOT,
                [subject.cap.scripts.parents[2], subject.subject.repo],
                source_binding=self.companion_sources))
            pending = subject.cap.P
            pending.scan_source.side_effect = lambda path, prefix=None, **kw: pending._scan_source_unheld(
                path, prefix, native_cli_version='0.153.4')
        self.bridge.configure_selected_profile = versioned_capture
        base_packet = self.bridge.child_packet
        consumer = Path(__file__).with_name('dg18_claim_discharge_consumer.py')
        def versioned_packet(mode):
            return {**base_packet(mode), 'constructed_scanner_cli_version': '0.153.4',
                'bridge_consumer': pin(BRIDGE.with_name('dg18_health_rotation_consumer.py')),
                'terminal_consumer': pin(consumer)}
        self.bridge.child_packet = versioned_packet
        B.CONSUMER_PATH = consumer
        self.initialize_bridge_subjects()
        self.failed_subject = False
        retained_failure = self.bridge.retain_failure
        def retain_failure(error):
            self.failed_subject = True
            retained_failure(error)
        self.bridge.retain_failure = retain_failure
        self.addCleanup(self.cleanup_bridge)
        def nominate_scanner(source):
            original_loader = source._np_module
            def selected_module(selected, basename, custody=None):
                actual = original_loader(selected, basename, custody)
                if basename == 'compaction-audit-pending.py':
                    actual.scan_source = lambda path, prefix=None, **kw: actual._scan_source_unheld(
                        path, prefix, native_cli_version='0.153.4')
                return actual
            source._np_module = selected_module
        nominate_scanner(self.bridge.case.source)
        self.bridge.case.scanner_cli_version = '0.153.4'
        original_owner = self.bridge.case.owner
        def versioned_owner(**options):
            owner, context = original_owner(**options)
            nominate_scanner(owner._NATIVE_PRIVATE_OWNER_V1)
            return owner, context
        self.bridge.case.owner = versioned_owner
        try:
            self.actual = self.bridge.complete_bridge()
        except BaseException as error:
            self.bridge.retain_failure(error)
            raise
        self.owner, self.context = self.actual['claim_owner'], self.actual['context']
        self.cap, self.P = self.actual['cap'], self.actual['pending_owner']
        self.source, self.subject = self.actual['source_owner'], self.actual['subject']
        self.case = self.actual['claim_case']
        self.controller = self.context['controller']
        self.denial_ref = 'refs/implementaudit/dg18-maintenance-denials/' + self.controller
        self.original_denial = self.subject.ref(self.denial_ref)
        self.original_effects = copy.deepcopy(self.cap.state()['dg18_maintenance']['effects'])
        self.assertEqual([cell['kind'] for cell in self.original_effects],
                         ['B1_BOUND', 'HEALTH_PROVED', 'ROTATION_SPENT', 'ROTATED', 'RECEIVED'])

    def initialize_bridge_subjects(self):
        if not OPTIONS.retain_failed_subjects:
            self.bridge.setUp()
            return
        # The namespace's private /tmp disappears at namespace exit. Allocate
        # the actual CAP subject on the existing external evidence mount before
        # any selection, checkpoint or custody capture; never relocate it later.
        # TypedRepo already originates on the persistent writable source mount.
        from unittest import mock
        self.assertIsNotNone(OPTIONS.evidence_directory,
                             '--retain-failed-subjects requires an external evidence directory')
        evidence = B.OPTIONS.evidence_directory.absolute()
        evidence.mkdir(parents=True, exist_ok=True)
        self.assertEqual(evidence.resolve(strict=True), evidence)
        self.retained_native_parent = evidence / 'live-native-subjects'
        self.retained_native_parent.mkdir(mode=0o700)
        with mock.patch.object(B.F.P.C.OPTIONS, 'scratch_parent', self.retained_native_parent):
            self.bridge.setUp()

    def cleanup_bridge(self):
        if not (OPTIONS.retain_failed_subjects and self.failed_subject):
            self.bridge.doCleanups()
            return
        # Diagnostic cleanup only, after measured execution has failed. Close
        # every existing handle/mock/process normally while retaining the two
        # newly constructed physical subjects for fresh owner readback. Never
        # restore files, physical identities, currentness or native authority.
        import contextlib
        import stat
        import tempfile
        from unittest import mock
        roots = (self.bridge.subject.repo.absolute(), self.bridge.cap.root.absolute())
        temporaries = (self.bridge.subject.temporary, self.bridge.cap.temp)
        prevented = []
        before = []
        cleanups_started = False
        cleanup_result = None
        def physical_root(root):
            info = root.lstat()
            self.assertTrue(stat.S_ISDIR(info.st_mode))
            self.assertEqual(root.resolve(strict=True), root)
            return [info.st_dev, info.st_ino, info.st_mode]
        try:
            with contextlib.ExitStack() as stack:
                for root, temporary in zip(roots, temporaries):
                    self.assertIsInstance(temporary, tempfile.TemporaryDirectory)
                    self.assertEqual(Path(temporary.name).absolute(), root)
                    before.append(physical_root(root))
                    original_rmtree = temporary._rmtree
                    def retain_owned_tree(path, *args, _root=root, _original=original_rmtree, **kwargs):
                        actual = Path(path).absolute()
                        if actual == _root:
                            prevented.append(str(actual))
                            return
                        return _original(path, *args, **kwargs)
                    # Python3.13 tempfile uses an import-time rmtree alias, so
                    # replacing shutil.rmtree does not intercept its cleanup.
                    # Intercept only these two owned instances. Their registered
                    # cleanup still runs and detaches each real finalizer.
                    stack.enter_context(mock.patch.object(temporary, '_rmtree', side_effect=retain_owned_tree))
                cleanups_started = True
                cleanup_result = self.bridge.doCleanups()
        finally:
            if not cleanups_started:
                self.bridge.doCleanups()
        after = [physical_root(root) for root in roots]
        detached = [not temporary._finalizer.alive for temporary in temporaries]
        if OPTIONS.evidence_directory is not None:
            target = B.OPTIONS.evidence_directory / 'live-failure-subjects.json'
            self.assertFalse(target.exists())
            target.write_text(json.dumps({
                'schema': 'dg18.constructed-failure-physical-custody.v1',
                'scope': 'Diagnostic preservation only; all owners must freshly verify before reuse.',
                'roots': [str(root) for root in roots], 'prevented_cleanup_paths': prevented,
                'roots_still_present': [root.is_dir() for root in roots],
                'root_identity_before_cleanup': before, 'root_identity_after_cleanup': after,
                'temporary_finalizers_detached': detached,
                'registered_bridge_cleanup_succeeded': cleanup_result,
                'native_scratch_parent_selected_before_setup': str(self.retained_native_parent),
                'files_or_identities_restored': False, 'native_authority': False,
            }, sort_keys=True, indent=2) + '\n')
        self.assertEqual(after, before, 'cleanup replaced an original constructed physical root')
        self.assertTrue(all(detached), 'an owned temporary finalizer remains armed')
        self.assertTrue(cleanup_result, 'registered bridge cleanup reported failure')
        self.assertEqual(set(prevented), {str(root) for root in roots})

    def child_operation(self, mode, **values):
        consumer = Path(__file__).with_name('dg18_claim_discharge_consumer.py')
        stem = self.bridge.out / ('terminal-%02d-' % (len(self.terminal_children) + 1) + mode)
        packet_path, result_path, log_path = (stem.with_suffix(suffix) for suffix in ('.input.json', '.result.json', '.log'))
        names = ['claim-run-rotation.py', 'rotate-canonical-state.py', 'canonical_hot_projection.py',
                 'canonical_rotation_inputs.py', 'canonical_custody.py', 'compaction-audit-pending.py',
                 'compaction-source-owner-codex-app.py', 'bounded_source_owner.py', 'host-session-binding.py']
        if mode in ('read-retained', 'reseal-governor'):
            self.assertFalse((self.subject.scripts / 'compaction-source-owner-codex-app.py').exists())
            names.remove('compaction-source-owner-codex-app.py')
        directory = ROOT / 'fixtures/operational-evidence/native-episode-controls'
        packet = {'mode': mode, 'repo': str(self.subject.repo), 'controller': self.controller,
                  'nominations': self.bridge.nominations, 'receipt_token': self.actual['R2']['receipt_token'],
                  'constructed_scanner_cli_version': '0.153.4',
                  'denial_ref': self.denial_ref,
                  'bridge_consumer': pin(BRIDGE.with_name('dg18_health_rotation_consumer.py')),
                  'terminal_consumer': pin(consumer),
                  'route_producer': pin(ROUTE_PRODUCER),
                  'source_files': [pin(self.subject.scripts / name) for name in names],
                  'reuse_files': [pin(directory / name) for name in (
                      'test_dg18_maintenance_audit_tail.py', 'test_dg18_maintenance_discharge.py',
                      'test_episode_export.py')], **values}
        packet_path.write_text(json.dumps(packet, sort_keys=True, indent=2) + '\n')
        argv = [sys.executable, '-B', str(consumer), '--packet', str(packet_path),
                '--result', str(result_path)]
        if mode == 'release':
            # Keep the standard allocator for this fresh, CPU-intensive child.
            argv = ['/usr/bin/env', 'PYTHONMALLOC=pymalloc', *argv]
        if B.LAUNCHER is not None:
            returncode = B.LAUNCHER.run(argv, log_path=log_path, timeout=240)['returncode']
        else:
            with log_path.open('xb') as stream:
                returncode = subprocess.run(argv, stdout=stream, stderr=subprocess.STDOUT, timeout=240).returncode
        self.assertTrue(result_path.is_file(), log_path.read_text())
        record = json.loads(result_path.read_bytes())
        self.terminal_children.append(record)
        if OPTIONS.evidence_directory is not None:
            directory = B.OPTIONS.evidence_directory
            directory.mkdir(parents=True, exist_ok=True)
            for path in (packet_path, result_path, log_path):
                target = directory / path.name
                self.assertFalse(target.exists())
                target.write_bytes(path.read_bytes())
        if mode == 'release':
            print(json.dumps({key: record[key] for key in (
                'mode','wall_seconds','raw_peak_rss_kib','returncode','observed_real_call_timings')}),flush=True)
        if returncode:
            self.bridge.retain_failure(record.get('error', record))
        self.assertEqual(returncode, 0, record.get('error', record))
        self.assertIs(type(record['raw_peak_rss_kib']), int)
        self.assertGreater(record['raw_peak_rss_kib'], 0)
        self.assertLessEqual(record['raw_peak_rss_kib'], 65536)
        return record['result']

    def discharge_and_retire(self):
        audit = self.child_operation('finish-d')
        self.assertEqual([cell['kind'] for cell in audit['effects']],
                         ['B1_BOUND', 'HEALTH_PROVED', 'ROTATION_SPENT', 'ROTATED', 'RECEIVED', 'AUDIT_READY'])
        result = self.child_operation('release', accepted_d_export=audit['accepted_d_export'],
            actual_route_open=audit['actual_route_open'], actual_route_completion=audit['actual_route_completion'])
        self.reused_methods = result['reused_existing_methods']
        self.assertNotEqual(result['terminal_oid'], self.original_denial)
        self.assertEqual(result['first_five_effects'], self.original_effects)
        self.terminal_oid, self.discharge_result = result['terminal_oid'], result
        # The producer child closes the real preparation in its finally block.
        # Its joined result must bind the registration observed by the consumer.
        self.assertEqual(self.bridge.produced['returncode'], 0)
        self.assertEqual(self.bridge.produced['result']['reservation_id'],
                         self.actual['preparation'].reservation_id)
        self.case.retire_optional_owner(self.owner)
        self.pending_before_retirement = self.case.pending_path.read_bytes()
        retired = self.cap.store.with_name(self.cap.store.name + '-retired-after-D')
        self.assertFalse(retired.exists())
        relative_pending = self.case.pending_path.relative_to(self.cap.store)
        self.cap.store.rename(retired)
        self.retired_pending = retired / relative_pending
        self.assertEqual(self.retired_pending.read_bytes(), self.pending_before_retirement)
        self.assertFalse((self.subject.scripts / 'compaction-source-owner-codex-app.py').exists())
        retained = self.child_operation('read-retained')
        self.assertEqual(retained['terminal_oid'], self.terminal_oid)
        self.discharge_result['retained_after_owner_and_store_retirement'] = retained['retained']
        return result

    def invalidate(self, event):
        result = self.subject.claim('--invalidate-continuity', self.controller,
                                    '--boundary', 'new-session', '--event', event)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
        return result.stdout.decode().strip()

    def resume(self, invalidation):
        return self.subject.claim('--resume-controller', self.controller,
            '--boundary', 'new-session', '--epoch', 'G0004',
            '--expected-pointer', self.actual['R2']['pointer_token'], '--expected-invalidation', invalidation)

    def retain(self, value):
        value.update(schema='dg18.public-terminal-discharge-control.v1', method=self._testMethodName,
            scope='ACTUAL_CANONICAL_AND_ROUTE_PUBLIC_CONTINUATION_WITH_CONSTRUCTED_D_NATIVE_GOVERNOR_DATA',
            native_execution=False, model_turns=0, acceptance_awards=0,
            fixture=pin(Path(__file__)), bridge_fixture=pin(BRIDGE), reused_existing_methods=self.reused_methods,
            canonical_join_or_archive_nominated=False, original_denial=self.original_denial,
            terminal_denial=self.terminal_oid, actual_R1=self.actual['R1'], actual_R2=self.actual['R2'],
            actual_terminal_discharge=self.discharge_result,
            actual_route_companions=self.route_companions, route_producer=pin(ROUTE_PRODUCER),
            fresh_terminal_children=self.terminal_children,
            terminal_consumer=pin(Path(__file__).with_name('dg18_claim_discharge_consumer.py')))
        print(json.dumps(value, sort_keys=True), flush=True)
        if OPTIONS.evidence_directory is not None:
            OPTIONS.evidence_directory.mkdir(parents=True, exist_ok=True)
            target = OPTIONS.evidence_directory / (self._testMethodName + '.json')
            self.assertFalse(target.exists())
            target.write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')

    def test_public_native_continuation_and_exact_retry_after_native_store_retirement(self):
        self.discharge_and_retire()
        invalidation = self.invalidate('constructed-public-after-D-discharge')
        result = self.resume(invalidation)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
        token = result.stdout.decode().strip()
        read = self.subject.claim('--resolve-canonical-generation', self.controller)
        self.assertEqual(read.returncode, 0, read.stderr.decode(errors='replace'))
        current = json.loads(read.stdout)
        self.assertEqual(current['receipt_token'], token)
        self.assertEqual(current['pointer']['continuity_epoch'], 'G0004')
        self.assertNotEqual(token, self.actual['R2']['receipt_token'])
        before = self.subject.snapshot()
        objects = self.subject.git('count-objects', '-v')
        retry = self.resume(invalidation)
        self.assertEqual(retry.returncode, 0, retry.stderr.decode(errors='replace'))
        self.assertEqual(retry.stdout, result.stdout)
        self.assertEqual(self.subject.snapshot(), before)
        self.assertEqual(self.subject.git('count-objects', '-v'), objects)
        self.assertEqual(self.retired_pending.read_bytes(), self.pending_before_retirement)
        self.assertEqual(self.subject.ref(self.denial_ref), self.terminal_oid)
        self.retain({'fresh_receipt': token, 'actual_G4_pointer': current['pointer'],
                     'exact_retry_no_effect': True, 'retired_native_store_unchanged': True,
                     'terminal_discovery_floor_retained': True})

    def test_resealed_governor_promotion_refuses_before_fresh_public_effect(self):
        self.discharge_and_retire()
        changed = self.child_operation('reseal-governor')
        self.assertEqual(changed['original_terminal_oid'], self.terminal_oid)
        altered = changed['altered_terminal_oid']
        invalidation = self.invalidate('constructed-resealed-governor-promotion')
        before = self.subject.snapshot()
        objects = self.subject.git('count-objects', '-v')
        result = self.resume(invalidation)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'DG18_MAINTENANCE_DISCHARGE_REFUSED', result.stderr)
        self.assertEqual(self.subject.snapshot(), before)
        self.assertEqual(self.subject.git('count-objects', '-v'), objects)
        self.assertEqual(self.retired_pending.read_bytes(), self.pending_before_retirement)
        self.assertEqual(self.subject.ref(self.denial_ref), altered)
        self.assertIsNone(self.subject.ref('refs/implementaudit/continuity-receipts/' + self.controller + '/G0004'))
        self.retain({'constructed_resealed_terminal_oid': altered,
                     'refusal': result.stderr.decode(errors='replace'),
                     'fresh_effect_prevented': True, 'canonical_snapshot_unchanged': True,
                     'git_object_census_unchanged': True, 'retired_native_store_unchanged': True})


if __name__ == '__main__':
    assert set(unittest.defaultTestLoader.getTestCaseNames(PublicDischarge)) == set(METHODS)
    unittest.main(argv=[sys.argv[0], *UNIT_ARGS], verbosity=2)
