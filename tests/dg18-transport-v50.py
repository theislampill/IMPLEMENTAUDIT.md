"""V50 source and acquisition controls. No native or controller operation."""
import hashlib
import importlib.util
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path("skills/implementaudit/scripts")
CORE = ROOT / SCRIPTS
CURRENT = "dg18-strict-reader-v1"
PREVIOUS = "dg18-ordinary-progress-final-integration-v1"
OLD = "dg18-final-admission-final-integration-v1"


def load(path):
    spec = importlib.util.spec_from_file_location("v50_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SealedContinuity(unittest.TestCase):
    def setUp(self):
        self.transport = load(ROOT / "scripts/work-graph-continuity-transport.py")

    def test_versioned_acquisition(self):
        t = self.transport
        for name, total in ((OLD, 1053052), (PREVIOUS, 1088582)):
            profile = t.SOURCE_PROFILES_V1[name]
            self.assertEqual(sum(r[1] for r in profile), total)
            self.assertEqual(t.source_budget_v1((profile,)), 1048576)
        previous = t.SOURCE_PROFILES_V1["dg18-typed-continuity-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1160181)
        previous = t.SOURCE_PROFILES_V1["dg18-selected-action-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1159657)
        previous = t.SOURCE_PROFILES_V1["dg18-serial-archive-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1154766)
        previous = t.SOURCE_PROFILES_V1["dg18-receiving-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1153340)
        previous = t.SOURCE_PROFILES_V1["dg18-lifecycle-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1152879)
        previous = t.SOURCE_PROFILES_V1["dg18-window-v2-projection-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1153585)
        previous = t.SOURCE_PROFILES_V1["dg18-discharge-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1153751)
        previous = t.SOURCE_PROFILES_V1["dg18-bracket-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1154901)
        previous = t.SOURCE_PROFILES_V1["dg18-counter-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1157959)
        previous = t.SOURCE_PROFILES_V1["dg18-review-binding-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1158133)
        previous = t.SOURCE_PROFILES_V1["dg18-retention-close-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1158273)
        previous = t.SOURCE_PROFILES_V1["dg18-owner-heap-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1158542)
        previous = t.SOURCE_PROFILES_V1["dg18-recovery-fence-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1158765)
        previous = t.SOURCE_PROFILES_V1["dg18-join-reuse-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1158624)
        previous = t.SOURCE_PROFILES_V1["dg18-phase-evidence-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1158261)
        previous = t.SOURCE_PROFILES_V1["dg18-phase-fields-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1158839)
        previous = t.SOURCE_PROFILES_V1["dg18-phase-status-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1158353)
        previous = t.SOURCE_PROFILES_V1["dg18-phase-admission-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1158324)
        previous = t.SOURCE_PROFILES_V1["dg18-phase-outcome-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1155444)
        previous = t.SOURCE_PROFILES_V1["dg18-phase-interval-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1154563)
        previous = t.SOURCE_PROFILES_V1["dg18-phase-live-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1153033)
        previous = t.SOURCE_PROFILES_V1["dg18-phase-physical-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1153935)
        previous = t.SOURCE_PROFILES_V1["dg18-phase-declaration-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1153870)
        previous = t.SOURCE_PROFILES_V1["dg18-phase-boundary-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1155908)
        previous = t.SOURCE_PROFILES_V1["dg18-phase-receiving-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1156163)
        previous = t.SOURCE_PROFILES_V1["dg18-phase-scope-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1156291)
        previous = t.SOURCE_PROFILES_V1["dg18-phase-selection-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1156383)
        previous = t.SOURCE_PROFILES_V1["dg18-phase-membership-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1155995)
        previous = t.SOURCE_PROFILES_V1["dg18-record-selection-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1161768)
        previous = t.SOURCE_PROFILES_V1["dg18-epoch-scope-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1161971)
        previous = t.SOURCE_PROFILES_V1["dg18-discovery-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1163254)
        previous = t.SOURCE_PROFILES_V1["dg18-phase-observation-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1163335)
        previous = t.SOURCE_PROFILES_V1["dg18-handoff-exclusive-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1163504)
        previous = t.SOURCE_PROFILES_V1["dg18-fence-boundary-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1176225)
        previous = t.SOURCE_PROFILES_V1["dg18-capture-bank-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1176540)
        previous = t.SOURCE_PROFILES_V1["dg18-stream-identity-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1177303)
        previous = t.SOURCE_PROFILES_V1["dg18-declaration-syntax-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1183541)
        previous = t.SOURCE_PROFILES_V1["dg18-comment-boundary-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1183595)
        previous = t.SOURCE_PROFILES_V1["dg18-expansion-extent-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1183958)
        previous = t.SOURCE_PROFILES_V1["dg18-invocation-roles-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1189203)
        previous = t.SOURCE_PROFILES_V1["dg18-writer-effects-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1192061)
        previous = t.SOURCE_PROFILES_V1["dg18-field-ownership-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1196343)
        previous = t.SOURCE_PROFILES_V1["dg18-positive-domain-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1201230)
        previous = t.SOURCE_PROFILES_V1["dg18-stage-reading-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1206906)
        previous = t.SOURCE_PROFILES_V1["dg18-quote-wrapper-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1212956)
        previous = t.SOURCE_PROFILES_V1["dg18-alias-boundary-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1213607)
        previous = t.SOURCE_PROFILES_V1["dg18-apostrophe-alias-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1216209)
        previous = t.SOURCE_PROFILES_V1["dg18-scalar-producer-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1216350)
        previous = t.SOURCE_PROFILES_V1["dg18-battery-corrective-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1216620)
        previous = t.SOURCE_PROFILES_V1["dg18-phase-custody-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1216919)
        previous = t.SOURCE_PROFILES_V1["dg18-bank-discovery-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1217924)
        previous = t.SOURCE_PROFILES_V1["dg18-retained-identity-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1220177)
        previous = t.SOURCE_PROFILES_V1["dg18-physical-member-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1222512)
        previous = t.SOURCE_PROFILES_V1["dg18-live-phase-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1224576)
        previous = t.SOURCE_PROFILES_V1["dg18-selector-scope-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1227271)
        previous = t.SOURCE_PROFILES_V1["dg18-phase-record-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1228336)
        previous = t.SOURCE_PROFILES_V1["dg18-andon-layout-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1229833)
        previous = t.SOURCE_PROFILES_V1["dg18-live-line-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1230557)
        previous = t.SOURCE_PROFILES_V1["dg18-record-binding-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1232479)
        previous = t.SOURCE_PROFILES_V1["dg18-record-owner-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1233445)
        previous = t.SOURCE_PROFILES_V1["dg18-lesson-proof-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1234386)
        previous = t.SOURCE_PROFILES_V1["dg18-chain-scope-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1235132)
        previous = t.SOURCE_PROFILES_V1["dg18-record-domain-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1235500)
        previous = t.SOURCE_PROFILES_V1["dg18-record-input-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1236003)
        previous = t.SOURCE_PROFILES_V1["dg18-record-narrow-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1240372)
        previous = t.SOURCE_PROFILES_V1["dg18-record-grammar-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1245066)
        previous = t.SOURCE_PROFILES_V1["dg18-record-receiving-v1"]
        self.assertEqual(t.source_budget_v1((previous,)), 1246424)
        previous = t.SOURCE_PROFILES_V1["dg18-record-structure-v10"]
        self.assertEqual(t.source_budget_v1((previous,)), 1305225)
        profile = t.SOURCE_PROFILES_V1[CURRENT]
        self.assertEqual(t.source_budget_v1((profile,)), 1270758)
        self.assertEqual(len(profile), 9)
        self.assertEqual(profile[-2][0], "canonical_typed_pair.py")
        self.assertEqual(t.source_budget_v1((profile,)), sum(r[1] for r in profile))
        self.assertEqual(t.source_budget_v1((profile[:-1],)), 1048576)
        self.assertEqual(t.source_budget_v1((profile, profile)), 1048576)
        foreign = profile[:-1] + ((profile[-1][0], profile[-1][1]+1, *profile[-1][2:]),)
        self.assertEqual(t.source_budget_v1((foreign,)), 1048576)
        self.assertFalse(t._windows_core_profile_v1(foreign))

    def test_exact_and_invalid_members(self):
        t = self.transport
        profile = t.SOURCE_PROFILES_V1[CURRENT]
        rows = tuple((str(CORE / n), (CORE / n).read_bytes()) for n, *_ in profile)
        self.assertEqual(t._source_profile(rows), t._platform_source_profile_v1(profile))
        for i, (path, raw) in enumerate(rows):
            with self.subTest(member=path):
                for delta in ((), (("foreign", raw),), ((path, raw + b"x"),),
                              ((path, bytes([raw[0] ^ 1]) + raw[1:]),), ((path, raw), (path, raw))):
                    with self.assertRaises(t.ContinuityTransportError):
                        t._source_profile(rows[:i] + delta + rows[i+1:])
        with self.assertRaises(t.ContinuityTransportError):
            t._source_profile(rows[::-1])

    def test_compiler_profiles(self):
        for source in (CORE, ROOT/"source-peers/route-graph"/SCRIPTS):
            with self.subTest(copy=str(source)), tempfile.TemporaryDirectory() as d:
                root = Path(d).resolve()
                scripts = root / SCRIPTS
                scripts.mkdir(parents=True)
                (root/"scripts").mkdir()
                for name in ("work-graph-continuity-transport.py","operational-evidence.py","operational_query_policy.py"):
                    shutil.copy2(ROOT/"scripts"/name, root/"scripts"/name)
                for name, *_ in self.transport.SOURCE_PROFILES_V1[CURRENT]:
                    shutil.copy2(CORE/name, scripts/name)
                shutil.copy2(source/"compile-work-graph.py", scripts/"compile-work-graph.py")
                graph = load(scripts/"compile-work-graph.py")
                owner, _, _ = graph._native_static_owner_module_v1()
                args = [owner, (scripts/"claim-run.sh").read_bytes(), (scripts/"validate-run-root.sh").read_bytes()]
                _, sources, _ = graph._native_six_source_transport_v1(*args)
                self.assertEqual(len(sources), 9)
                profile = self.transport.SOURCE_PROFILES_V1[CURRENT]
                limit = self.transport.source_budget_v1((profile,))
                # Isolate the aggregate guard. The final file is exactly its
                # allowed size; the supplied aggregate is one byte too small.
                for remaining in (limit, limit - 1):
                    budget = {"remaining": remaining}
                    for name, length, digest, _ in profile[:-1]:
                        raw, _ = graph._native_static_file_v1(owner, scripts/name, length, budget)
                        self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
                    name, length, digest, _ = profile[-1]
                    if remaining == limit:
                        raw, _ = graph._native_static_file_v1(owner, scripts/name, length, budget)
                        self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
                        self.assertEqual(budget["remaining"], 0)
                    else:
                        self.assertEqual(budget["remaining"], length - 1)
                        with self.assertRaises(graph.WorkGraphError):
                            graph._native_static_file_v1(owner, scripts/name, length, budget)
                for version, commit in (
                    (OLD, "54a125bc70b680c0656bf0a2ed95169a2e55100a"),
                    (PREVIOUS, "6b2e9a6e642792389aa0570e8a6aaf8c5a68d906"),
                ):
                    historical = self.transport.SOURCE_PROFILES_V1[version]
                    for name, length, digest, _ in historical:
                        data = subprocess.check_output([
                            "git", "-C", str(ROOT), "cat-file", "blob",
                            f"{commit}:{SCRIPTS.as_posix()}/{name}",
                        ])
                        self.assertEqual((len(data), hashlib.sha256(data).hexdigest()), (length, digest))
                        (scripts/name).write_bytes(data)
                    helpers = [(scripts/name).read_bytes() for name, *_ in historical[:2]]
                    with self.assertRaisesRegex(graph.WorkGraphError, "custody or byte bound"):
                        graph._native_six_source_transport_v1(owner, *helpers)
                for name, *_ in profile:
                    shutil.copy2(CORE/name, scripts/name)
                graph._native_six_source_transport_v1(*args)
                tail = scripts/"read-canonical-pair.py"
                original = tail.read_bytes()
                tail.write_bytes(original+b"x")
                with self.assertRaises(graph.WorkGraphError):
                    graph._native_six_source_transport_v1(*args)
                tail.write_bytes(original)
                typed = scripts/"canonical_typed_pair.py"
                raw = typed.read_bytes()
                typed.write_bytes(b"x" + raw[1:])
                with self.assertRaises(graph.WorkGraphError):
                    graph._native_six_source_transport_v1(*args)
                typed.rename(scripts/"foreign.py")
                with self.assertRaises(graph.WorkGraphError):
                    graph._native_six_source_transport_v1(*args)


if __name__ == "__main__":
    unittest.main(verbosity=2)
