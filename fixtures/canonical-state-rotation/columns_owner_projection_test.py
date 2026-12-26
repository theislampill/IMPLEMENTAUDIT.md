#!/usr/bin/env python3
"""Private budget propagation and verified model-view controls.

Pure constructed operands; existing owner currentness and native qualification
are outside this bank. The transferred golden and its independent tables are
the oracle. No production function is replaced on a positive path.
"""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('_columns_owner_oracle', HERE / 'columns_v1_test.py')
C = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = C
spec.loader.exec_module(C)
M = C.MODULE


def keyed(case='full'):
    return {role: C.frame_body(raw) for role, raw in C.frames(case, 'keyed_v2').items()}


def parsed(case='full', compact=True):
    semantic = keyed(case)
    wire = C.oracle_encode(semantic) if compact else semantic
    state, roadmap, owners, artifacts = C.make_pair(wire, semantic)
    return M.parse_canonical_pair_v2(state, roadmap, owner_map=owners, artifacts=artifacts)


def oracle_view(pre, role):
    body = copy.deepcopy(pre['bodies'][role])
    body['payload'] = copy.deepcopy(pre['payload'][role])
    for owner, group, sub, (columns, _codes) in C.LISTS:
        if owner == role:
            rows = body['payload'][group]['value']
            rows = rows[sub] if sub else rows
            if rows:
                rows[:] = [list(columns)] + [[row[column] for column in columns] for row in rows]
    return C.canonical({'schema': 'implementaudit.canonical-model-view.v1',
                        'authority_ceiling': 'NO_CURRENTNESS_AUTHORITY',
                        'source_sha256': pre['source_hashes'][role], 'body': body}) + b'\n'


class ColumnsOwnerProjection(unittest.TestCase):
    def test_model_view_preserves_every_semantic_value_and_other_body_member(self):
        for case in ('full', 'empty'):
            for compact in (True, False):
                pre = parsed(case, compact)
                before = copy.deepcopy(pre)
                for role in ('STATE', 'ROADMAP'):
                    with self.subTest(case=case, compact=compact, role=role):
                        raw = M.render_canonical_model_view_v1(pre, role)
                        self.assertEqual(raw, oracle_view(pre, role))
                        self.assertEqual(M._v2_model_view_pair(pre['state_bytes'], pre['roadmap_bytes'],
                                                              role, M.PROTECTED_EXPANSION_LIMIT), raw)
                        view = json.loads(raw)
                        self.assertEqual(view['source_sha256'], C.sha(pre[role.lower() + '_bytes']))
                        body = view['body']
                        for owner, group, sub, (columns, codes) in C.LISTS:
                            if owner != role:
                                continue
                            rows = body['payload'][group]['value']
                            rows = rows[sub] if sub else rows
                            if rows:
                                self.assertEqual(rows[0], list(columns))
                                expanded = [dict(zip(columns, row)) for row in rows[1:]]
                                for row in expanded:
                                    for column, values in codes.items():
                                        self.assertIn(row[column], values)
                                rows[:] = expanded
                        self.assertEqual(body, dict(pre['bodies'][role], payload=pre['payload'][role]))
                self.assertEqual(pre, before)

    def test_model_read_revalidates_both_halves_and_complete_semantic_ownership(self):
        base = parsed()
        for role in ('STATE', 'ROADMAP'):
            for mutation in ('wire', 'payload', 'owner', 'artifact'):
                pre = copy.deepcopy(base)
                if mutation == 'wire':
                    other = 'roadmap_bytes' if role == 'STATE' else 'state_bytes'
                    pre[other] += b'\n'
                elif mutation == 'payload':
                    pre['payload']['STATE']['instructions']['value'][0]['status'] = 'REVOKED'
                elif mutation == 'owner':
                    pre['owner_map'][0]['value_sha256'] = '0' * 64
                else:
                    pre['artifacts']['evidence'] += b'x'
                with self.subTest(role=role, mutation=mutation):
                    with self.assertRaises(M.ProjectionV2Error):
                        M.render_canonical_model_view_v1(pre, role)

    def test_model_role_is_closed(self):
        pre = parsed()
        for role in ('state', 'BODY', '', None):
            with self.subTest(role=role), self.assertRaises(M.ProjectionV2Error):
                M.render_canonical_model_view_v1(pre, role)

    def test_residual_budget_reaches_revalidation_derivation_and_equivalence(self):
        pre = parsed()
        charge = C.GOLD['cases']['full']['expansion_charge']
        pointers = C.F.archive_pointers(pre)
        candidate = M._v2_derive(M._v2_revalidate(pre, charge), None, pointers, 100000, 100000, 'group-v1')
        for limit in (charge, charge + 1):
            self.assertEqual(M._v2_revalidate(pre, limit), pre)
            self.assertTrue(M._v2_verify(pre, candidate, limit)['equivalent'])
            self.assertEqual(M._v2_model_view(pre, 'STATE', limit), oracle_view(pre, 'STATE'))
            self.assertEqual(M._v2_model_view_pair(pre['state_bytes'], pre['roadmap_bytes'], 'STATE', limit),
                             oracle_view(pre, 'STATE'))
        with mock.patch.object(M, '_v2_clone', side_effect=AssertionError('allocation before bound')):
            for operation in (lambda: M._v2_revalidate(pre, charge - 1),
                              lambda: M._v2_verify(pre, candidate, charge - 1),
                              lambda: M._v2_model_view(pre, 'STATE', charge - 1),
                              lambda: M._v2_model_view_pair(pre['state_bytes'], pre['roadmap_bytes'], 'STATE', charge - 1)):
                with self.assertRaisesRegex(M.ProjectionV2Error, 'PROTECTED_EXPANSION_BOUND'):
                    operation()

    def test_private_pair_display_rejects_other_half_frame_and_profile_changes(self):
        pre = parsed()
        for role, changed_role in (('STATE', 'ROADMAP'), ('ROADMAP', 'STATE')):
            for mutation in ('profile', 'identity', 'frame', 'owner', 'schema'):
                bodies = copy.deepcopy(pre['bodies'])
                if mutation == 'profile':
                    bodies[changed_role]['protected_row_encoding'] = None
                elif mutation == 'identity':
                    bodies[changed_role]['pair_id'] += '-other'
                elif mutation == 'owner':
                    bodies[changed_role]['payload']['native_guards'] = {'owner': 'claim-run.sh', 'value': {}}
                elif mutation == 'schema':
                    bodies[changed_role]['schema_version'] = 'implementaudit.canonical-pair.v9'
                raw = C.F.render_pair(bodies)
                if mutation == 'frame':
                    raw[changed_role] += b'\n'
                with self.subTest(role=role, mutation=mutation), self.assertRaises(M.ProjectionV2Error):
                    M._v2_model_view_pair(raw['STATE'], raw['ROADMAP'], role, M.PROTECTED_EXPANSION_LIMIT)

    def test_archive_expansion_is_internal_and_preserves_frozen_population(self):
        self.assertFalse(hasattr(M, 'expand_archive_group_v1'))
        pre = parsed()
        expected = C.F.archive_pointers(pre)
        candidate = M.derive_hot_pair_v2(pre, transition=None, archive_pointers=expected,
                                       profile='group-v1', **C.F.LIMITS)
        self.assertEqual(M._expand_archive_group_v1(candidate['archive_pointers'][-1], pre), expected)
        self.assertTrue(M.verify_projection_equivalence_v2(pre, candidate)['equivalent'])


if __name__ == '__main__':
    unittest.main()
