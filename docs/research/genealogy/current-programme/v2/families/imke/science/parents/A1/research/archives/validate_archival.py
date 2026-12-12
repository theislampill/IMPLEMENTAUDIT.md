# SCIENTIFIC READING VIEW — prepared 7 December 2026.
# Restore the complete logical tree before executing this instrument.
# The body differs only by the declared extra final LF bytes; no instrument was run.
# Exact bytes: validate_archival.py.gz; descriptor: validate_archival.py.storage.json
# Restoration guide: ../../../../SCIENTIFIC_DATA.md
# SCIENTIFIC_BODY_BEGIN_f38a8b50d9628673
#!/usr/bin/env python3
"""Structural validation of A1 archival authored records; does not prove science."""
import copy
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
FILES = {
    "sources": "SOURCE-REGISTER.json",
    "properties": "PROPERTY-REGISTER.json",
    "history": "CANDIDATE-HISTORY.json",
    "semantics": "TYPED-SEMANTICS.json",
    "cases": "CASES-AND-OBSERVATIONS.json",
    "relations": "RELATIONS-CONFIGURATIONS-NOVELTY.json",
    "coverage": "GENEALOGY-COVERAGE-LIMITS.json",
}
def check(data):
    errors = []
    def require(ok, message):
        if not ok: errors.append(message)
    def indexed(rows, label):
        ids = [r["id"] for r in rows]
        require(len(ids) == len(set(ids)), f"{label}: duplicate id")
        return set(ids)
    src = indexed(data["sources"]["sources"], "sources")
    props = indexed(data["properties"]["properties"], "properties")
    attrs = indexed(data["semantics"]["attributes"], "attributes")
    preds = indexed(data["semantics"]["predicates"], "predicates")
    profiles = indexed(data["semantics"]["profiles"], "profiles")
    cases = indexed(data["cases"]["cases"], "cases")
    history = indexed(data["history"]["candidate_history"], "history")
    rels = indexed(data["relations"]["relationships"], "relations")
    configs = indexed(data["relations"]["configurations"], "configurations")
    novelty = indexed(data["relations"]["novelty_candidates"], "novelty")
    deps = indexed(data["coverage"]["source_dependence"], "source-dependence")
    def refs(values, targets, label):
        for value in values:
            require(value in targets, f"{label}: missing reference {value}")
    for p in data["properties"]["properties"]:
        for key, targets in [("source_ids", src), ("attribute_ids", attrs),
                             ("predicate_ids", preds), ("profile_ids", profiles),
                             ("cases", cases)]:
            refs(p[key], targets, p["id"] + "." + key)
        require(p["disciplines"] == ["Archival Science"], p["id"] + ": membership drift")
        require(p["applicability"]["nontrigger"] != p["cheap_alternative"],
                p["id"] + ": cheap adequate realization substituted for absent trigger")
        require(bool(p["applicability"].get("status_rule")),
                p["id"] + ": missing facet applicability status rule")
        for key in ["bearer","problem","failure_mechanism","constructive_mechanism",
                    "inputs","outputs","consumer","assumptions","dependencies",
                    "cheap_alternative","benefit","costs","authority_boundary",
                    "criticism","change_reentry","evidence_strength"]:
            require(bool(p[key]), p["id"] + ": empty " + key)
        require(p["qualification"]["independent_review"] == "PENDING",
                p["id"] + ": unsupported independent qualification")
    maprows = data["history"]["canonical_map"]
    mapids = [r["history_id"] for r in maprows]
    require(set(mapids) == history and len(mapids) == len(history),
            "history mapping not total and single-valued")
    refs([r["canonical_id"] for r in maprows], props, "canonical_map")
    for h in data["history"]["candidate_history"]:
        match = [r for r in maprows if r["history_id"] == h["id"]]
        require(len(match) == 1 and match[0]["canonical_id"] == h["representative_id"],
                h["id"] + ": history/representative disagreement")
    require(set(data["history"]["canonical_ids"]) == props, "canonical population mismatch")
    require(set(data["semantics"]["evaluation_vocabulary"]) ==
            {"PASS","FAIL","UNKNOWN","INAPPLICABLE","NOT_EVALUATED"},
            "evaluation vocabulary mismatch")
    for p in data["semantics"]["predicates"]:
        refs(p["attribute_ids"], attrs, p["id"])
        require(bool(p["signature"]) and bool(p["vacuity_proxy_risk"]),
                p["id"] + ": missing typed/epistemic boundary")
    for p in data["semantics"]["profiles"]:
        refs(p["required_attributes"], attrs, p["id"])
        refs(p["predicate_ids"], preds, p["id"])
    for s in data["sources"]["sources"]:
        refs(s["claims_supported"], props, s["id"])
        refs(s["source_dependence"], deps, s["id"])
        require(bool(s["access_status"]) and bool(s["inspected_sections"]),
                s["id"] + ": missing access scope")
    for d in data["coverage"]["source_dependence"]:
        refs(d["members"], src, d["id"])
    for c in data["cases"]["cases"]:
        refs(c["property_ids"], props, c["id"])
        refs(c["profile_ids"], profiles, c["id"])
        require(c["kind"] == "ANALYTICAL_CONSTRUCTED", c["id"] + ": unsupported case type")
        require("NOT_EVALUATED" in c["empirical_observation"], c["id"] + ": empirical overclaim")
    for r in data["relations"]["relationships"]:
        refs([r["left"],r["right"]], props, r["id"])
        refs([r["case_id"]], cases, r["id"])
        require(bool(r["left_to_right"]) and bool(r["right_to_left"]),
                r["id"] + ": missing reverse direction")
    rel_lookup = {r["id"]: r for r in data["relations"]["relationships"]}
    for c in data["relations"]["configurations"]:
        refs(c["parents"], props, c["id"])
        refs(c["relations"], rels, c["id"])
        refs(c["case_ids"], cases, c["id"])
        refs([c["novelty_id"]], novelty, c["id"])
        for rid in c["relations"]:
            if rid in rel_lookup:
                r = rel_lookup[rid]
                require({r["left"],r["right"]}.issubset(set(c["parents"])),
                        c["id"] + ": hidden relation parent")
        removed = {x["element"] for x in c["removal_substitution"]}
        require(set(c["parents"] + c["relations"]).issubset(removed),
                c["id"] + ": incomplete removal/substitution")
    for n in data["relations"]["novelty_candidates"]:
        refs([n["configuration_id"]], configs, n["id"])
        refs(n["primary_prior_art"], src, n["id"])
        require(n["novel_scientific_property_admitted"] is False,
                n["id"] + ": unexpected novelty status")
    for b in data["coverage"]["branch_coverage"]:
        refs(b["sources"], src, b["id"])
        refs(b["claims"], props, b["id"])
        require(b["status"] == "EXAMINED_BOUNDED" and bool(b["stop_reason"])
                and bool(b["reopen"]), b["id"] + ": missing bounded closure")
    return errors

def main():
    data = {key: json.loads((BASE/name).read_text()) for key,name in FILES.items()}
    errors = check(data)
    controls = []
    for name, mutate in [
        ("missing_source_reference", lambda d: d["properties"]["properties"][0]["source_ids"].append("SRC-AR-BOGUS")),
        ("lost_history_mapping", lambda d: d["history"]["canonical_map"].pop()),
        ("missing_reverse_relation", lambda d: d["relations"]["relationships"][0].__setitem__("right_to_left", "")),
        ("hidden_configuration_parent", lambda d: d["relations"]["configurations"][0]["parents"].pop()),
        ("false_review_status", lambda d: d["properties"]["properties"][0]["qualification"].__setitem__("independent_review","QUALIFIED")),
        ("cheap_success_as_nontrigger", lambda d: d["properties"]["properties"][0]["applicability"].__setitem__("nontrigger",d["properties"]["properties"][0]["cheap_alternative"])),
    ]:
        altered = copy.deepcopy(data)
        mutate(altered)
        failures = check(altered)
        controls.append({"mutation":name, "detected":bool(failures), "first_failure":failures[0] if failures else None})
    result = {
        "instrument":"Python3 standard-library structural validator",
        "scope":"References, population mapping, declared statuses, directional fields, configuration parents/removals",
        "scientific_proof":False,
        "independent_review":False,
        "errors":errors,
        "corrupted_copy_controls":controls,
        "counts":{
            "canonical_properties":len(data["properties"]["properties"]),
            "history_records":len(data["history"]["candidate_history"]),
            "sources":len(data["sources"]["sources"]),
            "attributes":len(data["semantics"]["attributes"]),
            "predicates":len(data["semantics"]["predicates"]),
            "profiles":len(data["semantics"]["profiles"]),
            "constructed_cases":len(data["cases"]["cases"]),
            "within_field_relations":len(data["relations"]["relationships"]),
            "configurations":len(data["relations"]["configurations"]),
        },
        "result":"PASS" if not errors and all(c["detected"] for c in controls) else "FAIL"
    }
    (BASE/"VALIDATION.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
    return 0 if result["result"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())

# SCIENTIFIC_BODY_END_f38a8b50d9628673
