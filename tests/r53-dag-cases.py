"""Issue #209's constructed source and portable consumer acceptance cases."""

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import runpy
import shutil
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
        for name in ("A", "B"):
            self.node(name)["writes"] = [f"semantic:lane-{name}"]
        self.node("JOIN")["writes"] = ["semantic:joined-product"]
        self.fixture.write_source()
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
        batch, joined = after["completion_events"]
        self.assertEqual([batch["kind"], joined["kind"]], ["BATCH", "JOIN"])
        [record] = joined["records"]
        self.assertEqual(record["predecessors"], {r["node"]: r["digest"] for r in batch["records"]})
        self.assertEqual(record["digest"], result["completion_digest"])
        before_replay = self.consumer.history_digest
        self.assertTrue(self.join()["replay"])
        self.assertEqual(self.consumer.history_digest, before_replay)
        self.assertNotEqual(after["dispatch_id"], view["dispatch_id"])
        return result["status"] + " SOLE_PORTABLE_JOURNAL_WRITER GAP_NATIVE_PRODUCT_COMMIT"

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

    def required_omission(self):
        self.node("NEXT").update(effect="MUTATION", writes=["semantic:joined-product"])
        self.fixture.write_source()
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
        self.assertEqual(after["authority"], "NONE")
        self.assertNotIn("NEXT", after["selected"])
        return result["status"] + " B_MISSING DEPENDENT_MUTATION_BLOCKED"

    def remove_required_member(self):
        old = self.graph()
        dispatch = self.graph_owner.select_native_frontier_v1(old)
        results = [self.fixture.result(dispatch, name) for name in ("A", "B")]
        self.assertEqual(self.exact_join(old, dispatch, results)["status"], SATISFIED)
        self.assertEqual(self.exact_join(old, dispatch, results[:1])["missing"], ["B"])
        self.node("JOIN")["requires"].remove("B")
        self.fixture.write_source()
        changed = self.graph()
        outcome = self.exact_join(old, dispatch, results[:1], current=changed)
        self.assertEqual(outcome["status"], "RECOMPUTE_REQUIRED")
        self.assertIn("JOIN", outcome["invalidated"])
        return outcome["status"] + " REQUIRED_MEMBERSHIP_CHANGED"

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
        self.assertEqual(held["dispatch_id"], view["dispatch_id"])
        self.assertEqual(held["evidence_digest"], hashlib.sha256(b"a\n").hexdigest())
        return "STALE_RESULT_REFUSED B_RETAINED A_RECOMPUTED"

    def writer_conflict(self, *, compare_disjoint=False):
        for name in ("A", "B"):
            self.node(name).update(writes=[f"path:outputs/{name}", f"semantic:owner-{name}"],
                                   acceptance=[f"scope:review-{name}"])
        self.fixture.write_source()
        self.assertEqual(self.consumer.frontier()["selected"], ["A", "B"])
        if not compare_disjoint:
            for name in ("A", "B"):
                self.node(name)["acceptance"] = ["scope:review-joined-product"]
            self.fixture.write_source()
            acceptance_only = self.consumer.frontier()
            self.assertEqual(acceptance_only["selected"], ["A"])
            self.assertEqual(acceptance_only["deferred"]["B"], "CONFLICT")
        for name in ("A", "B"):
            self.node(name)["writes"][1] = "semantic:shared-owner"
            self.node(name)["acceptance"] = [f"scope:review-{name}"]
        self.fixture.write_source()
        view = self.consumer.frontier()
        self.assertEqual(view["selected"], ["A"])
        self.assertEqual(view["deferred"]["B"], "CONFLICT")
        self.submit(view, "A")
        self.assertEqual(self.join()["status"], "PENDING")
        self.assertEqual(self.consumer.frontier()["selected"], ["B"])
        self.assertEqual(view["authority"], "NONE")
        return view["deferred"]["B"] + " ISOLATED_WRITER_A_THEN_B"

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
        positive = self.fixture.result(view, "A")
        joined = self.exact_join(graph, view, [positive, passed])
        self.assertEqual(joined["status"], SATISFIED)
        self.assertTrue(joined["all_required_settled"])
        expected = (("PARTIAL", True, "NONVERDICT"), ("PARTIAL", False, "PENDING"),
                    ("PENDING", False, "PENDING"), ("NONVERDICT", True, "NONVERDICT"),
                    ("TRANSPORT_FAILURE", True, "FAIL"))
        for status, terminal, disposition in expected:
            with self.subTest(status=status, terminal=terminal):
                result = dict(positive, status=status, terminal=terminal)
                observed = self.exact_join(graph, view, [result, passed])
                self.assertEqual(observed["status"], disposition)
                self.assertEqual(observed["all_required_settled"], terminal)
                self.assertEqual(observed["lifecycle_credit"], "NONE")
        self.assertEqual(self.consumer.transition()["states"]["NEXT"], "BLOCKED")
        return "TRANSPORT_ZERO PENDING_NONVERDICT_OR_FAIL GAP_UPSTREAM_NORMALIZATION"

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
            context["operator_ceiling"] = 3
            self.fixture.write_source()
            alternate = self.graph_owner.select_native_frontier_v1(self.graph())
            self.assertEqual(alternate["selected"], ["A", "B"])
            mutant = dict(alternate, graph_digest=graph["digest"], event=graph["event"])
            mutant["dispatch_id"] = self.graph_owner._graph_hash(
                [graph["digest"], graph["event"], mutant["selected"]]
            )
            mutant["inputs"] = {row["id"]: row["input_digest"] for row in graph["nodes"]
                                if row["id"] in mutant["selected"]}
            results = [self.fixture.result(mutant, name) for name in mutant["selected"]]
            with self.assertRaisesRegex(self.graph_owner.WorkGraphError, "exact derived selection"):
                self.exact_join(graph, mutant, results)
        return "CAPACITY ACTIVE_1 FREE_1 B_DEFERRED" + (" OVERRIDE_REFUSED" if overspend else "")

    def unknown_population(self, *, mutate=False):
        # R0034 owns explicit UNKNOWN census accounting. The native document
        # schema has no UNKNOWN node-state operand.
        self.node("B")["state"] = "UNKNOWN"
        self.fixture.write_source()
        with self.assertRaisesRegex(self.graph_owner.WorkGraphError, r"tasks/B\.md\.state"):
            self.graph()
        root = self.fixture.root / "action-selection"
        paths = [
            "skills/implementaudit/SKILL.md",
            "fixtures/native-integration/single-plan-native-route.md",
            "fixtures/audit-object-routing/deep-pressure-disclosure.md",
        ]
        paths += [f"skills/implementaudit/references/{name}.md" for name in
                  ("planning-depth", "audit-playbook", "lean-operating-discipline",
                   "child-agents", "plan-lifecycle")]
        paths += [f"skills/implementaudit/templates/{name}.md" for name in ("THINKING", "ROADMAP")]
        for relative in paths:
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO / relative, target)
        shutil.copytree(REPO / "fixtures/audit-action-selection",
                        root / "fixtures/audit-action-selection")
        cases = root / "fixtures/audit-action-selection/engineering-value-cases.json"
        payload = json.loads(cases.read_bytes())
        case_id = "R34-C134-unknown-population-refuses-capacity-assumption"
        case = next(row for row in payload["cases"] if row["id"] == case_id)
        observed = case["observations"]
        observed.update(work_units=5, done_cells=1, active_cells=1, ready_cells=2,
                        blocked_cells=0, unknown_cells=1, host_capacity=4, operator_ceiling=3)

        def check():
            cases.write_bytes(support.canonical(payload))
            return subprocess.run(
                ["bash", str(REPO / "scripts/check-action-selection-contract.sh"),
                 "--repo-root", str(root)], cwd=REPO, capture_output=True, text=True, check=False
            )

        control = check()
        self.assertEqual(control.returncode, 0, control.stderr)
        if not mutate:
            return "R34_REACQUIRE_OR_SERIALISE GAP_NATIVE_UNKNOWN_CENSUS"
        observed.update(unknown_cells=0, blocked_cells=1)
        result = check()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stderr.strip(),
                         f"{case_id}: expected REACQUIRE_OR_SERIALISE, observed DISPATCH_2_READY_CELLS")
        observed.update(active_cells=2, blocked_cells=0)
        case["expected"] = "DISPATCH_1_READY_CELL"
        recovered = check()
        self.assertEqual(recovered.returncode, 0, recovered.stderr)
        return "R34_FALSE_BLOCKED_DISPATCH_2 ACTUALLY_ACTIVE_DISPATCH_1 GAP_NATIVE_UNKNOWN_CENSUS"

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
        native = runpy.run_path(str(REPO / "tests/native-work-graph-cases.py"))
        state = copy.deepcopy(self.fixture.state)
        state["nodes"] = ["ROOT", "A"]
        state["event"] = dict(id="one-ready", kind="RETURN", subject="A")
        state["context"]["host_capacity"] = 4
        root = self.fixture.root / "one-ready"
        nodes = [support.node("ROOT", None, "PLAN"), support.node("A")]
        native["write_run"](root, state, nodes)
        graph = self.graph_owner.read_native_run_v1(root)
        self.assertFalse(any(row["kind"] == "JOIN" for row in graph["nodes"]))
        view = self.graph_owner.select_native_frontier_v1(graph)
        self.assertEqual(view["selected"], ["A"])
        self.assertEqual(view["mode"], "CHEAP_SERIAL")
        self.assertFalse(view["graph_required"])
        self.assertEqual(view["placements"], {"A": "GOVERNOR"})
        self.assertEqual(self.graph_owner.cheap_path_v1(1, 1, 4)["mode"], "CHEAP_SERIAL")
        transition = self.graph_owner.compile_recursive_transition_v1(graph, [])
        self.assertEqual(transition["mode"], "CHEAP_SERIAL")
        forced = dict(transition, mode="GRAPH_CANDIDATE", graph_required=True)
        forced.pop("digest")
        with self.assertRaisesRegex(self.graph_owner.WorkGraphError, "source-derived graph/history"):
            self.graph_owner.check_recursive_execution_v1(
                graph, [], self.graph_owner._seal_graph(forced), [], []
            )
        return view["mode"] + " FORCED_GRAPH_REFUSED GAP_GRAPH_FREE_ACTUATION"

    def interruption(self):
        view = self.consumer.frontier()
        self.submit(view, "B")
        stale = self.fixture.result(view, "A")
        self.fixture.state["event"] = dict(id="interrupt-2", kind="INTERRUPTION", subject="A")
        self.fixture.write_source()
        old = self.consumer.history_digest
        with self.assertRaisesRegex(self.owner.CompletionError, "source interruption"):
            self.consumer.accept(view, [stale], "JOIN", expected_old=old)
        self.assertEqual(self.consumer.history_digest, old)
        state = self.consumer.transition()
        self.assertEqual(state["event"]["kind"], "INTERRUPTION")
        self.assertNotEqual(state["source_graph_digest"], view["source_graph_digest"])
        self.assertEqual(state["selected"], ["A"])
        self.assertEqual(state["states"]["JOIN"], "BLOCKED")
        self.assertEqual(state["states"]["B"], "DONE")
        self.assertEqual(state["authority"], "NONE")
        self.assertFalse(state["native_dispatch_authorized"])
        interrupted = self.fixture.result(state, "A", "INTERRUPTED", output=b"fixture interruption")
        receipt = self.consumer.accept(state, [interrupted], "JOIN", expected_old=old)
        self.assertEqual(receipt["body"]["records"][0]["result"]["status"], "INTERRUPTED")
        self.assertEqual(self.join()["status"], "NONVERDICT")
        return "SOURCE_INTERRUPTION_FENCED_LIVE_A B_RETAINED GAP_HOST_L4_ACTUATION"

    def lane_without_join(self):
        prompt_path = self.fixture.run / "inputs/lane-a-prompt.md"
        prompt_path.write_bytes(
            (REPO / "fixtures/child-agents/read-only-contract-auditor.md").read_bytes()
        )
        frontier_prompt = subprocess.run(
            ["bash", "scripts/check-plan-quality-contract.sh", "--child-prompt-file", str(prompt_path)],
            cwd=REPO, capture_output=True, text=True, check=False
        )
        self.assertEqual(frontier_prompt.returncode, 0, frontier_prompt.stderr)
        self.node("A")["reads"].append("path:inputs/lane-a-prompt.md")
        self.node("A")["context"]["locality"] = "CHILD"
        self.fixture.write_source()
        view = self.consumer.frontier()
        self.assertEqual(view["placements"]["A"], "DELEGATED_EXECUTOR_CANDIDATE")
        ledger = self.fixture.root / "lane-A-ledger.md"
        prompt_digest = hashlib.sha256(prompt_path.read_bytes()).hexdigest()
        ledger.write_bytes(
            (REPO / "fixtures/child-agents/normalized-findings-ledger.md").read_bytes()
            + f"\nLane: A\nPrompt SHA-256: {prompt_digest}\nReport state: FINAL\n".encode()
        )
        validated = subprocess.run(
            ["bash", "skills/implementaudit/scripts/validate-run-root.sh", "--ledger", str(ledger)],
            cwd=REPO, capture_output=True, text=True, check=False
        )
        self.assertEqual(validated.returncode, 0, validated.stderr)
        actual = ledger.read_bytes()
        self.assertIn(f"Lane: A\nPrompt SHA-256: {prompt_digest}\n".encode(), actual)
        lane_a = self.fixture.result(view, "A", output=actual)
        self.assertEqual(lane_a["evidence_digest"], hashlib.sha256(actual).hexdigest())
        # The constructed prompt and ledger reach their actual component
        # validators. There is no host producer binding in this fixture.
        before = self.consumer.history_digest
        wrong_input = dict(lane_a, input_digest=view["inputs"]["B"])
        with self.assertRaisesRegex(self.owner.CompletionError, "identity or scope"):
            self.consumer.accept(view, [wrong_input], "JOIN", expected_old=before)
        self.assertEqual(self.consumer.history_digest, before)
        accepted = self.consumer.accept(
            view, [lane_a, self.fixture.result(view, "B")], "JOIN",
            expected_old=self.consumer.history_digest
        )
        first = accepted["body"]["records"][0]["result"]
        self.assertEqual((first["node"], first["input_digest"], first["evidence_digest"]),
                         ("A", view["inputs"]["A"], hashlib.sha256(actual).hexdigest()))
        after = self.consumer.transition()
        self.assertEqual(after["states"]["A"], "DONE")
        self.assertEqual(after["states"]["B"], "DONE")
        self.assertEqual(after["states"]["JOIN"], "READY")
        self.assertEqual(after["states"]["NEXT"], "BLOCKED")
        self.assertEqual(self.join()["status"], SATISFIED)
        self.assertEqual(self.consumer.frontier()["selected"], ["NEXT"])
        return "LANE_A_PROMPT_AND_LEDGER_VALIDATED PARENT_JOIN_OWED GAP_FULL_R0036_RETURN"

    def correct_graph_bad_lane(self):
        self.node("B")["context"]["locality"] = "CHILD"
        self.fixture.write_source()
        graph = self.graph()
        view = self.graph_owner.select_native_frontier_v1(graph)
        self.assertEqual(view["selected"], ["A", "B"])
        self.assertEqual(view["placements"]["B"], "DELEGATED_EXECUTOR_CANDIDATE")
        a = self.fixture.result(view, "A")
        valid = self.fixture.result(view, "B")
        self.assertEqual(self.exact_join(graph, view, [a, valid])["status"], SATISFIED)
        nonverdict = self.fixture.result(view, "B", "NONVERDICT", output=b"seems good")
        omitted = self.exact_join(graph, view, [a])
        self.assertEqual(omitted["status"], "PENDING")
        self.assertEqual(omitted["missing"], ["B"])
        with self.assertRaisesRegex(self.graph_owner.WorkGraphError, "object"):
            self.exact_join(graph, view, [a, "seems good"])
        result = self.exact_join(graph, view, [a, nonverdict])
        self.assertEqual(result["status"], "NONVERDICT")
        self.assertEqual(result["lifecycle_credit"], "NONE")
        return "VALID_PAIR_SATISFIED DROPPED_LANE_PENDING UNTYPED_TEXT_REFUSED GAP_R0036_NORMALIZATION"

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
        return result["status"] + " NO_RESULT_AUTHORITY_OR_CLOSURE GAP_INTERNAL_CHILD_INGRESS"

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
        native = runpy.run_path(str(REPO / "tests/native-work-graph-cases.py"))
        root = self.fixture.root / "reminder"
        state, nodes = native["fixture"]()
        graph = native["graph"](root, state, nodes)
        owner = native["wg"]
        transition = owner.compile_recursive_transition_v1(graph, [])
        self.assertEqual(transition["selected"], ["PREP", "SIB"])
        executions, consumptions = [], []
        for name in transition["selected"]:
            output = self.fixture.root / f"{name}.json"
            code = native["execute_manifest"](root, graph, transition, name, output)
            execution, consumption = native["consume_manifest"](root, graph, transition, name, output, code)
            executions.append(execution)
            consumptions.append(consumption)
        report = owner.check_recursive_execution_v1(graph, [], transition, executions, consumptions)
        self.assertEqual(report["status"], "PORTABLE_RECORDS_CONSUMED")
        history = [report["event_receipt"]]
        state["event"].update(id="unchanged-reminder", kind="REMINDER")
        current = native["graph"](root, state, nodes)
        self.assertEqual(owner.select_native_frontier_v1(current)["selected"], ["PREP", "SIB"])
        held = owner.compile_recursive_transition_v1(current, history)
        self.assertEqual(held["selected"], [])
        result = owner.check_recursive_execution_v1(current, history, held, [], [])
        self.assertEqual(result["status"], "NO_REDISPATCH_AT_SUPPLIED_HISTORY")
        self.assertIsNone(result["event_receipt"])
        source = root / "inputs/a.txt"
        source.write_bytes(source.read_bytes() + b"changed input\n")
        changed = owner.read_native_run_v1(root)
        self.assertEqual(owner.compile_recursive_transition_v1(changed, history)["selected"], ["PREP", "SIB"])
        return result["status"] + " MATERIAL_CHANGE_RESTORES_SELECTION"

    def partial_scope(self):
        self.fixture.nodes.append(support.node("C", authorization="MISSING"))
        self.fixture.state["nodes"].append("C")
        self.node("ROOT")["requires"] = ["FINAL"]
        self.node("FINAL")["requires"].append("C")
        self.fixture.write_source()
        self.submit(self.consumer.frontier(), "A", "B")
        useful = self.join()
        self.assertEqual(useful["status"], SATISFIED)
        self.submit(self.consumer.frontier(), "NEXT", target="FINAL")
        after = self.consumer.transition()
        self.assertEqual(after["states"]["JOIN"], "DONE")
        self.assertEqual(after["states"]["NEXT"], "DONE")
        self.assertEqual(after["states"]["FINAL"], "BLOCKED")
        self.assertEqual(after["states"]["ROOT"], "BLOCKED")
        old = self.consumer.history_digest
        final = self.join("FINAL")
        self.assertEqual(final["status"], "PENDING")
        self.assertEqual(final["missing"], ["C"])
        self.assertEqual(final["retained_scopes"], {"NEXT": ["NEXT"]})
        self.assertEqual(self.consumer.history_digest, old)
        self.assertEqual(final["lifecycle_credit"], "NONE")
        self.assertEqual(after["authority"], "NONE")
        return "SCOPED_JOIN_RETAINED FINAL_AND_ROOT_BLOCKED"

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
    ("M01-REMOVE-REQUIRED-JOIN-MEMBER", DagCase.remove_required_member),
    ("M02-CHANGE-GRAPH-DIGEST", DagCase.mutate_graph_digest),
    ("M03-REOPEN-WRITER-CONFLICT", lambda c: c.writer_conflict(compare_disjoint=True)),
    ("M04-SUPPRESS-RECOMPUTATION", lambda c: c.old_frontier(compare_current=True)),
    ("M05-INFLATE-COMMON-CAUSE", lambda c: c.common_cause(compare_disjoint=True)),
    ("M06-OVERSPEND-CAPACITY", lambda c: c.bounded_fanout(overspend=True)),
    ("M07-RELABEL-UNKNOWN", lambda c: c.unknown_population(mutate=True)),
)


if __name__ == "__main__":
    support.CompletionCases.setUpClass()
    suite = unittest.TestSuite(DagCase("R53-DAG-" + case, check) for case, check in CASES + MUTATIONS)
    result = unittest.TextTestRunner().run(suite)
    if not result.wasSuccessful():
        sys.exit(1)
    print(f"r53-dag-cases: {len(CASES)} case checks and {len(MUTATIONS)} mutation checks passed "
          "at the reported fixture scopes")
