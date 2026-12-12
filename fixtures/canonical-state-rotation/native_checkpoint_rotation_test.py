#!/usr/bin/env python3
"""Real archive/publication/recovery of typed CAP checkpoint artifacts.

The archival history is deliberately constructed to exercise the existing byte
route; it supplies no authentic DG18 eligibility or native execution credit.
The source-bound native publication fixture supplies its explicitly declared
process/provider/C/JOIN seams. All HSB writes, typed publication, archive blobs,
claim CAS, finalization, receiving and recovery below use the existing owners.
The fixture does not ARM the new DG18 maintenance operation. D and unrelated
pending observations remain present, but these controls qualify historical
unarmed artifact rotation, not a health-spent maintenance rotation.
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
import tempfile
import time
import types
import unittest
from unittest import mock

sys.dont_write_bytecode = True
PARSER = argparse.ArgumentParser(add_help=False)
PARSER.add_argument('--repo-root', type=Path, default=Path(__file__).resolve().parents[2])
PARSER.add_argument('--evidence-directory', type=Path)
PARSER.add_argument('--isolated-child', action='store_true')
OPTIONS, REST = PARSER.parse_known_args()
ROOT = OPTIONS.repo_root.resolve(strict=True)
spec = importlib.util.spec_from_file_location('_native_checkpoint_rotation_composition',
    ROOT / 'fixtures/canonical-state-rotation/native_checkpoint_publication_test.py')
P = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = P
spec.loader.exec_module(P)
CHILD_PATH = Path(__file__).with_name('owner_operation_child.py')
_child_spec = importlib.util.spec_from_file_location('_owner_operation_child', CHILD_PATH)
CHILD = importlib.util.module_from_spec(_child_spec)
_child_spec.loader.exec_module(CHILD)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


class NativeCheckpointRotation(unittest.TestCase):
    def setUp(self):
        self.native = P.NativeCheckpointPublication(
            'test_public_cli_derives_publishes_and_cold_reads_all_seven_exact_artifacts')
        # Reuse actual typed INITIAL and UPDATE rather than manufacturing a
        # continuity receipt or installing a hand-authored protected frame.
        def publish_constructed_history(native):
            history = {'STATE': [P.F.history_record('history-1',
                'Constructed archive control; no native eligibility credit. ' * 3300)], 'ROADMAP': []}
            _, native.initial_output, _, native.initial = native.subject.publish_initial(
                native.subject.initial_facts(history=history))
            return native.initial
        self.native.published_initial = types.MethodType(publish_constructed_history, self.native)
        self.addCleanup(self.native.doCleanups)
        self.native.setUp()
        self.subject = self.native.subject
        self.costs = []
        self.addCleanup(self.report)
        path, _, prepared = self.native.prepared()
        published = self.subject.publish(path, prepared['manifest_sha256'])
        self.assertEqual(published.returncode, 0, published.stderr.decode())
        self.typed = json.loads(published.stdout)
        self.original_pair = {role: (self.subject.run / (role + '.md')).read_bytes()
                              for role in ('STATE', 'ROADMAP')}
        for role, raw in self.original_pair.items():
            self.retain('preimage-' + role + '.md', raw)
        self.assertGreaterEqual(sum(map(len, self.original_pair.values())), 131072)
        self.artifacts = {name: (self.subject.run / name).read_bytes() for name in P.F.NATIVE_RUN_FILES}
        self.pending_path = self.native.cap.P.state_path(self.native.cap.store, self.native.cap.session)
        self.pending = self.pending_path.read_bytes()
        self.report_value = {'scope': 'CONSTRUCTED_ELIGIBLE_HISTORY_LEGACY_UNARMED_BYTE_ROUTE_NO_NATIVE_CREDIT',
                             'method': self.id().split('.')[-1], 'typed_receipt': self.typed['receipt_token'],
                             'preimage_bytes': {role: len(raw) for role, raw in self.original_pair.items()},
                             'preimage_sha256': {role: digest(raw) for role, raw in self.original_pair.items()},
                             'native_files_sha256': {name: digest(raw) for name, raw in self.artifacts.items()},
                             'pending_preimage_sha256': digest(self.pending)}

    def retain(self, name, raw):
        if OPTIONS.evidence_directory is not None:
            path = OPTIONS.evidence_directory / self.id().split('.')[-1] / name
            path.parent.mkdir(parents=True, exist_ok=True)
            self.assertFalse(path.exists(), 'never overwrite earlier evidence')
            path.write_bytes(raw)

    def report(self):
        value = {**getattr(self, 'report_value', {}), 'actual_cli_costs': self.costs}
        raw = json.dumps(value, sort_keys=True, indent=2).encode() + b'\n'
        print(raw.decode(), flush=True)
        self.retain('composition.json', raw)

    def claim(self, *args):
        program = '''import json, subprocess, sys, time
try:
    import resource
except ImportError:
    resource = None
started=time.monotonic()
result=subprocess.run(sys.argv[2:],check=False)
with open(sys.argv[1],"w",encoding="utf-8") as stream:
    json.dump({"wall_seconds":time.monotonic()-started,
      "max_rss_kib":resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss if resource is not None else None},stream)
raise SystemExit(result.returncode)
'''
        with tempfile.TemporaryDirectory(prefix='checkpoint-rotation-cost-') as directory:
            metrics = Path(directory) / 'cost.json'
            shell = r'C:\Program Files\Git\bin\bash.exe' if os.name == 'nt' else 'bash'
            result = P.F.command([sys.executable, '-I', '-S', '-B', '-c', program, metrics,
                shell, self.subject.scripts / 'claim-run.sh', *args], self.subject.repo)
            self.costs.append({'operation': args[0], 'returncode': result.returncode,
                              'measurement': 'FRESH_PARENT_SOLE_CHILD_RAW_RUSAGE_CHILDREN',
                              **json.loads(metrics.read_bytes())})
            return result

    def owner_operation(self, mode, **values):
        """One fresh-exec actual owner operation; its raw whole-process peak must meet the frozen bound."""
        scripts = self.subject.scripts
        packet = {'mode': mode, 'repo': str(self.subject.repo), 'scripts': str(scripts), 'controller': P.F.CONTROLLER,
                  'module_name': 'typed_claim_' + self.subject.repo.name.replace('-', '_'),
                  'source_files': [CHILD.descriptor(scripts / name) for name in (
                      'claim-run-rotation.py', 'rotate-canonical-state.py', 'canonical_hot_projection.py',
                      'canonical_typed_pair.py', 'compile-work-graph.py')], **values}
        with tempfile.TemporaryDirectory(prefix='owner-operation-') as directory:
            packet_path, result_path = Path(directory) / 'packet.json', Path(directory) / 'result.json'
            packet_path.write_text(json.dumps(packet, sort_keys=True))
            run = subprocess.run([sys.executable, '-B', str(CHILD_PATH), '--packet', str(packet_path),
                                  '--result', str(result_path)], capture_output=True, timeout=120)
            self.assertTrue(result_path.is_file(), run.stderr.decode())
            record = json.loads(result_path.read_bytes())
        self.costs.append({'operation': mode, 'returncode': record['returncode'],
                           'measurement': 'FRESH_EXEC_CHILD_RAW_RUSAGE_SELF', 'max_rss_kib': record['raw_peak_rss_kib'],
                           'wall_seconds': record['wall_seconds']})
        self.assertEqual(record['returncode'], 0, record.get('error', record))
        self.assertLessEqual(record['raw_peak_rss_kib'], 65536, record)
        return record['value']

    def receive(self, published):
        result = self.claim('--resolve-canonical-generation', P.F.CONTROLLER)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        resolved = json.loads(result.stdout)
        self.assertEqual(resolved['receipt_token'], published['receipt_token'])
        self.assertEqual(resolved['pointer_token'], published['pointer_token'])
        protected = json.loads(Path(resolved['protected_manifest_path']).read_bytes())
        native = protected['PRESERVED_PAYLOAD']['native_episode']
        self.assertEqual(native['authority_ceiling'], 'NONE')
        self.assertEqual(native['governor_context_evidence'], 'UNPROVED')
        self.assertEqual(native['delegated_cause'], 'UNPROVED')
        self.assertEqual(native['profile'], 'implementaudit.protected-native-checkpoints-reference.v2')
        self.assertEqual(set(native['values']), {'export', 'capture', 'facts', 'W0', 'K1', 'K2', 'K3'})
        self.assertEqual(native['values']['K3']['source_state_sha256'],
                         json.loads(self.artifacts['native-k3.json'])['source_state_sha256'])
        for role in ('STATE', 'ROADMAP'):
            read = self.claim('--read-canonical-state', P.F.CONTROLLER, '--role', role,
                              '--expected-pointer', published['pointer_token'])
            self.assertEqual(read.returncode, 0, read.stderr.decode())
            self.assertEqual(read.stdout, Path(resolved[role.lower() + '_path']).read_bytes())
            self.assertEqual((self.subject.run / (role + '.md')).read_bytes(), self.original_pair[role])
        for name, raw in self.artifacts.items():
            self.assertEqual((self.subject.run / name).read_bytes(), raw)
        self.assertEqual(self.pending_path.read_bytes(), self.pending)
        self.report_value.update(current_receipt=resolved['receipt_token'], current_pointer=resolved['pointer_token'],
            native_protected_leaves=native['protected_leaf_count'],
            pending_postimage_sha256=digest(self.pending_path.read_bytes()),
            all_seven_native_files_preserved=True, authority_ceiling='NONE')
        return resolved

    def test_public_rotation_archives_finalizes_and_receives_all_seven_native_artifacts(self):
        result = self.claim('--rotate-canonical-state', P.F.CONTROLLER,
                            '--owner-map', self.subject.run / 'owner-map.json')
        self.retain('public-rotation.stdout', result.stdout)
        self.retain('public-rotation.stderr', result.stderr)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        published = json.loads(result.stdout)
        self.assertEqual(published['status'], 'ROTATED')
        resolved = self.receive(published)
        generation = Path(resolved['protected_manifest_path']).parent
        sizes = {}
        for role in ('STATE', 'ROADMAP'):
            draft = (generation / 'draft' / (role + '.md')).read_bytes()
            final = Path(resolved[role.lower() + '_path']).read_bytes()
            self.retain('draft-' + role + '.md', draft)
            self.retain('final-' + role + '.md', final)
            sizes[role] = {'draft_bytes': len(draft), 'final_bytes': len(final),
                           'transition_delta_bytes': len(final) - len(draft),
                           'remaining_65536_byte_margin': 65536 - len(final)}
        self.report_value['actual_transition_frame_sizes'] = sizes
        self.retain('archive-manifest.json', Path(resolved['archive_manifest_path']).read_bytes())
        self.retain('protected-state.json', Path(resolved['protected_manifest_path']).read_bytes())
        recovery = self.claim('--recover-canonical-state', P.F.CONTROLLER)
        self.assertEqual(recovery.returncode, 0, recovery.stderr.decode())
        self.report_value['public_recovery_readback'] = json.loads(recovery.stdout)
        self.assertEqual(self.pending_path.read_bytes(), self.pending)
        # Historical receiving after original live source/store retirement and
        # ordinary Git GC must use retained artifacts, not revive native state.
        retired = self.native.cap.root / 'retired-after-real-rotation-store'
        relative = self.pending_path.relative_to(self.native.cap.store)
        self.native.cap.store.rename(retired)
        self.pending_path = retired / relative
        self.native.cap.source.unlink()
        self.subject.git('reflog', 'expire', '--expire=now', '--all')
        self.subject.git('gc', '--prune=now')
        self.receive(published)
        self.report_value['after_source_retirement_and_git_gc_received'] = True

    def test_real_post_cas_failure_recovers_prior_native_artifacts_and_keeps_D_pending(self):
        # The actual owner runs in a fresh interpreter: the fixture harness's
        # residency is excluded from the frozen process-lifetime peak bound,
        # never subtracted from it. The constructed seam is unchanged.
        child = self.owner_operation('rotation-post-cas-failure', owner_map=str(self.subject.run / 'owner-map.json'))
        result = child['result']
        self.assertTrue(child['post_cas_point_executed'], 'the actual post-CAS readback point did not execute')
        self.assertEqual(result['status'], 'RECOVERED_PRIOR')
        self.retain('recovered.json', json.dumps(result, sort_keys=True).encode() + b'\n')
        resolved = self.receive(result)
        self.assertNotEqual(resolved['pointer']['continuity_epoch'], 'G0003')
        self.assertEqual(resolved['pointer']['predecessor_receipt_ref_oid'], self.typed['receipt_token'])
        self.report_value['post_cas_failure_recovered_prior'] = True


if __name__ == '__main__':
    methods = ('test_public_rotation_archives_finalizes_and_receives_all_seven_native_artifacts',
               'test_real_post_cas_failure_recovers_prior_native_artifacts_and_keeps_D_pending')
    explicit = any(arg.startswith('NativeCheckpointRotation.') for arg in REST)
    if not OPTIONS.isolated_child and not explicit:
        assert set(unittest.defaultTestLoader.getTestCaseNames(NativeCheckpointRotation)) == set(methods)
        failures = 0
        for method in methods:
            argv = [sys.executable, '-B', str(Path(__file__).resolve()), '--repo-root', str(ROOT), '--isolated-child']
            if OPTIONS.evidence_directory is not None:
                argv += ['--evidence-directory', str(OPTIONS.evidence_directory / method)]
            result = subprocess.run([*argv, 'NativeCheckpointRotation.' + method, '-v'], check=False)
            failures += result.returncode != 0
        print(json.dumps({'scope': 'TWO_FRESH_PROCESSES_NO_PEAK_SUBTRACTION',
                          'methods': 2, 'failed_processes': failures}, sort_keys=True), flush=True)
        raise SystemExit(bool(failures))
    unittest.main(argv=[sys.argv[0], *REST], verbosity=2)
