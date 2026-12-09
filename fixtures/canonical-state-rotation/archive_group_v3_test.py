#!/usr/bin/env python3
"""Real Git archive-group (canonical-pair.v3) controls; no native currentness or qualification claim."""
from __future__ import annotations

import atexit
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import native_resume_v2_test as N

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
GOLDEN = HERE / 'v3' / 'expand-golden.json'
A, F, M = N.A, N.F, N.H
CHP = F.MODULE
GROUP = 'implementaudit.typed-archive-group.v1'
V3 = 'implementaudit.canonical-pair.v3'
POINTER = 'implementaudit.typed-archive-pointer.v2'
FIELDS = {'role', 'source_role', 'source_pointer', 'source_sha256', 'source_bytes', 'blob_oid', 'record_id',
          'record_sha256', 'owner', 'schema_version', 'archive_ref', 'archive_manifest_oid',
          'archive_manifest_sha256', 'preparation_generation_id', 'authority'}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def materialized_peer():
    """The peer reader beside its declared projection and frozen core custody dependencies."""
    directory = Path(tempfile.mkdtemp(prefix='dg18-peer-reader-'))
    atexit.register(shutil.rmtree, directory, True)
    # Historical peer loaders retain their manifest's original core dependency;
    # the active prospective-OR materializer keeps the repaired candidate root.
    manifest = json.loads((ROOT / 'source-peers/native-runtime/SOURCE_MANIFEST.json').read_bytes())
    frozen = [row for row in manifest['frozen_core_dependencies']
              if row['path'] == 'skills/implementaudit/scripts/canonical_custody.py']
    if len(frozen) != 1:
        raise AssertionError('peer frozen custody dependency is missing or ambiguous')
    custody = (ROOT / 'test-support/dg18-complementary-test-history/commission03/tree'
               / 'skills/implementaudit/scripts/canonical_custody.py')
    raw = custody.read_bytes()
    if len(raw) != frozen[0]['bytes'] or hashlib.sha256(raw).hexdigest() != frozen[0]['sha256']:
        raise AssertionError('peer fixture custody differs from its frozen source contract')
    for source in (ROOT / 'source-peers/native-runtime/skills/implementaudit/scripts/read-canonical-pair.py',
                   ROOT / 'source-peers/native-runtime/skills/implementaudit/scripts/canonical_hot_projection.py', custody):
        (directory / source.name).write_bytes(source.read_bytes())
        shutil.copymode(source, directory / source.name)
    return load('group_reader_peer', directory / 'read-canonical-pair.py')


RCP = load('group_reader_product', ROOT / 'skills/implementaudit/scripts/read-canonical-pair.py')
PEER = materialized_peer()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def body(raw):
    return json.loads(raw.split(b'\n')[16])


def oracle_rows(state, roadmap, ref, oid, sha, generation):
    """Independent expansion from raw archived bytes only (no projection module code)."""
    whole, history = [], []
    for role, raw in (('STATE', state), ('ROADMAP', roadmap)):
        common = {'source_role': role, 'source_sha256': hashlib.sha256(raw).hexdigest(), 'source_bytes': len(raw),
                  'blob_oid': hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()}
        whole.append(dict(common, role=role + '_PREIMAGE', source_pointer='', record_id=role + '.md',
                          record_sha256=common['source_sha256'], owner=role + '.md'))
        for index, row in enumerate(body(raw)['history']):
            history.append(dict(common, role='HISTORY_RECORD', source_pointer='/history/%d' % index,
                                record_id=row['record_id'], record_sha256=hashlib.sha256(canonical(row)).hexdigest(),
                                owner=row['owner']))
    return [dict(row, schema_version=POINTER, archive_ref=ref, archive_manifest_oid=oid, archive_manifest_sha256=sha,
                 preparation_generation_id=generation, authority='ARCHIVED_ONLY_HISTORY') for row in whole + history]


def oracle_record(state, roadmap, row):
    raw = {'STATE': state, 'ROADMAP': roadmap}[row['source_role']]
    if row['role'] != 'HISTORY_RECORD':
        return raw
    return canonical(body(raw)['history'][int(row['source_pointer'].rsplit('/', 1)[1])])


def effects(subject):
    repo, run = subject['repo'], subject['run']
    objects = [line for line in A.git(repo, 'count-objects', '-v').decode().splitlines()
               if line.split(':')[0] in ('count', 'in-pack')]
    return (A.git(repo, 'for-each-ref', '--format=%(refname) %(objectname)'), objects,
            sorted(path.relative_to(run).as_posix() for path in run.rglob('*')))


def native_subject(base, name='repo', bodies=None, large=True):
    # archive_v2_test builds subjects from its own fixture-module instance (A.F).
    bodies = F.native_profile_bodies() if bodies is None else bodies
    with mock.patch.object(A.F, 'fixture_bodies', return_value=bodies):
        return A.make_subject(base / name, large=large)


def correction_record(subject):
    """Constructed C02 owner proposal (as in c02_projection_test); no adjudicator grant."""
    p = subject['predecessor']
    invalidation = M._anchor_object(subject['repo'], p['controller'],
        ('\t'.join(('implementaudit.continuity-invalidation.v1', p['controller'], p['controller_oid'], p['claim_id'],
                    'inferred-context-gap', 'constructed-false-gap')) + '\n').encode())
    source_oid = M._anchor_object(subject['repo'], p['controller'], b'constructed source-owner census\n')
    grant_oid = M._anchor_object(subject['repo'], p['controller'], b'constructed issuer grant, not production admission\n')
    record = {'schema': 'implementaudit.c02-correction-record.v1',
              'observation': {'controller': p['controller'], 'claim_id': p['claim_id'],
                              'run_root_identity': p['run_root_identity'], 'pointer_oid': p['pointer_oid'],
                              'receipt_oid': p['receipt_oid'], 'marker_oid': p['migration_marker_oid'],
                              'invalidation_oid': invalidation},
              'expected_old': {'controller': p['controller'], 'claim_id': p['claim_id'],
                               'run_root_identity': p['run_root_identity'], 'controller_oid': p['controller_oid'],
                               'pointer_oid': p['pointer_oid'], 'receipt_oid': p['receipt_oid'],
                               'receipt_ref': p['receipt_ref'], 'marker_oid': p['migration_marker_oid'],
                               'invalidation_oid': invalidation},
              'decision': {'kind': 'ERRONEOUS_INVALIDATION'}, 'source': {'oid': source_oid, 'grant_oid': grant_oid},
              'currentness': 'DISABLED_PENDING_OWNER_PROTOCOL'}
    M._anchor_object(subject['repo'], p['controller'], F.canonical(record))
    return record


def prepare(subject, profile='group-v1', generation='G0002'):
    return M.prepare_canonical_draft(subject['repo'], subject['run'], subject['predecessor']['controller'],
                                     generation, subject['owner_map'], subject['predecessor'],
                                     M.calibration_contract_v1(), profile=profile)


def draft_bodies(subject, prepared):
    directory = subject['run'] / prepared['draft_path']
    return {role: body((directory / (role + '.md')).read_bytes()) for role in ('STATE', 'ROADMAP')}


def guard_resolution(subject, pointer):
    path = subject['run'] / 'state-generations' / pointer['projection_generation_id'] / 'protected-state.json'
    return {'pointer': pointer, 'protected_manifest_path': str(path)}


def grouped_successor(subject, first, *, history=True):
    """Constructed v3 G0002 predecessor that retains the first real group (legacy fixture receipts)."""
    group = draft_bodies(subject, first)['STATE']['archive_pointers'][-1]
    bodies = F.native_profile_bodies()
    bodies['STATE']['history'][0]['payload']['text'] = ('Later exact retained history.\n' * 7000) if history else 'Short.'
    for value in bodies.values():
        value['schema_version'] = V3
        value['archive_pointers'] = [copy.deepcopy(group)]
        value['continuity'].update(continuity_epoch='G0002', projection_generation_id='G0002',
            expected_receipt_ref='refs/implementaudit/continuity-receipts/' + first['controller'] + '/G0002',
            predecessor_receipt_ref_oid=subject['predecessor']['receipt_ref'] + '@' + subject['predecessor']['receipt_oid'])
        for declaration in value['artifact_refs']:
            if declaration['role'] == 'CONTINUITY_RECEIPT':
                declaration['locator'] = value['continuity']['expected_receipt_ref']
    state, roadmap, owners, artifacts = F.fixture_pair(bodies)
    for role, raw in (('STATE', state), ('ROADMAP', roadmap)):
        (subject['run'] / (role + '.md')).write_bytes(raw)
        subject['predecessor'][role.lower() + '_sha256'] = M.sha256(raw)
    receipt_oid = A.git(subject['repo'], 'hash-object', '-w', '--stdin', data=artifacts['receipt']).decode().strip()
    receipt_ref = bodies['STATE']['continuity']['expected_receipt_ref']
    A.git(subject['repo'], 'update-ref', receipt_ref, receipt_oid, '0' * 40)
    subject['owner_map'].write_bytes(M.canonical_bytes({'schema': 'implementaudit.rotation-owner-map.v2', 'owner_map': owners}))
    subject['predecessor'].update(continuity_epoch='G0002', projection_generation_id='G0002',
                                  receipt_ref=receipt_ref, receipt_oid=receipt_oid)
    subject['source'] = (state, roadmap)
    return group


def g3_transition(subject, prepared):
    successor = A.transition(subject, prepared)
    successor.update(projection_generation_id='G0003', continuity_epoch='G0003')
    successor['expected_receipt_ref_schema']['ref'] = ('refs/implementaudit/continuity-receipts/'
                                                       + prepared['controller'] + '/G0003')
    return successor


class ArchiveGroupRealGit(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='dg18-group-')
        self.base = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def published(self, name='repo'):
        subject = native_subject(self.base, name)
        source = subject['source']
        prepared = prepare(subject)
        output = M.finalize_canonical_projection(subject['repo'], subject['run'], prepared, A.transition(subject, prepared))
        return subject, source, prepared, output

    def test_prepare_publish_rotate_cold_read_select_and_recover_exact_bytes(self):
        subject, source, prepared, output = self.published()
        manifest = M.verify_canonical_archive(subject['repo'], prepared['controller'], prepared['archive_ref'],
                                              prepared['archive_manifest_sha256'])
        self.assertEqual(manifest['hot_archive_representation'], GROUP)
        drafts = draft_bodies(subject, prepared)
        self.assertEqual(drafts['STATE']['archive_pointers'], drafts['ROADMAP']['archive_pointers'])
        self.assertEqual([row['schema_version'] for row in drafts['STATE']['archive_pointers']], [GROUP])
        # Ordinary re-entry bytes carry the compact projection, never the expanded descriptors.
        resolved = M.read_canonical_generation(subject['repo'], subject['run'], output['pointer'])
        for raw in (resolved['state_bytes'], resolved['roadmap_bytes']):
            self.assertNotIn(POINTER.encode(), raw)
            self.assertNotIn(b'"source_role"', raw)
        self.assertEqual(resolved['protected_manifest']['ARCHIVED_ONLY_HISTORY'],
                         body(resolved['state_bytes'])['archive_pointers'])
        self.assertNotIn(POINTER.encode(), M.canonical_bytes(resolved['protected_manifest']))
        self.assertEqual(body(resolved['state_bytes'])['schema_version'], V3)
        A.git(subject['repo'], 'gc', '--prune=now')
        M.archive_retention_guards(subject['repo'], prepared['controller'], prepared['archive_ref'],
                                   prepared['archive_manifest_sha256'])
        # Cold paired read with native guards: packaged and peer consumers admit the grouped pair.
        pair = {'STATE.md': resolved['state_bytes'], 'ROADMAP.md': resolved['roadmap_bytes']}
        self.assertTrue(RCP.typed_root_candidate(pair))
        views = RCP.native_guard_views(subject['run'], dict(pair), guard_resolution(subject, output['pointer']))
        peer = PEER.native_guard_views(subject['run'], dict(pair), guard_resolution(subject, output['pointer']))
        self.assertEqual(views, peer)
        self.assertIn(b'Current epoch: G0002', views['native-STATE.md'])
        # Deterministic Expand equals an independent derivation, 15 fields per descriptor.
        group = body(resolved['state_bytes'])['archive_pointers'][-1]
        rows = M._expand_verified_group(subject['repo'], group)
        expected = oracle_rows(*source, prepared['archive_ref'], prepared['archive_manifest_oid'],
                               prepared['archive_manifest_sha256'], 'G0002')
        self.assertEqual(rows, expected)
        self.assertEqual(group['record_count'], len(rows))
        self.assertTrue(all(set(row) == FIELDS for row in rows))
        # Selective retrieval of every direct member: exact bytes, archived-only authority.
        for row in expected:
            with self.subTest(member=row['source_role'] + row['source_pointer']):
                result = M.resolve_typed_archive_group_member_v1(subject['repo'], group, row['source_role'], row['source_pointer'])
                self.assertEqual(result['bytes'], oracle_record(*source, row))
                self.assertEqual(result['authority_ceiling'], 'ARCHIVED_ONLY_HISTORY')
                self.assertEqual((result['record_id'], result['role']), (row['record_id'], row['role']))
        self.assertEqual(M.resolve_typed_archive_group_member_v1(subject['repo'], group, 'STATE', '')['bytes'], source[0])
        self.assertEqual(M.resolve_typed_archive_group_member_v1(subject['repo'], group, 'ROADMAP', '')['bytes'], source[1])
        for role, pointer in (('STATE', '/history/9'), ('OWNER', ''), ('STATE', '/history/0/payload')):
            with self.subTest(selector=(role, pointer)), self.assertRaises(M.RotationError):
                M.resolve_typed_archive_group_member_v1(subject['repo'], group, role, pointer)

    def test_unknown_profile_refuses_before_any_effect(self):
        subject = native_subject(self.base)
        for profile in ('group-v2', 'pointer-v1', '', 1):
            before = effects(subject)
            with self.subTest(profile=profile), self.assertRaises(M.RotationError):
                prepare(subject, profile)
            self.assertEqual(effects(subject), before)

    def test_grouped_predecessor_downgrade_refuses_before_effects_and_default_keeps_group(self):
        subject = native_subject(self.base)
        first = prepare(subject)
        group1 = grouped_successor(subject, first)
        before = effects(subject)
        with self.assertRaisesRegex(M.RotationError, 'grouped predecessor'):
            prepare(subject, 'pointer-v2', 'G0003')
        self.assertEqual(effects(subject), before)
        self.assertIsNone(M._ref(subject['repo'], M._identity(first['controller'], 'G0003'), absent=True))
        second = prepare(subject, None, 'G0003')
        manifest = M.verify_canonical_archive(subject['repo'], second['controller'], second['archive_ref'],
                                              second['archive_manifest_sha256'])
        self.assertEqual(manifest['hot_archive_representation'], GROUP)
        drafts = draft_bodies(subject, second)
        refs = drafts['STATE']['archive_pointers']
        self.assertEqual(refs, drafts['ROADMAP']['archive_pointers'])
        self.assertEqual(refs[0], group1)
        self.assertEqual([row['preparation_generation_id'] for row in refs], ['G0002', 'G0003'])
        self.assertEqual(refs[1]['record_count'], 4)
        final = M.finalize_canonical_projection(subject['repo'], subject['run'], second, g3_transition(subject, second))
        A.git(subject['repo'], 'update-ref', 'refs/dg18-test/constructed-invalidation',
              g3_transition(subject, second)['invalidation_oid'], '0' * 40)
        A.git(subject['repo'], 'gc', '--prune=now')
        M.read_canonical_generation(subject['repo'], subject['run'], final['pointer'])
        guards = M.archive_retention_guards(subject['repo'], second['controller'], second['archive_ref'],
                                            second['archive_manifest_sha256'])
        self.assertIn(first['archive_ref'], guards)
        self.assertEqual(len(M._expand_verified_group(subject['repo'], refs[1])), 4)
        # M4: the private Expand performs the complete ancestor walk.
        self.assertFalse(hasattr(M, 'expand_verified_archive_group_v1'))
        A.git(subject['repo'], 'update-ref', '-d', first['archive_ref'], first['archive_manifest_oid'])
        with self.assertRaises(M.RotationError):
            M._expand_verified_group(subject['repo'], refs[1])
        with self.assertRaises(M.RotationError):
            M.resolve_typed_archive_group_member_v1(subject['repo'], refs[1], 'STATE', '')
        A.git(subject['repo'], 'update-ref', first['archive_ref'], first['archive_manifest_oid'], '0' * 40)
        self.assertEqual(M.resolve_typed_archive_group_member_v1(subject['repo'], refs[1], 'STATE', '')['bytes'],
                         subject['source'][0])

    def test_payoff_refusal_keeps_retained_archive_semantics_with_group_profile(self):
        bodies = F.native_profile_bodies()
        # Triggered by bytes, within the successor caps, but removable history is below the payoff minimum.
        bodies['STATE']['payload']['andons']['value'][0]['description'] = 'Protected exact text. ' * 2600
        bodies['ROADMAP']['payload']['obligations']['value'][0]['description'] = 'Protected exact text. ' * 2600
        bodies['STATE']['history'][0]['payload']['text'] = 'Exact retained narrative.\n' * 600
        subject = native_subject(self.base, bodies=bodies, large=False)
        self.assertGreaterEqual(sum(map(len, subject['source'])), M.calibration_contract_v1()['byte_threshold'])
        with self.assertRaisesRegex(M.RotationError, 'archive retained'):
            prepare(subject)
        manifest = M.verify_canonical_archive(subject['repo'], subject['predecessor']['controller'],
                                              M._identity(subject['predecessor']['controller'], 'G0002'),
                                              M.sha256(M._blob(subject['repo'], M._ref(subject['repo'], M._identity(
                                                  subject['predecessor']['controller'], 'G0002')))))
        self.assertEqual(manifest['hot_archive_representation'], GROUP)
        self.assertFalse((subject['run'] / 'state-generations/G0002/draft').exists())
        with self.assertRaisesRegex(M.RotationError, 'already used'):
            prepare(subject)

    def test_native_resume_and_c02_on_grouped_pair_keep_group_without_downgrade(self):
        for kind in ('native-resume', 'c02-correction'):
            with self.subTest(kind=kind):
                subject, source, first, output = self.published(kind)
                N.fixture_commit_pointer(subject, output['pointer'])
                subject['owner_map'].unlink()
                p = subject['predecessor']
                if kind == 'native-resume':
                    call = lambda: M.prepare_native_resume_draft(subject['repo'], subject['run'], p['controller'], 'G0003', p, native_boundary='host-reported-compaction')
                else:
                    record = correction_record(subject)
                    call =lambda: M.prepare_c02_correction_draft(subject['repo'], subject['run'], p['controller'], 'G0003', p, record)
                prepared = call()
                manifest = M.verify_canonical_archive(subject['repo'], p['controller'], prepared['archive_ref'],
                                                      prepared['archive_manifest_sha256'])
                self.assertEqual((manifest['preparation_kind'], manifest['hot_archive_representation']), (kind, GROUP))
                refs = draft_bodies(subject, prepared)['STATE']['archive_pointers']
                self.assertEqual([row['preparation_generation_id'] for row in refs], ['G0002', 'G0003'])
                self.assertTrue(all(row['schema_version'] == GROUP for row in refs))
                before = effects(subject)
                self.assertEqual(call(), prepared)
                self.assertEqual(effects(subject), before)
                transition = N.helper_native_transition(subject)
                if kind == 'c02-correction':
                    transition.update(schema='implementaudit.c02-correction-transition.v1', transition_kind=kind,
                                      boundary='erroneous-invalidation-correction')
                final = M.finalize_canonical_projection(subject['repo'], subject['run'], prepared, transition)
                landed = M.read_canonical_generation(subject['repo'], subject['run'], final['pointer'])
                self.assertEqual(body(landed['state_bytes'])['schema_version'], V3)
                pair = {'STATE.md': landed['state_bytes'], 'ROADMAP.md': landed['roadmap_bytes']}
                RCP.native_guard_views(subject['run'], dict(pair), guard_resolution(subject, final['pointer']))
                PEER.native_guard_views(subject['run'], dict(pair), guard_resolution(subject, final['pointer']))
                self.assertEqual(M.resolve_typed_archive_group_member_v1(subject['repo'], refs[0], 'STATE', '')['bytes'], source[0])

    def test_mixed_representations_refuse_and_v2_pointers_retained_under_v3_are_admitted(self):
        subject = native_subject(self.base)
        original = subject['source']
        first = prepare(subject, None)  # a v2 predecessor keeps the incumbent profile by default
        old = draft_bodies(subject, first)['STATE']['archive_pointers']
        self.assertTrue(old and all(row['schema_version'] == POINTER for row in old))
        self.assertEqual(draft_bodies(subject, first)['STATE']['schema_version'], 'implementaudit.canonical-pair.v2')
        # Admitted mixed case: a v3 pair retains earlier unflagged v2 pointers verbatim plus one new group.
        bodies = F.native_profile_bodies()
        bodies['STATE']['history'][0]['payload']['text'] = 'Later exact retained history.\n' * 7000
        for value in bodies.values():
            value['archive_pointers'] = copy.deepcopy(old)
            value['continuity'].update(continuity_epoch='G0002', projection_generation_id='G0002',
                expected_receipt_ref='refs/implementaudit/continuity-receipts/' + first['controller'] + '/G0002',
                predecessor_receipt_ref_oid=subject['predecessor']['receipt_ref'] + '@' + subject['predecessor']['receipt_oid'])
            for declaration in value['artifact_refs']:
                if declaration['role'] == 'CONTINUITY_RECEIPT':
                    declaration['locator'] = value['continuity']['expected_receipt_ref']
        state, roadmap, owners, artifacts = F.fixture_pair(bodies)
        for role, raw in (('STATE', state), ('ROADMAP', roadmap)):
            (subject['run'] / (role + '.md')).write_bytes(raw)
            subject['predecessor'][role.lower() + '_sha256'] = M.sha256(raw)
        receipt_oid = A.git(subject['repo'], 'hash-object', '-w', '--stdin', data=artifacts['receipt']).decode().strip()
        receipt_ref = bodies['STATE']['continuity']['expected_receipt_ref']
        A.git(subject['repo'], 'update-ref', receipt_ref, receipt_oid, '0' * 40)
        subject['owner_map'].write_bytes(M.canonical_bytes({'schema': 'implementaudit.rotation-owner-map.v2', 'owner_map': owners}))
        subject['predecessor'].update(continuity_epoch='G0002', projection_generation_id='G0002',
                                      receipt_ref=receipt_ref, receipt_oid=receipt_oid)
        second = prepare(subject, 'group-v1', 'G0003')
        refs = draft_bodies(subject, second)['STATE']['archive_pointers']
        self.assertEqual(sorted(refs[:-1], key=canonical), sorted(old, key=canonical))
        self.assertEqual(refs[-1]['schema_version'], GROUP)
        self.assertEqual(draft_bodies(subject, second)['STATE']['schema_version'], V3)
        whole = next(row for row in old if row['role'] == 'STATE_PREIMAGE')
        self.assertEqual(M.resolve_typed_archive_pointer_v2(subject['repo'], whole)['bytes'], original[0])
        manifest =M.verify_canonical_archive(subject['repo'], second['controller'], second['archive_ref'],
                                              second['archive_manifest_sha256'])
        source = M._archive_preimage(subject['repo'], manifest)
        expanded = M._pointers(source, second['archive_ref'], second['archive_manifest_oid'],
                               second['archive_manifest_sha256'], 'G0003')
        identity = source['payload']['STATE']['identity']['value']
        walk = lambda rows: M._verify_retained_archives(subject['repo'], {
            'payload': {'STATE': {'identity': {'value': identity}}},
            'current_continuity': {'projection_generation_id': 'G0003'},
            'protected_manifest': {'ARCHIVED_ONLY_HISTORY': rows}})
        walk([refs[-1]] + old)
        # M1: an expanded v2 pointer cannot address a group-represented archive (resolver and walk).
        with self.assertRaisesRegex(M.RotationError, 'group-represented'):
            M.resolve_typed_archive_pointer_v2(subject['repo'], expanded[0])
        with self.assertRaises(M.RotationError):
            walk([expanded[0]])
        # A group for an unflagged (v2) archive, or a forged group, refuses.
        forged = dict(refs[-1], archive_ref=first['archive_ref'], archive_manifest_oid=first['archive_manifest_oid'],
                      archive_manifest_sha256=first['archive_manifest_sha256'], preparation_generation_id='G0002')
        for changed in (forged, dict(refs[-1], record_count=refs[-1]['record_count'] + 1),
                        dict(refs[-1], extra=True), dict(refs[-1], authority='CURRENT')):
            with self.subTest(group=changed), self.assertRaises(M.RotationError):
                M.resolve_typed_archive_group_member_v1(subject['repo'], changed, 'STATE', '')
            with self.subTest(walk=changed), self.assertRaises(M.RotationError):
                walk([changed])
        # Pair-level mixtures refuse in the parser and both native-guard readers.
        drafts = draft_bodies(subject, second)
        s, r = drafts['STATE'], drafts['ROADMAP']
        cases = [('mixed', s, dict(r, schema_version='implementaudit.canonical-pair.v2')),
                 ('disagree', s, dict(r, archive_pointers=r['archive_pointers'][:-1])),
                 ('no-group', dict(s, archive_pointers=old), dict(r, archive_pointers=old))]
        for name, state_body, roadmap_body in cases:
            bodies = {'STATE': state_body, 'ROADMAP': roadmap_body}
            with self.subTest(pair=name), self.assertRaises(CHP.ProjectionV2Error):
                CHP._v2_existing_archives(bodies, identity['controller_id'])
            for reader in (RCP, PEER):
                with self.subTest(reader=reader.__name__, pair=name), self.assertRaises(reader.ReaderError):
                    reader.grouped_pair(bodies, False)
        v2_pair = {role: dict(value, schema_version='implementaudit.canonical-pair.v2') for role, value in drafts.items()}
        with self.assertRaises(CHP.ProjectionV2Error):  # a group inside a v2 body
            CHP._v2_existing_archives(v2_pair, identity['controller_id'])
        with self.assertRaises(RCP.ReaderError):  # a grouped pair is never a pre-pointer typed root
            RCP.grouped_pair(drafts, True)
        RCP.grouped_pair(drafts, False)
        PEER.grouped_pair(drafts, False)


class ArchiveGroupUnflaggedSource(unittest.TestCase):
    def test_unflagged_archive_of_a_grouped_source_refuses(self):
        with tempfile.TemporaryDirectory(prefix='dg18-group-flag-') as temp:
            subject = native_subject(Path(temp))
            first = prepare(subject)
            grouped_successor(subject, first)
            second = prepare(subject, None, 'G0003')
            manifest = M.verify_canonical_archive(subject['repo'], second['controller'], second['archive_ref'],
                                                  second['archive_manifest_sha256'])
            for change in (lambda m: m.pop('hot_archive_representation'),
                           lambda m: m.update(hot_archive_representation='implementaudit.typed-archive-group.v2')):
                changed = copy.deepcopy(manifest)
                change(changed)
                raw = M.canonical_bytes(changed)
                oid = M._store_blob(subject['repo'], raw)
                A.git(subject['repo'], 'update-ref', second['archive_ref'], oid, second['archive_manifest_oid'])
                with self.subTest(manifest=sorted(changed)), self.assertRaises(M.RotationError):
                    M.verify_canonical_archive(subject['repo'], second['controller'], second['archive_ref'], M.sha256(raw))
                A.git(subject['repo'], 'update-ref', second['archive_ref'], second['archive_manifest_oid'], oid)


class ExpandGoldenV1(unittest.TestCase):
    """M2: group v1 Expand semantics are frozen bytes, independent of the current reader code."""

    def test_expand_v1_reproduces_the_committed_golden_rows(self):
        golden = json.loads(GOLDEN.read_text(encoding='utf-8'))
        self.assertEqual(golden['schema'], 'implementaudit.typed-archive-group-expand-golden.v1')
        state, roadmap, owners, artifacts = F.fixture_pair(F.native_profile_bodies())
        self.assertEqual([M.sha256(state), M.sha256(roadmap)], golden['source_sha256'])
        preimage = CHP.parse_canonical_pair_v2(state, roadmap, owner_map=owners, artifacts=artifacts)
        group = golden['group']
        rows = CHP._expand_archive_group_v1(group, preimage)
        self.assertEqual([canonical(row).decode() for row in rows], golden['rows'])
        self.assertEqual(hashlib.sha256(canonical(rows)).hexdigest(), golden['rows_sha256'])
        self.assertEqual(len(rows), group['record_count'])
        self.assertTrue(all(set(row) == FIELDS for row in rows))
        self.assertEqual(rows, oracle_rows(state, roadmap, group['archive_ref'], group['archive_manifest_oid'],
                                           group['archive_manifest_sha256'], group['preparation_generation_id']))
        for changed in (dict(group, record_count=group['record_count'] + 1), dict(group, preparation_generation_id='G0003',
                        archive_ref=group['archive_ref'][:-5] + 'G0003'), dict(group, population='DIRECT'),
                        dict(group, archive_ref=group['archive_ref'].replace('r0039-fixture', 'other'))):
            with self.subTest(group=changed), self.assertRaises(CHP.ProjectionV2Error):
                CHP._expand_archive_group_v1(changed, preimage)

    def test_pointer_v2_profile_output_is_unchanged_and_v3_equivalence_dispatches(self):
        state, roadmap, owners, artifacts = F.fixture_pair(F.native_profile_bodies())
        preimage = CHP.parse_canonical_pair_v2(state, roadmap, owner_map=owners, artifacts=artifacts)
        pointers = F.archive_pointers(preimage)
        default = CHP.derive_hot_pair_v2(preimage, transition=None, archive_pointers=pointers, **F.LIMITS)
        explicit = CHP.derive_hot_pair_v2(preimage, transition=None, archive_pointers=pointers, profile='pointer-v2', **F.LIMITS)
        self.assertEqual(default, explicit)
        grouped = CHP.derive_hot_pair_v2(preimage, transition=None, archive_pointers=pointers, profile='group-v1', **F.LIMITS)
        self.assertTrue(CHP.verify_projection_equivalence_v2(preimage, grouped)['equivalent'])
        self.assertLess(len(grouped['state_bytes']), len(default['state_bytes']))
        changed = copy.deepcopy(grouped)
        changed['archive_pointers'][-1]['record_count'] += 1
        with self.assertRaises(CHP.ProjectionV2Error):
            CHP.verify_projection_equivalence_v2(preimage, changed)
        with self.assertRaises(CHP.ProjectionV2Error):
            CHP.derive_hot_pair_v2(preimage, transition=None, archive_pointers=pointers, profile='group-v2', **F.LIMITS)


if __name__ == '__main__':
    unittest.main(verbosity=2)
