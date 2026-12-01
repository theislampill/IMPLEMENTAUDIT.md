"""Issue #209 amendment discriminators (5314412493 items 2-7, 5349213181 items 1-4).

Every arm reads the production compiler/consumer state: the live verifier
registry, native-format source documents read by read_native_run_v1, and the
portable CompletionContract. No case compares against a fixture's expected
label; each fail-closed arm is paired with a passing arm that differs only in
the named mutation. Constructed filesystem scope; no native dispatch,
host-hook or issue-closure authority is claimed.
"""

import copy
import hashlib
import importlib.util
from pathlib import Path
import sys
import unittest


REPO = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "r53_amendment_fixture", REPO / "tests/work-graph-completion-cases.py"
)
support = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(support)
SATISFIED = "SATISFIED_AT_DECLARED_RESULT_CONTRACT"
BOUNDARY = b"bash scripts/generate-readme-diagrams.sh --check\n"


class Case(unittest.TestCase):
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
        self.wg = self.consumer.wg
        self.fixture.state["context"]["host_capacity"] = 3
        self.fixture.write_source()
        self.journals = 0

    def runTest(self):
        observed = self.check(self)
        print(f"{self.case_id} {observed}", flush=True)

    # -- helpers ---------------------------------------------------------
    def node(self, name):
        return next(row for row in self.fixture.nodes if row["id"] == name)

    def graph(self):
        return self.wg.read_native_run_v1(self.fixture.run)

    def gnode(self, graph, name):
        return next(row for row in graph["nodes"] if row["id"] == name)

    def select(self, graph):
        return self.wg.select_native_frontier_v1(graph)

    def reconcile(self, graph, dispatch, results, current=None, join="JOIN"):
        return self.wg.reconcile_native_results_v1(
            graph, graph if current is None else current, dispatch, results, join)

    def result(self, view, name, status="PASS", output=None):
        return self.fixture.result(view, name, status, output)

    def write_input(self, name, data):
        (self.fixture.run / "inputs" / name).write_bytes(data)

    def add_task(self, name, **kw):
        kw.setdefault("reads", [f"path:inputs/{name.lower()}"])
        self.fixture.nodes.append(support.node(name, **kw))
        self.fixture.state["nodes"].append(name)
        self.write_input(name.lower(), name.lower().encode() + b"\n")

    def fresh_consumer(self):
        self.journals += 1
        contract = self.owner.CompletionContract(
            self.fixture.run, self.fixture.root / f"journal-{self.journals}")
        self.addCleanup(contract.close)
        return contract

    def submit(self, consumer, view, *pairs, target="JOIN"):
        results = [self.result(view, *pair) if isinstance(pair, tuple) else self.result(view, pair)
                   for pair in pairs]
        return consumer.accept(view, results, target, expected_old=consumer.history_digest)

    def refuses(self, error, text, call):
        with self.assertRaises(error) as caught:
            call()
        self.assertRegex(str(caught.exception), text)
        return str(caught.exception)

    def reset_population(self):
        import shutil
        for name in ("plans", "phases", "tasks"):
            shutil.rmtree(self.fixture.run / name, ignore_errors=True)

    def affected_closure(self, graph, direct):
        """Independent R0035 affected rule over the read native graph:
        direct nodes, then required/optional dependents, then ancestors."""
        nodes = {n["id"]: n for n in graph["nodes"]}
        affected = set(direct)
        while True:
            grown = affected | {n for n, row in nodes.items()
                                if affected & set(row["requires"] + row["optional"])}
            if grown == affected:
                break
            affected = grown
        for name in tuple(affected):
            cursor = nodes[name]["parent"]
            while cursor is not None:
                affected.add(cursor)
                cursor = nodes[cursor]["parent"]
        return affected

    def live_registry(self):
        registry = (REPO / "scripts/verify-package.sh").read_bytes()
        return registry, self.wg.verifier_registered_tests_v1(registry)

    # == 5314412493 item 2 ===============================================
    def i2_population_and_mapping(self):
        registry, obligations = self.live_registry()
        census = []
        for line in registry.decode("utf-8").splitlines():
            words = line.split()
            if len(words) >= 2 and words[0] == "bash" and words[1].startswith("tests/") \
                    and words[1].endswith(".test.sh"):
                census.append(words[1])
        self.assertEqual(len(census), len(set(census)))
        self.assertEqual(sorted(census), obligations)
        graph = self.wg.compile_verifier_graph_v1(registry, obligations, {})
        tests = [n for n in graph["nodes"] if n["kind"] == "TEST"]
        multiplicity = {o: sum(n["command"] == o for n in tests) for o in obligations}
        self.assertEqual(set(multiplicity.values()), {1})
        self.assertEqual(len(tests), len(obligations))
        self.assertEqual(sorted(graph["test_nodes"]), obligations)
        self.assertEqual(len(set(graph["test_nodes"].values())), len(obligations))
        self.assertEqual(graph["covered_bytes"], len(registry))
        for row in tests:
            self.assertEqual(row["environment_digest"], self.wg._graph_hash({}))
            self.assertEqual(row["writer_resource_constraint"], "SHARED_SHELL_AND_REPOSITORY_SERIAL")
            self.assertEqual(row["evidence"], ["raw_stdout", "raw_stderr", "process_exit", "node_start_end"])
            self.assertEqual(row["invalidators"], ["registry_bytes", "candidate_source", "environment",
                                                   "order", "currentness"])
        return (f"POPULATION_{len(obligations)}_FROM_REGISTRY MAPPED_{len(graph['test_nodes'])} "
                f"MULTIPLICITY_1 BYTES_{graph['covered_bytes']}/{len(registry)}")

    def i2_unmapped_obligation(self):
        registry, obligations = self.live_registry()
        self.wg.compile_verifier_graph_v1(registry, obligations, {})
        omitted = self.refuses(self.wg.WorkGraphError, "population mismatch",
                               lambda: self.wg.compile_verifier_graph_v1(registry, obligations[1:], {}))
        hidden = registry.replace(BOUNDARY, b"bash tests/zz-unmapped-obligation.test.sh\n" + BOUNDARY, 1)
        hidden_population = self.wg.verifier_registered_tests_v1(hidden)
        self.assertEqual(len(hidden_population), len(obligations) + 1)
        prelude = self.refuses(self.wg.WorkGraphError, "test hidden in composed prelude",
                               lambda: self.wg.compile_verifier_graph_v1(hidden, hidden_population, {}))
        return f"CONTROL_MAPPED OMITTED:'{omitted}' NO_OWN_NODE:'{prelude}'"

    def i2_double_mapped_obligation(self):
        registry, obligations = self.live_registry()
        self.wg.compile_verifier_graph_v1(registry, obligations, {})
        line = f"bash {obligations[0]}\n".encode()
        self.assertEqual(registry.count(line), 1)
        doubled = registry.replace(line, line + line, 1)
        twice = self.refuses(self.wg.WorkGraphError, "duplicate test",
                             lambda: self.wg.compile_verifier_graph_v1(doubled, obligations, {}))
        listed = self.refuses(self.wg.WorkGraphError, "duplicate value",
                              lambda: self.wg.compile_verifier_graph_v1(
                                  registry, obligations + [obligations[0]], {}))
        return f"CONTROL_MAPPED REGISTRY_TWICE:'{twice}' POPULATION_TWICE:'{listed}'"

    # == 5314412493 item 3 ===============================================
    def four_member_fixture(self):
        f = self.fixture
        self.reset_population()
        f.nodes[:] = [support.node("ROOT", None, "PLAN", requires=["NEXT"])]
        f.state["nodes"] = ["ROOT"]
        for name in "WXYZ":
            self.add_task(name, future_consumer=dict(node="JOIN", condition="exact retained output"))
        f.nodes += [support.node("JOIN", kind="JOIN", requires=list("WXYZ")),
                    support.node("NEXT", requires=["JOIN"])]
        f.state["nodes"] += ["JOIN", "NEXT"]
        f.state["event"] = dict(id="event-four", kind="RETURN", subject="W")
        f.state["context"]["host_capacity"] = 4
        f.write_source()

    def i3_all_settled_four_semantics(self):
        self.four_member_fixture()
        consumer = self.fresh_consumer()
        view = consumer.frontier()
        self.assertEqual(view["selected"], list("WXYZ"))
        arms = (("W", "FAIL", b"w failed"), ("X", "NONVERDICT", b"x nonverdict"),
                ("Y", "PARTIAL", b"y partial"), ("Z", "PASS", None))
        self.submit(consumer, view, *arms)
        joined = consumer.join("JOIN", expected_old=consumer.history_digest)
        self.assertTrue(joined["all_required_settled"])
        self.assertEqual(joined["missing"], [])
        self.assertEqual(joined["status"], "FAIL")
        self.assertEqual(joined["lifecycle_credit"], "NONE")
        after = consumer.transition()
        records = {r["node"]: r for e in after["completion_events"] for r in e["records"]}
        statuses = {n: records[n]["status"] for n in "WXYZ"}
        self.assertEqual(len(set(statuses.values())), 4)
        self.assertEqual(statuses, {n: s for n, s, _ in arms})
        self.assertEqual(len({records[n]["evidence_digest"] for n in "WXYZ"}), 4)
        self.assertNotEqual(after["states"]["JOIN"], "DONE")
        self.assertEqual(after["states"]["NEXT"], "BLOCKED")
        # Each member semantics independently moves the aggregate (pure reducer).
        graph = self.graph()
        dispatch = self.select(graph)
        base = {n: self.result(dispatch, n) for n in "WXYZ"}
        self.assertEqual(self.reconcile(graph, dispatch, list(base.values()))["status"], SATISFIED)
        single = {}
        for name, status, output in arms[:3]:
            mutated = dict(base, **{name: self.result(dispatch, name, status, output)})
            single[status] = self.reconcile(graph, dispatch, list(mutated.values()))["status"]
        self.assertEqual(single, {"FAIL": "FAIL", "NONVERDICT": "NONVERDICT", "PARTIAL": "NONVERDICT"})
        return ("JOIN_FAIL_ALL_SETTLED RETAINED W=FAIL X=NONVERDICT Y=PARTIAL Z=PASS "
                f"CONTROL_ALL_PASS={SATISFIED} SINGLE_MEMBER={single} NEXT_BLOCKED")

    def i3_nonterminal_member_does_not_satisfy(self):
        self.four_member_fixture()
        terminal = self.fresh_consumer()
        view = terminal.frontier()
        self.submit(terminal, view, "W", "X", ("Y", "PARTIAL", b"y partial"), "Z")
        settled = terminal.join("JOIN", expected_old=terminal.history_digest)
        self.assertTrue(settled["all_required_settled"])
        self.assertEqual(settled["status"], "NONVERDICT")
        nonterminal = self.fresh_consumer()
        view = nonterminal.frontier()
        partial = dict(self.result(view, "Y", "PARTIAL", b"y partial"), terminal=False)
        results = [self.result(view, n) for n in "WXZ"] + [partial]
        nonterminal.accept(view, results, "JOIN", expected_old=nonterminal.history_digest)
        pending = nonterminal.join("JOIN", expected_old=nonterminal.history_digest)
        self.assertFalse(pending["all_required_settled"])
        self.assertEqual(pending["missing"], [])
        self.assertEqual(pending["status"], "PENDING")
        after = nonterminal.transition()
        self.assertNotEqual(after["states"]["JOIN"], "DONE")
        self.assertEqual(after["states"]["NEXT"], "BLOCKED")
        return "TERMINAL_PARTIAL_SETTLED_NONVERDICT NONTERMINAL_PARTIAL_PENDING NEXT_BLOCKED"

    # == 5314412493 item 4 ===============================================
    def dispatched(self):
        graph = self.graph()
        view = self.select(graph)
        self.assertEqual(view["selected"], ["A", "B"])
        a, b = self.result(view, "A"), self.result(view, "B")
        self.assertEqual(self.reconcile(graph, view, [a, b])["status"], SATISFIED)
        return graph, view, a, b

    def i4_missing(self):
        graph, view, a, b = self.dispatched()
        observed = self.reconcile(graph, view, [a])
        self.assertEqual((observed["status"], observed["missing"]), ("PENDING", ["B"]))
        self.assertFalse(observed["all_required_settled"])
        return f"CONTROL={SATISFIED} MISSING_B={observed['status']}"

    def i4_duplicate(self):
        graph, view, a, b = self.dispatched()
        pure = self.refuses(self.wg.WorkGraphError, "duplicate contributor",
                            lambda: self.reconcile(graph, view, [a, b, b]))
        consumer = self.fresh_consumer()
        live = consumer.frontier()
        before = consumer.history_digest
        dup = self.refuses(self.owner.CompletionError, "duplicate",
                           lambda: consumer.accept(live, [self.result(live, "A")] * 2, "JOIN",
                                                   expected_old=before))
        self.assertEqual(consumer.history_digest, before)
        self.submit(consumer, live, "A")
        return f"CONTROL={SATISFIED} REDUCER:'{pure}' CONSUMER:'{dup}' CONTROL_SINGLE_ACCEPTED"

    def i4_reordered(self):
        graph, view, a, b = self.dispatched()
        # Unordered arrival of independent results is not a fault.
        self.assertEqual(self.reconcile(graph, view, [b, a]), self.reconcile(graph, view, [a, b]))
        registry, obligations = self.live_registry()
        trace = self.wg.compile_verifier_graph_v1(registry, obligations, {})
        self.assertTrue(self.wg.verifier_command_stream_v1(trace, registry))
        nodes = list(trace["nodes"])
        first, second = [i for i, n in enumerate(nodes) if n["kind"] == "TEST"][:2]
        nodes[first], nodes[second] = nodes[second], nodes[first]
        body = {k: v for k, v in trace.items() if k != "digest"}
        reordered_graph = self.wg._seal_graph(dict(body, nodes=nodes))
        graph_order = self.refuses(self.wg.WorkGraphError, "differs from current owner derivation",
                                   lambda: self.wg.verifier_command_stream_v1(reordered_graph, registry))
        line0, line1 = (f"bash {nodes[i]['command']}\n".encode() for i in (second, first))
        swapped = registry.replace(line0, b"\x00", 1).replace(line1, line0, 1).replace(b"\x00", line1, 1)
        self.assertNotEqual(swapped, registry)
        registry_order = self.refuses(self.wg.WorkGraphError, "stale registry",
                                      lambda: self.wg.verifier_command_stream_v1(trace, swapped))
        requalified = self.wg.compile_verifier_graph_v1(swapped, obligations, {})
        self.assertNotEqual(requalified["digest"], trace["digest"])
        return (f"ARRIVAL_ORDER_INVARIANT TRACE_NODES_SWAPPED:'{graph_order}' "
                f"REGISTRY_LINES_SWAPPED:'{registry_order}' REQUALIFIED_NEW_DIGEST")

    def i4_stale(self):
        graph, view, a, b = self.dispatched()
        self.write_input("a", b"changed a\n")
        current = self.graph()
        fresh = self.select(current)
        a2 = self.result(fresh, "A")
        b2 = self.result(fresh, "B")
        self.assertEqual(self.reconcile(current, fresh, [a2, b2])["status"], SATISFIED)
        stale = self.refuses(self.wg.WorkGraphError, "stale graph/dispatch/source identity",
                             lambda: self.reconcile(current, fresh, [a, b2]))
        return f"CONTROL_FRESH={SATISFIED} OLD_DISPATCH_A:'{stale}'"

    def i4_falsely_settled(self):
        graph, view, a, b = self.dispatched()
        arms = {"PASS_NONTERMINAL": (dict(a, terminal=False), "contradictory PASS envelope"),
                "PASS_EXIT_1": (dict(a, exit_code=1), "contradictory PASS envelope"),
                "PASS_NO_EVIDENCE": (dict(a, evidence_digest=None), "contradictory PASS envelope"),
                "PENDING_TERMINAL": (dict(a, status="PENDING", terminal=True), "contradictory terminal PENDING")}
        observed = {}
        for label, (mutant, text) in arms.items():
            observed[label] = self.refuses(self.wg.WorkGraphError, text,
                                           lambda m=mutant: self.reconcile(graph, view, [m, b]))
        return f"CONTROL={SATISFIED} " + " ".join(f"{k}:'{v}'" for k, v in observed.items())

    def i4_unknown(self):
        graph, view, a, b = self.dispatched()
        ghost = self.refuses(self.wg.WorkGraphError, "unknown or undispatched contributor",
                             lambda: self.reconcile(graph, view, [dict(a, node="GHOST"), b]))
        status = self.refuses(self.wg.WorkGraphError, "result.status",
                              lambda: self.reconcile(graph, view, [dict(a, status="MAYBE"), b]))
        unsettled = self.reconcile(graph, view, [dict(a, status="UNKNOWN", exit_code=None), b])
        self.assertEqual(unsettled["status"], "NONVERDICT")
        return (f"CONTROL={SATISFIED} UNKNOWN_NODE:'{ghost}' UNKNOWN_STATUS_TOKEN:'{status}' "
                f"UNKNOWN_DISPOSITION={unsettled['status']}")

    def i4_changed_registry(self):
        registry, obligations = self.live_registry()
        trace = self.wg.compile_verifier_graph_v1(registry, obligations, {})
        self.assertTrue(self.wg.verifier_command_stream_v1(trace, registry))
        changed = b"# registry byte change\n" + registry
        stale = self.refuses(self.wg.WorkGraphError, "stale registry",
                             lambda: self.wg.verifier_command_stream_v1(trace, changed))
        requalified = self.wg.compile_verifier_graph_v1(changed, obligations, {})
        self.assertNotEqual(requalified["registry_sha256"], trace["registry_sha256"])
        self.assertTrue(self.wg.verifier_command_stream_v1(requalified, changed))
        return f"CONTROL_STREAM_OK CHANGED:'{stale}' REQUALIFIED_STREAM_OK"

    def i4_changed_schema(self):
        graph, view, a, b = self.dispatched()
        body = {k: v for k, v in graph.items() if k != "digest"}
        foreign = self.wg._seal_graph(dict(body, schema="implementaudit.native-work-graph.v9"))
        graph_schema = self.refuses(self.wg.WorkGraphError, "unknown schema",
                                    lambda: self.reconcile(graph, view, [a, b], current=foreign))
        result_schema = self.refuses(self.wg.WorkGraphError, "unknown schema",
                                     lambda: self.reconcile(graph, view, [dict(a, schema="implementaudit.work-result.v9"), b]))
        self.fixture.state["schema"] = "implementaudit.native-state.v9"
        self.fixture.write_source()
        source_schema = self.refuses(self.wg.WorkGraphError, "schema", self.graph)
        self.fixture.state["schema"] = "implementaudit.native-state.v1"
        self.fixture.write_source()
        self.assertEqual(self.graph()["digest"], graph["digest"])
        return (f"CONTROL={SATISFIED} GRAPH_SCHEMA:'{graph_schema}' RESULT_SCHEMA:'{result_schema}' "
                f"SOURCE_SCHEMA:'{source_schema}' RESTORED_SAME_DIGEST")

    def i4_changed_graph_digest(self):
        graph, view, a, b = self.dispatched()
        self.write_input("b", b"changed b\n")
        current = self.graph()
        self.assertNotEqual(current["digest"], graph["digest"])
        outcome = self.reconcile(graph, view, [a, b], current=current)
        self.assertEqual(outcome["status"], "RECOMPUTE_REQUIRED")
        self.assertTrue(outcome["recompute_required"])
        self.assertIn("B", outcome["invalidated"])
        self.assertIn("A", outcome["preserved"])
        forged = self.refuses(self.wg.WorkGraphError, "stale graph/dispatch/source identity",
                              lambda: self.reconcile(graph, view, [dict(a, graph_digest="0" * 64), b]))
        return f"CONTROL={SATISFIED} CHANGED_GRAPH=RECOMPUTE_REQUIRED B_INVALIDATED FORGED_DIGEST:'{forged}'"

    # == 5314412493 item 5 ===============================================
    def three_lane(self, *, common_cause):
        self.add_task("C", future_consumer=dict(node="JOIN", condition="exact retained output"))
        self.node("JOIN")["requires"].append("C")
        if common_cause:
            self.node("B")["reads"].append("path:inputs/a")
        self.fixture.write_source()
        consumer = self.fresh_consumer()
        view = consumer.frontier()
        self.assertEqual(view["selected"], ["A", "B", "C"])
        before = self.graph()
        self.submit(consumer, view, "A", "B", "C")
        held = consumer.transition()
        self.assertEqual({n: held["states"][n] for n in "ABC"}, dict.fromkeys("ABC", "DONE"))
        retained = {r["node"]: r["digest"] for e in held["completion_events"] for r in e["records"]}
        old_results = {n: self.result(view, n) for n in "ABC"}
        self.write_input("a", b"changed a\n")
        after_graph = self.graph()
        affected = {n["id"] for n in before["nodes"] if n["kind"] == "TASK" and "path:inputs/a" in n["reads"]}
        after = consumer.transition()
        rerun = set(after["selected"])
        self.assertEqual(rerun, affected)
        self.assertEqual(set(after["invalidated"]), affected)
        self.assertEqual(rerun, set(self.wg.diff_native_graphs_v1(before, after_graph)["invalidated"]) & set("ABC"))
        kept = set("ABC") - affected
        self.assertEqual({n: after["states"][n] for n in kept}, dict.fromkeys(kept, "DONE"))
        now = {r["node"]: r["digest"] for e in after["completion_events"] for r in e["records"]}
        self.assertEqual(now, {n: retained[n] for n in kept})
        refused = {}
        for name in sorted(affected):
            # The old result's own identities are reused against the recomputed frontier.
            refused[name] = self.refuses(self.owner.CompletionError, "result identity or scope mismatch",
                                         lambda n=name: consumer.accept(after, [old_results[n]], "JOIN",
                                                                        expected_old=consumer.history_digest))
        fresh = {n: self.result(after, n) for n in sorted(affected)}
        consumer.accept(after, list(fresh.values()), "JOIN", expected_old=consumer.history_digest)
        self.assertEqual(consumer.join("JOIN", expected_old=consumer.history_digest)["status"], SATISFIED)
        return (f"AFFECTED={sorted(affected)} RERUN={sorted(rerun)} RETAINED={sorted(kept)} "
                f"OLD_EVIDENCE_REFUSED={refused} CONTROL_FRESH_RERUN_JOIN={SATISFIED}")

    def i5_exact_rerun_set(self):
        return self.three_lane(common_cause=False)

    def i5_common_cause_rerun_set(self):
        return self.three_lane(common_cause=True)

    # == 5314412493 item 6 ===============================================
    def i6_held_out_topology(self):
        graph, view, a, b = self.dispatched()
        self.add_task("C")
        self.node("JOIN")["requires"].append("C")
        self.fixture.write_source()
        current = self.graph()
        outcome = self.reconcile(graph, view, [a, b], current=current)
        self.assertEqual(outcome["status"], "RECOMPUTE_REQUIRED")
        self.assertEqual(outcome["added"], ["C"])
        self.assertIn("JOIN", outcome["invalidated"])
        self.fixture.state["nodes"].remove("C")
        self.fixture.write_source()
        unenumerated = self.refuses(self.wg.WorkGraphError, "disagrees with complete source enumeration",
                                    self.graph)
        return f"CONTROL={SATISFIED} NEW_REQUIRED_NODE=RECOMPUTE_REQUIRED_ADDED_C UNENUMERATED:'{unenumerated}'"

    def i6_concurrent_change_during_join(self):
        consumer = self.fresh_consumer()
        view = consumer.frontier()
        self.submit(consumer, view, "A", "B")
        calls = []

        def passthrough(*args, **kwargs):
            calls.append("observed")
            return original(*args, **kwargs)

        def mutate_during(*args, **kwargs):
            calls.append("mutated")
            self.write_input("a", b"changed while JOIN reads\n")
            return original(*args, **kwargs)
        control = self.fresh_consumer()
        cview = control.frontier()
        self.submit(control, cview, "A", "B")
        # Each CompletionContract executes its own captured compiler module.
        original = control.wg._join_native_results_v1
        control.wg._join_native_results_v1 = passthrough
        try:
            ok = control.join("JOIN", expected_old=control.history_digest)
        finally:
            control.wg._join_native_results_v1 = original
        self.assertEqual(ok["status"], SATISFIED)
        before = consumer.history_digest
        original = consumer.wg._join_native_results_v1
        consumer.wg._join_native_results_v1 = mutate_during
        try:
            refused = self.refuses(self.owner.CompletionError, "changed during intake",
                                   lambda: consumer.join("JOIN", expected_old=before))
        finally:
            consumer.wg._join_native_results_v1 = original
        self.assertEqual(calls, ["observed", "mutated"])
        self.assertEqual(consumer.history_digest, before)
        self.assertEqual(consumer.transition()["states"]["JOIN"], "BLOCKED")
        return f"CONTROL_JOIN={SATISFIED} CONCURRENT:'{refused}' JOURNAL_UNCHANGED JOIN_BLOCKED"

    def i6_interrupted_node(self):
        control = self.fresh_consumer()
        cview = control.frontier()
        self.submit(control, cview, "A", "B")
        consumer = self.fresh_consumer()
        view = consumer.frontier()
        stale = self.result(view, "A")
        self.fixture.state["event"] = dict(id="interrupt-a", kind="INTERRUPTION", subject="A")
        self.fixture.write_source()
        before = consumer.history_digest
        refused = self.refuses(self.owner.CompletionError, "source interruption",
                               lambda: consumer.accept(view, [stale], "JOIN", expected_old=before))
        self.assertEqual(consumer.history_digest, before)
        state = consumer.transition()
        self.assertEqual(state["selected"], ["A", "B"])
        return f"CONTROL_ACCEPTED_A_B INTERRUPTED:'{refused}' A_RESELECTED"

    def i6_duplicate_evidence(self):
        self.node("JOIN")["independent_results"] = True
        self.fixture.write_source()
        graph, view, a, b = self.dispatched()
        same_evidence = self.reconcile(graph, view, [a, dict(b, evidence_digest=a["evidence_digest"])])
        same_key = self.reconcile(graph, view, [a, dict(b, independence_key=a["independence_key"])])
        self.assertEqual(same_evidence["status"], "NONVERDICT")
        self.assertEqual(same_key["status"], "NONVERDICT")
        self.assertTrue(same_evidence["all_required_settled"])
        return f"CONTROL={SATISFIED} SAME_EVIDENCE={same_evidence['status']} SAME_KEY={same_key['status']}"

    def i6_shared_semantic_writer(self):
        for name in ("A", "B"):
            self.node(name)["writes"] = [f"semantic:owner-{name}"]
        self.fixture.write_source()
        disjoint = self.select(self.graph())
        self.assertEqual(disjoint["selected"], ["A", "B"])
        for name in ("A", "B"):
            self.node(name)["writes"] = ["semantic:shared-owner"]
        self.fixture.write_source()
        shared = self.select(self.graph())
        self.assertEqual(shared["selected"], ["A"])
        self.assertEqual(shared["deferred"]["B"], "CONFLICT")
        return f"CONTROL_SELECTED={disjoint['selected']} SHARED_SELECTED={shared['selected']} B={shared['deferred']['B']}"

    def i6_unknown_owner_schema(self):
        graph, view, a, b = self.dispatched()
        self.node("B")["owner"] = "UNREGISTERED"
        self.fixture.write_source()
        owner = self.refuses(self.wg.WorkGraphError, "member", self.graph)
        del self.node("B")["owner"]
        self.fixture.write_source()
        self.assertEqual(self.graph()["digest"], graph["digest"])
        path = self.fixture.run / "tasks/B.md"
        original = path.read_bytes()
        path.write_bytes(original.replace(b"implementaudit.native-spec.v1", b"implementaudit.native-spec.v9"))
        schema = self.refuses(self.wg.WorkGraphError, "schema", self.graph)
        path.write_bytes(original)
        self.assertEqual(self.graph()["digest"], graph["digest"])
        return f"CONTROL={SATISFIED} UNKNOWN_OWNER_FIELD:'{owner}' UNKNOWN_SPEC_SCHEMA:'{schema}'"

    def i6_undeclared_coupling(self):
        known = self.select(self.graph())
        self.assertEqual(known["selected"], ["A", "B"])
        self.node("B")["independence"] = "UNKNOWN"
        self.fixture.write_source()
        unknown_graph = self.graph()
        unknown = self.select(unknown_graph)
        self.assertEqual(self.gnode(unknown_graph, "B")["blocked_reasons"], ["INDEPENDENCE_UNKNOWN"])
        self.assertNotIn("B", unknown["selected"])
        self.node("B")["independence"] = "KNOWN"
        self.node("A")["writes"] = ["semantic:global-state"]
        self.node("B")["reads"].append("semantic:global-state")
        self.fixture.write_source()
        coupled = self.select(self.graph())
        self.assertEqual(coupled["selected"], ["A"])
        self.assertEqual(coupled["deferred"]["B"], "CONFLICT")
        registry, obligations = self.live_registry()
        trace = self.wg.compile_verifier_graph_v1(registry, obligations, {})
        chained = all(n["requires"] == [trace["nodes"][i - 1]["id"]] for i, n in enumerate(trace["nodes"]) if i)
        self.assertTrue(chained)
        self.assertEqual(trace["selective_reuse"], "UNQUALIFIED_READ_SETS_REFUSE_REUSE")
        return ("CONTROL_SELECTED=['A', 'B'] INDEPENDENCE_UNKNOWN_B_BLOCKED GLOBAL_STATE_READ_WRITE_B_CONFLICT "
                "VERIFIER_ORDER_SERIAL_REUSE_REFUSED")

    # == 5314412493 item 7 ===============================================
    def cheap_census(self, count, capacity=4):
        f = self.fixture
        self.reset_population()
        f.nodes[:] = [support.node("ROOT", None, "PLAN")]
        f.state["nodes"] = ["ROOT"]
        for name in ("T1", "T2", "T3")[:count]:
            self.add_task(name)
        f.state["event"] = dict(id=f"census-{count}", kind="RETURN",
                                subject="T1" if count else "ROOT")
        f.state["context"]["host_capacity"] = capacity
        f.write_source()
        graph = self.graph()
        view = self.select(graph)
        executable = sum(n["kind"] in {"TASK", "JOIN"} for n in graph["nodes"])
        ready = sum(n["state"] == "READY" and n["kind"] in {"TASK", "JOIN"} for n in graph["nodes"])
        self.assertEqual((executable, ready), (count, count))
        transition = self.wg.compile_recursive_transition_v1(graph, [])
        return graph, view, transition

    def i7_cheap_path_zero_one_two(self):
        modes = {}
        for count in (0, 1, 2):
            graph, view, transition = self.cheap_census(count)
            self.assertFalse(view["graph_required"])
            self.assertEqual(view["mode"], "CHEAP_SERIAL")
            self.assertEqual(transition["mode"], "CHEAP_SERIAL")
            self.assertFalse(any(n["kind"] == "JOIN" for n in graph["nodes"]))
            self.assertEqual(len(view["selected"]), count)
            forced = {k: v for k, v in dict(transition, mode="GRAPH_CANDIDATE", graph_required=True).items()
                      if k != "digest"}
            self.refuses(self.wg.WorkGraphError, "source-derived graph/history",
                         lambda g=graph, t=self.wg._seal_graph(forced):
                         self.wg.check_recursive_execution_v1(g, [], t, [], []))
            modes[count] = view["mode"]
        graph, view, transition = self.cheap_census(3)
        self.assertTrue(view["graph_required"])
        self.assertEqual(view["mode"], "GRAPH_CANDIDATE")
        return f"N0/N1/N2={modes[0]}/{modes[1]}/{modes[2]} GRAPH_REQUIRED=False FORCED_GRAPH_REFUSED CONTROL_N3={view['mode']}"

    def i7_r0036_lane_adjacency(self):
        self.node("B")["context"]["locality"] = "CHILD"
        self.fixture.write_source()
        graph = self.graph()
        view = self.select(graph)
        self.assertEqual(view["placements"]["B"], "DELEGATED_EXECUTOR_CANDIDATE")
        self.assertEqual(view["authority"], "NONE")
        a, b = self.result(view, "A"), self.result(view, "B")
        self.assertEqual(self.reconcile(graph, view, [a, b])["status"], SATISFIED)
        widened = self.refuses(self.wg.WorkGraphError, "scope cannot grant whole-parent credit",
                               lambda: self.reconcile(graph, view, [a, dict(b, scope=["B", "JOIN"])]))
        return f"CONTROL={SATISFIED} PLACEMENT_CANDIDATE_ONLY AUTHORITY_NONE LANE_SCOPE_WIDENED:'{widened}'"

    def i7_r0037_nested_adjacency(self):
        graph = self.graph()
        digest = "e" * 64
        leaf = self.wg.derive_completion_frontier_v1(graph, {"A": dict(status="PASS", digest=digest)})
        self.assertEqual(leaf["states"]["A"], "DONE")
        self.assertFalse(leaf["native_dispatch_authorized"])
        ancestor = self.refuses(self.wg.WorkGraphError, "cannot grant ancestor or foreign scope",
                                lambda: self.wg.derive_completion_frontier_v1(
                                    graph, {"ROOT": dict(status="PASS", digest=digest)}))
        consumer = self.fresh_consumer()
        self.submit(consumer, consumer.frontier(), "A", "B")
        joined = consumer.join("JOIN", expected_old=consumer.history_digest)
        self.assertEqual(joined["status"], SATISFIED)
        self.assertEqual(joined["lifecycle_credit"], "NONE")
        after = consumer.transition()
        self.assertNotEqual(after["states"]["ROOT"], "DONE")
        self.assertEqual(after["authority"], "NONE")
        return f"CONTROL_LEAF_DONE ANCESTOR_OUTCOME:'{ancestor}' JOIN_LIFECYCLE_CREDIT_NONE ROOT_NOT_DONE"

    def i7_r0038_projection_adjacency(self):
        graph = self.graph()
        self.assertEqual(self.gnode(graph, "EXTERNAL")["state"], "BLOCKED")
        self.assertNotIn("EXTERNAL", self.select(graph)["selected"])
        body = {k: v for k, v in graph.items() if k != "digest"}
        body["nodes"] = [dict(n, state="READY", blocked_reasons=[]) if n["id"] == "EXTERNAL" else n
                         for n in body["nodes"]]
        forged = self.wg._seal_graph(body)
        refused = self.refuses(self.wg.WorkGraphError, "differs from source-derived projection",
                               lambda: self.select(forged))
        return f"CONTROL_EXTERNAL_BLOCKED PROJECTED_READY:'{refused}'"

    # == 5349213181 items 1-4 ============================================
    def route(self, status, *, generation="route-1", satisfaction=None, expected=None):
        self.node("A")["route_scopes"] = ["admission"]
        self.fixture.state["context"]["route_facts"] = [dict(
            schema="implementaudit.work-graph-route-fact.v1", scope="admission",
            obligation="obligation-1", generation=generation, binding="binding-1",
            continuity="continuity-1", status=status, satisfaction=satisfaction,
            expected_satisfaction=expected, source_digest="f" * 64)]
        self.fixture.write_source()
        return self.graph()

    def r12_selective_scope(self):
        clear = self.route("NOT_REQUIRED")
        self.fixture.state["context"]["route_facts"][0]["obligation"] = None
        self.fixture.write_source()
        clear = self.graph()
        self.assertEqual(self.gnode(clear, "A")["state"], "READY")
        self.assertEqual(self.select(clear)["selected"], ["A", "B"])
        graph = self.route("BLOCKED")
        n, m = self.gnode(graph, "A"), self.gnode(graph, "B")
        self.assertEqual((n["state"], n["blocked_reasons"]), ("BLOCKED", ["ROUTE_UNSATISFIED"]))
        self.assertEqual((m["state"], m["blocked_reasons"]), ("READY", []))
        view = self.select(graph)
        self.assertEqual(view["selected"], ["B"])
        self.assertNotIn("A", view["deferred"])
        b = self.result(view, "B")
        undispatched = self.refuses(self.wg.WorkGraphError, "unknown or undispatched contributor",
                                    lambda: self.reconcile(graph, view, [dict(b, node="A", scope=["A"],
                                                                         input_digest=n["input_digest"]), b]))
        join = self.reconcile(graph, view, [b])
        self.assertEqual((join["status"], join["missing"]), ("PENDING", ["A"]))
        consumer = self.fresh_consumer()
        live = consumer.frontier()
        self.assertEqual(live["selected"], ["B"])
        self.submit(consumer, live, "B")
        self.assertEqual(consumer.join("JOIN", expected_old=consumer.history_digest)["status"], "PENDING")
        return (f"CONTROL_NOT_REQUIRED_SELECTED=['A', 'B'] N=A_BLOCKED_ROUTE_UNSATISFIED M=B_READY_SELECTED "
                f"N_DISPATCH:'{undispatched}' JOIN_PENDING_MISSING_A")

    def r3_satisfaction_recompute(self):
        blocked = self.route("BLOCKED")
        again = self.route("BLOCKED")
        unchanged = self.wg.diff_native_graphs_v1(blocked, again)
        self.assertEqual((unchanged["invalidated"], unchanged["recompute_required"]), ([], False))
        consumer = self.fresh_consumer()
        first = consumer.frontier()
        self.assertEqual(first["selected"], ["B"])
        self.submit(consumer, first, "B")
        b_digest = next(r["digest"] for e in consumer.transition()["completion_events"] for r in e["records"])
        satisfied = self.route("SATISFIED", satisfaction="receipt-route-1", expected="receipt-route-1")
        delta = self.wg.diff_native_graphs_v1(blocked, satisfied)
        affected = self.affected_closure(blocked, {"A"})
        self.assertEqual(set(delta["invalidated"]), affected)
        self.assertEqual(set(delta["preserved"]), {n["id"] for n in blocked["nodes"]} - affected)
        self.assertTrue(delta["recompute_required"])
        after = consumer.transition()
        self.assertEqual(after["selected"], ["A"])
        self.assertEqual(after["states"]["B"], "DONE")
        self.assertEqual([r["digest"] for e in after["completion_events"] for r in e["records"]], [b_digest])
        regenerated = self.route("BLOCKED", generation="route-2")
        regen = self.wg.diff_native_graphs_v1(blocked, regenerated)
        self.assertEqual(set(regen["invalidated"]), affected)
        return (f"UNCHANGED_RECOMPUTE=[] RECEIPT_INVALIDATED={sorted(delta['invalidated'])} "
                f"EXPECTED_AFFECTED={sorted(affected)} PRESERVED={sorted(delta['preserved'])} "
                f"A_SELECTED B_RETAINED GENERATION_CHANGE_INVALIDATED_SAME_SET")

    def r4_stale_generation(self):
        current = self.route("SATISFIED", generation="route-1",
                             satisfaction="receipt-route-1", expected="receipt-route-1")
        self.assertEqual(self.gnode(current, "A")["state"], "READY")
        self.assertIn("A", self.select(current)["selected"])
        stale = self.route("SATISFIED", generation="route-2",
                           satisfaction="receipt-route-1", expected="receipt-route-2")
        node = self.gnode(stale, "A")
        self.assertEqual((node["state"], node["blocked_reasons"]), ("BLOCKED", ["ROUTE_UNSATISFIED"]))
        self.assertNotIn("A", self.select(stale)["selected"])
        fresh = self.route("SATISFIED", generation="route-2",
                           satisfaction="receipt-route-2", expected="receipt-route-2")
        self.assertEqual(self.gnode(fresh, "A")["state"], "READY")
        fact = self.fixture.state["context"]["route_facts"][0]
        native = self.wg._native_route_block(fact, "NATIVE_CONTINUITY_VERIFIED")
        self.assertEqual(native, "ROUTE_PRODUCER_UNAVAILABLE")
        return ("CONTROL_GEN1_RECEIPT_READY STALE_GEN1_RECEIPT_UNDER_GEN2=BLOCKED_ROUTE_UNSATISFIED "
                f"FRESH_GEN2_RECEIPT_READY NATIVE_SCOPE={native}")


CASES = (
    ("I2-REGISTRY-POPULATION-EXACT-MAPPING", Case.i2_population_and_mapping),
    ("I2-UNMAPPED-OBLIGATION", Case.i2_unmapped_obligation),
    ("I2-DOUBLE-MAPPED-OBLIGATION", Case.i2_double_mapped_obligation),
    ("I3-ALL-SETTLED-FOUR-SEMANTICS", Case.i3_all_settled_four_semantics),
    ("I3-NONTERMINAL-MEMBER-PENDING", Case.i3_nonterminal_member_does_not_satisfy),
    ("I4-MISSING", Case.i4_missing),
    ("I4-DUPLICATE", Case.i4_duplicate),
    ("I4-REORDERED", Case.i4_reordered),
    ("I4-STALE", Case.i4_stale),
    ("I4-FALSELY-SETTLED", Case.i4_falsely_settled),
    ("I4-UNKNOWN", Case.i4_unknown),
    ("I4-CHANGED-REGISTRY", Case.i4_changed_registry),
    ("I4-CHANGED-SCHEMA", Case.i4_changed_schema),
    ("I4-CHANGED-GRAPH-DIGEST", Case.i4_changed_graph_digest),
    ("I5-EXACT-RERUN-SET", Case.i5_exact_rerun_set),
    ("I5-COMMON-CAUSE-RERUN-SET", Case.i5_common_cause_rerun_set),
    ("I6-HELD-OUT-TOPOLOGY", Case.i6_held_out_topology),
    ("I6-CONCURRENT-CHANGE-DURING-JOIN", Case.i6_concurrent_change_during_join),
    ("I6-INTERRUPTED-NODE", Case.i6_interrupted_node),
    ("I6-DUPLICATE-EVIDENCE", Case.i6_duplicate_evidence),
    ("I6-SHARED-SEMANTIC-WRITER", Case.i6_shared_semantic_writer),
    ("I6-UNKNOWN-OWNER-SCHEMA", Case.i6_unknown_owner_schema),
    ("I6-UNDECLARED-ORDER-GLOBAL-COUPLING", Case.i6_undeclared_coupling),
    ("I7-CHEAP-PATH-ZERO-ONE-TWO", Case.i7_cheap_path_zero_one_two),
    ("I7-R0036-ADJACENCY", Case.i7_r0036_lane_adjacency),
    ("I7-R0037-ADJACENCY", Case.i7_r0037_nested_adjacency),
    ("I7-R0038-ADJACENCY", Case.i7_r0038_projection_adjacency),
    ("RO12-SELECTIVE-SCOPE-N-BLOCKED-M-ELIGIBLE", Case.r12_selective_scope),
    ("RO3-SATISFACTION-RECOMPUTES-AFFECTED", Case.r3_satisfaction_recompute),
    ("RO4-STALE-GENERATION-KEEPS-N-BLOCKED", Case.r4_stale_generation),
)


if __name__ == "__main__":
    support.CompletionCases.setUpClass()
    suite = unittest.TestSuite(Case("R53-AMD-" + name, check) for name, check in CASES)
    result = unittest.TextTestRunner().run(suite)
    if not result.wasSuccessful():
        sys.exit(1)
    print(f"r53-amendment-discriminators: {len(CASES)} paired discriminator checks passed "
          "at constructed/portable fixture scope")
