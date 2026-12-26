#!/usr/bin/env python3
"""Lossless envelope controls with an independently written wire oracle.

Constructed pure operands. Actual owner, source-custody and native qualification
remain separate. Existing columns-v1 golden bytes are never regenerated here.
"""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('_columns_v2_old_oracle', HERE / 'columns_v1_test.py')
C = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = C
SPEC.loader.exec_module(C)
M = C.MODULE

# Wire contract, independently spelled out rather than imported from production.
FIELDS = {
    'continuity': ('boundary', 'continuity_epoch', 'expected_receipt_ref', 'expected_receipt_schema',
                   'invalidation_oid', 'predecessor_receipt_ref_oid', 'projection_generation_id', 'reconciled'),
    'transition': ('boundary', 'continuity_epoch', 'expected_receipt_ref', 'expected_receipt_schema',
                   'failed_projection_generation_id', 'failed_transition_epoch', 'failed_transition_receipt_ref_oid',
                   'invalidation_oid', 'predecessor_epoch', 'predecessor_generation_id',
                   'predecessor_receipt_ref_oid', 'projection_generation_id', 'reconciled',
                   'schema_version', 'transition_kind'),
}


def keyed(case='full'):
    bodies = {role: C.frame_body(raw) for role, raw in C.frames(case, 'keyed_v2').items()}
    for body in bodies.values():
        body['protected_row_encoding'] = 'columns-v2'
    return bodies


def wire_bodies(semantic):
    wire = C.oracle_encode(semantic)
    for role, body in wire.items():
        body['protected_row_encoding'] = 'columns-v2'
        for name, columns in FIELDS.items():
            value = semantic[role][name]
            body[name] = None if value is None else [value[column] for column in columns]
    return wire


def wire_frames(semantic, wire=None):
    # Use the independently written old header, then supply the new exact JSON.
    headers = C.F.render_pair(semantic)
    wire = wire_bodies(semantic) if wire is None else wire
    return {role: raw.split(b'```json\n', 1)[0] + b'```json\n' + C.canonical(wire[role]) + b'\n```\n'
            for role, raw in headers.items()}


def operands(semantic, wire=None, raw=None):
    raw = wire_frames(semantic, wire) if raw is None else raw
    artifacts = {key: value.encode() for key, value in C.GOLD['artifact_texts'].items()}
    artifacts['receipt'] = C.receipt(semantic, raw)
    owners = C.F.build_owner_map(semantic, raw, artifacts)
    return raw['STATE'], raw['ROADMAP'], owners, artifacts


def parse(semantic=None):
    st, rd, owners, artifacts = operands(semantic or keyed())
    return M.parse_canonical_pair_v2(st, rd, owner_map=owners, artifacts=artifacts)


def decode_body(raw):
    body = C.frame_body(raw)
    for name, columns in FIELDS.items():
        if body[name] is not None:
            body[name] = dict(zip(columns, body[name]))
    for role, group, sub, (columns, codes) in C.LISTS:
        if role == body['role']:
            rows = body['payload'][group]['value']
            rows = rows[sub] if sub else rows
            rows[:] = [{c: codes[c][v] if c in codes else v for c, v in zip(columns, row)} for row in rows]
    return body


def charge_for(raw):
    wire = {role: C.frame_body(value) for role, value in raw.items()}
    charge = sum(len(value) for value in raw.values())
    for role, group, sub, (columns, codes) in C.LISTS:
        rows = wire[role]['payload'][group]['value']
        rows = rows[sub] if sub else rows
        for row in rows:
            for column, value in zip(columns, row):
                charge += len(column) + 3
                if column in codes:
                    charge += len(codes[column][value]) + 2 - len(str(value))
    for body in wire.values():
        for name, columns in FIELDS.items():
            if body[name] is not None:
                charge += sum(len(column) + 3 for column in columns)
    return charge


def successor_semantic(pre, candidate):
    return {role: decode_body(candidate[role.lower() + '_bytes']) for role in ('STATE', 'ROADMAP')}


class ColumnsV2Envelopes(unittest.TestCase):
    def test_closed_field_order_and_unchanged_semantic_denominators(self):
        self.assertEqual({name: tuple(value) for name, value in M._V5_ENVELOPES.items()}, FIELDS)
        self.assertEqual(set(FIELDS['continuity']), M._V2_CONTINUITY_KEYS)
        self.assertEqual(set(FIELDS['transition']), M._V2_TRANSITION_KEYS)
        self.assertEqual(tuple(map(len, FIELDS.values())), (8, 15))
        self.assertEqual(sum(len(key) + 3 for key in FIELDS['continuity']), 168)
        self.assertEqual(sum(len(key) + 3 for key in FIELDS['transition']), 347)

    def test_full_and_empty_source_roundtrip_every_value_and_exact_hash(self):
        for case in ('full', 'empty'):
            semantic = keyed(case)
            before = copy.deepcopy(semantic)
            raw = wire_frames(semantic)
            pre = parse(semantic)
            for role in ('STATE', 'ROADMAP'):
                self.assertEqual(decode_body(raw[role]), semantic[role])
                self.assertEqual(pre['source_hashes'][role], C.sha(raw[role]))
                self.assertEqual(pre['payload'][role], semantic[role]['payload'])
                self.assertEqual(pre['bodies'][role]['continuity'], semantic[role]['continuity'])
                self.assertIsNone(pre['bodies'][role]['transition'])
                self.assertEqual(pre['bodies'][role]['artifact_refs'], semantic[role]['artifact_refs'])
                self.assertEqual(pre['bodies'][role]['history'], semantic[role]['history'])
                self.assertEqual(M._v2_load_body(raw[role], role), C.frame_body(raw[role]))
            self.assertEqual(M._v2_revalidate(pre), pre)
            self.assertEqual(semantic, before)

    def test_v1_golden_frames_and_refusal_contract_remain_exact(self):
        # All 25 v1 methods also run; only their future-unknown marker advances to v3.
        for case in ('full', 'empty'):
            for representation in ('keyed_v2', 'compact_v2', 'compact_group-v1'):
                raw = C.frames(case, representation)
                bodies = {role: C.frame_body(value) for role, value in raw.items()}
                for role in ('STATE', 'ROADMAP'):
                    action = bodies['STATE']['payload']['continuation']['value']['next_action']
                    identity = bodies['STATE']['payload']['identity']['value']
                    self.assertEqual(M._v2_render(bodies[role], action, identity), raw[role])

    def test_null_rotation_recovery_and_non_null_failed_receipt_values_are_lossless(self):
        pre = parse()
        pointers = C.F.archive_pointers(pre)
        transitions = [None, C.F.successor(pre), C.F.successor(pre, recovery=True)]
        failed = copy.deepcopy(transitions[-1])
        failed['failed_transition_receipt_ref_oid'] = pre['current_continuity']['expected_receipt_ref'].rsplit('/', 1)[0] + '/G0002@' + 'a' * 40
        failed['predecessor_receipt_ref_oid'] = failed['failed_transition_receipt_ref_oid']
        transitions.append(failed)
        for transition in transitions:
            candidate = M.derive_hot_pair_v2(pre, transition=transition, archive_pointers=pointers,
                                           profile='group-v1', **C.F.LIMITS)
            self.assertTrue(M.verify_projection_equivalence_v2(pre, candidate)['equivalent'])
            for role in ('STATE', 'ROADMAP'):
                body = decode_body(candidate[role.lower() + '_bytes'])
                self.assertEqual(body['payload'], pre['payload'][role])
                self.assertEqual(body['transition'], transition)
                self.assertEqual(body['continuity'], pre['current_continuity'])
                self.assertEqual(body['history'], [])
                self.assertEqual(body['protected_row_encoding'], 'columns-v2')
            semantic = successor_semantic(pre, candidate)
            self.assertEqual(wire_frames(semantic), {role: candidate[role.lower() + '_bytes'] for role in ('STATE', 'ROADMAP')})

    def test_native_resume_and_c02_envelope_variants_keep_exact_closed_values(self):
        first = parse()
        candidate = M.derive_hot_pair_v2(first, transition=C.F.successor(first), archive_pointers=C.F.archive_pointers(first),
                                       profile='group-v1', **C.F.LIMITS)
        pre = parse(successor_semantic(first, candidate))
        for kind, schema, boundary in (
            ('native-resume', 'implementaudit.native-resume-transition.v1', 'host-reported-compaction'),
            ('c02-correction', 'implementaudit.c02-correction-transition.v1', 'erroneous-invalidation-correction')):
            transition = C.F.successor(pre)
            transition.update(transition_kind=kind, schema_version=schema, boundary=boundary, invalidation_oid='b' * 40)
            projected = M.derive_hot_pair_v2(pre, transition=transition, archive_pointers=C.F.archive_pointers(pre, 'G0003'),
                                           profile='group-v1', **C.F.LIMITS)
            self.assertTrue(M.verify_projection_equivalence_v2(pre, projected)['equivalent'])
            for role in ('STATE', 'ROADMAP'):
                body = decode_body(projected[role.lower() + '_bytes'])
                self.assertEqual(body['transition'], transition)
                self.assertEqual(body['payload'], pre['payload'][role])

    def test_model_view_has_named_envelopes_and_no_authority(self):
        pre = parse()
        for role in ('STATE', 'ROADMAP'):
            view = json.loads(M.render_canonical_model_view_v1(pre, role))
            self.assertEqual(view['authority_ceiling'], 'NO_CURRENTNESS_AUTHORITY')
            self.assertEqual(view['source_sha256'], pre['source_hashes'][role])
            self.assertEqual(view['body']['continuity'], pre['current_continuity'])
            self.assertIsNone(view['body']['transition'])
            for owner, group, sub, (columns, codes) in C.LISTS:
                if owner != role:
                    continue
                rows = view['body']['payload'][group]['value']
                rows = rows[sub] if sub else rows
                if rows:
                    self.assertEqual(rows[0], list(columns))
                    self.assertEqual([dict(zip(columns, row)) for row in rows[1:]],
                                     pre['payload'][role][group]['value'][sub] if sub else pre['payload'][role][group]['value'])

    def refuse_wire(self, semantic, wire, message=None):
        raw = wire_frames(semantic, wire)
        with self.assertRaisesRegex(M.ProjectionV2Error, message or '.'):
            M._v2_wire_pair(raw['STATE'], raw['ROADMAP'], M.PROTECTED_EXPANSION_LIMIT)

    def test_unknown_absent_and_known_mixed_profiles_refuse(self):
        semantic = keyed()
        for role in ('STATE', 'ROADMAP'):
            for profile in (None, False, 2, [], {}, '', 'columns-v0', 'columns-v3', 'columns-v1'):
                wire = wire_bodies(semantic)
                wire[role]['protected_row_encoding'] = profile
                self.refuse_wire(semantic, wire, 'PROTECTED_ROW_ENCODING')
            wire = wire_bodies(semantic)
            del wire[role]['protected_row_encoding']
            self.refuse_wire(semantic, wire, 'MIXED_PROTECTED_ROW_ENCODING')

    def test_wrong_envelope_width_keyed_form_and_scalar_types_refuse(self):
        pre = parse()
        candidate = M.derive_hot_pair_v2(pre, transition=C.F.successor(pre), archive_pointers=C.F.archive_pointers(pre),
                                       profile='group-v1', **C.F.LIMITS)
        semantic = successor_semantic(pre, candidate)
        for role in ('STATE', 'ROADMAP'):
            for name, columns in FIELDS.items():
                for value in ([], {}, semantic[role][name], ['x'], [None] * (len(columns) + 1)):
                    wire = wire_bodies(semantic)
                    wire[role][name] = value
                    self.refuse_wire(semantic, wire, 'PROTECTED_ENVELOPE_WIDTH')
                for index, column in enumerate(columns):
                    for value in ([], {}, 1, False if column != 'reconciled' else 'true'):
                        wire = wire_bodies(semantic)
                        wire[role][name][index] = value
                        self.refuse_wire(semantic, wire, 'PROTECTED_ENVELOPE_TYPE')

    def test_semantic_continuity_false_null_identity_and_frame_mutations_refuse(self):
        semantic = keyed()
        for column, value in (('reconciled', False), ('boundary', ''), ('continuity_epoch', 'G0002'),
                              ('expected_receipt_ref', 'refs/foreign/G0001'), ('projection_generation_id', None)):
            wire = wire_bodies(semantic)
            for body in wire.values():
                body['continuity'][FIELDS['continuity'].index(column)] = value
            self.refuse_wire(semantic, wire)
        raw = wire_frames(semantic)
        for changed in (raw['ROADMAP'] + b'\n', raw['ROADMAP'].replace(b'Current epoch: G0001', b'Current epoch: G0002'),
                        raw['ROADMAP'].replace(b'"continuity":', b'"continuity": ', 1),
                        raw['ROADMAP'].replace(b'"role":"ROADMAP"', b'"role":"ROADMAP","role":"ROADMAP"')):
            with self.assertRaises(M.ProjectionV2Error):
                M._v2_wire_pair(raw['STATE'], changed, M.PROTECTED_EXPANSION_LIMIT)

    def test_aggregate_budget_exact_and_one_byte_below_precedes_all_expansion(self):
        pre = parse()
        raw = {'STATE': pre['state_bytes'], 'ROADMAP': pre['roadmap_bytes']}
        charge = charge_for(raw)
        self.assertEqual(charge, C.GOLD['cases']['full']['expansion_charge'])
        candidate = M.derive_hot_pair_v2(pre, transition=None, archive_pointers=C.F.archive_pointers(pre),
                                       profile='group-v1', **C.F.LIMITS)
        for limit in (charge, charge + 1):
            self.assertEqual(M._v2_revalidate(pre, limit), pre)
            self.assertTrue(M._v2_verify(pre, candidate, limit)['equivalent'])
        with (mock.patch.object(M, '_v2_clone', side_effect=AssertionError('copy before expansion bound')),
              mock.patch.object(M, '_v5_semantic_bodies', side_effect=AssertionError('envelope before expansion bound'))):
            for operation in (lambda: M._v2_revalidate(pre, charge - 1),
                              lambda: M._v2_verify(pre, candidate, charge - 1),
                              lambda: M._v2_model_view(pre, 'STATE', charge - 1),
                              lambda: M._v2_wire_pair(raw['STATE'], raw['ROADMAP'], charge - 1)):
                with self.assertRaisesRegex(M.ProjectionV2Error, 'PROTECTED_EXPANSION_BOUND'):
                    operation()
        # A final transition has a second charged envelope in each half.
        candidate = M.derive_hot_pair_v2(pre, transition=C.F.successor(pre), archive_pointers=C.F.archive_pointers(pre),
                                       profile='group-v1', **C.F.LIMITS)
        next_pre = parse(successor_semantic(pre, candidate))
        charge = charge_for({'STATE': next_pre['state_bytes'], 'ROADMAP': next_pre['roadmap_bytes']})
        self.assertEqual(M._v2_revalidate(next_pre, charge), next_pre)
        with mock.patch.object(M, '_v2_clone', side_effect=AssertionError('copy before transition envelope bound')):
            with self.assertRaisesRegex(M.ProjectionV2Error, 'PROTECTED_EXPANSION_BOUND'):
                M._v2_revalidate(next_pre, charge - 1)

    def test_source_owner_artifact_and_semantic_substitution_refuse(self):
        base = parse()
        for mutation in ('source', 'owner', 'artifact', 'envelope', 'profile'):
            pre = copy.deepcopy(base)
            if mutation == 'source':
                pre['roadmap_bytes'] += b'\n'
            elif mutation == 'owner':
                pre['owner_map'][0]['value_sha256'] = '0' * 64
            elif mutation == 'artifact':
                pre['artifacts']['evidence'] += b'x'
            elif mutation == 'profile':
                pre['bodies']['STATE']['protected_row_encoding'] = 'columns-v1'
            else:
                pre['bodies']['STATE']['continuity']['reconciled'] = False
            with self.subTest(mutation=mutation), self.assertRaises(M.ProjectionV2Error):
                M.render_canonical_model_view_v1(pre, 'STATE')

    def test_output_caps_are_enforced_at_the_actual_rendered_size(self):
        pre = parse()
        kwargs = {'transition': C.F.successor(pre), 'archive_pointers': C.F.archive_pointers(pre), 'profile': 'group-v1'}
        candidate = M.derive_hot_pair_v2(pre, **kwargs, **C.F.LIMITS)
        sizes = {role: len(candidate[role.lower() + '_bytes']) for role in ('STATE', 'ROADMAP')}
        self.assertEqual(M.derive_hot_pair_v2(pre, **kwargs, max_state_bytes=sizes['STATE'],
                                             max_roadmap_bytes=sizes['ROADMAP'])['state_bytes'], candidate['state_bytes'])
        for role in ('STATE', 'ROADMAP'):
            limits = {'max_state_bytes': sizes['STATE'], 'max_roadmap_bytes': sizes['ROADMAP']}
            limits['max_' + role.lower() + '_bytes'] -= 1
            with self.assertRaisesRegex(M.ProjectionV2Error, 'complete protected projection exceeds'):
                M.derive_hot_pair_v2(pre, **kwargs, **limits)


if __name__ == '__main__':
    unittest.main()
