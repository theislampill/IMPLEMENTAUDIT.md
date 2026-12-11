"""Final-form admission and source thresholds, without publishing or allocating."""
import importlib.util
from pathlib import Path
import unittest

import protected_projection_v2_test as fixture

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("rotation_gate", ROOT / "skills/implementaudit/scripts/rotate-canonical-state.py")
R = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(R)
H = R._hot_projection_module


class Admission(unittest.TestCase):
    def setUp(self):
        state, roadmap, owners, artifacts = fixture.fixture_pair()
        self.p = H.parse_canonical_pair_v2(state, roadmap, owner_map=owners, artifacts=artifacts)
        self.current = self.p["current_continuity"]
        self.controller = "a" * 48
        self.pred = dict(controller=self.controller, head="3"*40, tree="4"*40,
                         claim_id="claim", run_root_identity="run", invalidation_oid=self.current["invalidation_oid"])
        self.p["current_receipt_ref_oid"] = H._v2_receipt_ref(self.controller, self.current["continuity_epoch"]) + "@" + "a"*40

    def gate(self, a, b, kind=None, boundary=None, profile="pooled-pair-v1", retained=False):
        R._check_preparation_final_output(self.p, self.pred, H._v2_next(self.current["projection_generation_id"]),
            a, b, output_profile=profile, preparation_kind=kind, native_boundary=boundary, retained_archive=retained)

    def delta(self, kind, boundary, encoding):
        recovery = kind is None
        t = fixture.successor(self.p, recovery)
        if recovery:
            token = H._v2_receipt_ref(self.controller, t["failed_transition_epoch"]) + "@" + "b"*40
            t.update(predecessor_receipt_ref_oid=token, failed_transition_receipt_ref_oid=token)
        else:
            t.update(transition_kind=kind, schema_version="implementaudit."+kind+"-transition.v1", boundary=boundary)
        t["expected_receipt_ref"] = H._v2_receipt_ref(self.controller, t["continuity_epoch"])
        body = dict(role="STATE", continuity=self.current, transition=None)
        if encoding:
            body[H._V4_KEY] = encoding
            self.p["bodies"]["STATE"][H._V4_KEY] = encoding
        identity = dict(candidate="3"*40, tree="4"*40)
        draft = H._v2_render(body, "next", identity)
        return len(H._v2_render(dict(body, transition=t), "next", identity)) - len(draft)

    def test_limits(self):
        cases = [(None, None), ("c02-correction", "erroneous-invalidation-correction")]
        cases += [("native-resume", b) for b in sorted(H._V2_NATIVE_BOUNDARIES)]
        for kind, boundary in cases:
            for encoding in (None, "columns-v1", "columns-v2"):
                with self.subTest(kind=kind, boundary=boundary, encoding=encoding):
                    self.setUp()
                    if kind:
                        self.current["expected_receipt_schema"] = "implementaudit.continuity-receipt.v3"
                    delta = self.delta(kind, boundary, encoding)
                    for profile, offset in ((None, 0), ("pooled-pair-v1", 10000)):
                        for sign in (-1, 1):
                            a, b = 65536-delta+sign*offset, 65536-delta-sign*offset
                            self.gate(a, b, kind, boundary, profile)
                            with self.assertRaisesRegex(R.RotationError, "already used.*final form"):
                                self.gate(a+(sign>0), b+(sign<0), kind, boundary, profile, True)

    def test_exhaustion(self):
        for field in ("projection_generation_id", "continuity_epoch"):
            self.setUp()
            self.current[field] = "GFFFE"
            with self.assertRaisesRegex(R.RotationError, "archive retained"):
                self.gate(100, 100)

    def test_independent_source_predicates(self):
        self.assertEqual(R.rotation_trigger_v1(128422, 33101, 2501), ["TOKENS"])
        self.assertEqual(R.rotation_trigger_v1(131071, 32767, 2501), [])
        self.assertEqual(R.rotation_trigger_v1(131072, 32768, 2500), ["BYTES", "TOKENS", "CONTEXT_HEALTH"])
        self.assertTrue(R.rotation_payoff_v1(32768, 8192))
        self.assertFalse(R.rotation_payoff_v1(32767, 8192))
        self.assertFalse(R.rotation_payoff_v1(32768, 8191))


if __name__ == "__main__":
    unittest.main()
