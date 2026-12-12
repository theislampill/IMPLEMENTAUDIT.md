#!/usr/bin/env python3
"""Real typed CLI publication/recovery of constructed CAP-owned checkpoints.

CAP uses the explicit native/provider/current-route/JOIN seams documented by
its capture fixture. Its real HSB store and write-once receipts feed the actual
fixed native provider selection, typed compiler admission, T1--T5 Git/file
publication, fresh-process recovery and cold reader. No native process starts.

The five public CLI controls capture the historical, unarmed maintenance case.
They retain all four checkpoints and every pending observation. Active DG18
maintenance now requires its separate B1 authority; its positive/negative
compositions live in dg18_claim_maintenance_test.py. The fixture-only class
attribute below lets that bank construct the real ARM/latch without granting
any product permission or changing the CLI.
"""
from __future__ import annotations
import argparse
import copy
import importlib.util
import io
import json
import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path
try:
    import resource
except ImportError:
    resource = None
import sys
import time
import unittest
from unittest import mock
import contextlib

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(add_help=False)
parser.add_argument('--repo-root', type=Path, default=ROOT)
parser.add_argument('--evidence-directory', type=Path)
parser.add_argument('--isolated-child', action='store_true')
OPTIONS, REST = parser.parse_known_args()
ROOT = OPTIONS.repo_root.resolve(strict=True)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


F = load('_existing_typed_checkpoint_cli_fixture', ROOT / 'fixtures/canonical-state-rotation/typed_publication_test.py')
previous = sys.argv
sys.argv = [sys.argv[0], '--repo-root', str(ROOT), '--pending-source', str(ROOT / 'source-peers/native-runtime/skills/implementaudit/scripts/compaction-audit-pending.py')]
try:
    C = load('_existing_cap_checkpoint_cli_fixture', ROOT / 'fixtures/operational-evidence/native-episode-controls/test_native_checkpoint_retention.py')
finally:
    sys.argv = previous


class NativeCheckpointPublication(F.RealGitCase, F.UpdateHelpers):
    maintenance_prefix = False

    def setUp(self):
        if (self._testMethodName == 'test_partial_publication_recovers_from_retained_blobs_after_source_store_retirement'
                and sys.platform == 'linux'):
            # Start before constructing the CAP store. The child retains the
            # real publisher and its complete unadjusted process high water.
            self.child_path = Path(__file__).with_name('owner_operation_child.py').resolve()
            self.child = load('_checkpoint_child', self.child_path)
            self.launcher = self.child.FreshExecLauncher()
            self.addCleanup(self.launcher.close)
        self.command_costs = []
        self.cost_started = time.monotonic()
        self.addCleanup(self.report_costs)
        original_command = F.command
        def measured_command(argv, cwd, data=None):
            arguments = list(map(str, argv))
            operation = next((arg for arg in arguments if arg in ('--prepare-typed-pair', '--publish-typed-pair')), None)
            if operation is None and any(Path(arg).name == 'read-canonical-pair.py' for arg in arguments):
                operation = 'read-canonical-pair'
            if operation is None:
                return original_command(argv, cwd, data)
            # One fresh measuring parent has exactly one child command. Its
            # raw RUSAGE_CHILDREN peak includes that command's descendants;
            # there is no inherited-fixture subtraction or ceiling change.
            measurement = '''import json, subprocess, sys, time
try:
    import resource
except ImportError:
    resource = None
started = time.monotonic()
result = subprocess.run(sys.argv[2:], check=False)
value = {"wall_seconds": time.monotonic() - started,
         "max_rss_kib": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss if resource is not None else None,
         "measurement": "FRESH_PARENT_SOLE_CHILD_RAW_RUSAGE_CHILDREN"}
with open(sys.argv[1], "w", encoding="utf-8") as stream:
    json.dump(value, stream, sort_keys=True)
raise SystemExit(result.returncode)
'''
            with tempfile.TemporaryDirectory(prefix='native-cli-cost-') as directory:
                metrics = Path(directory) / 'time.json'
                result = original_command([sys.executable, '-I', '-S', '-B', '-c', measurement,
                    str(metrics), *arguments], cwd, data)
                cost = json.loads(metrics.read_text())
            fact_kind = None
            native = False
            if '--facts' in arguments:
                facts = json.loads(Path(arguments[arguments.index('--facts') + 1]).read_bytes())
                fact_kind, native = facts['kind'], facts.get('native_episode') == 'DERIVE'
            self.command_costs.append({'operation': operation, 'kind': fact_kind, 'native_derive': native,
                                       'returncode': result.returncode, **cost})
            return result
        patch = mock.patch.object(F, 'command', side_effect=measured_command)
        patch.start()
        self.addCleanup(patch.stop)
        super().setUp()
        invalidated = self.subject.claim('--invalidate-continuity', F.CONTROLLER,
            '--boundary', 'new-session', '--event', 'constructed-original-B0')
        self.assertEqual(invalidated.returncode, 0, invalidated.stderr.decode())
        self.published_initial()
        self.cap = C.NativeCheckpointComposition('test_real_store_full_capture_and_frozen_receiving_preserve_all_pending')
        self.cap.setUp()
        self.addCleanup(self.cap.doCleanups)
        self.bind_constructed_owner()
        self.cap.capture('W0')
        if self.maintenance_prefix:
            self.maintenance('arm')
        self.cap.boundary('C')
        self.cap.open_episode()
        self.cap.capture('K1')
        self.cap.joined_export()
        self.cap.capture('K2')
        if self.maintenance_prefix:
            self.maintenance('advance', {'state': 'C_JOINED'})
        self.cap.boundary('D')
        state = self.cap.state()
        self.cap.P.add_observation(state, 'unresolved-owned-signal', 'UNRESOLVED_SIGNAL',
                                   {'constructed': 'must remain pending through publication'})
        self.cap.save(state)
        self.cap.joined_export(satisfied=True)
        self.cap.capture('K3')
        if self.maintenance_prefix:
            self.maintenance('advance', {'state': 'D_HELD'})
        self.original = {stage: self.cap.path(stage).read_bytes() for stage in ('W0', 'K1', 'K2', 'K3')}
        self.invalidate(boundary='handoff-resume', event='constructed-actual-owner-invalidation-B1')
        self.facts = self.update_facts(boundary='handoff-resume', native_episode='DERIVE')

    def report_costs(self):
        value = {'scope': 'ONE_FRESH_FIXTURE_PROCESS_RAW_PEAK_NO_SUBTRACTION',
                 'maintenance_prefix_constructed': self.maintenance_prefix,
                 'method': self.id().split('.')[-1],
                 'fixture_wall_seconds': time.monotonic() - self.cost_started,
                 'fixture_peak_rss_kib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss if resource is not None else None,
                 'observed_child_peak_rss_kib': resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss if resource is not None else None,
                 'actual_cli_costs': self.command_costs}
        print(json.dumps(value, sort_keys=True), flush=True)
        self.retain_evidence('costs-' + value['method'] + '.json',
                             json.dumps(value, sort_keys=True).encode('utf-8') + b'\n')

    def maintenance(self, action, request=None):
        cap = self.cap
        return cap.P.operate(cap.store, cap.session, cap.owner_id, 'maintenance-' + action, request)

    def retain_evidence(self, name, raw):
        if OPTIONS.evidence_directory is not None:
            path = OPTIONS.evidence_directory / name
            path.parent.mkdir(parents=True, exist_ok=True)
            self.assertFalse(path.exists(), 'never overwrite earlier evidence')
            path.write_bytes(raw)

    def bind_constructed_owner(self):
        """Use actual fixed-owner template/slot; only observation provenance is constructed."""
        cap, s = self.cap, self.subject
        for source in s.scripts.iterdir():
            target = cap.scripts / source.name
            if source.is_file() and not target.exists():
                shutil.copy2(source, target)
        shutil.copy2(ROOT / 'source-peers/route-graph/skills/implementaudit/scripts/route_request_policy.py',
                     cap.scripts / 'route_request_policy.py')
        # The new positive-absence check uses the actual selected runtime.
        # Materialize its existing code closure beside the canonical CLAIM;
        # cross-directory helper pins are correctly refused by that owner.
        for source in cap.scripts.iterdir():
            target = s.scripts / source.name
            if source.is_file() and not target.exists():
                shutil.copy2(source, target)
        shutil.copy2(cap.scripts / 'host-session-binding.py', s.scripts / 'host-session-binding.py')
        for name in C.SUPPORT.CORE_FILES:
            target = s.repo / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(cap.scripts.parents[2] / name, target)
        state = cap.state()
        home = cap.root / 'owned-profile'
        home.mkdir()
        cap.sessions.rename(home / 'sessions')
        cap.sessions = home / 'sessions'
        cap.source, cap.child_source = cap.sessions / cap.source.name, cap.sessions / cap.child_source.name
        state['source']['path'] = str(cap.source)
        state['source']['sessions_root'] = str(cap.sessions)
        cap.store = cap.root / 'publication-host-store'
        cap.args.store = str(cap.store)
        cap.args.controller_id, cap.args.claim_id = F.CONTROLLER, s.claim_id
        cap.args.repository_identity = cap.args.worktree_identity = str(s.repo)
        cap.args.git_common_directory_identity = str(s.repo / '.git')
        cap.args.explicit_run_root = str(s.run)
        cap.args.continuity_receipt = self.initial['receipt_token']
        cap.receipt = self.initial['receipt_token']
        cap.repo, cap.run, cap.common = s.repo, s.run, s.repo / '.git'
        with contextlib.redirect_stdout(io.StringIO()):
            cap.P.CORE.command_init(cap.args)
            cap.P.CORE.command_bind(cap.args)
        cap.binding = cap.P.attribution(cap.store, cap.session, cap.owner_id)
        cap.save(state)
        cap.current.update(controller_id=F.CONTROLLER, claim_id=s.claim_id, repository_identity=str(s.repo),
            explicit_run_root=str(s.run), continuity_receipt=cap.receipt,
            controller_record_oid=s.ref('refs/implementaudit/controllers/' + F.CONTROLLER))
        inert = cap.root / 'inert-native-image.bin'
        inert.write_bytes(b'CONSTRUCTED BYTE IDENTITY ONLY; NEVER EXECUTED.\n')
        capture_file = cap.root / 'constructed-live-capture.json'
        capture_file.write_bytes(b'{"constructed":"native process acquisition is a named fixture seam"}\n')
        pin = lambda path: {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha(path.read_bytes())}
        cap.capture_pin = pin(capture_file)
        selected = {'schema': 'implementaudit.codex-owned-stdio-provider-selection.v1',
            'profile_id': cap.selected['profile_id'], 'root_thread_id': cap.session, 'root_agent_path': '/root',
            'root_source': str(cap.source), 'session_root': str(cap.sessions), 'cwd': str(s.repo),
            'cli_version': '0.153.4', 'native_version': 'codex-cli 0.153.4', 'native_executable': pin(inert),
            'codex_home': str(home), 'runtime_helpers': {name: pin(s.scripts / name) for name in
                ('bounded_native_reader.py', 'bounded_source_owner.py', 'bounded_file_custody.py')},
            'episode_owner': {'module_pin': pin(s.scripts / 'route-transaction.py'),
                              'repository': str(s.repo), 'controller': F.CONTROLLER},
            'pending_owner': {'store': str(cap.store), 'session_id': cap.session, 'owner_id': cap.owner_id},
            'producer_capture_pin': cap.capture_pin, 'capture_producer_pin': pin(inert),
            'producer_dependencies': {'claim-run-rotation.py': pin(s.scripts / 'claim-run-rotation.py'),
                'bounded_source_owner.py': pin(s.scripts / 'bounded_source_owner.py'),
                'owned_stdio_loop.py': pin(ROOT / 'source-peers/native-runtime/prospective-or/owned_stdio_loop.py'),
                'compaction-source-owner-codex-app.py': pin(ROOT / 'source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py')},
            'tool_evidence_contract': 'EXACT_ORIGINAL_CUSTOM_EXEC_AND_COLLABORATION_V1',
            'rotation_input_owner': {'repo': str(s.repo), 'controller': F.CONTROLLER, 'claim_id': s.claim_id,
                'run_root_identity': s.run.relative_to(s.repo).as_posix(), 'issuer': 'CONSTRUCTED-NO-NATIVE-AUTHORITY',
                'source_contract_sha256': 'a' * 64,
                'owner_decision_locator': 'constructed:historical-checkpoint-publication-only'}}
        provider_file = cap.root / 'selected-provider.json'
        provider_file.write_bytes(F.canonical(selected))
        cap.selection_pin = pin(provider_file)
        cap.selected = selected
        template = (ROOT / 'source-peers/native-runtime/prospective-or/compaction-source-owner-codex-app.py').read_bytes()
        marker = b'OWNED_STDIO_SELECTION_PIN = None'
        self.assertEqual(template.count(marker), 1)
        private = template.replace(marker, b'OWNED_STDIO_SELECTION_PIN = ' + repr(cap.selection_pin).encode())
        target = s.scripts / 'compaction-source-owner-codex-app.py'
        self.assertEqual(target.read_bytes(), (cap.scripts / target.name).read_bytes())
        target.write_bytes(private)
        # The constructed capture runs the same executing source-owner bytes
        # and provider digest that the real CLAIM loader later independently admits.
        (cap.scripts / 'compaction-source-owner-codex-app.py').write_bytes(private)

    def prepared(self):
        return self.subject.prepared(self.facts)

    def test_public_cli_derives_publishes_and_cold_reads_all_seven_exact_artifacts(self):
        started = time.monotonic()
        before = self.subject.snapshot()
        plain_facts = copy.deepcopy(self.facts)
        del plain_facts['native_episode']
        plain_path, plain_output, plain_prepared = self.subject.prepared(plain_facts)
        path, output, prepared = self.prepared()
        self.assertEqual(self.subject.snapshot(), before)
        native_reference = json.loads((output / 'STATE.md').read_bytes().split(b'\n')[16])['payload']['native_episode']['value']
        self.assertEqual(native_reference['schema_version'], 'implementaudit.protected-native-checkpoints-reference.v2')
        self.assertEqual(set(native_reference), {'schema_version', 'contract_sha256'})
        for label, facts_path, directory in (('without-native', plain_path, plain_output), ('with-native', path, output)):
            self.retain_evidence(label + '-facts.json', facts_path.read_bytes())
            for name in ('STATE.md', 'ROADMAP.md', 'candidate-manifest.json', 'receipt.predicted'):
                self.retain_evidence(label + '-' + name, (directory / name).read_bytes())
        self.retain_evidence('same-preimage-binding.json', F.canonical({
            'scope': 'CONSTRUCTED_SCHEMA_INCREMENT_ONLY_NOT_AUTHENTIC_V6_ELIGIBILITY',
            'controller': F.CONTROLLER, 'claim_id': self.subject.claim_id,
            'run_root_identity': self.subject.run.relative_to(self.subject.repo).as_posix(),
            'predecessor_receipt': self.initial['receipt_token'],
            'preimage': {name: sha((self.subject.run / name).read_bytes()) for name in ('STATE.md', 'ROADMAP.md', 'owner-map.json')},
            'without_native_manifest_sha256': plain_prepared['manifest_sha256'],
            'with_native_manifest_sha256': prepared['manifest_sha256'],
            'facts_only_difference': {'native_episode': 'DERIVE'}}))
        result = self.subject.publish(path, prepared['manifest_sha256'])
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        published = json.loads(result.stdout)
        self.assertEqual(published['status'], 'PUBLISHED')
        self.assertTrue(any('MECHANICAL_ONLY' in warning for warning in published['warnings']))
        for stage, raw in self.original.items():
            self.assertEqual((self.subject.run / ('native-' + stage.lower() + '.json')).read_bytes(), raw)
        (self.subject.work / 'cold-native-view').mkdir()
        received = F.command([sys.executable, '-B', self.subject.scripts / 'read-canonical-pair.py',
            '--run-root', self.subject.run, '--output', self.subject.work / 'cold-native-view', '--native-guards'],
            self.subject.repo)
        self.assertEqual(received.returncode, 0, received.stderr.decode())
        owner = self.subject.owner()
        with self.inside():
            context = owner.discover(F.CONTROLLER)
            cold = owner.resolve_pre_pointer_guards(context)
        self.assertEqual(len([name for name in cold['artifacts'] if name.startswith('dg18-native-')]), 7)
        retry = self.subject.publish(path, prepared['manifest_sha256'])
        self.assertEqual(retry.returncode, 0, retry.stderr.decode())
        self.assertEqual(json.loads(retry.stdout)['status'], 'EXACT_RETRY_NO_EFFECT')
        print(json.dumps({'scope': 'LEGACY_UNARMED_CAP_TO_REAL_TYPED_CLI_NO_NATIVE_CREDIT',
            'elapsed_seconds': time.monotonic() - started,
            'process_peak_rss_kib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss if resource is not None else None,
            'observed_child_peak_rss_kib': resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss if resource is not None else None,
            'actual_cli_costs': self.command_costs,
            'run_file_bytes': {name: (self.subject.run / name).stat().st_size for name in F.NATIVE_RUN_FILES},
            'published': published['receipt_token'], 'manifest_sha256': prepared['manifest_sha256']}, sort_keys=True))

    def test_partial_publication_recovers_from_retained_blobs_after_source_store_retirement(self):
        path, output, prepared = self.prepared()
        if sys.platform == 'linux':
            scripts = self.subject.scripts
            names = ('claim-run.sh', 'claim-run-rotation.py', 'canonical_custody.py',
                     'canonical_hot_projection.py', 'rotate-canonical-state.py',
                     'canonical_typed_pair.py', 'compile-work-graph.py')
            packet = dict(mode='checkpoint-cut', repo=str(self.subject.repo), scripts=str(scripts),
                          module_name='typed_claim_' + self.subject.repo.name.replace('-', '_'),
                          controller=F.CONTROLLER, facts=str(path), manifest_sha256=prepared['manifest_sha256'],
                          source_files=[self.child.descriptor(scripts / name) for name in names])
            with tempfile.TemporaryDirectory() as tmp:
                request, output = Path(tmp) / 'request.json', Path(tmp) / 'result.json'
                request.write_text(json.dumps(packet))
                run = self.launcher.run([sys.executable, '-B', self.child_path,
                                         '--packet', request, '--result', output])
                self.assertTrue(output.is_file(), run['stderr'])
                evidence = output.read_bytes()
            self.retain_evidence('checkpoint-cut.json', evidence)
            record = json.loads(evidence)
            self.assertEqual(run['returncode'], 0, record)
            self.assertEqual(record['child_source'], self.child.descriptor(self.child_path))
            self.assertEqual(record['mode'], 'checkpoint-cut')
            self.assertTrue(0 < record['raw_peak_rss_kib'] <= 65536)
            self.command_costs.append(record)
            writes = record['value']
            self.assertEqual(len({name for name, digest in writes}), 2)
            for name, digest in writes:
                self.assertEqual(sha((self.subject.run / name).read_bytes()), digest)
        else:
            owner = self.subject.owner()
            replace = owner._typed_replace_run_file
            writes = []
            def cut(context, name, allowed, raw):
                result = replace(context, name, allowed, raw)
                writes.append(name)
                if len(writes) == 2:
                    raise owner.TypedPublicationRefusal('CONSTRUCTED_LOST_PUBLICATION_REPLY')
                return result
            with self.inside(), mock.patch.object(owner, '_typed_replace_run_file', side_effect=cut):
                context = owner.discover(F.CONTROLLER)
                with self.assertRaisesRegex(owner.TypedPublicationRefusal, 'CONSTRUCTED_LOST_PUBLICATION_REPLY'):
                    owner.publish_typed_pair_v1(context, path, prepared['manifest_sha256'])
        self.assertEqual(len(writes), 2)
        self.assertIsNone(self.subject.ref('refs/implementaudit/continuity-receipts/' + F.CONTROLLER + '/G0002'))
        retained = self.subject.ref('refs/implementaudit/typed-pair-publications/' + F.CONTROLLER + '/G0002')
        self.assertIsNotNone(retained)
        self.cap.store.rename(self.cap.root / 'retired-original-store')
        self.cap.source.unlink()
        result = self.subject.publish(path, prepared['manifest_sha256'])
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(json.loads(result.stdout)['status'], 'PUBLISHED')
        for stage, raw in self.original.items():
            self.assertEqual((self.subject.run / ('native-' + stage.lower() + '.json')).read_bytes(), raw)

    def test_changed_retained_capture_after_prepare_refuses_before_intent_or_run_file_effect(self):
        path, output, prepared = self.prepared()
        before = self.subject.snapshot()
        self.cap.path('K3').write_bytes(self.cap.path('K3').read_bytes() + b' ')
        result = self.subject.publish(path, prepared['manifest_sha256'])
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.subject.snapshot(), before)

    def test_caller_placed_matching_derived_file_refuses_before_first_owner_write(self):
        (self.subject.run / 'native-w0.json').write_bytes(self.original['W0'])
        before = self.subject.snapshot()
        _, _, result = self.subject.prepare(self.facts)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'FOREIGN_RUN_FILE', result.stderr)
        self.assertEqual(self.subject.snapshot(), before)

    def test_foreign_selected_store_owner_refuses_before_publication(self):
        marker = self.cap.store / 'owner.json'
        value = json.loads(marker.read_bytes())
        value['owner_id'] = 'foreign-store-owner'
        marker.write_bytes(F.canonical(value))
        before = self.subject.snapshot()
        _, _, result = self.subject.prepare(self.facts)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'NATIVE_CHECKPOINT_OWNER_ABSENT', result.stderr)
        self.assertEqual(self.subject.snapshot(), before)

    def published_and_rebound_preflight(self):
        path, _, prepared = self.prepared()
        result = self.subject.publish(path, prepared['manifest_sha256'])
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        published = json.loads(result.stdout)
        args = copy.copy(self.cap.args)
        args.expected_generation, args.reason = 'G0001', 'constructed-owner-admitted-R1-binding'
        args.continuity_generation, args.continuity_receipt = 'G0002', published['receipt_token']
        with contextlib.redirect_stdout(io.StringIO()):
            self.cap.P.CORE.command_rebind(args)
        # Actual fixed-byte claim loader and actual route owner. Only the
        # process/provider/source-custody acquisition remains the named seam.
        source = load('_constructed_preflight_selected_source_' + self.id().split('.')[-1],
                      self.cap.scripts / 'compaction-source-owner-codex-app.py')
        helper = source._np_module(self.cap.selected['runtime_helpers']['bounded_source_owner.py'], 'bounded_source_owner.py')
        old_runtime = self.cap.provider._np_runtime
        self.cap.provider._np_runtime = lambda *a: (*old_runtime(*a)[:3], helper, None)
        self.cap.provider._np_read_pin = source._np_read_pin
        self.cap.provider._np_module = source._np_module
        return published

    def check_post_d_preflight_receives_actual_typed_lineage_without_manufacturing_missing_authority(self):
        self.assertTrue(self.maintenance_prefix, 'Post-D check requires the separate actual maintenance composition.')
        published = self.published_and_rebound_preflight()
        before = self.cap.P.state_path(self.cap.store, self.cap.session).read_bytes()
        with self.inside():
            received = self.maintenance('post-d-preflight')
        self.assertEqual(received['status'], 'BLOCKED_OWNER_OPERANDS')
        self.assertEqual(received['original_R0'], self.initial['receipt_token'])
        self.assertEqual(received['current_R1'], published['receipt_token'])
        self.assertEqual(received['typed_publication_intent_oid'],
                         self.subject.ref('refs/implementaudit/typed-pair-publications/' + F.CONTROLLER + '/G0002'))
        self.assertEqual({stage: pin['sha256'] for stage, pin in received['published_checkpoints'].items()},
                         {stage: sha(raw) for stage, raw in self.original.items()})
        self.assertEqual(received['native_requests_sent'], 0)
        self.assertFalse(received['ledger_transfer_performed'])
        self.assertFalse(received['pending_consumed'])
        self.assertEqual(received['effect_entitlement'], 'NONE')
        self.assertEqual(received['CAP_D_assignment'], 'UNASSIGNED')
        self.assertEqual(received['native_child_start_state'], 'UNPROVED')
        self.assertEqual(len(received['missing_owner_operands']), 5)
        self.assertIn(received['current_route']['status'],
                      ('STRICT_CURRENT_ROUTE_READ_REFUSED', 'CURRENT_REQUIRED_OPEN_OBSERVED_D_RELATION_UNPROVED'))
        self.assertEqual(self.cap.P.state_path(self.cap.store, self.cap.session).read_bytes(), before)
        self.retain_evidence('post-d-preflight.json', F.canonical(received))

    def check_post_d_preflight_refuses_changed_actual_publication_predecessor(self):
        self.assertTrue(self.maintenance_prefix, 'Post-D check requires the separate actual maintenance composition.')
        self.published_and_rebound_preflight()
        ref = 'refs/implementaudit/typed-pair-publications/' + F.CONTROLLER + '/G0002'
        old = self.subject.ref(ref)
        record = json.loads(self.subject.git('cat-file', 'blob', old))
        record['predecessor']['reference'] = record['predecessor']['reference'].replace('G0001', 'G0002')
        changed = F.command(['git', 'hash-object', '-w', '--stdin'], self.subject.repo, data=F.canonical(record))
        self.assertEqual(changed.returncode, 0, changed.stderr.decode())
        self.subject.git('update-ref', ref, changed.stdout.decode().strip(), old)
        before = self.cap.P.state_path(self.cap.store, self.cap.session).read_bytes()
        with self.inside(), self.assertRaisesRegex(ValueError, 'POST_D_NOT_EXACT_R0_TO_TYPED_R1'):
            self.maintenance('post-d-preflight')
        self.assertEqual(self.cap.P.state_path(self.cap.store, self.cap.session).read_bytes(), before)


if __name__ == '__main__':
    methods = ('test_caller_placed_matching_derived_file_refuses_before_first_owner_write',
        'test_changed_retained_capture_after_prepare_refuses_before_intent_or_run_file_effect',
        'test_foreign_selected_store_owner_refuses_before_publication',
        'test_partial_publication_recovers_from_retained_blobs_after_source_store_retirement',
        'test_public_cli_derives_publishes_and_cold_reads_all_seven_exact_artifacts')
    explicit = any(arg.startswith('NativeCheckpointPublication.') for arg in REST)
    if not OPTIONS.isolated_child and not explicit:
        assert set(unittest.defaultTestLoader.getTestCaseNames(NativeCheckpointPublication)) == set(methods)
        failed = 0
        for method in methods:
            argv = [sys.executable, '-B', str(Path(__file__).resolve()), '--repo-root', str(ROOT), '--isolated-child']
            if OPTIONS.evidence_directory is not None:
                argv += ['--evidence-directory', str(OPTIONS.evidence_directory)]
            result = subprocess.run([*argv, 'NativeCheckpointPublication.' + method, '-v'], check=False)
            failed += result.returncode != 0
        print(json.dumps({'scope': 'FIVE_FRESH_PROCESSES_NO_PEAK_SUBTRACTION',
                          'methods': len(methods), 'failed_processes': failed}, sort_keys=True), flush=True)
        raise SystemExit(1 if failed else 0)
    unittest.main(argv=[sys.argv[0], *REST], verbosity=2)
