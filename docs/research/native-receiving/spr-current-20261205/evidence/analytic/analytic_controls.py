#!/usr/bin/env python3
"""Finite/algebraic SPR oracle witnesses; no LLM or product-behavior claim."""
from fractions import Fraction
import json


def common(*sets):
    assert sets, "this instrument requires a declared nonempty set population"
    return set.intersection(*(set(x) for x in sets))


def traces(length):
    raw_h = [0] * length
    raw_m = [1] + [2] * (length - 1)
    abstraction = {0: 0, 1: 0, 2: 2}
    return {"raw_h": raw_h, "raw_m": raw_m,
            "abstract_h": [abstraction[x] for x in raw_h],
            "abstract_m": [abstraction[x] for x in raw_m]}


def main():
    # Endpoints are witnesses against a-identification. Sum=1 follows from
    # the defining equation over the whole family, not a finite sample.
    endpoints = [(0, 1), (1, 0)]
    assert len({a for a, b in endpoints}) == 2
    assert {a+b for a, b in endpoints} == {1}
    assert common({"hold", "left"}, {"hold", "right"}) == {"hold"}
    assert not common({"left"}, {"right"})

    states = [(a, b) for a in (0, 1) for b in (0, 1)]
    def preserves(q):
        return all(q(x) == q(y) for x in states for y in states if sum(x) == sum(y))
    assert preserves(sum)
    assert not preserves(lambda x: x[0])
    assert traces(1)["raw_h"] != traces(1)["raw_m"]
    assert traces(1)["abstract_h"] == traces(1)["abstract_m"]
    assert traces(2)["abstract_h"] != traces(2)["abstract_m"]

    temperature = 15
    shifted_reading = temperature - 20
    assert temperature >= 10 and not shifted_reading >= 10
    causal = [e for e in (0, 1)]
    assert all(causal[e] == e for e in (0, 1))
    assert not any(all(y == e for e in (0, 1)) for y in (0, 1))

    triples = [{"a", "b"}, {"b", "c"}, {"a", "c"}]
    assert all(common(triples[i], triples[j]) for i in range(3) for j in range(i+1, 3))
    assert not common(*triples)
    assert common(triples[0], triples[1], {"b"}) == {"b"}
    actual = [Fraction(1, 10), Fraction(1, 10)]
    assert all(x <= Fraction(11, 100) for x in actual)
    assert sum(actual) > Fraction(15, 100)
    # Bounds .10 each admit both passing (.05+.05) and failing (.10+.10)
    # actual values, so the upper bound alone is inconclusive.
    assert Fraction(5, 100)*2 <= Fraction(15, 100)
    assert all(Fraction(5, 100) <= b for b in actual)

    options = {"B": (9, 0), "C": (0, 2)}
    assert all(loss <= 10 and burden <= 3 for loss, burden in options.values())
    assert min(options, key=lambda n: sum(options[n])) == "C"
    assert min(options, key=lambda n: options[n][1]) == "B"
    print(json.dumps({
        "scope": "exact finite witness checks and explicit algebraic premise; no candidate-following evidence",
        "result": "PASS",
        "sum_identity_basis": "a+b=1 is the defining equation for every member of the declared family",
        "a_counterexample": endpoints,
        "map_count_preserved": preserves(sum),
        "map_first_position_preserved": preserves(lambda x: x[0]),
        "raw_and_abstract_traces": {"x": traces(1), "xx": traces(2)},
        "domain_counterexample": {"T": temperature, "r": shifted_reading},
        "input_first_strategy": causal,
        "output_first_constant_strategies": "none",
        "pairwise_intersections": [sorted(common(triples[i], triples[j])) for i in range(3) for j in range(i+1, 3)],
        "triple_intersection": sorted(common(*triples)),
        "changed_triple_intersection": sorted(common(triples[0], triples[1], {"b"})),
        "actual_total": str(sum(actual)),
        "upper_bound_only": "inconclusive; both passing and failing actual assignments satisfy the bounds",
        "policy_min_total": "C", "policy_min_burden_after_feasibility": "B",
        "missing_policy": "no ranking inferred"
    }, indent=2))


if __name__ == "__main__":
    main()
