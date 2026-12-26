#!/usr/bin/env python3
"""Constructed checkpoint -> pure material -> typed protected cold-read controls.

No native observations, model dispatch or governor/delegation authority occur.
The complete HSB/CAP constructed capture is reused; all seven exact artifacts
then pass through actual paired-frame rendering, owner maps and CHP consumers.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
try:
    import resource
except ImportError:
    resource = None
import sys
import time
import unittest

sys.dont_write_bytecode = True
parser = argparse.ArgumentParser(add_help=False)
parser.add_argument('--repo-root', required=True, type=Path)
parser.add_argument('--pending-source', required=True, type=Path)
parser.add_argument('--projection', required=True, type=Path)
parser.add_argument('--typed-source', required=True, type=Path)
args, rest = parser.parse_known_args()
REPO = args.repo_root.resolve(strict=True)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


previous = sys.argv
sys.argv = [sys.argv[0], '--repo-root', str(REPO), '--pending-source', str(args.pending_source.resolve())]
try:
    CAP = load('_checkpoint_capture_fixture', Path(__file__).with_name('test_native_checkpoint_retention.py'))
finally:
    sys.argv = previous
F = load('_checkpoint_paired_frame_fixture', REPO / 'fixtures/canonical-state-rotation/protected_projection_v2_test.py')
M = load('_checkpoint_pure_projection', args.projection)
T = load('_checkpoint_pure_typed', args.typed_source)
CWG = load('_checkpoint_pure_compiler', REPO / 'skills/implementaudit/scripts/compile-work-graph.py')
TF = load('_checkpoint_existing_typed_fixtures', REPO / 'fixtures/canonical-state-rotation/typed_publication_test.py')


class NativeCheckpointProjection(unittest.TestCase):
    def setUp(self):
        self.capture = CAP.NativeCheckpointComposition('test_real_store_full_capture_and_frozen_receiving_preserve_all_pending')
        self.capture.setUp()
        self.addCleanup(self.capture.doCleanups)
        self.capture.through(extra_pending=True)
        self.checkpoints = {stage: self.capture.path(stage).read_bytes() for stage in ('W0', 'K1', 'K2', 'K3')}
        self.material = M._v2_checkpoint_material(self.checkpoints)

    def pair(self, material=None, reference=None, run_root_identity=None):
        bodies = F.fixture_bodies()
        bodies = json.loads(json.dumps(bodies).replace('r0039-fixture', self.capture.args.controller_id))
        bodies['STATE']['payload']['identity']['value']['claim_id'] = self.capture.args.claim_id
        bodies['STATE']['payload']['identity']['value']['run_root_identity'] = (self.capture.run.relative_to(self.capture.repo).as_posix()
            if run_root_identity is None else run_root_identity)
        texts = json.loads(F.FIXTURE.read_text())['artifact_texts']
        material = self.material if material is None else material
        ids = {}
        for name, raw in material.items():
            identifier, path = M.NATIVE_CHECKPOINT_FILES[name]
            ids[name] = identifier
            bodies['STATE']['artifact_refs'].append({'artifact_id': identifier, 'owner': 'R0033/continuity',
                'role': 'EVIDENCE', 'locator': path, 'object_format': 'sha1'})
            bodies['STATE']['payload']['runtime_artifacts']['value'].append(identifier)
            texts[identifier] = raw.decode('utf-8')
        bodies['STATE']['payload']['native_episode'] = {'owner': 'R0033/continuity', 'value': reference or {
            'schema_version': M.NATIVE_CHECKPOINT_PROFILE, 'artifacts': ids,
            'contract_sha256': M.NATIVE_CHECKPOINT_WRITER_SHA256}}
        return F.fixture_pair(bodies, texts)

    def parse(self, material=None, reference=None):
        state, road, owners, artifacts = self.pair(material, reference)
        return M.parse_canonical_pair_v2(state, road, owner_map=owners, artifacts=artifacts)

    def test_complete_capture_to_protected_cold_read_keeps_seven_artifacts_and_unproved_floor(self):
        started = time.monotonic()
        parsed = self.parse()
        native = parsed['protected_manifest']['PRESERVED_PAYLOAD']['native_episode']
        self.assertEqual(set(native['values']), set(M.NATIVE_CHECKPOINT_FILES))
        self.assertEqual(native['authority_ceiling'], 'NONE')
        self.assertEqual(native['governor_context_evidence'], 'UNPROVED')
        self.assertEqual(native['delegated_cause'], 'UNPROVED')
        self.assertEqual(native['values']['export'], self.capture.export)
        self.assertEqual(native['values']['capture']['original_W0_source_cutoff'], json.loads(self.checkpoints['W0'])['source_cutoff'])
        self.assertEqual(native['values']['facts']['source_state_sha256'], json.loads(self.checkpoints['K3'])['source_state_sha256'])
        self.assertEqual(native['values']['capture']['original13520_14114_credit'], False)
        self.assertTrue(all(len(raw) <= 1024 * 1024 for raw in self.material.values()))
        # The registered source/custody descriptors and exact pending owner state
        # are retained. Full native rollout bytes are never copied as an artifact.
        for raw in self.material.values():
            self.assertNotIn(b'constructed compaction C', raw)
            self.assertNotIn(b'constructed compaction D', raw)
        print(json.dumps({'scope': 'CONSTRUCTED_CAP_TO_PURE_COLD_READ_NO_NATIVE_CREDIT',
            'artifact_bytes': {name: len(raw) for name, raw in self.material.items()},
            'artifact_total_bytes': sum(map(len, self.material.values())),
            'protected_leaf_count': native['protected_leaf_count'],
            'consumer_seconds': time.monotonic() - started,
            'process_peak_rss_kib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss if resource is not None else None}, sort_keys=True))

    def test_derivation_is_deterministic_and_preserves_original_receipt_bytes(self):
        self.assertEqual(M._v2_checkpoint_material(self.checkpoints), self.material)
        self.assertEqual({stage: self.material[stage] for stage in self.checkpoints}, self.checkpoints)

    def compact_reference(self):
        return {'schema_version': M.NATIVE_CHECKPOINT_COMPACT_PROFILE,
                'contract_sha256': M.NATIVE_CHECKPOINT_WRITER_SHA256}

    def test_compact_profile_preserves_legacy_native_values_and_saves_exactly_192_frame_bytes(self):
        legacy = self.pair()
        compact = self.pair(reference=self.compact_reference())
        self.assertEqual(len(legacy[0]) - len(compact[0]), 192)
        self.assertEqual(legacy[1], compact[1])
        old = self.parse()['protected_manifest']['PRESERVED_PAYLOAD']['native_episode']
        new = self.parse(reference=self.compact_reference())['protected_manifest']['PRESERVED_PAYLOAD']['native_episode']
        self.assertEqual(old['profile'], M.NATIVE_CHECKPOINT_PROFILE)
        self.assertEqual(new['profile'], M.NATIVE_CHECKPOINT_COMPACT_PROFILE)
        self.assertEqual({key: value for key, value in old.items() if key != 'profile'},
                         {key: value for key, value in new.items() if key != 'profile'})
        self.assertEqual(old['protected_leaf_count'], new['protected_leaf_count'])

    def test_compact_profile_requires_each_of_the_seven_fixed_artifacts(self):
        state, road, owners, artifacts = self.pair(reference=self.compact_reference())
        for name, (identifier, _) in M.NATIVE_CHECKPOINT_FILES.items():
            changed = dict(artifacts)
            del changed[identifier]
            with self.subTest(artifact=name), self.assertRaises(M.ProjectionV2Error):
                M.parse_canonical_pair_v2(state, road, owner_map=owners, artifacts=changed)

    def test_compact_profile_refuses_relabelled_fixed_identity_even_with_complete_owner_map(self):
        state, road, _, artifacts = self.pair(reference=self.compact_reference())
        bodies = {role: json.loads(raw.split(b'\n')[16]) for role, raw in [('STATE', state), ('ROADMAP', road)]}
        original = M.NATIVE_CHECKPOINT_FILES['W0'][0]
        alias = 'caller-native-w0-alias'
        row = next(row for row in bodies['STATE']['artifact_refs'] if row['artifact_id'] == original)
        row['artifact_id'] = alias
        values = bodies['STATE']['payload']['runtime_artifacts']['value']
        values[values.index(original)] = alias
        texts = {key: value.decode() for key, value in artifacts.items()}
        texts[alias] = texts.pop(original)
        state, road, owners, artifacts = F.fixture_pair(bodies, texts)
        with self.assertRaisesRegex(M.ProjectionV2Error, 'unentitled native checkpoint'):
            M.parse_canonical_pair_v2(state, road, owner_map=owners, artifacts=artifacts)

    def test_compact_profile_cannot_override_the_fixed_map_or_remove_legacy_required_fields(self):
        compact = self.compact_reference()
        identities = {name: row[0] for name, row in M.NATIVE_CHECKPOINT_FILES.items()}
        for reference in ({**compact, 'artifacts': identities},
                          {**compact, 'contract_sha256': 'f' * 64},
                          {**compact, 'schema_version': M.NATIVE_CHECKPOINT_PROFILE}):
            with self.subTest(reference=reference), self.assertRaises(M.ProjectionV2Error):
                self.parse(reference=reference)

    def test_cold_reader_refuses_foreign_canonical_run_roots(self):
        for root in ('.IMPLEMENTAUDIT/runs/unrelated', 'runs/constructed-sibling', '../runs/constructed'):
            state, road, owners, artifacts = self.pair(run_root_identity=root)
            with self.subTest(root=root), self.assertRaisesRegex(M.ProjectionV2Error, 'another canonical owner'):
                M.parse_canonical_pair_v2(state, road, owner_map=owners, artifacts=artifacts)

    def test_each_original_checkpoint_is_indispensable(self):
        for stage in self.checkpoints:
            changed = dict(self.checkpoints)
            del changed[stage]
            with self.subTest(stage=stage), self.assertRaises(M.ProjectionV2Error):
                M._v2_checkpoint_material(changed)

    def test_one_mib_per_typed_file_cap_is_unchanged(self):
        changed = dict(self.checkpoints)
        changed['W0'] = b'x' * (1024 * 1024 + 1)
        with self.assertRaisesRegex(M.ProjectionV2Error, 'file byte bound'):
            M._v2_checkpoint_material(changed)
        self.assertEqual(self.capture.P.NATIVE_CHECKPOINT_MAX_V1, 2 * 1024 * 1024)
        self.assertEqual(T.MAX_FACTS_BYTES, 1024 * 1024)
        self.assertEqual(T.MAX_FRAME_BYTES, 16 * 1024 * 1024)

    def test_caller_derived_material_mutation_refuses_even_with_new_owner_map(self):
        for name in ('export', 'capture', 'facts'):
            changed = dict(self.material)
            value = json.loads(changed[name])
            value['authority_ceiling'] = 'GRANTED_BY_CALLER'
            changed[name] = F.canonical(value)
            with self.subTest(name=name), self.assertRaises(M.ProjectionV2Error):
                self.parse(changed)

    def test_unentitled_artifact_role_refuses(self):
        state, road, owners, artifacts = self.pair()
        bodies = {role: json.loads(raw.split(b'\n')[16]) for role, raw in [('STATE', state), ('ROADMAP', road)]}
        row = next(row for row in bodies['STATE']['artifact_refs'] if row['artifact_id'] == M.NATIVE_CHECKPOINT_FILES['W0'][0])
        row['owner'] = 'STATE.md'
        rebuilt = F.render_pair(bodies)
        owners = F.build_owner_map(bodies, rebuilt, artifacts)
        # Receipt binding changes when the pair is changed, so regenerate it too.
        texts = {key: value.decode() for key, value in artifacts.items()}
        state, road, owners, artifacts = F.fixture_pair(bodies, texts)
        with self.assertRaisesRegex(M.ProjectionV2Error, 'unentitled native checkpoint'):
            M.parse_canonical_pair_v2(state, road, owner_map=owners, artifacts=artifacts)

    def test_unknown_or_stripped_checkpoint_profile_refuses(self):
        ids = {name: M.NATIVE_CHECKPOINT_FILES[name][0] for name in M.NATIVE_CHECKPOINT_FILES}
        cases = [{'schema_version': 'implementaudit.protected-native-episode-reference.v1', 'artifacts': ids,
                  'contract_sha256': M.NATIVE_CHECKPOINT_WRITER_SHA256},
                 {'schema_version': M.NATIVE_CHECKPOINT_PROFILE, 'artifacts': ids,
                  'contract_sha256': 'f' * 64}]
        for reference in cases:
            with self.subTest(reference=reference['schema_version']), self.assertRaises(M.ProjectionV2Error):
                self.parse(reference=reference)

    def test_writer_pin_cannot_be_self_selected_by_retained_record(self):
        changed = dict(self.checkpoints)
        record = json.loads(changed['K3'])
        key = next(key for key in record['code_pins'] if key.endswith('compaction-audit-pending.py'))
        record['code_pins'][key] = 'f' * 64
        record['checkpoint_digest'] = F.sha(F.canonical({k: v for k, v in record.items() if k != 'checkpoint_digest'}))
        changed['K3'] = (json.dumps(record, indent=2, sort_keys=True) + '\n').encode()
        with self.assertRaisesRegex(M.ProjectionV2Error, 'writer was not independently admitted'):
            M._v2_checkpoint_material(changed)

    def test_facts_allow_only_update_derive_intent_not_caller_native_objects(self):
        initial = TF.initial_facts(native_episode='DERIVE')
        with self.assertRaises(T.TypedPairRefusal):
            T.parse_facts(TF.raw_facts(initial), CWG)
        facts = {'schema': T.FACTS_SCHEMA, 'kind': 'UPDATE', 'controller': 'typed-run',
                 'expected': {'claim_id': 'e' * 32, 'run_root_identity': '.IMPLEMENTAUDIT/runs/fixture',
                    'head': 'a' * 40, 'tree': 'b' * 40, 'controller_oid': 'c' * 40,
                    'predecessor_receipt': 'refs/implementaudit/continuity-receipts/typed-run/G0001@' + 'd' * 40,
                    'invalidation_oid': 'e' * 40, 'target_epoch': 'G0002', 'boundary': 'handoff-resume'},
                 'changes': [], 'work_graph': 'UNCHANGED', 'evidence': 'UNCHANGED', 'native_episode': 'DERIVE'}
        self.assertEqual(T.parse_facts(TF.raw_facts(facts), CWG)['native_episode'], 'DERIVE')
        for value in ({'export': {}}, 'caller-record.json', True, None):
            changed = dict(facts, native_episode=value)
            with self.subTest(value=value), self.assertRaises(T.TypedPairRefusal):
                T.parse_facts(TF.raw_facts(changed), CWG)
        for name, (identifier, path) in M.NATIVE_CHECKPOINT_FILES.items():
            changed = dict(facts, evidence=[{'op': 'add', 'artifact_id': identifier,
                'owner': 'R0033/continuity', 'locator': path, 'sha256': 'a' * 64}])
            with self.subTest(name=name), self.assertRaises(T.TypedPairRefusal):
                T.parse_facts(TF.raw_facts(changed), CWG)


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0], *rest], verbosity=2)
