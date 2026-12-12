# SCIENTIFIC READING VIEW — prepared 7 December 2026.
# Restore the complete logical tree before executing this instrument.
# The body differs only by the declared extra final LF bytes; no instrument was run.
# Exact bytes: probes.py.gz; descriptor: probes.py.storage.json
# Restoration guide: ../../../../SCIENTIFIC_DATA.md
# SCIENTIFIC_BODY_BEGIN_920391b4742851a7
"""Constructed A2 probes. Pure Python; no production data or solver claims."""
from itertools import chain, combinations, product
from pathlib import Path
import json

def powerset(xs):
    xs = tuple(xs)
    return (frozenset(c) for n in range(len(xs)+1) for c in combinations(xs,n))

def implication(rows, a, b):
    return all(not a <= row or b <= row for row in rows.values())

def closure(rows, attributes, seed):
    extent = frozenset(g for g,row in rows.items() if seed <= row)
    intent = frozenset.intersection(*(rows[g] for g in extent)) if extent else attributes
    return extent, intent

attrs = frozenset(("local","remote","snapshot","stream","offline","reversible"))
rows = {
  "local_snapshot": frozenset(("local","snapshot","offline","reversible")),
  "remote_snapshot": frozenset(("remote","snapshot","reversible")),
  "local_stream": frozenset(("local","stream","offline")),
  "remote_stream": frozenset(("remote","stream")),
}
concepts = set(closure(rows,attrs,s) for s in powerset(attrs))
snapshot_concept = closure(rows,attrs,frozenset(("snapshot",)))
before = implication(rows, frozenset(("snapshot",)), frozenset(("reversible",)))
revised = dict(rows)
revised["remote_corrupt_snapshot"] = frozenset(("remote","snapshot"))
after = implication(revised, frozenset(("snapshot",)), frozenset(("reversible",)))
revised_attrs = attrs | {"verified"}
for g in ("local_snapshot","remote_snapshot"):
    revised[g] = revised[g] | {"verified"}
refined = implication(revised, frozenset(("snapshot","verified")), frozenset(("reversible",)))
completion_values = [implication({"g1":frozenset(("A","B")),"g2":frozenset(("A",)) if x else frozenset()},
                                frozenset(("A",)),frozenset(("B",))) for x in (False,True)]
consequent_values = [implication({"g1":frozenset(("A","B")),"g2":frozenset(("A","B")) if x else frozenset(("A",))},
                                frozenset(("A",)),frozenset(("B",))) for x in (False,True)]

# A declared finite interpretation probe, not an OWL implementation.
# A unary Sensor and Device are fixed true on s, while Fault is unconstrained.
models = [{"Sensor_s":True,"Device_s":True,"Fault_s":f} for f in (False,True)]
# A mistaken equivalence remains satisfiable: no disjointness or observations constrain it.
mapping_models = [{"component_fault":a,"observation_invalid":b}
                  for a,b in product((False,True),repeat=2) if a == b]
# A two-element domain permits two names to coincide or differ absent inequalities.
name_interpretations = [{"a":a,"b":b} for a,b in product((0,1),repeat=2)]
out = {
 "metadata":{"date":"2026-12-06","evidence_type":"executed_constructed_finite_enumeration","scope":"toy contexts and finite interpretations only","performance_claim":False},
 "CASE-FCA-01":{"objects":{k:sorted(v) for k,v in rows.items()},"attributes":sorted(attrs),
     "concepts":[{"extent":sorted(a),"intent":sorted(b)} for a,b in sorted(concepts,key=lambda x:(len(x[0]),sorted(x[0])))],
     "new_group":{"extent":sorted(snapshot_concept[0]),"intent":sorted(snapshot_concept[1])},
     "snapshot_implies_reversible_before":before,"after_material_counterexample":after,
     "refined_rule_with_declared_verified_attribute":refined,
     "direct_selected_rule_row_checks":len(rows),"exhaustive_closure_seed_count":2**len(attrs),
     "unique_concept_count":len(concepts),
     "warning":"Verification incidence is stipulated. Refined rule validity is local, not established general efficacy of snapshot verification."},
 "CASE-FCA-02":{"unknown_antecedent_completion_results":completion_values,
      "possible":any(completion_values),"certain":all(completion_values),
      "missing_as_absent_result":completion_values[0],
      "unknown_consequent_completion_results":consequent_values,
      "consequent_missing_as_absent_result":consequent_values[0],
      "warning":"Completion possibilities are unweighted; no probability assigned."},
 "CASE-ONT-01":{"models_of_sensor_device_assertions":models,
      "Fault_s_entailed":all(m["Fault_s"] for m in models),
      "not_Fault_s_entailed":all(not m["Fault_s"] for m in models),
      "mapping_models":mapping_models,
      "wrong_equivalence_satisfiable":bool(mapping_models),
      "name_interpretations":name_interpretations,
      "names_forced_distinct":all(m["a"]!=m["b"] for m in name_interpretations),
      "warning":"Finite illustrations witness non-entailment for these formulas only; no completeness claim for full OWL or benchmark of reasoners."}
}
assert before and not after and refined
assert completion_values == [True,False]
assert consequent_values == [False,True]
assert not out["CASE-ONT-01"]["Fault_s_entailed"] and not out["CASE-ONT-01"]["not_Fault_s_entailed"]
Path(__file__).with_name("probe-results.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps({k:v for k,v in out["CASE-FCA-01"].items() if k not in ("objects","concepts","attributes")},indent=2))
print(json.dumps(out["CASE-FCA-02"],indent=2))

# SCIENTIFIC_BODY_END_920391b4742851a7
