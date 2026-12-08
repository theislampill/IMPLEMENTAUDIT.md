"""Focused receiving calculations on preserved A2 diagnosis operands.

Only this new instrument runs. It does not execute any prior suite or source
algorithm. Its input receipts identify the already produced finite values.
"""
from pathlib import Path
from itertools import combinations
import hashlib
import json

HERE = Path(__file__).resolve().parent


def factor(domain, projection, question):
    if not domain:
        return {"status": "INAPPLICABLE_EMPTY_DOMAIN", "fiber_constant": None,
                "lost_pairs": [], "reduced_answers": None}
    lost = [[a, b] for a, b in combinations(domain, 2)
            if projection[a] == projection[b] and question[a] != question[b]]
    fibers = {}
    for h in domain:
        fibers.setdefault(str(projection[h]), []).append(h)
    return {"status": "PASS" if not lost else "FAIL", "fiber_constant": not lost,
            "domain": domain, "projection": {h: projection[h] for h in domain},
            "question": {h: question[h] for h in domain}, "fibers": fibers,
            "lost_pairs": lost,
            "reduced_answers": {z: question[hs[0]] for z, hs in fibers.items()} if not lost else None}


def common_actions(domain, menus, forbidden=()):
    missing = [h for h in domain if h not in menus]
    if not domain:
        return {"status": "UNKNOWN_EMPTY_DOMAIN", "common": None, "missing_menu": []}
    if missing:
        return {"status": "INCOMPLETE", "domain": domain, "common": None,
                "missing_menu": missing,
                "reason": "A returned population is received, but an action menu for every member is required before a complete intersection is defined."}
    sets = [set(menus[h]) - set(forbidden) for h in domain]
    common = sorted(set.intersection(*sets))
    return {"status": "PASS" if common else "FAIL", "domain": domain,
            "common": common, "missing_menu": [], "forbidden": sorted(forbidden)}


def names_for_faults(faults, states):
    return [h for h, fs in states.items() if sorted(fs) in faults]


def run(data):
    fixture = data["composite_fixture"]
    cases = {c["id"]: c for c in data["diagnosis_cases"]}
    states = {r["id"]: [c for c in "AB" if r["fault_" + c]] for r in fixture["hypotheses"]}
    full = list(states)
    pi = {h: "fault" if fs else "healthy" for h, fs in states.items()}
    queries = {q["id"]: q for q in fixture["diagnostic_queries"]}
    q_both = {h: h in queries["is_both"]["yes"] for h in full}
    q_identity = {h: h for h in full}
    domains = {}
    domain_receiving = {}
    reverse_admission = {}
    for mode, cid in [("weak", "DIA-CASE-WEAK-1"), ("strong", "DIA-CASE-STRONG-1")]:
        h = names_for_faults(cases[cid]["all_diagnoses"], states)
        domains[mode] = h
        domain_receiving[mode] = factor(h, pi, q_both)
        reverse_admission[mode] = factor(full, pi, {x: x in h for x in full})
    actions = {
        "strong": common_actions(domains["strong"], fixture["safe_actions"]),
        "strong_pause_forbidden": common_actions(domains["strong"], fixture["safe_actions"], ["pause"]),
        "weak": common_actions(domains["weak"], fixture["safe_actions"]),
    }
    exact = factor(full, pi, q_identity)
    separating_queries = [{"pair": pair,
        "available_separators": [qid for qid, q in queries.items()
          if (pair[0] in q["yes"]) != (pair[1] in q["yes"])]} for pair in exact["lost_pairs"]]
    minimal_h = names_for_faults(cases["DIA-CASE-WEAK-1"]["subset_minimal_diagnoses"], states)
    minimal = {
        "answer_class": "all subset-minimal diagnoses of the weak input-0/output-1 problem",
        "complete_for_that_answer_class": True,
        "returned_H": minimal_h,
        "is_both_on_returned_H": factor(minimal_h, pi, q_both),
        "is_both_on_all_compatible_H": domain_receiving["weak"],
        "minimal_membership_on_full_carrier": factor(full, pi, {h: h in minimal_h for h in full}),
        "common_actions_on_returned_minimal_H": common_actions(minimal_h, fixture["safe_actions"]),
        "common_actions_on_all_compatible_weak_H": actions["weak"],
        "boundary": "A complete minimal-output population is not the entire compatible fault population; a successful check on the former cannot be advertised on the latter."
    }
    ranking = cases["DIA-CASE-RANKING"]
    rank_rows = ranking["all_assignments_posterior"]
    rank_h = ["".join(r["faults"]) for r in rank_rows]
    ranking_receiving = factor(rank_h, {h: len(h) for h in rank_h},
                               {"".join(r["faults"]): r["posterior"] for r in rank_rows})
    sensor = cases["DIA-CASE-FAULTY-OBSERVATION"]
    sensor_h = ["".join(fs) for fs in sensor["revisable_sensor_minimal"]]
    trusted_h = ["".join(fs) for fs in sensor["trusted_sensor_minimal"]]
    sensor_receiving = {
        "trusted_H": trusted_h, "revisable_H": sensor_h,
        "stipulated_actual_fault": "".join(sensor["actual_faults"]),
        "truth_in_trusted_H": "".join(sensor["actual_faults"]) in trusted_h,
        "truth_in_revisable_H": "".join(sensor["actual_faults"]) in sensor_h,
        "report_only_exact_explanation": factor(sensor_h, {h: sensor["reported_output"] for h in sensor_h}, {h: h for h in sensor_h}),
        "boundary": "The added S hypothesis is a supplied modeling alternative, not a diagnosis of an external sensor. The same report still cannot choose among A,B,S."
    }
    query_receiving = {
        "is_both_as_required_question_on_alarm": factor(full, pi, q_both),
        "is_both_answer_partition_as_representation": factor(full, q_both, q_both),
        "available_separators_for_exact_question": separating_queries,
    }
    quiet_h = names_for_faults(cases["DIA-CASE-STRONG-0"]["all_diagnoses"], states)
    quiet_pi = {h: 0 for h in quiet_h}
    # Already explained in report03 §11: under input0, normal A is NOT and
    # faulty A is a buffer. This is a predicted intermediate value, not a
    # newly acquired measurement or a DKIPNO key-node procedure.
    intermediate_pi = {h: 0 if "A" in states[h] else 1 for h in quiet_h}
    masking = {
        "source_case": "DIA-CASE-STRONG-0",
        "final_output_view": factor(quiet_h, quiet_pi, q_both),
        "existing_intermediate_wire_proposal": factor(quiet_h, intermediate_pi, q_both),
        "boundary": "One stipulated input/run and the stated buffer model only. No temporal completeness, permanent-health inference, virtual pruning, physical measurement or installation follows."
    }
    supplement = data["supplement_results"]
    if isinstance(supplement, dict):
        supp_cases = supplement.get("cases", supplement.get("results", []))
    else:
        supp_cases = supplement
    smap = {x["id"]: x for x in supp_cases}
    marginal = smap["DIA-SCASE-01"]
    mh = ["".join(x["faults"]) for x in marginal["joint_posterior"]]
    ranking_summary = json.dumps(marginal["component_marginals"], sort_keys=True)
    component_contract = {
        "source_case": "DIA-SCASE-01", "support_H": mh,
        "supplied_marginals": marginal["component_marginals"],
        "joint_probability_of_top_two": marginal["probability_of_top_two_joint"],
        "same_information_summary_exact_identity": factor(mh, {h: ranking_summary for h in mh}, {h: h for h in mh}),
        "same_information_summary_inspection_first": factor(mh, {h: ranking_summary for h in mh}, {h: marginal["top_two_components"][0] for h in mh}),
        "boundary": "Given the same stipulated uncertain-information state, its suspicion ranking does not identify the realized joint fault. No claim about the unread estimator or an arbitrary probability-preserving projection."
    }
    cache = smap["DIA-SCASE-02"]
    ch = list(cache["models"])
    cache_receiving = {
        "observation_only": factor(ch, {h: cache["observation"] for h in ch}, cache["diagnoses_by_model"]),
        "versioned_key": factor(ch, {h: [h, cache["observation"]] for h in ch}, cache["diagnoses_by_model"]),
        "boundary": "Supplied finite deterministic model change, not a source-cache audit or general sufficient-key schema."
    }
    direct_table = {mode: {h: h in domain for h in full} for mode, domain in domains.items()}
    joint = {mode: {"admissible_H": h, "additional_existing_question_as_requirement": "is_both=True",
                    "joint_witnesses": [x for x in h if q_both[x]]} for mode, h in domains.items()}
    ancestry = {"strong_admitted_H": ["buffer_fault_law", "input_0", "stipulated_output_1"],
                "strong_is_both_factorization": ["strong_admitted_H", "fault_alarm_map", "is_both_question"]}
    dependencies = {"premise_graph": ancestry,
                    "shared_premises_of_H_and_its_factorization": ["buffer_fault_law", "input_0", "stipulated_output_1"],
                    "additional_independent_physical_observations": [],
                    "claim": "The factorization receipt reuses the accepted H and cannot independently confirm the fault law that produced H."}
    trace = data["received_modeled_query_trace"]["trace"]
    step = trace["steps"][0]
    assert step["query"] == "is_A" and step["answer"] is True
    partitions = {mode: {"query": "is_both", "yes": [h for h in domain if q_both[h]],
                          "no": [h for h in domain if not q_both[h]],
                          "informativeness": "SPLITS_DOMAIN" if any(q_both[h] for h in domain) and any(not q_both[h] for h in domain) else "CONSTANT_FALSE_ON_NONEMPTY_DOMAIN"}
                  for mode, domain in domains.items()}
    trace_receiving = {mode: {"received_query": step["query"], "received_answer": step["answer"],
                              "source_modeled_actual": trace["actual"], "H_before": domain,
                              "H_after": [h for h in domain if h in queries[step["query"]]["yes"]]}
                       for mode, domain in domains.items()}
    refinement = {"accepted_domain_partition": partitions,
                  "received_existing_modeled_oracle_answer": trace_receiving,
                  "interpretation": "is_A=True means fault_A and not fault_B on these exact named Boolean hypotheses.",
                  "boundary": "The partition input alone is not a completed loop. The separately received existing answer yields a modeled exclusion, not a new physical observation, a revised fault law or new attribute semantics."}
    assert domains == {"weak": ["A_failed", "B_failed", "both_failed"], "strong": ["A_failed", "B_failed"]}
    assert domain_receiving["weak"]["fiber_constant"] is False and domain_receiving["strong"]["fiber_constant"] is True
    assert reverse_admission["weak"]["fiber_constant"] is True and reverse_admission["strong"]["fiber_constant"] is False
    assert actions["strong"]["common"] == ["pause"] and actions["strong_pause_forbidden"]["common"] == []
    assert actions["weak"]["status"] == "INCOMPLETE" and actions["weak"]["common"] is None
    assert actions["weak"]["missing_menu"] == ["both_failed"]
    assert minimal["common_actions_on_returned_minimal_H"]["common"] == ["pause"]
    assert minimal["common_actions_on_all_compatible_weak_H"]["status"] == "INCOMPLETE"
    assert len(exact["lost_pairs"]) == 3
    assert not masking["final_output_view"]["fiber_constant"] and masking["existing_intermediate_wire_proposal"]["fiber_constant"]
    assert trace_receiving["strong"]["H_after"] == ["A_failed"]
    return {"schema": "IMKE-A2-v3-diagnostic-receiving-results-1", "status": "PASS",
            "source_core_manifest_sha256": data["core_manifest_sha256"],
            "identity_map": states, "fault_alarm": pi, "existing_is_both": q_both,
            "domain_receiving": domain_receiving, "reverse_admission": reverse_admission,
            "common_action_receiving": actions, "exact_identification_question": exact,
            "minimal_output_receiving": minimal, "cardinality_posterior_receiving": ranking_receiving,
            "sensor_domain_receiving": sensor_receiving, "query_receiving": query_receiving,
            "masking_and_representation_receiving": masking, "component_output_receiving": component_contract,
            "cache_receiving": cache_receiving, "direct_admission_table": direct_table,
            "joint_requirement_receiving": joint, "premise_dependence_receiving": dependencies,
            "refinement_receiving": refinement,
            "scope": "New finite receiving calculations on exact preserved source outputs. No prior suite, benchmark, physical experiment or published source algorithm was rerun."}


if __name__ == "__main__":
    data = json.loads((HERE / "inputs.json").read_text())
    result = run(data)
    result["code_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    result["input_sha256"] = hashlib.sha256((HERE / "inputs.json").read_bytes()).hexdigest()
    (HERE / "results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"status": result["status"], "weak_action_status": result["common_action_receiving"]["weak"]["status"], "domain_cases": result["domain_receiving"], "output": "results.json"}, ensure_ascii=False))
