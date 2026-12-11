#!/usr/bin/env python3
"""Actual Linux owner controls for columns-v1 and grouped archive selection.

Construction is confined to disposable Git subjects, typed facts, native-boundary
stimuli and the existing configured-C02 issuer fixture. No native execution,
governor authorization or acceptance evidence is supplied by this bank.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import resource
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
OUT = None
SCOPE = 'ACTUAL_ENCODING_OWNERS_CONSTRUCTED_SUBJECTS_NO_NATIVE_ENTITLEMENT'
METHODS = (
    'test_actual_typed_initial_update_and_model_reads',
    'test_initial_only_selection_and_closing_pre_pointer_drift',
    'test_actual_owner_map_bytes_bound_parse_derive_and_equivalence',
    'test_paired_reader_uses_exact_source_and_compact_intake',
    'test_compact_actual_first_rotation_and_selective_archive_read',
    'test_keyed_owner_opt_in_and_rebound_null_archive_refusal',
    'test_compact_actual_recovery_after_pointer_cas',
    'test_compact_actual_native_resume_and_exact_model_selectors',
    'test_compact_actual_configured_c02_fresh_transition',
    'test_compact_and_grouped_cheap_path_refuse_downgrade_without_owner_map',
)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                      allow_nan=False).encode()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def modules():
    fixture = ROOT / 'fixtures/canonical-state-rotation'
    if str(fixture) not in sys.path:
        sys.path.insert(0, str(fixture))
    import columns_v1_test as codec
    import claim_transaction_test as transactions
    return codec, transactions


def physical_snapshot(subject):
    refs = subject.git('for-each-ref', '--format=%(refname) %(objectname)')
    run = subject.run if hasattr(subject, 'run') else subject.run_root
    files = {path.relative_to(run).as_posix(): {'bytes': path.stat().st_size,
             'sha256': digest(path.read_bytes()), 'mode': path.stat().st_mode & 0o777}
             for path in sorted(run.rglob('*')) if path.is_file()}
    objects = subject.git('cat-file', '--batch-all-objects', '--batch-check=%(objectname) %(objecttype) %(objectsize)')
    return {'refs': refs, 'run_files': files, 'objects': objects}


class CompactOwnerMixin:
    def configure_constructed_bodies(self, bodies, artifact_texts):
        for body in bodies.values():
            body['protected_row_encoding'] = 'columns-v1'
        typed = self.owner._load_typed_pair_module()
        projection = self.owner.projection_helper()._hot_projection_module
        # This existing fixture hook supplies source facts; actual CTP renders
        # the wire and the independent fixture binds semantic owner-map leaves.
        self.factory.render_pair = lambda value: typed.render_frames(value, projection)

    def compact_join(self, joined):
        for role in ('state', 'roadmap'):
            body = json.loads(joined[role + '_bytes'].split(b'\n')[16])
            self.assertEqual(body['protected_row_encoding'], 'columns-v1')
            self.assertEqual(body['schema_version'], 'implementaudit.canonical-pair.v3')
            self.assertTrue(any(row.get('schema_version') == 'implementaudit.typed-archive-group.v1'
                                for row in body['archive_pointers']))


class ProtectedRowOwners(unittest.TestCase, CompactOwnerMixin):
    def setUp(self):
        self.details = {'scope': SCOPE, 'native_events': 'CONSTRUCTED_FIXTURE_STIMULI',
                        'authentic_native_qualification': False}

    def tearDown(self):
        if OUT is not None:
            (OUT / (self._testMethodName + '.json')).write_bytes(canonical(self.details) + b'\n')

    def actual_typed(self):
        modules()
        import typed_publication_test as typed_tests
        self.typed_tests = typed_tests
        self.subject = typed_tests.TypedRepo(self)
        self.addCleanup(self.subject.close)
        return self.subject

    def actual_rotation(self, compact=True):
        _, transactions = modules()
        if compact:
            transactions.RealHelperIntegration.setUp(self)
        else:
            with mock.patch.object(self, 'configure_constructed_bodies', lambda *_: None):
                transactions.RealHelperIntegration.setUp(self)
        self.transactions = transactions
        return self.fixture

    def rotate(self, profile=None):
        return self.owner.run_canonical_rotation_v1(self.context, self.owner_map,
            self.helper.calibration_contract_v1(), archive_profile=profile)

    def body(self, role):
        module = modules()[0].MODULE
        pair = [(self.subject.run / (name + '.md')).read_bytes() for name in ('STATE', 'ROADMAP')]
        _, bodies, payload = module._v2_wire_pair(*pair, module.PROTECTED_EXPANSION_LIMIT)
        return dict(bodies[role], payload=payload[role])

    def test_actual_typed_initial_update_and_model_reads(self):
        s = self.actual_typed()
        path, output, prepared, first = s.publish_initial(s.initial_facts(protected_row_encoding='columns-v1'))
        self.assertEqual(first['status'], 'PUBLISHED')
        keyed_values = copy.deepcopy(s.groups())
        snapshots = []
        for stage in ('INITIAL', 'UPDATE'):
            wire = {role: (s.run / (role + '.md')).read_bytes() for role in ('STATE', 'ROADMAP')}
            before = physical_snapshot(s)
            for role in ('STATE', 'ROADMAP'):
                raw = s.claim('--read-canonical-state', self.typed_tests.CONTROLLER, '--role', role)
                self.assertEqual((raw.returncode, raw.stdout), (0, wire[role]), raw.stderr.decode())
                view = s.claim('--read-canonical-state', self.typed_tests.CONTROLLER, '--role', role, '--model-view')
                self.assertEqual(view.returncode, 0, view.stderr.decode())
                value = json.loads(view.stdout)
                self.assertEqual(view.stdout, canonical(value) + b'\n')
                self.assertEqual(value['schema'], 'implementaudit.canonical-model-view.v1')
                self.assertEqual(value['authority_ceiling'], 'NO_CURRENTNESS_AUTHORITY')
                self.assertEqual(value['source_sha256'], digest(wire[role]))
                self.assertEqual(value['body']['protected_row_encoding'], 'columns-v1')
                if role == 'STATE':
                    rows = value['body']['payload']['instructions']['value']
                    self.assertIn('status', rows[0])
                    self.assertIsInstance(rows[1][rows[0].index('status')], str)
            read = s.work / ('model-snapshot-' + stage)
            read.mkdir()
            argv = [sys.executable, '-B', s.scripts / 'read-canonical-pair.py', '--run-root', s.run,
                    '--output', read, '--native-guards']
            for suffix in ([], ['--verify-current']):
                result = self.typed_tests.command(argv + suffix, s.repo)
                self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertEqual({role: (read / (role + '.md')).read_bytes() for role in wire}, wire)
            self.assertEqual(physical_snapshot(s), before)
            snapshots.append({'stage': stage, 'pair': {role: digest(raw) for role, raw in wire.items()}})
            if stage == 'INITIAL':
                invalidation = s.claim('--invalidate-continuity', self.typed_tests.CONTROLLER,
                    '--boundary', 'manual-resume', '--event', 'constructed-columns-update')
                self.assertEqual(invalidation.returncode, 0, invalidation.stderr.decode())
                facts = self.typed_tests.UpdateHelpers.update_facts(self)
                self.assertNotIn('protected_row_encoding', facts)
                path, output, prepared = s.prepared(facts)
                published = s.publish(path, prepared['manifest_sha256'])
                self.assertEqual(published.returncode, 0, published.stderr.decode())
        owner = s.owner()
        rows, loaded = owner._typed_closure({'compiler_sha256': s.admission['selection']['sha256']}, owner.projection_helper())
        for name in ('canonical_typed_pair.py', 'compile-work-graph.py'):
            selected = [row for row in rows if Path(row['path']) == s.scripts / name]
            self.assertEqual(len(selected), 1)
            self.assertEqual(selected[0]['sha256'], loaded[name])
        self.details.update(actual_publication=snapshots, full_typed_closure=rows,
                            original_group_population=sorted(keyed_values['STATE']))

    def test_initial_only_selection_and_closing_pre_pointer_drift(self):
        s = self.actual_typed()
        before = physical_snapshot(s)
        for value in (None, False, 'columns-v2'):
            _, _, result = s.prepare(s.initial_facts(protected_row_encoding=value))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'UNKNOWN_PROTECTED_ROW_ENCODING', result.stderr)
            self.assertEqual(physical_snapshot(s), before)
        s.publish_initial(s.initial_facts(protected_row_encoding='columns-v1'))
        owner = s.owner()
        with contextlib.chdir(s.repo):
            context = owner.discover(self.typed_tests.CONTROLLER)
            path = s.run / 'ROADMAP.md'
            saved = path.read_bytes()
            original = owner._model_component_v1
            calls = []
            def change_after_render(*args):
                value = original(*args)
                path.write_bytes(saved + b'\n')
                calls.append('actual paired source changed inside the existing closing interval')
                return value
            try:
                with mock.patch.object(owner, '_model_component_v1', side_effect=change_after_render):
                    with self.assertRaises(owner.RotationError) as caught:
                        owner.read_component(context, 'STATE', model_view=True)
                self.assertTrue(calls)
                self.details['closing_refusal'] = str(caught.exception)
            finally:
                path.write_bytes(saved)
            self.assertEqual(owner.read_component(context, 'ROADMAP'), saved)
        invalidation = s.claim('--invalidate-continuity', self.typed_tests.CONTROLLER,
            '--boundary', 'manual-resume', '--event', 'constructed-profile-override')
        self.assertEqual(invalidation.returncode, 0, invalidation.stderr.decode())
        facts = self.typed_tests.UpdateHelpers.update_facts(self, protected_row_encoding='columns-v1')
        before = physical_snapshot(s)
        _, _, result = s.prepare(facts)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'PROTECTED_ROW_ENCODING_DOWNGRADE', result.stderr)
        self.assertEqual(physical_snapshot(s), before)
        self.details['update_override_refusal'] = result.stderr.decode()

    def test_actual_owner_map_bytes_bound_parse_derive_and_equivalence(self):
        codec, _ = modules()
        helper = load('encoding_budget_rotation', ROOT / 'skills/implementaudit/scripts/rotate-canonical-state.py')
        keyed = copy.deepcopy(codec.GOLD['cases']['full']['keyed_bodies'])
        pair = codec.make_pair(codec.oracle_encode(keyed), keyed)
        state, roadmap, rows, artifacts = pair
        base = canonical({'schema': 'implementaudit.rotation-owner-map.v2', 'owner_map': rows}) + b'\n'
        charge = codec.GOLD['cases']['full']['expansion_charge']
        padding = helper._hot_projection_module.PROTECTED_EXPANSION_LIMIT - sum(map(len, artifacts.values())) - charge - len(base)
        self.assertGreater(padding, 0)
        accepted = []
        for delta in (-1, 0, 1):
            owner_raw = base + b' ' * (padding + delta)
            limit = helper._protected_expansion_limit_v1(owner_raw, artifacts)
            self.assertEqual(limit, charge - delta)
            if delta <= 0:
                parsed = helper._parse(state, roadmap, rows, artifacts, expansion_limit=limit)
                self.assertEqual(parsed['payload'], {role: keyed[role]['payload'] for role in keyed})
                accepted.append({'actual_owner_bytes': len(owner_raw), 'residual': limit, 'map_sha256': digest(owner_raw)})
            else:
                with mock.patch.object(helper._hot_projection_module, '_v2_clone',
                                       side_effect=AssertionError('expanded before aggregate bound')):
                    with self.assertRaisesRegex(helper.RotationError, 'PROTECTED_EXPANSION_BOUND'):
                        helper._parse(state, roadmap, rows, artifacts, expansion_limit=limit)
        pointers = codec.oracle_pointers({'STATE': state, 'ROADMAP': roadmap})
        observed = []
        original = helper._hot_projection_module._v2_revalidate
        def exact_revalidation(preimage, expansion_limit=helper._hot_projection_module.PROTECTED_EXPANSION_LIMIT):
            observed.append(expansion_limit)
            return original(preimage, expansion_limit)
        with mock.patch.object(helper._hot_projection_module, '_v2_revalidate', side_effect=exact_revalidation):
            candidate = helper._derive(parsed, None, pointers, limits=(100000, 100000), profile='group-v1',
                                        expansion_limit=charge)
        self.assertEqual(observed, [charge, charge])
        self.assertEqual(candidate['payload'], parsed['payload'])
        with self.assertRaisesRegex(helper.RotationError, 'PROTECTED_EXPANSION_BOUND'):
            helper._derive(parsed, None, pointers, limits=(100000, 100000), profile='group-v1', expansion_limit=charge - 1)
        self.details.update(actual_noncanonical_owner_charge=accepted, independent_wire_charge=charge,
                            derivation_and_equivalence_limits=observed)

    def test_paired_reader_uses_exact_source_and_compact_intake(self):
        codec, _ = modules()
        with tempfile.TemporaryDirectory(prefix='columns-reader-') as temporary:
            scripts = Path(temporary)
            for name in ('canonical_hot_projection.py', 'canonical_custody.py', 'read-canonical-pair.py'):
                shutil.copy2(ROOT / 'skills/implementaudit/scripts' / name, scripts / name)
            reader = load('encoding_paired_reader', scripts / 'read-canonical-pair.py')
            bodies = codec.F.native_profile_bodies()
            wire = codec.oracle_encode(bodies)
            raw = codec.F.render_pair(wire)
            pair = {role + '.md': value for role, value in raw.items()}
            reader.guard_profiles(pair)
            path = scripts / 'canonical_hot_projection.py'
            saved = path.read_bytes()
            path.write_bytes(saved.replace(b'from __future__', b'#rom __future__', 1))
            with self.assertRaisesRegex(reader.ReaderError, 'source identity mismatch'):
                reader.guard_profiles(pair)
            path.write_bytes(saved)
            malformed = copy.deepcopy(wire)
            malformed['ROADMAP'].pop('protected_row_encoding')
            with self.assertRaisesRegex(reader.ReaderError, 'MIXED_PROTECTED_ROW_ENCODING'):
                reader.guard_profiles({role + '.md': value for role, value in codec.F.render_pair(malformed).items()})
            path.unlink()
            os.symlink(ROOT / 'skills/implementaudit/scripts/canonical_hot_projection.py', path)
            with self.assertRaises((OSError, reader.ReaderError)):
                reader.guard_profiles(pair)
            self.details['reader_controls'] = ['actual shared paired intake', 'changed admitted code after cached load',
                                               'mixed profile', 'source alias rejected without following']

    def test_compact_actual_first_rotation_and_selective_archive_read(self):
        self.actual_rotation()
        before = physical_snapshot(self.fixture)
        with self.assertRaisesRegex(self.helper.RotationError, 'compact predecessor requires group-v1'):
            self.rotate('pointer-v2')
        self.assertEqual(physical_snapshot(self.fixture), before)
        result = self.rotate()
        self.assertEqual(result['status'], 'ROTATED')
        joined = self.owner.require_current_generation_join_v1(self.context)
        self.compact_join(joined)
        group = json.loads(joined['state_bytes'].split(b'\n')[16])['archive_pointers'][-1]
        selected = self.helper.resolve_typed_archive_group_member_v1(self.fixture.repo, group, 'STATE', '')
        self.assertEqual(selected['bytes'], self.original_pair['STATE'])
        self.assertEqual(selected['authority_ceiling'], 'ARCHIVED_ONLY_HISTORY')
        with self.assertRaises(self.helper.RotationError):
            self.helper.resolve_typed_archive_group_member_v1(self.fixture.repo, group, 'STATE', '/payload/instructions/value/0')
        stable = physical_snapshot(self.fixture)
        for changed in (dict(group, archive_manifest_oid='f' * 40),
                        dict(group, archive_manifest_sha256='f' * 64),
                        dict(group, record_count=group['record_count'] + 1),
                        dict(group, authority='CURRENT')):
            with self.assertRaises(self.helper.RotationError):
                self.helper.resolve_typed_archive_group_member_v1(self.fixture.repo, changed, 'STATE', '')
            self.assertEqual(physical_snapshot(self.fixture), stable)
        for role in ('STATE', 'ROADMAP'):
            read = self.fixture.claim('--read-canonical-state', self.transactions.CONTROLLER, '--role', role,
                '--expected-pointer', result['pointer_token'], '--model-view')
            self.assertEqual(read.returncode, 0, read.stderr.decode())
            self.assertEqual(json.loads(read.stdout)['source_sha256'], digest(joined[role.lower() + '_bytes']))
        self.assertEqual(physical_snapshot(self.fixture), stable)
        self.details.update(actual_rotation=result, verified_group=group,
                            snapshot_cutoff='current JOIN completed before pure model rendering')

    def test_keyed_owner_opt_in_and_rebound_null_archive_refusal(self):
        self.actual_rotation(compact=False)
        result = self.rotate('group-v1')
        joined = self.owner.require_current_generation_join_v1(self.context)
        manifest = joined['archive_manifest']
        self.assertEqual(manifest['hot_archive_representation'], self.helper.GROUP_REPRESENTATION)
        ref = self.helper._identity(self.transactions.CONTROLLER, 'G0002')
        old = self.owner.read_ref(self.fixture.repo, ref)
        rebound = dict(manifest, hot_archive_representation=None)
        raw = self.helper.canonical_bytes(rebound)
        oid = self.fixture.blob(raw)
        self.fixture.git('update-ref', ref, oid, old)
        before = physical_snapshot(self.fixture)
        try:
            with self.assertRaisesRegex(self.helper.RotationError, 'unknown hot archive representation'):
                self.helper.verify_canonical_archive(self.fixture.repo, self.transactions.CONTROLLER, ref, digest(raw))
            self.assertEqual(physical_snapshot(self.fixture), before)
        finally:
            self.fixture.git('update-ref', ref, old, oid)
        self.assertEqual(self.owner.require_current_generation_join_v1(self.context)['receipt_token'], result['receipt_token'])
        self.details.update(actual_keyed_group_opt_in=result, rebound_null_archive={'ref': ref, 'oid': oid,
                            'sha256': digest(raw), 'predecessor_profile': 'keyed canonical-pair.v2'})

    def test_compact_actual_recovery_after_pointer_cas(self):
        self.actual_rotation()
        self.transactions.RealHelperIntegration.test_real_helper_recovers_a_failed_epoch_without_a_fake_receipt(self)
        joined = self.owner.require_current_generation_join_v1(self.context)
        self.compact_join(joined)
        read = self.fixture.claim('--read-canonical-state', self.transactions.CONTROLLER, '--role', 'STATE',
                                 '--expected-pointer', self.context['pointer_ref'] + '@' + joined['pointer_oid'])
        self.assertEqual((read.returncode, read.stdout), (0, joined['state_bytes']), read.stderr.decode())
        self.details.update(actual_recovery_receipt=joined['receipt_token'], actual_epoch=joined['pointer']['continuity_epoch'])

    def test_compact_actual_native_resume_and_exact_model_selectors(self):
        self.actual_rotation()
        result = self.rotate()
        before = self.owner.require_current_generation_join_v1(self.context)
        invalidation = self.fixture.claim('--invalidate-continuity', self.transactions.CONTROLLER,
            '--boundary', 'host-reported-compaction', '--event', 'constructed-columns-resume')
        self.assertEqual(invalidation.returncode, 0, invalidation.stderr.decode())
        token = invalidation.stdout.decode().strip()
        source = self.fixture.claim('--resolve-resume-generation', self.transactions.CONTROLLER)
        self.assertEqual(source.returncode, 0, source.stderr.decode())
        self.assertEqual(json.loads(source.stdout)['status'], 'PRE_RESUME_EVIDENCE')
        unchanged = physical_snapshot(self.fixture)
        args = ['--expected-pointer', result['pointer_token'], '--expected-invalidation', token]
        for role in ('STATE', 'ROADMAP'):
            read = self.fixture.claim('--read-resume-state', self.transactions.CONTROLLER, '--role', role, *args, '--model-view')
            self.assertEqual(read.returncode, 0, read.stderr.decode())
            self.assertEqual(json.loads(read.stdout)['source_sha256'], digest(before[role.lower() + '_bytes']))
        refused = self.fixture.claim('--read-resume-state', self.transactions.CONTROLLER, '--role', 'STATE',
            '--expected-pointer', result['pointer_token'], '--expected-invalidation', token[:-40] + 'f' * 40, '--model-view')
        self.assertNotEqual(refused.returncode, 0)
        self.assertEqual(physical_snapshot(self.fixture), unchanged)
        resumed = self.fixture.claim('--resume-controller', self.transactions.CONTROLLER,
            '--boundary', 'host-reported-compaction', '--epoch', 'G0003', *args)
        self.assertEqual(resumed.returncode, 0, resumed.stderr.decode())
        joined = self.owner.require_current_generation_join_v1(self.context)
        self.compact_join(joined)
        self.assertEqual(joined['protected_manifest']['PRESERVED_PAYLOAD']['payload'],
                         before['protected_manifest']['PRESERVED_PAYLOAD']['payload'])
        self.details.update(actual_resume_receipt=joined['receipt_token'], prior_evidence_status='PRE_RESUME_EVIDENCE',
                            snapshot_cutoff='bound resume owner completed before pure model rendering')

    def test_compact_actual_configured_c02_fresh_transition(self):
        _, transactions = modules()
        import c02_publication_test as corrections
        class Case(CompactOwnerMixin, corrections.ConfiguredIssuerPublication):
            pass
        case = Case('test_configured_reader_materializes_append_and_distinct_fresh_transition')
        try:
            case.setUp()
            case.test_configured_reader_materializes_append_and_distinct_fresh_transition()
            joined = case.owner.require_current_generation_join_v1(case.context)
            case.compact_join(joined)
            self.details.update(actual_c02_receipt=joined['receipt_token'],
                issuer_scope='existing configured file issuer with explicit constructed decision and source lease',
                marker_preserved=joined['marker_oid'] == case.joined['marker_oid'])
        finally:
            case.doCleanups()

    def test_compact_and_grouped_cheap_path_refuse_downgrade_without_owner_map(self):
        self.actual_rotation()
        result = self.rotate()
        joined = self.owner.require_current_generation_join_v1(self.context)
        before = physical_snapshot(self.fixture)
        missing = self.fixture.run_root / 'absent-owner-map.json'
        self.assertFalse(missing.exists())
        self.assertLess(len(joined['state_bytes']) + len(joined['roadmap_bytes']), 131072)
        with self.assertRaisesRegex(self.helper.RotationError, 'grouped predecessor cannot be prepared as v2 pointers'):
            self.owner.run_canonical_rotation_v1(self.context, missing, self.helper.calibration_contract_v1(),
                                                archive_profile='pointer-v2')
        self.assertEqual(physical_snapshot(self.fixture), before)
        no_effect = self.owner.run_canonical_rotation_v1(self.context, missing, self.helper.calibration_contract_v1())
        self.assertEqual(no_effect['status'], 'NOT_TRIGGERED')
        self.assertEqual(physical_snapshot(self.fixture), before)
        self.details.update(actual_no_effect=no_effect, original_rotation=result)


def main():
    global ROOT, OUT
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo-root', type=Path, default=ROOT)
    parser.add_argument('--evidence-directory', type=Path, required=True)
    parser.add_argument('--method', choices=METHODS)
    parser.add_argument('--child', action='store_true')
    args = parser.parse_args()
    if not sys.platform.startswith('linux'):
        parser.error('this finite bank qualifies Linux owner execution only')
    ROOT, OUT = args.repo_root.absolute(), args.evidence_directory.absolute()
    OUT.mkdir(parents=True, exist_ok=True)
    os.environ['R0039_CLAIM_EVIDENCE_DIR'] = str(OUT / 'claim-controls')
    if args.child:
        if args.method is None:
            parser.error('--child requires one exact method')
        suite = unittest.defaultTestLoader.loadTestsFromName('ProtectedRowOwners.' + args.method, sys.modules[__name__])
        started = time.monotonic()
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        record = {'scope': SCOPE, 'method': args.method, 'tests_run': result.testsRun,
                  'skipped': len(result.skipped), 'failures': len(result.failures), 'errors': len(result.errors),
                  'expected_failures': len(result.expectedFailures), 'successful': result.wasSuccessful(),
                  'wall_seconds': time.monotonic() - started, 'raw_peak_kib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
        (OUT / (args.method + '.result.json')).write_bytes(canonical(record) + b'\n')
        return 0 if record['successful'] and record['tests_run'] == 1 and not record['skipped'] and not record['expected_failures'] else 1
    rows = []
    for method in (args.method,) if args.method else METHODS:
        argv = [sys.executable, '-B', str(Path(__file__).absolute()), '--repo-root', str(ROOT),
                '--evidence-directory', str(OUT), '--method', method, '--child']
        result = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
        (OUT / (method + '.log')).write_bytes(result.stdout)
        sys.stdout.buffer.write(result.stdout)
        sys.stdout.buffer.flush()
        rows.append({'method': method, 'returncode': result.returncode, 'log_sha256': digest(result.stdout)})
    record = {'scope': SCOPE, 'methods': rows, 'expected': list((args.method,) if args.method else METHODS),
              'fresh_process_per_method': True, 'successful': all(row['returncode'] == 0 for row in rows)}
    (OUT / 'CONTROL-CENSUS.json').write_bytes(canonical(record) + b'\n')
    return 0 if record['successful'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
