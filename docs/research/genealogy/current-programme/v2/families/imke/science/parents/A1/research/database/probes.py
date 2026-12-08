"""Constructed scientific discriminators for A1 database research.

Stdlib only. These finite models test explicitly stated universal implications;
they do not benchmark a production system or establish IMKE benefit.
Run: python research/database/probes.py
"""
from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent


def run():
    cases = []

    def record(case_id, kind, claim, inputs, observed, interpretation, ceiling):
        cases.append(dict(id=case_id, kind=kind, claim_tested=claim, inputs=inputs,
                          observed=observed, interpretation=interpretation,
                          evidence_ceiling=ceiling))

    # A key-only join creates a result even when the observation is inapplicable.
    observations = [dict(subject="component-A", context="release-1", result="PASS")]
    requirements = [dict(subject="component-A", context="release-2", criterion="test-passes")]
    loose = [(o, r) for o in observations for r in requirements if o["subject"] == r["subject"]]
    qualified = [(o, r) for o, r in loose if o["context"] == r["context"]]
    record("DB-CASE-01", "adverse", "Entity identity alone suffices for evidence joins",
           dict(observations=observations, requirements=requirements),
           dict(unqualified_join_rows=len(loose), qualified_join_rows=len(qualified),
                requested_release_verdict="UNKNOWN"),
           "The stored PASS remains true as an observation about release-1. No applicable observation was supplied for release-2.",
           "Finite relational counterexample; does not establish any native join is wrong.")

    # Same representation bytes, changed interpretation.
    payload = b'{"duration":10}'
    digest = hashlib.sha256(payload).hexdigest()
    record("DB-CASE-02", "adverse", "Byte identity suffices for semantic identity",
           dict(payload=payload.decode(), old_unit="milliseconds", new_unit="seconds"),
           dict(old_hash=digest, new_hash=digest, old_seconds=0.010, new_seconds=10.0),
           "The same bytes answer different duration questions under different schemas; a schema/units dependency is necessary for this use.",
           "Constructed interpretation counterexample; hashes are not attacked.")

    # Lossless and lossy decompositions distinguished by a declared dependency.
    r = {("s1", "p1", 10), ("s2", "p1", 10), ("s1", "p2", 20)}
    sp = {(s, p) for s, p, v in r}
    pv = {(p, v) for s, p, v in r}
    rebuilt = {(s, p, v) for s, p in sp for p2, v in pv if p == p2}
    bad = {("a", "b1", "c1"), ("a", "b2", "c2")}
    ab = {(a, b) for a, b, c in bad}
    ac = {(a, c) for a, b, c in bad}
    bad_rebuilt = {(a, b, c) for a, b in ab for a2, c in ac if a == a2}
    record("DB-CASE-03", "constructive_and_adverse", "Arbitrary decomposition preserves query answers",
           dict(good_relation=sorted(r), assumed_dependency="part -> price", bad_relation=sorted(bad), bad_decomposition=["AB", "AC"]),
           dict(good_reconstructs=rebuilt == r, bad_spurious_tuples=sorted(bad_rebuilt - bad)),
           "The declared part-to-price dependency supports the first construction; the second creates associations absent from its source.",
           "Finite witnesses; agreement on one instance cannot establish a schema dependency over all admissible instances.")

    expenditure = [dict(id="e1", value=100)]
    labels = [dict(id="e1", label="travel"), dict(id="e1", label="work")]
    joined_sum = sum(e["value"] for e in expenditure for label in labels if e["id"] == label["id"])
    record("DB-CASE-04", "adverse_and_cheap_control", "A successful join preserves the intended aggregate",
           dict(expenditure=expenditure, labels=labels),
           dict(sum_after_join=joined_sum, entity_once_total=sum(e["value"] for e in expenditure)),
           "Bag multiplicity can be appropriate for label assignments yet wrong for expenditure-once totals; compute the intended aggregate directly when labels are irrelevant.",
           "Relational multiplicity witness; DISTINCT is not prescribed universally.")

    # All complete worlds, rather than coercing an unknown to False.
    worlds = [dict(id="r1", amount=v) for v in [0, 10]]
    hits = [w["amount"] > 5 for w in worlds]
    record("DB-CASE-05", "adverse_and_constructive", "An incomplete observation determines a Boolean answer",
           dict(partial_record=dict(id="r1", amount=None), allowed_completions=[0, 10], predicate="amount > 5"),
           dict(certain_true=all(hits), certain_false=not any(hits), possible_true=any(hits), world_proposition_status="UNKNOWN", asserted_negative_entailment_warrant_status="FAIL"),
           "Neither truth nor falsity of amount>5 is entailed, so that proposition remains UNKNOWN. The asserted warrant that evidence entails NOT(amount>5) FAILS because a permitted true completion exists. The finite completion set is explicit, not a claim that all SQL NULLs mean this.",
           "Finite possible-world calculation, distinct from SQL engine behavior.")

    # Abstract snapshot-isolation schedule, not a test of a product isolation level.
    initial = dict(alice=1, bob=1)
    snap_a, snap_b = initial.copy(), initial.copy()
    a_write = dict(alice=0) if snap_a["bob"] else {}
    b_write = dict(bob=0) if snap_b["alice"] else {}
    final = dict(initial, **a_write, **b_write)
    serial = initial.copy()
    if serial["bob"]: serial["alice"] = 0
    if serial["alice"]: serial["bob"] = 0
    record("DB-CASE-06", "adverse_and_constructive", "Consistent individual snapshots and disjoint writes preserve cross-row invariants",
           dict(initial=initial, invariant="alice + bob >= 1", schedule="both read initial; Alice writes own row; Bob writes own row; commit both"),
           dict(snapshot_final=final, snapshot_invariant=sum(final.values()) >= 1,
                serial_final=serial, serial_invariant=sum(serial.values()) >= 1, write_sets_disjoint=True),
           "This write-skew schedule violates the application invariant; sequential guarded execution preserves it in this example.",
           "Analytical concurrency model, no implementation or recovery benchmark.")

    # Repeated support is the same Boolean event, not fresh independent evidence.
    p = 0.8
    record("DB-CASE-07", "adverse", "Two derivations imply two independent confirmations",
           dict(shared_base_event_probability=p, displayed_derivations=["x", "x"]),
           dict(correct_shared_event_probability=p, false_independent_union=1-(1-p)**2),
           "Boolean x OR x equals x. A provenance polynomial multiplicity or two displayed copies does not license independent-probability combination.",
           "Elementary probability witness with explicit shared event; no calibrated human belief model claimed.")

    # Positive witness provenance misses possible future anti-join blockers.
    R, S = {"a"}, set()
    before = R-S
    witness_lineage = {"a": {"R:a"}}
    inserted = "S:a"
    after = R-{"a"}
    naive_invalidate = inserted in witness_lineage["a"]
    record("DB-CASE-08", "adverse_and_constructive", "Current output tuple witnesses suffice for all future view maintenance",
           dict(R=sorted(R), S=sorted(S), query="R EXCEPT S", existing_witnesses=witness_lineage["a"].copy().pop(), update="insert a into S"),
           dict(before=sorted(before), after=sorted(after), witness_only_invalidation=naive_invalidate,
                predicate_relation_dependency_invalidates=True),
           "The output depended on the absence of an S row; predicate/relation dependencies or equivalent delta semantics can detect the insertion.",
           "Finite anti-join counterexample; not a claim against every provenance system.")

    # Group-local maintenance with a direct recomputation control.
    base = [("a", 10), ("a", 20), ("b", 40), ("b", 60), ("c", 3), ("c", 7)]
    sums = {k: sum(v for g, v in base if g == k) for k in {g for g, v in base}}
    updated = list(base); updated[0] = ("a", 15)
    incremental = dict(sums); incremental["a"] += 5
    direct = {k: sum(v for g, v in updated if g == k) for k in sums}
    record("DB-CASE-09", "constructive_and_cheap_control", "Complete local delta information can preserve exact view results",
           dict(base=base, update=dict(row=0, old=10, new=15), query="SUM(value) GROUP BY group"),
           dict(incremental=incremental, direct=direct, identical=incremental == direct,
                incremental_group_updates=1, direct_row_visits=len(base), maintained_groups=len(sums)),
           "A supplied delta and current group map avoid revisiting unrelated groups. The retained map and update protocol have real costs; one direct query needs no maintained map.",
           "Operation counts in this declared toy model; no measured time, token, monetary, production benefit, or universal complexity claim.")

    # Monotonicity does not imply strict sensitivity in the max-path model.
    def dominated_by(a, b):
        return (b["quality"] >= a["quality"] and b["cost"] <= a["cost"] and b["latency"] <= a["latency"] and b != a)

    def join_plan(a, b):
        return dict(quality=a["quality"]*b["quality"], cost=a["cost"]+b["cost"]+1,
                    latency=max(a["latency"], b["latency"])+1)

    A = dict(quality=1.0, cost=1.0, latency=10.0)
    B = dict(quality=1.0, cost=1.0, latency=5.0)
    Bp = dict(quality=1.0, cost=1.0, latency=4.0)
    plans = [join_plan(A, B), join_plan(A, Bp)]
    record("DB-CASE-10", "adversarial_formal_check", "Every subplan of every Pareto-optimal plan is Pareto-optimal under the published independent max-path model",
           dict(A=A, B=B, B_prime=Bp, common_join=dict(quality=1, cost=1, latency=1), feasible_plan_space=["join(A,B)", "join(A,B_prime)"]),
           dict(B_dominated_by_B_prime=dominated_by(B, Bp), whole_plans=plans,
                every_whole_plan_nondominated=all(not any(dominated_by(p, other) for other in plans) for p in plans),
                root_strictly_improves=dominated_by(plans[0], plans[1])),
           "A noncritical-path improvement is absorbed by max. A nondominated representative using B-prime still exists; safe pruning may rely on this weaker property.",
           "Analytical check of Abacus Eq.(1)/Theorem3.1 under ordinary nondominance and admitted branching. No reproduction or disproof of its measured algorithmic performance; narrower intended conventions require author clarification.")

    # A merged schema may lose source identity even though values stay present.
    source_states = [(frozenset({"x"}), frozenset()), (frozenset(), frozenset({"x"}))]
    projections = [sorted(a | b) for a, b in source_states]
    record("DB-CASE-11", "adverse_and_constructive", "A schema merge is automatically reversible",
           dict(source_states=[dict(left=sorted(a), right=sorted(b)) for a,b in source_states], merge="set union without origin"),
           dict(merged_states=projections, distinct_source_states=True, equal_output_states=projections[0] == projections[1],
                query_left_contains_x=["x" in a for a,b in source_states]),
           "Value-preserving union can erase which source asserted the fact. Retaining an origin tag or limiting the future query family resolves different needs.",
           "Finite information-loss witness; not a theorem that every migration needs all old data.")

    # Staleness of warrant can be hidden by unchanged final aggregate.
    before_values, after_values = [10, 20], [15, 15]
    record("DB-CASE-12", "adverse", "Unchanged derived result implies unchanged support",
           dict(before_values=before_values, after_values=after_values, query="SUM"),
           dict(before_sum=sum(before_values), after_sum=sum(after_values), support_changed=before_values != after_values),
           "Refreshing a warrant/provenance record can be necessary even when the answer value is unchanged; this depends on the consumer question.",
           "Finite distinction between value and support equality; no automatic demand to refresh every historical object.")

    checks = {
        "DB-CASE-01": len(loose)==1 and len(qualified)==0,
        "DB-CASE-02": 0.010 != 10.0,
        "DB-CASE-03": rebuilt==r and len(bad_rebuilt-bad)==2,
        "DB-CASE-04": joined_sum==200,
        "DB-CASE-05": hits==[False,True],
        "DB-CASE-06": sum(final.values())==0 and sum(serial.values())==1,
        "DB-CASE-07": abs((1-(1-p)**2)-0.96)<1e-12,
        "DB-CASE-08": before != after and not naive_invalidate,
        "DB-CASE-09": incremental==direct,
        "DB-CASE-10": dominated_by(B,Bp) and plans[0]==plans[1],
        "DB-CASE-11": projections[0]==projections[1],
        "DB-CASE-12": sum(before_values)==sum(after_values) and before_values!=after_values,
    }
    assert all(checks.values()), checks
    result = dict(research_date="2026-12-06", evaluation_kind="constructed finite discriminators",
                  evidence_ceiling="No native implementation, LLM runs, external benchmark replication, or observed user benefit",
                  checks=checks, cases=cases)
    (OUT / "probe-results.json").write_text(json.dumps(result, indent=2)+"\n")
    return result


if __name__ == "__main__":
    result = run()
    print(json.dumps(dict(cases=len(result["cases"]), checks=result["checks"], output=str(OUT/"probe-results.json")), indent=2))
