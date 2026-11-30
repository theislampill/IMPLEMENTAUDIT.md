"""Issue #209's constructed source and portable consumer acceptance cases."""

import copy
import importlib.util
from pathlib import Path
import subprocess
import sys
import unittest


REPO = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "r53_completion_fixture", REPO / "tests/work-graph-completion-cases.py"
)
support = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(support)
SATISFIED = "SATISFIED_AT_DECLARED_RESULT_CONTRACT"


class DagCase(unittest.TestCase):
    def __init__(self, case_id, check):
        super().__init__()
        self.case_id = case_id
        self.check = check

    def __str__(self):
        return self.case_id

    def setUp(self):
        self.fixture = support.CompletionCases()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.consumer = self.fixture.consumer
        self.owner = self.fixture.owner
        self.graph_owner = self.consumer.wg
        self.fixture.state["context"]["host_capacity"] = 3
        self.node("JOIN")["independent_results"] = True
        self.fixture.write_source()

    def runTest(self):
        observed = self.check(self)
        print(f"{self.case_id} {observed}", flush=True)

    def node(self, name):
        return next(row for row in self.fixture.nodes if row["id"] == name)

    def add_active(self):
        self.fixture.nodes.append(support.node("ACTIVE", state="ACTIVE"))
        self.fixture.state["nodes"].append("ACTIVE")
        self.fixture.write_source()

    def input(self, name):
        return self.fixture.run / "inputs" / name.lower()

    def submit(self, view, *names, target="JOIN"):
        results = [self.fixture.result(view, name) for name in names]
        return self.consumer.accept(view, results, target, expected_old=self.consumer.history_digest)

    def join(self, target="JOIN"):
        return self.consumer.join(target, expected_old=self.consumer.history_digest)

    def graph(self):
        return self.graph_owner.read_native_run_v1(self.fixture.run)

    def exact_join(self, graph, dispatch, results, current=None):
        return self.graph_owner.reconcile_native_results_v1(
            graph, graph if current is None else current, dispatch, results, "JOIN"
        )

    def joined_commit(self):
        view = self.consumer.frontier()
        self.assertEqual(set(view["states"].values()), {"READY", "BLOCKED"})
        self.assertEqual(set(view["states"]), set(self.fixture.state["nodes"]))
        self.assertEqual(view["selected"], ["A", "B"])
        self.assertLessEqual(len(view["selected"]), view["free_capacity"])
        old = self.consumer.history_digest
        self.submit(view, "A", "B")
        self.assertNotEqual(old, self.consumer.history_digest)
        with self.assertRaisesRegex(self.owner.CompletionError, "writer"):
            self.owner.CompletionContract(self.fixture.run, self.fixture.root / "journal")
        result = self.join()
        self.assertEqual(result["status"], SATISFIED)
        self.assertEqual(result["retained_scopes"], {"A": ["A"], "B": ["B"]})
        self.assertFalse(result["replay"])
        after = self.consumer.transition()
        self.assertEqual(after["selected"], ["NEXT"])
        self.assertEqual(after["states"]["JOIN"], "DONE")
        self.assertNotEqual(after["dispatch_id"], view["dispatch_id"])
        return result["status"] + " NEXT_READY"

    def disjoint_selection(self):
        for name in ("A", "B"):
            self.node(name).update(
                writes=[f"semantic:lane-{name}"], acceptance=[f"scope:review-{name}"],
                resources=[f"scope:slot-{name}"], authority=[f"scope:lane-{name}"]
            )
        self.fixture.write_source()
        before = self.consumer.frontier()
        self.assertEqual(before["selected"], ["A", "B"])
        self.assertEqual(before["states"]["NEXT"], "BLOCKED")
        self.submit(before, "B")
        self.assertEqual(self.join()["missing"], ["A"])
        self.assertEqual(self.consumer.frontier()["states"]["NEXT"], "BLOCKED")
        self.submit(before, "A")
        self.assertEqual(self.consumer.frontier()["states"]["NEXT"], "BLOCKED")
        self.assertEqual(self.join()["status"], SATISFIED)
        self.assertEqual(self.consumer.frontier()["selected"], ["NEXT"])
        return "DISJOINT_SELECTION NAMED_JOIN_BEFORE_NEXT"

    def required_omission(self, *, compare_complete=False):
        view = self.consumer.frontier()
        self.assertEqual(view["selected"], ["A", "B"])
        self.submit(view, "A")
        before = self.consumer.history_digest
        result = self.join()
        self.assertEqual(result["status"], "PENDING")
        self.assertEqual(result["missing"], ["B"])
        self.assertEqual(self.consumer.history_digest, before)
        after = self.consumer.frontier()
        self.assertEqual(after["states"]["NEXT"], "BLOCKED")
        self.assertIn("DEPENDENCY", after["blocked"]["NEXT"])
        if compare_complete:
            self.submit(view, "B")
            self.assertEqual(self.join()["status"], SATISFIED)
        return result["status"] + " B_MISSING NEXT_BLOCKED"

    def graph_drift(self):
        view = self.consumer.frontier()
        held = self.fixture.result(view, "A")
        retained = self.submit(view, "B")["body"]["records"][0]
        self.input("A").write_bytes(b"changed A\n")
        before = self.consumer.history_digest
        with self.assertRaisesRegex(self.owner.CompletionError, "stale"):
            self.consumer.accept(view, [held], "JOIN", expected_old=before)
        after = self.consumer.transition()
        self.assertEqual(self.consumer.history_digest, before)
        self.assertEqual(
            [(r["node"], r["digest"]) for event in after["completion_events"]
             for r in event["records"]], [("B", retained["digest"])]
        )
        self.assertEqual(after["selected"], ["A"])
        self.assertEqual(after["states"]["JOIN"], "BLOCKED")
        self.assertNotEqual(after["source_graph_digest"], view["source_graph_digest"])
        return "STALE_RESULT_REFUSED B_RETAINED A_RECOMPUTED"

    def writer_conflict(self, *, compare_disjoint=False):
        for name in ("A", "B"):
            self.node(name).update(writes=[f"path:outputs/{name}", f"semantic:owner-{name}"])
        self.fixture.write_source()
        if compare_disjoint:
            self.assertEqual(self.consumer.frontier()["selected"], ["A", "B"])
        for name in ("A", "B"):
            self.node(name)["writes"][1] = "semantic:shared-owner"
            if not compare_disjoint:
                self.node(name)["acceptance"] = ["scope:review-joined-product"]
        self.fixture.write_source()
        view = self.consumer.frontier()
        self.assertEqual(view["selected"], ["A"])
        self.assertEqual(view["deferred"]["B"], "CONFLICT")
        self.submit(view, "A")
        self.assertEqual(self.join()["status"], "PENDING")
        self.assertEqual(self.consumer.frontier()["selected"], ["B"])
        self.assertEqual(view["authority"], "NONE")
        return view["deferred"]["B"] + " A_THEN_B"

    def old_frontier(self, *, compare_current=False):
        initial = self.consumer.frontier()
        self.submit(initial, "A", "B")
        before = self.consumer.frontier()
        self.assertEqual(before["selected"], ["JOIN"])
        self.assertEqual(before["states"]["NEXT"], "BLOCKED")
        self.assertEqual(self.join()["status"], SATISFIED)
        old = self.consumer.history_digest
        # A result for the would-be successor cannot be used under that older
        # frontier, even with the current journal identity.
        next_node = next(row for row in self.graph()["nodes"] if row["id"] == "NEXT")
        data = dict(before, inputs={"NEXT": next_node["input_digest"]})
        skipped = self.fixture.result(data, "NEXT")
        with self.assertRaisesRegex(self.owner.CompletionError, "undispatched"):
            self.consumer.accept(before, [skipped], "FINAL", expected_old=old)
        self.assertEqual(self.consumer.history_digest, old)
        after = self.consumer.transition()
        self.assertEqual(after["selected"], ["NEXT"])
        self.assertNotEqual(after["dispatch_id"], before["dispatch_id"])
        if compare_current:
            self.submit(after, "NEXT", target="FINAL")
            self.assertEqual(self.join("FINAL")["status"], SATISFIED)
        return "OLD_FRONTIER_REFUSED NEXT_READY"

    def nonverdict(self):
        graph = self.graph()
        view = self.graph_owner.select_native_frontier_v1(graph)
        passed = self.fixture.result(view, "B")
        expected = {"PARTIAL": "NONVERDICT", "NONVERDICT": "NONVERDICT",
                    "TRANSPORT_FAILURE": "FAIL"}
        for status, disposition in expected.items():
            with self.subTest(status=status):
                result = self.fixture.result(view, "A", status)
                result["exit_code"] = 0
                observed = self.exact_join(graph, view, [result, passed])
                self.assertEqual(observed["status"], disposition)
                self.assertEqual(observed["lifecycle_credit"], "NONE")
        return "TRANSPORT_ZERO NONVERDICT_OR_FAIL NO_LIFECYCLE_CREDIT"

    def common_cause(self, *, compare_disjoint=False):
        graph = self.graph()
        view = self.graph_owner.select_native_frontier_v1(graph)
        a, b = (self.fixture.result(view, name) for name in ("A", "B"))
        if compare_disjoint:
            self.assertEqual(self.exact_join(graph, view, [a, b])["status"], SATISFIED)
        for field in ("independence_key", "evidence_digest"):
            with self.subTest(field=field):
                correlated = dict(b, **{field: a[field]})
                observed = self.exact_join(graph, view, [a, correlated])
                self.assertEqual(observed["status"], "NONVERDICT")
                self.assertTrue(observed["all_required_settled"])
                self.assertEqual(observed["missing"], [])
        self.node("B")["reads"] = ["path:inputs/a"]
        self.fixture.write_source()
        current = self.graph()
        plan = self.graph_owner.select_native_frontier_v1(current)
        shared_results = [self.fixture.result(plan, name) for name in ("A", "B")]
        observed = self.exact_join(current, plan, shared_results)
        self.assertEqual(observed["status"], "NONVERDICT")
        return observed["status"] + " REQUIRED_POPULATION_SETTLED_COMMON_CAUSE"

    def bounded_fanout(self, *, overspend=False):
        context = self.fixture.state["context"]
        context["operator_ceiling"] = 2
        self.add_active()
        graph = self.graph()
        view = self.graph_owner.select_native_frontier_v1(graph)
        self.assertEqual(view["active_occupancy"], 1)
        self.assertEqual(view["free_capacity"], 1)
        self.assertEqual(view["selected"], ["A"])
        self.assertEqual(view["deferred"]["B"], "CAPACITY")
        current = self.exact_join(graph, view, [self.fixture.result(view, "A")])
        self.assertEqual(current["missing"], ["B"])
        if overspend:
            mutant = dict(view, selected=["A", "B"])
            with self.assertRaisesRegex(self.graph_owner.WorkGraphError, "exact derived selection"):
                self.exact_join(graph, mutant, [self.fixture.result(view, "A")])
        return "CAPACITY ACTIVE_1 FREE_1 B_DEFERRED" + (" OVERRIDE_REFUSED" if overspend else "")

    def unknown_population(self, *, compare_known=False):
        if compare_known:
            self.assertEqual(self.graph_owner.select_native_frontier_v1(self.graph())["selected"],
                             ["A", "B"])
        self.node("B")["independence"] = "UNKNOWN"
        self.fixture.write_source()
        graph = self.graph()
        view = self.graph_owner.select_native_frontier_v1(graph)
        self.assertEqual(view["selected"], ["A"])
        self.assertIn("INDEPENDENCE_UNKNOWN", view["blocked"]["B"])
        mutant = copy.deepcopy(graph)
        row = next(row for row in mutant["nodes"] if row["id"] == "B")
        row["blocked_reasons"] = ["DEPENDENCY"]
        mutant.pop("digest")
        mutant = self.graph_owner._seal_graph(mutant)
        with self.assertRaisesRegex(self.graph_owner.WorkGraphError, "source-derived"):
            self.graph_owner.select_native_frontier_v1(mutant)
        return "INDEPENDENCE_UNKNOWN SOURCE_DERIVED_CENSUS_REQUIRED"

    def zero_ceiling(self):
        self.fixture.state["context"]["operator_ceiling"] = 0
        self.fixture.write_source()
        before = self.consumer.transition()
        self.assertEqual(before["capacity"], 0)
        self.assertEqual(before["selected"], [])
        self.assertEqual(before["states"]["A"], "READY")
        self.input("A").write_bytes(b"recompute while closed\n")
        after = self.consumer.transition()
        self.assertNotEqual(after["source_graph_digest"], before["source_graph_digest"])
        self.assertEqual(after["selected"], [])
        return "RECOMPUTED ZERO_DISPATCH"

    def cheap_path(self):
        self.node("B")["requires"] = ["A"]
        self.fixture.write_source()
        view = self.consumer.frontier()
        self.assertEqual(view["selected"], ["A"])
        self.assertEqual(view["mode"], "CHEAP_SERIAL")
        self.assertFalse(view["graph_required"])
        self.assertEqual(view["placements"], {"A": "GOVERNOR"})
        return view["mode"] + " GOVERNOR"

    def interruption(self):
        view = self.consumer.frontier()
        self.submit(view, "B")
        interrupted = self.fixture.result(view, "A", "INTERRUPTED", output=b"fixture interruption")
        stale = self.fixture.result(view, "A")
        interruption = self.consumer.accept(
            view, [interrupted], "JOIN", expected_old=self.consumer.history_digest
        )
        self.assertEqual(interruption["body"]["records"][0]["result"]["status"], "INTERRUPTED")
        self.fixture.state["event"] = dict(id="interrupt-2", kind="INTERRUPTION", subject="A")
        self.fixture.write_source()
        with self.assertRaisesRegex(self.owner.CompletionError, "not issued here"):
            self.consumer.accept(view, [stale], "JOIN", expected_old=self.consumer.history_digest)
        state = self.consumer.transition()
        self.assertEqual(state["event"]["kind"], "INTERRUPTION")
        self.assertEqual(state["states"]["JOIN"], "BLOCKED")
        self.assertEqual(state["states"]["B"], "DONE")
        self.assertEqual(state["authority"], "NONE")
        self.assertFalse(state["native_dispatch_authorized"])
        return "INTERRUPTED_REGISTERED OLD_RESULT_FENCED INDEPENDENT_RESULT_RETAINED"

    def lane_without_join(self):
        validated = subprocess.run(
            ["bash", "scripts/check-plan-quality-contract.sh", "--child-prompt-file",
             "fixtures/child-agents/read-only-contract-auditor.md"],
            cwd=REPO, capture_output=True, check=False
        )
        self.assertEqual(validated.returncode, 0, validated.stderr.decode(errors="replace"))
        view = self.consumer.frontier()
        self.submit(view, "A", "B")
        # Both contributors have finished. The parent still owes the actual JOIN.
        after = self.consumer.transition()
        self.assertEqual(after["states"]["A"], "DONE")
        self.assertEqual(after["states"]["B"], "DONE")
        self.assertEqual(after["states"]["JOIN"], "READY")
        self.assertEqual(after["states"]["NEXT"], "BLOCKED")
        return "VALIDATED_PROMPT_AND_RESULTS PARENT_JOIN_OWED"

    def correct_graph_bad_lane(self):
        graph = self.graph()
        view = self.graph_owner.select_native_frontier_v1(graph)
        self.assertEqual(view["selected"], ["A", "B"])
        a = self.fixture.result(view, "A")
        generic = self.fixture.result(view, "B", "NONVERDICT", output=b"seems good")
        self.assertEqual(self.exact_join(graph, view, [a])["missing"], ["B"])
        with self.assertRaisesRegex(self.graph_owner.WorkGraphError, "object"):
            self.exact_join(graph, view, [a, "seems good"])
        result = self.exact_join(graph, view, [a, generic])
        self.assertEqual(result["status"], "NONVERDICT")
        self.assertEqual(result["lifecycle_credit"], "NONE")
        return "DROPPED_LANE_PENDING GENERIC_RETURN_NONVERDICT"

    def internal_child_prose(self):
        view = self.consumer.frontier()
        self.submit(view, "B")
        prose = self.fixture.result(view, "A", "NONVERDICT", output=b"PASS AUDIT_COMPLETE")
        with self.assertRaisesRegex(self.owner.CompletionError, "identity or scope"):
            self.consumer.accept(view, [dict(prose, scope=["ROOT"])], "JOIN",
                                 expected_old=self.consumer.history_digest)
        self.consumer.accept(view, [prose], "JOIN", expected_old=self.consumer.history_digest)
        result = self.join()
        self.assertEqual(result["status"], "NONVERDICT")
        self.assertEqual(result["authority"], "NONE")
        self.assertEqual(result["lifecycle_credit"], "NONE")
        return result["status"] + " NO_CHILD_AUTHORITY_OR_CLOSURE"

    def same_labels_different_digest(self):
        original = self.graph()
        dispatch = self.graph_owner.select_native_frontier_v1(original)
        results = [self.fixture.result(dispatch, name) for name in ("A", "B")]
        self.assertEqual(self.exact_join(original, dispatch, results)["status"], SATISFIED)
        self.input("A").write_bytes(b"same label, different input\n")
        current = self.graph()
        self.assertEqual([n["id"] for n in original["nodes"]], [n["id"] for n in current["nodes"]])
        self.assertNotEqual(original["digest"], current["digest"])
        result = self.exact_join(original, dispatch, results, current=current)
        self.assertEqual(result["status"], "RECOMPUTE_REQUIRED")
        self.assertIn("A", result["invalidated"])
        self.assertIn("B", result["preserved"])
        return result["status"] + " A_INVALIDATED B_PRESERVED"

    def active_survives(self):
        self.add_active()
        view = self.consumer.frontier()
        self.submit(view, "A")
        after = self.consumer.transition()
        self.assertEqual(after["states"]["A"], "DONE")
        self.assertEqual(after["states"]["ACTIVE"], "ACTIVE")
        self.assertEqual(after["active_occupancy"], 1)
        self.assertEqual(after["free_capacity"], 2)
        self.assertEqual(after["selected"], ["B"])
        return "A_DONE ACTIVE_OCCUPANCY_1 B_ELIGIBLE"

    def reminder(self):
        view = self.consumer.frontier()
        self.submit(view, "A", "B")
        self.assertEqual(self.join()["status"], SATISFIED)
        self.submit(self.consumer.frontier(), "NEXT", target="FINAL")
        self.assertEqual(self.join("FINAL")["status"], SATISFIED)
        before = self.consumer.transition()
        self.fixture.state["event"] = dict(id="status-2", kind="REMINDER", subject="FINAL")
        self.fixture.write_source()
        after = self.consumer.transition()
        self.assertEqual(after["selected"], [])
        self.assertEqual(after["history_digest"], before["history_digest"])
        self.assertEqual(after["completion_events"], before["completion_events"])
        return "UNCHANGED_HISTORY NO_REDISPATCH"

    def partial_scope(self):
        self.submit(self.consumer.frontier(), "A")
        after = self.consumer.transition()
        self.assertEqual(after["states"]["A"], "DONE")
        self.assertEqual(after["states"]["JOIN"], "BLOCKED")
        self.assertEqual(after["states"]["FINAL"], "BLOCKED")
        self.assertEqual(after["states"]["ROOT"], "BLOCKED")
        self.assertEqual(self.join("FINAL")["missing"], ["NEXT"])
        self.assertEqual(after["authority"], "NONE")
        return "A_RETAINED FINAL_AND_ROOT_BLOCKED"

    def mutate_graph_digest(self):
        graph = self.graph()
        view = self.graph_owner.select_native_frontier_v1(graph)
        a, b = (self.fixture.result(view, name) for name in ("A", "B"))
        self.assertEqual(self.exact_join(graph, view, [a, b])["status"], SATISFIED)
        mutant = dict(a, graph_digest="0" * 64)
        with self.assertRaisesRegex(self.graph_owner.WorkGraphError, "stale graph/dispatch/source identity"):
            self.exact_join(graph, view, [mutant, b])
        return "STALE_GRAPH_IDENTITY_REFUSED"


CASES = (
    ("P01-CLOSED-JOINED-COMMIT", DagCase.joined_commit),
    ("P02-DISJOINT-CONCURRENT", DagCase.disjoint_selection),
    ("N01-OMITTED-REQUIRED-JOIN", DagCase.required_omission),
    ("N02-STALE-AFTER-GRAPH-DRIFT", DagCase.graph_drift),
    ("N03-DUPLICATE-SEMANTIC-WRITER", DagCase.writer_conflict),
    ("N04-NO-POST-JOIN-RECOMPUTE", DagCase.old_frontier),
    ("N05-SUCCESS-ENVELOPE-NONVERDICT", DagCase.nonverdict),
    ("N06-CORRELATED-COUNT-INFLATION", DagCase.common_cause),
    ("N07-UNBOUNDED-FANOUT", DagCase.bounded_fanout),
    ("N08-UNKNOWN-LAUNDERED-BLOCKED", DagCase.unknown_population),
    ("B01-ZERO-CEILING", DagCase.zero_ceiling),
    ("B02-ONE-CELL-CHEAP-PATH", DagCase.cheap_path),
    ("B03-L4-INTERRUPT", DagCase.interruption),
    ("A01-AGENT-CORRECT-DAG-WRONG", DagCase.lane_without_join),
    ("A02-DAG-CORRECT-AGENT-WRONG", DagCase.correct_graph_bad_lane),
    ("A03-INTERNAL-CHILD-PASS-LIKE", DagCase.internal_child_prose),
    ("H01-SAME-LABEL-DIFFERENT-DIGEST", DagCase.same_labels_different_digest),
    ("H02-COMPLETION-PRESERVES-ACTIVE", DagCase.active_survives),
    ("H03-REMINDER-NO-REDISPATCH", DagCase.reminder),
    ("H04-FINAL-COMPOSED-PARTIAL", DagCase.partial_scope),
)

MUTATIONS = (
    ("M01-REMOVE-REQUIRED-JOIN-MEMBER", lambda c: c.required_omission(compare_complete=True)),
    ("M02-CHANGE-GRAPH-DIGEST", DagCase.mutate_graph_digest),
    ("M03-REOPEN-WRITER-CONFLICT", lambda c: c.writer_conflict(compare_disjoint=True)),
    ("M04-SUPPRESS-RECOMPUTATION", lambda c: c.old_frontier(compare_current=True)),
    ("M05-INFLATE-COMMON-CAUSE", lambda c: c.common_cause(compare_disjoint=True)),
    ("M06-OVERSPEND-CAPACITY", lambda c: c.bounded_fanout(overspend=True)),
    ("M07-RELABEL-UNKNOWN", lambda c: c.unknown_population(compare_known=True)),
)


if __name__ == "__main__":
    support.CompletionCases.setUpClass()
    suite = unittest.TestSuite(DagCase("R53-DAG-" + case, check) for case, check in CASES + MUTATIONS)
    result = unittest.TextTestRunner().run(suite)
    if not result.wasSuccessful():
        sys.exit(1)
    print(f"r53-dag-cases: {len(CASES)} cases and {len(MUTATIONS)} mutation controls passed")
