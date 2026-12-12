#!/usr/bin/env python3
"""Author receiving of D-A2-EX01 on the unchanged EX-C02 fixture.

All costs are stipulated, the prior is uniform, and answers are deterministic.
This standalone instrument compares inquiry costs, not execution speed or field
efficacy. It neither edits nor reruns the other original composite cases.
"""
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parent


def evaluate(data, unit_cost=False):
    states = tuple(sorted(x["id"] for x in data["hypotheses"]))
    queries = {q["id"]: frozenset(q["yes"]) for q in data["diagnostic_queries"]}
    costs = {q["id"]: Fraction(1 if unit_cost else q["cost"])
             for q in data["diagnostic_queries"]}
    assert states and all(c > 0 for c in costs.values())

    def split(live, name):
        return (tuple(h for h in live if h in queries[name]),
                tuple(h for h in live if h not in queries[name]))

    def available(live):
        return [name for name in sorted(queries) if all(split(live, name))]

    def information(live, name):
        return -sum(len(part) / len(live) * math.log2(len(part) / len(live))
                    for part in split(live, name) if part)

    @lru_cache(None)
    def optimum(live):
        if len(live) == 1:
            return Fraction(0), None
        choices = []
        for name in available(live):
            expectation = costs[name] + sum(
                Fraction(len(part), len(live)) * optimum(part)[0]
                for part in split(live, name))
            choices.append((expectation, name))
        if not choices:
            raise ValueError("The declared queries cannot identify the live population")
        return min(choices)

    def choose(live, policy):
        if policy == "exact_expected_cost":
            return optimum(live)[1]
        if policy == "information_gain_per_cost":
            return min(available(live), key=lambda name:
                       (-information(live, name) / float(costs[name]), name))
        return min(available(live), key=lambda name: (-information(live, name), name))

    outcomes = {}
    for policy in ("information_gain", "information_gain_per_cost", "exact_expected_cost"):
        traces = []
        for actual in states:
            live, total, steps = states, Fraction(0), []
            while len(live) > 1:
                name = choose(live, policy)
                yes, no = split(live, name)
                answer = actual in yes
                before = live
                live = yes if answer else no
                total += costs[name]
                steps.append({"live_before": list(before), "query": name,
                              "answer": answer, "live_after": list(live),
                              "query_cost": str(costs[name])})
            traces.append({"actual": actual, "retained": list(live),
                           "stipulated_cost": str(total), "steps": steps})
        values = [Fraction(t["stipulated_cost"]) for t in traces]
        outcomes[policy] = {
            "mean_stipulated_cost_exact": str(sum(values) / len(values)),
            "mean_stipulated_cost": float(sum(values) / len(values)),
            "worst_stipulated_cost": float(max(values)),
            "all_identified": all(t["retained"] == [t["actual"]] for t in traces),
            "traces": traces,
        }
    initial_scores = [{"query": q, "information_bits": information(states, q),
                       "stipulated_cost": str(costs[q]),
                       "information_per_cost": information(states, q) / float(costs[q])}
                      for q in available(states)]
    return {"policies": outcomes, "initial_scores": initial_scores}


def run():
    raw = (ROOT / "fixture.json").read_bytes()
    data = json.loads(raw)
    original, unit = evaluate(data), evaluate(data, True)
    for setting in (original, unit):
        assert all(v["all_identified"] for v in setting["policies"].values())
    assert original["policies"]["information_gain"]["mean_stipulated_cost_exact"] == "10"
    assert original["policies"]["information_gain_per_cost"]["mean_stipulated_cost_exact"] == "9/4"
    assert original["policies"]["exact_expected_cost"]["mean_stipulated_cost_exact"] == "9/4"
    assert all(unit["policies"][p]["mean_stipulated_cost_exact"] == "2"
               for p in unit["policies"])
    return {
        "id": "EX-V2-Q01",
        "question": "Does the existing fixture distinguish exact policy search from the received cheap cost-aware control?",
        "fixture": "fixture.json", "fixture_sha256": hashlib.sha256(raw).hexdigest(),
        "predecessor_case": "EX-C02", "reviewer_discriminator": "D-A2-EX01",
        "assumptions": data["query_assumptions"],
        "tie_break": "Lexicographic query ID; hypotheses and allowed tests are unchanged.",
        "original_costs": original, "all_unit_costs": unit,
        "finding": "Information-gain/cost greedy and exact expected-cost search tie on both received regimes. The fixture demonstrates the consequence of query prices, not an incremental advantage of exact policy optimization.",
        "preserved_result": "EX-C02's cost-blind information-gain counterexample and fixed-singleton-chain cost reversal remain valid at their original scope; all original files and results are unchanged.",
        "comparison_stop": "No stronger comparative claim over a competent cost-aware baseline is retained, so no additional policy benchmark is required by this continuation.",
        "unknowns": ["General optimality of the ratio policy", "Policy computation and setup cost",
                     "Real human or provider cost", "Nonuniform priors or unreliable answers",
                     "Value for an action objective that differs from exact identification"],
        "evidence_class": "Executed author receiving of a reviewer-provided finite comparator; no independent empirical replication or field efficacy claim.",
    }


if __name__ == "__main__":
    result = run()
    (ROOT / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"id": result["id"], "original": {p: v["mean_stipulated_cost"]
                      for p, v in result["original_costs"]["policies"].items()},
                      "unit_costs": {p: v["mean_stipulated_cost"]
                      for p, v in result["all_unit_costs"]["policies"].items()}}, indent=2))
