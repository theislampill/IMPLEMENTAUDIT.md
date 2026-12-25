#!/usr/bin/env python3
"""Historical fixture integrity and explicit current-source refusal controls.

These checks qualify source admission only. They execute no original live leaf,
import no receipt, and do not replace current composite-prefix qualification.
"""
import hashlib
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
    return module


H = load("historical_test_inputs", ROOT / "tests/work-graph-historical-fixture.py")
A = load("current_finite_owner", ROOT / "scripts/qualify-work-graph-finite-leaf.py")


class HistoricalInputCases(unittest.TestCase):
    def test_exact_specimens_and_original_registry_are_retained(self):
        for name, row in {**H.MANIFEST["files"], **H.SUPPLEMENTAL}.items():
            with self.subTest(path=name):
                raw = H.original(name)
                self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()),
                                 (row["bytes"], row["sha256"]))
                self.assertIn(row["mode"], (0o644, 0o755))
        self.assertEqual(hashlib.sha256(H.original(A.REGISTRY)).hexdigest(), A.REGISTRY_SHA256)
        self.assertEqual(hashlib.sha256(H.original(A.PREFIX_HELPER)).hexdigest(), A.PREFIX_HELPER_SHA256)
        for profile in (name for name in A._CONTRACTS if name not in A.COMPOSITE_CUSTODY_APPEND_PROFILES):
            contract = A.contract_for(profile)
            for name, expected in {**contract["programs"], **contract.get("pinned_data", {})}.items():
                with self.subTest(profile=profile, pin=name):
                    self.assertEqual(hashlib.sha256(H.selected_input_bytes(name, expected)).hexdigest(), expected,
                                     "each fixture must use its exact selected source profile")
        # Reference specimens do not recursively enter the acquired tests/fixtures subjects.
        self.assertEqual(H.COLLECTION, ROOT / "test-support/work-graph-registry")

    def test_runner_successor_selection_preserves_historical_default(self):
        name = "scripts/run-work-graph-verifier.sh"
        old = H.original(name)
        current_pin = "6f6d2bdbcf8350d6b370d37a5e15f4ddb73d336b5bc42d941540f3269613150f"
        self.assertEqual(H.input_bytes(name), old)
        retained = H.selected_input_bytes(name, current_pin)
        self.assertEqual((len(retained), hashlib.sha256(retained).hexdigest()), (15266, current_pin))
        self.assertNotEqual(retained, old)
        self.assertNotEqual(retained, (ROOT / name).read_bytes())
        with self.assertRaisesRegex(ValueError, "selected source pin"):
            H.selected_input_bytes(name, "0" * 64)
        with tempfile.TemporaryDirectory() as temporary:
            changed_collection = Path(temporary)
            path = changed_collection / H.ORIGINAL105_RUNNER["specimen"]
            path.parent.mkdir(parents=True)
            changed = retained[:-1] + b"X"
            path.write_bytes(changed)
            with mock.patch.object(H, "COLLECTION", changed_collection):
                with self.assertRaisesRegex(ValueError, "selected source pin"):
                    H.selected_input_bytes(name, current_pin)
            self.assertEqual(path.read_bytes(), changed)
        self.assertEqual(H.input_bytes(name), old)

    def test_changed_specimen_refuses_without_repairing_it(self):
        name = A.REGISTRY
        with tempfile.TemporaryDirectory() as temporary:
            collection = Path(temporary)
            path = collection / H.MANIFEST["files"][name]["specimen"]
            path.parent.mkdir(parents=True)
            changed = H.original(name) + b"\n"
            path.write_bytes(changed)
            with mock.patch.object(H, "COLLECTION", collection):
                with self.assertRaisesRegex(ValueError, "historical specimen changed"):
                    H.original(name)
            self.assertEqual(path.read_bytes(), changed)

    def test_registry_preimages_refuse_current_pins_and_changed_specimens(self):
        for name, expected in A.contract_for(A.REGISTRY_PROFILE)["programs"].items():
            with self.subTest(path=name):
                old = H.selected_input_bytes(name, expected)
                current = (ROOT / name).read_bytes()
                self.assertNotEqual(old, current)
                self.assertEqual(H.input_mode(name), 0o644)
                with self.assertRaisesRegex(ValueError, "selected source pin"):
                    H.selected_input_bytes(name, hashlib.sha256(current).hexdigest())
                with tempfile.TemporaryDirectory() as temporary:
                    collection = Path(temporary)
                    path = collection / H.SUPPLEMENTAL[name]["specimen"]
                    path.parent.mkdir(parents=True)
                    changed = old[:-1] + b"X"
                    path.write_bytes(changed)
                    with mock.patch.object(H, "COLLECTION", collection):
                        with self.assertRaisesRegex(ValueError, "historical specimen changed"):
                            H.selected_input_bytes(name, expected)
                    self.assertEqual(path.read_bytes(), changed)

    def test_commit_wrapper_preimage_refuses_current_pin_and_changed_specimen(self):
        name = "tests/commit-message-contract.test.sh"
        expected = A.contract_for(A.COMMIT_PROFILE)["programs"][name]
        old = H.selected_input_bytes(name, expected)
        self.assertEqual((len(old), hashlib.sha256(old).hexdigest()), (3906, expected))
        self.assertEqual(H.input_mode(name), 0o644)
        current = (ROOT / name).read_bytes()
        self.assertNotEqual(old, current)
        with self.assertRaisesRegex(ValueError, "selected source pin"):
            H.selected_input_bytes(name, hashlib.sha256(current).hexdigest())
        with tempfile.TemporaryDirectory() as temporary:
            collection = Path(temporary)
            path = collection / H.SUPPLEMENTAL[name]["specimen"]
            path.parent.mkdir(parents=True)
            changed = old[:-1] + b"X"
            self.assertEqual(len(changed), len(old))
            path.write_bytes(changed)
            with mock.patch.object(H, "COLLECTION", collection):
                with self.assertRaisesRegex(ValueError, "historical specimen changed"):
                    H.selected_input_bytes(name, expected)
            self.assertEqual(path.read_bytes(), changed)
        self.assertEqual((ROOT / name).read_bytes(), current)

    @unittest.skipUnless(sys.platform == "linux", "finite source admission requires Linux")
    def test_commit_wrapper_current_substitution_refuses_before_session(self):
        name = "tests/commit-message-contract.test.sh"
        current = (ROOT / name).read_bytes()
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "source"
            for path in A.source_paths(A.COMMIT_PROFILE):
                H.copy_input(path, source / path)
            state, _ = A.snapshot_source(H.P, source, {}, profile=A.COMMIT_PROFILE)
            self.assertEqual(len(state["files"]), 31)
            selected = source / name
            self.assertNotEqual(selected.read_bytes(), current)
            selected.write_bytes(current)
            with self.assertRaisesRegex(ValueError, "unsupported finite-leaf executable or registry source"):
                A.snapshot_source(H.P, source, {}, profile=A.COMMIT_PROFILE)
            self.assertEqual(selected.read_bytes(), current)
            self.assertFalse(list(Path(temporary).rglob("receipt.json")))
        self.assertEqual((ROOT / name).read_bytes(), current)

    @unittest.skipUnless(sys.platform == "linux", "physical source descriptors require Linux")
    def test_readme_fixture_preserves_completion_pin_and_refuses_current_substitution(self):
        name = "scripts/work-graph-completion.py"
        with tempfile.TemporaryDirectory() as temporary:
            engine = H.copy_readme_engine(Path(temporary) / "engine")
            selected = engine / name
            self.assertEqual(hashlib.sha256(selected.read_bytes()).hexdigest(),
                             "1a73009c7085c66797d9310258b2b1d723f304a0034cbc6a7ce16e1c97283b92")
            loader = load("historical_completion_loader", engine / "scripts/load-work-graph-readme-effect.py")
            loader._load_owner()  # The complete selected historical closure loads.
            selected.write_bytes((ROOT / name).read_bytes())
            with mock.patch.object(loader._Engine, "execute") as executed:
                with self.assertRaisesRegex(ValueError, "unsupported fixed engine source"):
                    loader._load_owner()
            executed.assert_not_called()
            self.assertEqual(selected.read_bytes(), (ROOT / name).read_bytes())

    def test_changed_supplemental_completion_refuses_without_repair(self):
        name = "scripts/work-graph-completion.py"
        with tempfile.TemporaryDirectory() as temporary:
            collection = Path(temporary)
            path = collection / H.SUPPLEMENTAL[name]["specimen"]
            path.parent.mkdir(parents=True)
            changed = H.original(name) + b"\nchanged specimen\n"
            path.write_bytes(changed)
            with mock.patch.object(H, "COLLECTION", collection):
                with self.assertRaisesRegex(ValueError, "historical specimen changed"):
                    H.input_bytes(name)
            self.assertEqual(path.read_bytes(), changed)

    def test_validator_preimages_refuse_current_pins_and_changed_specimens(self):
        # These exact historical inputs are separate from the repaired current
        # validators. Neither a current pin nor same-size specimen corruption
        # may be accepted as a historical source selection.
        expected_inputs = {
            "skills/implementaudit/scripts/validate-phase.sh":
                (45816, "07b2e04ba9aefffc572ac9cf60ecddf88654a26590aaa045dadf464da7bc7dab", 0o755),
            "skills/implementaudit/scripts/check-closure-surface.sh":
                (94842, "ba994fed1fb6c5d4688627bd31a577e7ce6fec5f6214fa3cc1093c9b70337ed7", 0o644),
        }
        for name, (size, expected, mode) in expected_inputs.items():
            with self.subTest(path=name):
                old = H.selected_input_bytes(name, expected)
                self.assertEqual((len(old), hashlib.sha256(old).hexdigest()), (size, expected))
                self.assertEqual(H.input_mode(name), mode)
                current = (ROOT / name).read_bytes()
                self.assertNotEqual(old, current)
                with self.assertRaisesRegex(ValueError, "selected source pin"):
                    H.selected_input_bytes(name, hashlib.sha256(current).hexdigest())
                with tempfile.TemporaryDirectory() as temporary:
                    collection = Path(temporary)
                    path = collection / H.SUPPLEMENTAL[name]["specimen"]
                    path.parent.mkdir(parents=True)
                    changed = old[:-1] + b"X"
                    self.assertNotEqual(changed, old)
                    path.write_bytes(changed)
                    with mock.patch.object(H, "COLLECTION", collection):
                        with self.assertRaisesRegex(ValueError, "historical specimen changed"):
                            H.selected_input_bytes(name, expected)
                    self.assertEqual(path.read_bytes(), changed)
                self.assertEqual((ROOT / name).read_bytes(), current)

    def test_qualification_preimages_refuse_current_pins_and_changed_specimens(self):
        # Exact cbb616cc inputs remain separate from the changed current
        # acceptance fixtures. Copying occurs only during fixture construction.
        expected_inputs = {
            "tests/lean-discipline.test.sh":
                (9724, "bef7d7bda08172f7a8aa709db10003a8709d9448bf552bf8b2fba157c1a30b3c"),
            "fixtures/semantic-preservation/test-cases.sh":
                (3388, "d1e398c230f2762c10580409d4ffb6a47ce64075dff6b641ea1d322b769c7194"),
            "fixtures/e2e-mini-audit-loop/phase-1.md":
                (5194, "44a48a1a22e8bb7a783aa0b4c3608e2d75afe4ad4d74ac720931f759b7cde06b"),
        }
        for name, (size, expected) in expected_inputs.items():
            with self.subTest(path=name):
                old = H.selected_input_bytes(name, expected)
                self.assertEqual((len(old), hashlib.sha256(old).hexdigest()), (size, expected))
                self.assertEqual(H.input_mode(name), 0o644)
                current = (ROOT / name).read_bytes()
                self.assertNotEqual(old, current)
                with self.assertRaisesRegex(ValueError, "selected source pin"):
                    H.selected_input_bytes(name, hashlib.sha256(current).hexdigest())
                with tempfile.TemporaryDirectory() as temporary:
                    copied = Path(temporary) / "copied-input"
                    H.copy_input(name, copied)
                    self.assertEqual(copied.read_bytes(), old)
                    self.assertEqual(copied.stat().st_mode & 0o777, 0o644)
                    collection = Path(temporary) / "collection"
                    path = collection / H.SUPPLEMENTAL[name]["specimen"]
                    path.parent.mkdir(parents=True)
                    changed = old[:-1] + b"X"
                    self.assertEqual(len(changed), len(old))
                    self.assertNotEqual(changed, old)
                    path.write_bytes(changed)
                    with mock.patch.object(H, "COLLECTION", collection):
                        with self.assertRaisesRegex(ValueError, "historical specimen changed"):
                            H.selected_input_bytes(name, expected)
                    self.assertEqual(path.read_bytes(), changed)
                self.assertEqual((ROOT / name).read_bytes(), current)


    def test_physical_finite_engine_uses_current_code_and_exact_old_dependency(self):
        self.assertEqual(H.Q.ROOT, H.ENGINE_ROOT)
        self.assertEqual(H.Q.LOADED_DRIVER_PATH, H.ENGINE_ROOT / H.ENGINE_NAMES[0])
        retained = {path: A.contract_for(profile)["prefix_helper_sha256"]
                    for profile, path in A.RETAINED_PREFIX_HELPERS.items()}
        for name in H.ENGINE_NAMES:
            if name == A.PREFIX_HELPER:
                expected = H.original(name)
                mode = (ROOT / name).stat().st_mode & 0o777
            elif name == A.RUNNER:
                expected = H.selected_input_bytes(name, H.ORIGINAL105_RUNNER["sha256"])
                mode = (ROOT / name).stat().st_mode & 0o777
            else:
                expected, mode = H.engine_input(name)
                if name in retained:
                    self.assertEqual(hashlib.sha256(expected).hexdigest(), retained[name])
            installed = H.ENGINE_ROOT / name
            self.assertEqual(installed.read_bytes(), expected)
            if sys.platform != "win32":
                self.assertEqual(installed.stat().st_mode & 0o777, mode)

    def test_all_historical_selectors_refuse_current_registry(self):
        old, current = H.original(A.REGISTRY), (ROOT / A.REGISTRY).read_bytes()
        self.assertNotEqual(old, current)
        for profile in (name for name in A._CONTRACTS if name not in A.COMPOSITE_CUSTODY_APPEND_PROFILES):
            with self.subTest(profile=profile):
                graph, scope, node = A.select_node(H.Q.WG, old, H.P.ENVIRONMENT, profile=profile)
                self.assertEqual(len(graph["nodes"]), 117)
                self.assertEqual(scope["profile"], profile)
                with self.assertRaisesRegex(ValueError, "registry"):
                    A.select_node(H.Q.WG, current, H.P.ENVIRONMENT, profile=profile)
                with self.assertRaisesRegex(ValueError, "registry"):
                    A.select_node(H.Q.WG, old + b"\n", H.P.ENVIRONMENT, profile=profile)

    def test_current_factory_cannot_use_old_profile_or_create_evidence(self):
        current = load("actual_current_factory", ROOT / "scripts/qualify-work-graph-verifier.py")
        with tempfile.TemporaryDirectory() as temporary:
            for number, profile in enumerate(name for name in A._CONTRACTS if name not in A.COMPOSITE_CUSTODY_APPEND_PROFILES):
                output = Path(temporary) / str(number)
                with self.subTest(profile=profile), self.assertRaisesRegex(ValueError, "captured prefix helper"):
                    current.create_finite_leaf_session(ROOT, output, profile=profile)
                self.assertFalse(output.exists())

    @unittest.skipUnless(sys.platform == "linux", "physical source descriptors require Linux")
    def test_current_readme_closure_refuses_before_dependent_execution(self):
        current = load("actual_current_readme_loader", ROOT / "scripts/load-work-graph-readme-effect.py")
        with mock.patch.object(current._Engine, "execute") as executed:
            with self.assertRaisesRegex(ValueError, "unsupported fixed engine source"):
                current._load_owner()
        executed.assert_not_called()


@unittest.skipUnless(sys.platform == "linux", "finite source admission requires Linux")
class ChangedCurrentInputCases(unittest.TestCase):
    def test_all_changed_populations_refuse_before_runtime_or_receipt(self):
        cases = {
            A.REGISTRY_PROFILE: ("finite-batch", "RegistryAdmissionCases"),
            A.ACTION_SELECTION_PROFILE: ("action-selection", "SourceCases"),
            A.INTERNAL_ROUTING_PROFILE: ("internal-routing", "AdmissionCases"),
            A.AUDIT_OBJECT_CONTRACT_PROFILE: ("audit-object-contract", "AdmissionCases"),
            A.RESPEC_PROFILE: ("respec-impact-set", "AdmissionCases"),
            A.MARKER_PROFILE: ("finite-batch", "MarkerAdmissionCases"),
            A.TERMINAL_PROFILE: ("recursive", "TerminalAdmission"),
            A.AUTHORIZATION_PROFILE: ("planning", "AuthorizationAdmission"),
            A.BOOTSTRAP_BUDGET_PROFILE: ("bootstrap-budget", "AdmissionCases"),
            A.LEAN_DISCIPLINE_PROFILE: ("lean-discipline", "AdmissionCases"),
            A.SKILL_LAYOUT_PROFILE: ("skill-layout", "AdmissionCases"),
            A.RETENTION_PROFILE: ("audit-retention", "AdmissionCases"),
            A.CLAIM_BOUNDARY_PROFILE: ("claim-boundary", "AdmissionCases"),
            A.TERMINOLOGY_PROFILE: ("terminology", "AdmissionCases"),
            A.COMMIT_PROFILE: ("finite-next", "CommitAdmission"),
            A.MINI_AUDIT_PROFILE: ("mini-audit-loop", "CatalogCases"),
            A.INSTALLED_PROFILE: ("installed", "AdmissionCases"),
            A.SAFEGUARD_PROFILE: ("safeguard", "AdmissionCases"),
        }
        changed = {}
        for profile, contract in A._CONTRACTS.items():
            for name, pin in dict(contract["programs"], **contract.get("pinned_data", {})).items():
                if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != pin:
                    changed.setdefault(profile, []).append(name)
        self.assertEqual(set(changed), set(cases))
        for profile, names in changed.items():
            stem, class_name = cases[profile]
            module = load("selected_" + stem.replace("-", "_"),
                          ROOT / ("tests/work-graph-" + stem + "-cases.py"))
            for name in names:
                fixture = getattr(module, class_name)()
                try:
                    fixture.setUp()
                    fixture.snapshot()  # Prove the selected positive is admissible first.
                    path = fixture.source / name
                    original = path.read_bytes()
                    current = (ROOT / name).read_bytes()
                    self.assertNotEqual(original, current)
                    refusal = "source|executable|pinned branch"
                    if len(current) > A.contract_for(profile)["bounds"]["file_bytes"]:
                        # Size admission precedes identity comparison.
                        refusal = r"^input file byte bound exceeded$"
                    path.write_bytes(current)
                    session = (fixture.session() if hasattr(fixture, "session") else
                               H.Q.create_finite_leaf_session(fixture.source, fixture.base / "evidence", profile=profile))
                    scope = session._acquire.__func__.__globals__
                    with mock.patch.object(session, "_observer", return_value=mock.sentinel.source_only), \
                         mock.patch.dict(scope, {"finite_runtime": mock.Mock(side_effect=AssertionError("runtime reached"))}), \
                         mock.patch.object(session, "_execute", side_effect=AssertionError("dispatch reached")):
                        with self.subTest(profile=profile, path=name), self.assertRaisesRegex(ValueError, refusal):
                            session.run()
                    self.assertEqual(session.dispatch_count, 0)
                    self.assertEqual(session._issued, {})
                    self.assertFalse(list(session.output.rglob("receipt.json")))
                    self.assertEqual(path.read_bytes(), current)  # Acquisition did not restore old input.
                finally:
                    fixture.doCleanups()


if __name__ == "__main__":
    unittest.main(verbosity=2)
