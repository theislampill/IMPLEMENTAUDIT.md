#!/usr/bin/env python3
"""Focused receiving calculations over copied v2 outputs; no old suite rerun.

Run beside inputs.json. Only Python's standard library and those local excerpts
are used. The calculator is an author scientific instrument, not an independent
reviewer, benchmark, source implementation, learner, or deployment.
"""
from pathlib import Path
from itertools import combinations, product
import hashlib
import json

HERE = Path(__file__).resolve().parent


def key(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def factor(ids, pi, question):
    """Finite receiving test, retaining exact maps and every lost pair."""
    assert ids and len(ids) == len(set(ids))
    assert set(ids) == set(pi) == set(question)
    fibers = {}
    for h in ids:
        fibers.setdefault(key(pi[h]), []).append(h)
    lost = [[a, b] for a, b in combinations(ids, 2)
            if pi[a] == pi[b] and question[a] != question[b]]
    answer = {
        "domain": ids, "pi": pi, "q": question,
        "fibers": list(fibers.values()), "factorable": not lost,
        "lost_pairs": lost, "lost_pair_count": len(lost),
    }
    if not lost:
        answer["decoder_on_image"] = [
            {"representation": pi[group[0]], "answer": question[group[0]]}
            for group in fibers.values()
        ]
    return answer


def seed_name(seed):
    return "".join(seed) or "empty"


def main():
    data = json.loads((HERE / "inputs.json").read_text())
    out = {}

    # OP01. No FCA extraction: consume the shipped row/closure example.
    rows = data["snapshot"]["objects"]
    h = list(rows)
    pi = {x: "snapshot" in rows[x] for x in h}
    q = {x: "reversible" in rows[x] for x in h}
    old = factor(h, pi, q)
    extra = data["snapshot_added_row_literal"]
    h2 = h + [extra["id"]]
    new = factor(h2, {**pi, extra["id"]: True},
                 {**q, extra["id"]: False})
    out["OP01"] = {
        "name": "Closed snapshot extent received as a question-bearing view",
        "original": old, "changed_context": new,
        "consequence": "Snapshot membership answers reversibility on the original four rows, but not after the supplied corrupt snapshot; two concrete pairs are lost.",
        "limit": "Both incidences and verification meanings remain stipulated; no storage-system generalization.",
    }

    # OP02. Read all old answers and overwrite only already published changes.
    c = data["closure"]
    entries = c["all_closures"]
    ids = [seed_name(e["seed"]) for e in entries]
    old_answers = {seed_name(e["seed"]): e["closure"] for e in entries}
    new_answers = dict(old_answers)
    for e in c["changed_context"]["affected_seeds"]:
        assert old_answers[seed_name(e["seed"])] == e["old_closure"]
        new_answers[seed_name(e["seed"])] = e["new_closure"]
    r = set(c["changed_context"]["added_object"]["attributes"])
    membership = {seed_name(e["seed"]): set(e["seed"]) <= r for e in entries}
    refined = {h: [old_answers[h], membership[h]] for h in ids}
    decoded = {h: sorted(set(old_answers[h]) & r) if membership[h]
               else old_answers[h] for h in ids}
    assert decoded == new_answers
    out["OP02"] = {
        "name": "Changed-context closure received through a sufficient cache refinement",
        "same_version_control": factor(ids, old_answers, old_answers),
        "old_closure_for_new_question": factor(ids, old_answers, new_answers),
        "refined_representation": factor(ids, refined, new_answers),
        "row_membership_bit": membership,
        "decoder_formula": "d(B,t) = B intersect r if t else B; r={a,b,c}",
        "decoder_results_equal_received_K2_answers": decoded == new_answers,
        "worked_pair": {"seeds": ["ac", "abcd"],
                        "old_closures": [old_answers["ac"], old_answers["abcd"]],
                        "new_closures": [new_answers["ac"], new_answers["abcd"]],
                        "membership_bits": [membership["ac"], membership["abcd"]]},
        "consequence": "C_K1 alone is insufficient for the K2 question. (C_K1(X), X subset r) suffices by the received row-addition formula; retaining the old seed is another sufficient option.",
        "limit": "No basis extraction/evaluator comparison was rerun. Sufficiency does not prove a minimal encoder, general deletion strategy, optimal storage, or measured cache benefit.",
    }

    # OP03. Two native compatible completions and their supplied answer values.
    completions = data["partial_completions"]
    h = ["unknown_A_false", "unknown_A_true"]
    ans = {h[i]: e["A_implies_B"] for i, e in enumerate(completions)}
    pi = {x: data["partial_context"] for x in h}
    out["OP03"] = {
        "name": "Completion envelope received as answer ambiguity",
        "receiving": factor(h, pi, ans),
        "necessary": all(ans.values()), "possible": any(ans.values()),
        "consequence": "The supplied partial view admits both answers; its unknown cannot be silently interpreted as false. No probability is introduced.",
    }

    # OP04. Exact f/o meanings from CASE-FCA-03 and CASE-ONT-02.
    h = ["f", "o"]
    meanings = {"f": {"component_fault": True, "observation_invalid": False},
                "o": {"component_fault": False, "observation_invalid": True}}
    incident = {x: meanings[x]["component_fault"] or meanings[x]["observation_invalid"] for x in h}
    out["OP04"] = {
        "name": "Actual fault/invalid-observation distinction received through a coarse incident scale",
        "meanings": meanings,
        "fault_question": factor(h, incident, {x: meanings[x]["component_fault"] for x in h}),
        "required_inquiry_question": factor(h, incident, {"f": "component investigation", "o": "remeasurement"}),
        "refined_question": factor(h, {x: [incident[x], meanings[x]["observation_invalid"]] for x in h},
                                  {"f": "component investigation", "o": "remeasurement"}),
        "wrong_equivalence_truth": {x: meanings[x]["component_fault"] == meanings[x]["observation_invalid"] for x in h},
        "consequence": "The existing constant incident scale collapses f/o, while the supplied observation-validity feature separates the required inquiries. A wrong equivalence excludes both intended cases rather than constituting a total faithful mapping.",
        "limit": "Required inquiry labels are not a complete Safe-action menu. These are authored meanings, not an observed learned alignment.",
    }

    # OP05. Compute only the already defined finite witnessedStep attribute.
    gr = data["relational"]
    h = list(gr["context_rows"])
    fork = gr["fork"]
    relation = [[fork["source"], fork["left"]], [fork["source"], fork["right"]]]
    exists_y = {x: any(a == x and "HostY" in gr["context_rows"][b]
                       for a, b in relation) for x in h}
    host = {x: gr["context_rows"][x][0] for x in h}
    base_y = {x: "HostY" in gr["context_rows"][x] for x in h}
    out["OP05"] = {
        "name": "Finite relational attribute received independently of RCA convergence",
        "witnessedStep": relation, "exists_witnessedStep_HostY": exists_y,
        "endpoint_question": factor(h, exists_y, host),
        "add_already_supplied_HostY": factor(h, {x: [exists_y[x], base_y[x]] for x in h}, host),
        "consequence": "The finite relation attribute merges GY/GZ for their current host question; retaining the existing HostY predicate restores the distinction on these three states.",
        "limit": "witnessedStep is exactly the two supplied edges. It is not all rewrite reachability, a learned relation, an RCA iteration, or a convergence proof.",
    }

    # OP06. Consume finite interpretations; do not run a DL/OWL reasoner.
    models = data["ontology_models"]["models_of_sensor_device_assertions"]
    h = ["I_fault_false", "I_fault_true"]
    pi = {h[i]: [m["Sensor_s"], m["Device_s"]] for i, m in enumerate(models)}
    q = {h[i]: m["Fault_s"] for i, m in enumerate(models)}
    out["OP06"] = {
        "name": "Ontology countermodels received as query distinctions",
        "receiving": factor(h, pi, q),
        "Fault_s_entailed_on_received_models": all(q.values()),
        "not_Fault_s_entailed_on_received_models": not any(q.values()),
        "consequence": "The asserted Sensor/Device view cannot answer Fault_s; one received countermodel defeats each polarity's entailment. Missing assertion is not a false answer.",
        "limit": "Finite countermodel witnesses for the stated formulas, not a completeness theorem or reasoner implementation.",
    }

    # OP07. Reuse the published counterexample as received, not an extractor run.
    out["OP07"] = {
        "name": "Module signature received against its actual query class",
        "source_case": data["module_query_case"]["id"],
        "receiving": factor(["T={A(a)}", "M=empty"],
                            {"T={A(a)}": ["A"], "M=empty": ["A"]},
                            {"T={A(a)}": True, "M=empty": False}),
        "q": "entails exists x A(x)",
        "consequence": "The selected signature alone fails to determine this query answer; the conditional module's actual protected query class must accompany the preservation claim.",
        "limit": "The query is outside the cited extractor's guarantee. No refutation of that theorem, module extraction, or ontology-version transaction is inferred.",
    }

    # OP08. Directly inspect the supplied lens projection and its complement.
    states = list(product(range(3), repeat=2))
    h = [f"{a},{b}" for a, b in states]
    pi = {name: state[0] for name, state in zip(h, states)}
    first = {name: state[0] for name, state in zip(h, states)}
    second = {name: state[1] for name, state in zip(h, states)}
    out["OP08"] = {
        "name": "Existing lawful view received against two different questions",
        "first_field": factor(h, pi, first), "complement_field": factor(h, pi, second),
        "native_bad_put_witness": data["lens"]["adverse_witness"],
        "consequence": "The first-field view suffices for the first-field task but loses the complement; the existing bad_put witness (1,2)->(1,0) is exactly a lost pair for the second-field question.",
        "limit": "No old lens-law suite is rerun. Factorization neither proves put laws nor establishes meters/seconds meaning.",
    }

    # OP09. Evaluate only the existing two-row renderer binding.
    original = data["migration_old_models_literal"]["value"]
    migrated = data["migration"]["migrated_models"]
    h = [x["id"] for x in original]
    pi = {x["id"]: x for x in migrated}
    q = {x["id"]: x["name"].upper() for x in original}
    actual_decoded = {x["id"]: x["display_name"].upper() for x in migrated}
    stale = {x["id"]: "UNDEFINED: missing name" if "name" not in x else x["name"].upper() for x in migrated}
    assert actual_decoded == q
    out["OP09"] = {
        "name": "Migration output received with its actual answer decoder",
        "receiving": factor(h, pi, q), "new_decoder_values": actual_decoded,
        "old_renderer_on_new_objects": stale,
        "affected_dependencies": data["migration"]["affected"],
        "conditional_unaffected_dependencies": data["migration"]["unaffected"],
        "consequence": "The migrated representation admits the exact uppercase-name decoder, yielding ADA/LIN. The old renderer is undefined on both new rows; existence of a decoder does not make the old consumer valid.",
        "limit": "Undefined old expressions are not passed to the total-map theorem. This is actual field/renderer semantics, not merely distinct ID preservation. Dependency completeness remains stipulated.",
    }

    # OP10. Receive actual four generated placements; do not regenerate them.
    candidates = data["designs"]["feasible"]
    h = ["".join(c[t] for t in ["u", "v", "w"]) for c in candidates]
    scores = {name: [int(c["u"] != c["v"]) + int(c["v"] != c["w"]),
                     max(sum(v == p for v in c.values()) for p in ["A", "B"])]
              for name, c in zip(h, candidates)}
    full = {name: c for name, c in zip(h, candidates)}
    communication = {name: score[0] for name, score in scores.items()}
    out["OP10"] = {
        "name": "Candidate and comparator outputs received with explicit required outcomes",
        "actual_candidates": candidates, "stipulated_scores": scores,
        "score_for_exact_placement": factor(h, scores, full),
        "communication_for_score_vector": factor(h, communication, scores),
        "score_table": data["designs"]["pareto_scores"],
        "cheap_comparator_received_result": data["designs"]["cheap_control"],
        "costs": {"setup": "UNKNOWN", "use": "UNKNOWN", "revision": "UNKNOWN", "correction": "UNKNOWN"},
        "consequence": "The same-information table comparison may preserve the actual feasible placements, but reporting only two objective vectors loses which named placement was produced. Communication count suffices for the two-coordinate score question on these four outputs.",
        "limit": "This checks the supplied outcome distinction, not a new generator or lifecycle-cost experiment. Equal feasible outputs and adequate score answers do not imply net benefit.",
    }

    # OP11. Only the two fully supplied action menus are intersected.
    menus = data["composite_inputs"]["safe_actions"]
    h = ["A_failed", "B_failed"]
    alarm = {x: data["composite_alarm"][x] for x in h}
    common = sorted(set(menus[h[0]]) & set(menus[h[1]]))
    active_common = [x for x in common if x != "pause"]
    out["OP11"] = {
        "name": "Action question received separately from exact menu recovery",
        "full_menu_question": factor(h, alarm, {x: sorted(menus[x]) for x in h}),
        "pause_acceptable_question": factor(h, alarm, {x: "pause" in menus[x] for x in h}),
        "common_actions": common, "common_actions_excluding_pause": active_common,
        "weak_population": ["A_failed", "B_failed", "both_failed"],
        "weak_population_status": "INCOMPLETE_UNKNOWN: Safe(both_failed) is not supplied",
        "missing_menu_keys": ["both_failed"],
        "consequence": "A representation can suffice for the common-pause question while failing exact menu/localization recovery. Complete strong-case menus yield pause; the weak branch remains unknown.",
    }

    # OP12. Consume the already enumerated eight rows and their assessments.
    designs = data["composite_design"]["enumerated"]
    h = ["/".join(map(str, e["choice"])) for e in designs]
    full = {name: e["model"] for name, e in zip(h, designs)}
    compact = {name: e["choice"] for name, e in zip(h, designs)}
    coarse = {name: e["choice"][:2] for name, e in zip(h, designs)}
    q = {name: e["assessment"]["meets_task"] for name, e in zip(h, designs)}
    out["OP12"] = {
        "name": "Compact configuration and deliberate omission received against actual task outcomes",
        "full_model": factor(h, full, q), "compact_table": factor(h, compact, q),
        "monitor_omitted": factor(h, coarse, q),
        "same_information_control": data["composite_design"]["same_information_extensional_agreement"],
        "existing_table_solutions": data["composite_design"]["direct_table_solutions"],
        "consequence": "The full model and exact compact choice tuple preserve the supplied task answer; deleting monitor mode loses the distinction between the two distinct-resource/two-worker rows.",
        "limit": "Existing answer table reused; no model generation or experimental advantage claim.",
    }

    # OP13. An elementary same-variable calculation, not a solver campaign.
    states = list(product([0, 1], repeat=3))
    h = ["".join(map(str, state)) for state in states]
    pi = {name: list(state[:2]) for name, state in zip(h, states)}
    eq_yz = {name: y == z for name, (x, y, z) in zip(h, states)}
    joint = {name: x == y and y == z and x != z for name, (x, y, z) in zip(h, states)}
    out["OP13"] = {
        "name": "Shared constraint question received without confusing pairwise and joint feasibility",
        "individual_y_eq_z": factor(h, pi, eq_yz),
        "joint_satisfaction": factor(h, pi, joint),
        "received_pair_witnesses": data["composite_joint"]["pair_witnesses"],
        "received_joint_witnesses": data["composite_joint"]["joint_witnesses"],
        "consequence": "The (x,y) projection loses the y=z question, but can answer the joint constraint question because the conjunction is false throughout this exact carrier. Sufficiency of that answer does not establish a feasible joint assignment.",
    }

    # OP14. Analytical dependency calculation over named shipped derivations.
    graph = data["evidence_dependencies"]
    def leaves(node):
        parents = graph[node]["parents"]
        return {node} if not parents else set().union(*(leaves(p) for p in parents))
    ancestors = {node: sorted(leaves(node)) for node in graph}
    derived = ["DG_basis_and_answers", "CDUB_basis_and_answers", "CMP01_old_answer_factorization"]
    shared = sorted(set.intersection(*(set(ancestors[node]) for node in derived)))
    empirical = sorted({leaf for node in derived for leaf in ancestors[node]
                        if graph[leaf]["kind"] == "independent_empirical_observation"})
    out["OP14"] = {
        "name": "Actual premise lineage received at the external-interpretation boundary",
        "analytical_dependency_graph": graph, "leaf_dependencies": ancestors,
        "shared_context_premise": shared, "independent_empirical_observation_leaves": empirical,
        "receiving_slot": "CMP-01 input: External interpretation if applied",
        "mathematical_factorization_change": "NONE: the finite theorem and computed fiber verdicts stand",
        "consequence": "The actual basis/evaluator/factorization outputs reuse K1 and supply no independent empirical observation. They establish the stated finite answer relation; world adequacy remains a distinct premise. The v2 u_abc row adds a stipulated context delta, not a measured field observation.",
        "limit": "This is a premise-identity ledger, not a statistical independence model or a new inference that all evidence is dependent.",
    }

    checks = {
        "OP01_context_change_loses_two_pairs": old["factorable"] and new["lost_pair_count"] == 2,
        "OP02_changed_cache_fails_and_refinement_succeeds": not out["OP02"]["old_closure_for_new_question"]["factorable"] and out["OP02"]["refined_representation"]["factorable"],
        "OP03_unknown_not_false": out["OP03"]["possible"] and not out["OP03"]["necessary"],
        "OP04_explanation_retained_only_after_refinement": not out["OP04"]["required_inquiry_question"]["factorable"] and out["OP04"]["refined_question"]["factorable"],
        "OP05_finite_relation_not_full_RCA": out["OP05"]["endpoint_question"]["lost_pairs"] == [["GY", "GZ"]] and out["OP05"]["add_already_supplied_HostY"]["factorable"],
        "OP06_two_countermodels_received": not out["OP06"]["Fault_s_entailed_on_received_models"] and not out["OP06"]["not_Fault_s_entailed_on_received_models"],
        "OP07_query_class_boundary_preserved": not out["OP07"]["receiving"]["factorable"],
        "OP08_lens_question_dependence": out["OP08"]["first_field"]["factorable"] and not out["OP08"]["complement_field"]["factorable"],
        "OP09_decoder_values_and_stale_consumer": actual_decoded == {"p1": "ADA", "p2": "LIN"} and all(v.startswith("UNDEFINED") for v in stale.values()),
        "OP10_candidate_identity_not_score_equivalence": out["OP10"]["score_for_exact_placement"]["lost_pair_count"] == 2 and out["OP10"]["communication_for_score_vector"]["factorable"],
        "OP11_complete_and_incomplete_branches_separate": common == ["pause"] and not active_common and "both_failed" not in menus,
        "OP12_monitor_omission_consequential": out["OP12"]["compact_table"]["factorable"] and out["OP12"]["monitor_omitted"]["lost_pair_count"] == 1,
        "OP13_query_sufficiency_not_feasibility": not out["OP13"]["individual_y_eq_z"]["factorable"] and out["OP13"]["joint_satisfaction"]["factorable"] and not any(joint.values()),
        "OP14_lineage_not_added_observation": shared == ["K1_incidence"] and empirical == [],
    }
    assert all(checks.values()), checks
    result = {
        "schema": "IMKE.A2.v3.other-receiving-results.v1",
        "role": "Author receiving calculation, not independent qualification",
        "scope": "Fourteen focused receiving constructions over exact predecessor outputs; none of the nine predecessor suites is rerun.",
        "inputs_sha256": hashlib.sha256((HERE / "inputs.json").read_bytes()).hexdigest(),
        "code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "constructions": out, "checks": checks,
        "all_checks_pass": all(checks.values()),
    }
    (HERE / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"constructions": len(out), "receiving_checks": len(checks), "all_pass": all(checks.values())}))


if __name__ == "__main__":
    main()
