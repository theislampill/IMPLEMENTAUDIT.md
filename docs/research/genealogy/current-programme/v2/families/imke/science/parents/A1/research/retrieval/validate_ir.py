#!/usr/bin/env python3
"""Validate recovery invariants, not scholarly truth. Python3 standard library."""
from copy import deepcopy
import json
from pathlib import Path
import sys

R = Path(__file__).resolve().parent
FILES = ["sources.json", "properties.json", "attributes.json", "predicates.json", "profiles.json", "candidate-history.json", "canonical-map.json", "internal-composition.json", "source-claim-map.json", "coverage.json", "search-log.json", "probe-results.json"]

def load():
    return {f: json.loads((R / f).read_text()) for f in FILES}

def validate(d):
    errors = []
    def require(ok, message):
        if not ok:
            errors.append(message)
    sets = {}
    for f in ["sources.json", "properties.json", "attributes.json", "predicates.json", "profiles.json", "candidate-history.json", "coverage.json", "search-log.json"]:
        ids = [x["id"] for x in d[f]]
        require(len(ids) == len(set(ids)), f"Duplicate identity in {f}")
        sets[f] = set(ids)
    required = ["original_statement", "evolved_statement", "retention_status", "research_status", "evidence_strength", "applicability", "bearer", "problem", "failure_mechanism", "constructive_mechanism", "inputs", "outputs", "consumer", "assumptions_dependencies", "cheap_alternative", "benefit", "costs", "authority_boundary", "criticism_contrary_evidence", "qualification", "cases", "open_questions"]
    for p in d["properties.json"]:
        for k in required:
            require(bool(p.get(k)), f"{p['id']} lacks developed field {k}")
        for k, f in [("source_ids", "sources.json"), ("attribute_ids", "attributes.json"), ("predicate_ids", "predicates.json"), ("profile_ids", "profiles.json")]:
            require(bool(p.get(k)), f"{p['id']} lacks {k}")
            require(set(p.get(k, [])) <= sets[f], f"{p['id']} has dangling {k}")
    for p in d["profiles.json"]:
        require(set(p["required_attributes"]) <= sets["attributes.json"], f"{p['id']} has missing attribute")
        require(bool(p.get("unknown_semantics")), f"{p['id']} lacks missing-data semantics")
    outcome_set = {"PASS", "FAIL", "UNKNOWN", "INAPPLICABLE", "NOT_EVALUATED"}
    for p in d["predicates.json"]:
        require(set(p["attribute_ids"]) <= sets["attributes.json"], f"{p['id']} has missing attribute")
        require(set(p["outcomes"]) == outcome_set, f"{p['id']} conflates or omits evaluator state")
    canon = d["canonical-map.json"]
    require(set(canon["canonical_population"]) == sets["properties.json"], "Canonical population differs from claims")
    candidate_map = {x["candidate_id"]: x for x in canon["mapping"]}
    require(set(candidate_map) == sets["candidate-history.json"], "Candidate mapping omits or adds identity")
    for c in d["candidate-history.json"]:
        require(bool(c["canonical_ids"]) and set(c["canonical_ids"]) <= sets["properties.json"], f"{c['id']} lost canonical relational content")
        require(c["id"] in candidate_map and candidate_map[c["id"]]["canonical_ids"] == c["canonical_ids"], f"{c['id']} inconsistent canonical map")
    for e in d["internal-composition.json"]["typed_relations"]:
        require(e["from_id"] in sets["properties.json"] and e["to_id"] in sets["properties.json"], "Dangling internal relation")
        require(bool(e["activation"]) and bool(e["adverse_or_limit"]), "Relation lacks condition or adverse boundary")
    scm = {s["source_id"]: s for s in d["source-claim-map.json"]}
    require(set(scm) == sets["sources.json"], "Source/claim mapping not total over sources")
    for sid, s in scm.items():
        expected = {p["id"] for p in d["properties.json"] if sid in p["source_ids"]}
        require(set(s["property_ids"]) == expected, f"{sid} source-claim edges disagree")
    require(d["probe-results.json"]["status"] == "EXECUTED_CONSTRUCTED_ANALYTICAL_PROBE", "Probe evidence kind overstated or missing")
    require(bool(d["probe-results.json"].get("evidence_ceiling")), "Probe lacks evidence ceiling")
    return errors

d = load()
errors = validate(d)
controls = []
if "--self-test" in sys.argv:
    mutations = [
        ("remove_canonical_claim", lambda x: x["properties.json"].pop()),
        ("remove_required_attribute", lambda x: x["attributes.json"].pop()),
        ("erase_rejected_candidate_mapping", lambda x: x["candidate-history.json"][0].update(canonical_ids=[])),
        ("conflate_unknown_with_pass", lambda x: x["predicates.json"][0]["outcomes"].pop("UNKNOWN")),
        ("promote_fixture_to_empirical_trial", lambda x: x["probe-results.json"].update(status="EMPIRICAL_COMPETENCE_PROVEN"))
    ]
    for name, mutate in mutations:
        z = deepcopy(d)
        mutate(z)
        found = validate(z)
        controls.append({"control": name, "rejected": bool(found), "example_error": found[0] if found else None})
result = {"date": "2026-12-06", "scope": "JSON parse, unique identities, developed-field presence, reference integrity, candidate retention and canonical agreement, evaluator-state distinction, typed relation endpoints, source-claim agreement and fixture evidence label. No source truth, scholarly adequacy, causal inference or independent review certified.", "errors": errors, "passed": not errors, "corrupted_copy_controls": controls, "controls_passed": all(c["rejected"] for c in controls) if controls else None}
(R / "validation-results.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
sys.exit(0 if not errors and all(c["rejected"] for c in controls) else 1)
