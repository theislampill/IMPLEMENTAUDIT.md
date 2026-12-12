"""Constructed finite discriminators for the A2 MDE/GTS research.

No external packages, claimed industrial benchmark, or graph-rewriting engine.
These executable examples check only the explicitly enumerated domains below.
Run: python experiments/models_graphs/discriminators.py
"""
from itertools import product
import json
from pathlib import Path

OUT = Path(__file__).parent


def reachable(edges, start):
    seen, todo = {start}, [start]
    while todo:
        for nxt in edges.get(todo.pop(), []):
            if nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    return seen


def normal_forms(edges, start):
    return sorted(x for x in reachable(edges, start) if not edges.get(x))


def main():
    results = []
    values = [0, 1, 2]
    sources = list(product(values, repeat=2))
    get = lambda c: c[0]
    put = lambda a, c: (a, c[1])
    bad_put = lambda a, c: (a, 0)
    lawful = {
        "GetPut": all(put(get(c), c) == c for c in sources),
        "PutGet": all(get(put(a, c)) == a for c in sources for a in values),
        "PutPut": all(put(b, put(a, c)) == put(b, c) for c in sources for a in values for b in values),
    }
    assert all(lawful.values())
    c = (1, 2)
    assert bad_put(get(c), c) != c
    results.append({
        "id": "CASE-MDE-01", "label": "Lawful projection with preserved complement",
        "input_domain": "C={0,1,2}^2; A={0,1,2}; get(c)=c[0]; put(a,c)=(a,c[1])",
        "result": lawful, "adverse_witness": {"input": c, "bad_put": bad_put(get(c), c)},
        "external_limit": "Relabeling the first component from meters to seconds changes intended meaning without changing any checked equation.",
        "cheap_control": "Direct assignment of the first field gives identical values on this domain; a lens framework earns its cost only through composition, repeated updates, or stronger checked obligations.",
    })

    # Complete bounded option enumeration, with equal information in two encodings.
    # Tasks u,v,w must each have one processor. u and v must share a processor.
    tasks = ["u", "v", "w"]
    processors = ["A", "B"]
    generated = [dict(zip(tasks, a)) for a in product(processors, repeat=3)]
    feasible = [a for a in generated if a["u"] == a["v"]]
    score = lambda a: (sum(a[x] != a[y] for x, y in [("u", "v"), ("v", "w")]), max(sum(v == p for v in a.values()) for p in processors))
    pareto = [a for a in feasible if not any(score(b) != score(a) and all(x <= y for x, y in zip(score(b), score(a))) for b in feasible)]
    relation = [{(t, p) for t, p in a.items()} for a in generated]
    table_feasible = [dict(r) for r in relation if dict(r)["u"] == dict(r)["v"]]
    canon = lambda xs: sorted(tuple(sorted(x.items())) for x in xs)
    assert canon(feasible) == canon(table_feasible)
    assert len(feasible) == 4 and len(pareto) == 4
    results.append({
        "id": "CASE-MDE-02", "label": "Generate feasible alternatives without an initial defect",
        "input": {"tasks": tasks, "processors": processors, "constraint": "u and v colocated", "objectives": ["cross-processor dependency count", "maximum processor load"]},
        "generated_options": len(generated), "feasible": feasible,
        "pareto_scores": sorted(set(score(a) for a in pareto)),
        "result": "All four feasible solutions are Pareto-optimal because communication and load trade off; no universal best solution follows.",
        "cheap_control": "Plain relation/table enumeration with identical inputs yields exactly the same feasible set.",
        "external_limit": "The dependency and load definitions are stipulated. No operational suitability, scalability, or cost advantage is measured.",
    })

    old_models = [{"id": "p1", "name": "Ada"}, {"id": "p2", "name": "Lin"}]
    migrated = [{"id": x["id"], "display_name": x["name"]} for x in old_models]
    old_render = lambda x: x["name"].upper()
    new_render = lambda x: x["display_name"].upper()
    stale_failure = None
    try:
        old_render(migrated[0])
    except KeyError as exc:
        stale_failure = str(exc)
    assert stale_failure is not None
    assert [old_render(x) for x in old_models] == [new_render(x) for x in migrated]
    dependencies = {"schema_name": {"models", "renderer"}, "models": {"snapshot"}, "renderer": {"snapshot"}, "billing": set()}
    affected = reachable(dependencies, "schema_name") - {"schema_name"}
    assert affected == {"models", "renderer", "snapshot"}
    assert "billing" not in affected
    results.append({
        "id": "CASE-MDE-03", "label": "Coupled field migration and selective revision",
        "migration": "name -> display_name preserving IDs and values", "migrated_models": migrated,
        "stale_consumer_failure": stale_failure, "repaired_output": [new_render(x) for x in migrated],
        "affected": sorted(affected), "unaffected": ["billing"],
        "cheap_control": "A one-off explicit migration and renderer edit is sufficient here. Dependency indexing becomes useful when the map is large or reused.",
        "external_limit": "Exclusion of billing is conditional on the declared complete dependency map, not a discovered real-system independence fact.",
    })

    nodes = {"a", "b"}
    edges = {("a", "b")}
    delete_nodes = {"a"}
    dangling = lambda matched_edges: any((u in delete_nodes or v in delete_nodes) and (u, v) not in matched_edges for u, v in edges)
    assert dangling(set()) and not dangling({("a", "b")})
    results.append({
        "id": "CASE-GTS-01", "label": "Deletion context is part of admissibility",
        "graph": {"nodes": sorted(nodes), "edges": sorted(edges)},
        "delete_node_only": "FAIL: unmatched incident edge would dangle",
        "delete_node_and_incident_edge": "PASS for this explicit finite dangling check",
        "cheap_control": "An explicit referential-integrity check detects exactly this one incident-edge obstruction.",
        "external_limit": "No DPO engine was implemented; the finite injective node/edge case has no other identification obstruction. No permission to erase the adjacent relation follows.",
    })

    set_a = lambda state: (1, state[1])
    set_b = lambda state: (state[0], 1)
    assert set_a(set_b((0, 0))) == set_b(set_a((0, 0)))
    inc, double = lambda x: x + 1, lambda x: 2 * x
    assert inc(double(1)) != double(inc(1))
    capacity_guard = lambda state: sum(state) == 0
    initial = (0, 0)
    assert capacity_guard(initial)
    assert not capacity_guard(set_a(initial)) and not capacity_guard(set_b(initial))
    results.append({
        "id": "CASE-GTS-02", "label": "Structural disjointness, shared data, and negative guards",
        "positive": "Independent writes to two coordinates commute.",
        "shared_attribute": {"double_then_increment": inc(double(1)), "increment_then_double": double(inc(1))},
        "negative_guard": "Both disjoint coordinate updates are initially allowed by 'no occupied slot'; either first step disables the other.",
        "cheap_control": "A declared read/write/guard set is enough for these tiny updates; graph critical-pair machinery is not shown cheaper.",
        "external_limit": "The global guard is a finite state analogue of produce-forbid interference, not an executed NAC critical-pair implementation.",
    })

    reduction = {"s": ["t"], "t": ["a", "b"], "a": [], "b": []}
    domain = {"s"}
    local = all(len(reduction[x]) <= 1 for x in domain)
    closed = all(y in domain for x in domain for y in reduction[x])
    nfs = normal_forms(reduction, "s")
    assert local and not closed and nfs == ["a", "b"]
    diamond = {"s": ["x", "y"], "x": ["z"], "y": ["z"], "z": []}
    assert normal_forms(diamond, "s") == ["z"]
    results.append({
        "id": "CASE-GTS-03", "label": "Restricted local checks need domain closure",
        "positive_diamond": diamond, "positive_normal_forms": normal_forms(diamond, "s"),
        "adverse_relation": reduction, "declared_domain": sorted(domain),
        "locally_confluent_on_domain": local, "domain_closed": closed, "reachable_normal_forms": nfs,
        "cheap_control": "Complete reachability enumeration decides these finite systems directly.",
        "external_limit": "This is an abstract reduction counterexample to dropping closure; it does not implement graph critical-pair analysis or refute a theorem with closure.",
    })

    transition = {"start": ["greedy", "detour"], "greedy": [], "detour": ["best"], "best": []}
    violations = {"start": 2, "greedy": 1, "detour": 3, "best": 0}
    ranked = sorted(transition["start"], key=lambda x: violations[x])
    greedy = ranked[0]
    best = min(reachable(transition, "start"), key=lambda x: violations[x])
    assert greedy == "greedy" and best == "best"
    hard_valid = {s: True for s in transition}
    assert all(hard_valid[s] for s in reachable(transition, "start"))
    blocked = {"start": [x for x in transition["start"] if violations[x] == 0]}
    assert blocked["start"] == []
    results.append({
        "id": "CASE-GTS-04", "label": "Exact local improvement can miss a better reachable repair",
        "transition": transition, "violation_count": violations,
        "greedy_terminal": greedy, "best_reachable": best, "all_states_hard_valid": True,
        "no_zero_violation_first_move": blocked,
        "result": "A temporary soft-constraint worsening reaches zero violations; greedy improvement stops at one. Requiring immediate full satisfaction deadlocks this repair path.",
        "cheap_control": "Enumerating all four states finds the better result; an exact local ranking has no global-optimality implication.",
        "external_limit": "Scores and transition availability are stipulated; no empirical graph-repair algorithm comparison is claimed.",
    })
    (OUT / "discriminator-results.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps({"status": "PASS", "cases": [r["id"] for r in results], "bounded_only": True}, indent=2))


if __name__ == "__main__":
    main()
