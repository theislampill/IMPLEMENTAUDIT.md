#!/usr/bin/env python3
"""Author receiving of twelve FCA/formal-action directions over copied values.

Only adjacent inputs.json is read. No predecessor runner, graph engine, FCA
extractor, exploration algorithm, RCA iteration, or physical action is run.
"""
from pathlib import Path
from itertools import combinations
import hashlib
import json

HERE = Path(__file__).resolve().parent


def common(population, menus):
    """Keep complete empty and missing-menu results scientifically distinct."""
    if not population:
        return {"H": [], "status": "EMPTY_DOMAIN_UNKNOWN", "common": None}
    missing = [g for g in population if g not in menus]
    known = [set(tuple(a) if isinstance(a, list) else a for a in menus[g])
             for g in population if g in menus]
    bound = set.intersection(*known) if known else None
    def ordered(s):
        return [list(a) if isinstance(a, tuple) else a for a in sorted(s)]
    if missing:
        return {"H": population, "status": "INCOMPLETE_MISSING_MENU", "common": None,
                "missing_menus": missing, "known_menu_upper_bound": None if bound is None else ordered(bound)}
    return {"H": population, "status": "COMPLETE_FORMAL_LEGAL_STEP_INTERSECTION",
            "menus": {g: menus[g] for g in population}, "common": ordered(bound)}


def fibers(states, values):
    out = []
    for value in sorted(set(values.values())):
        out.append({"view_value": value, "extent": [g for g in states if values[g] == value]})
    return out


def main():
    inp = json.loads((HERE / "inputs.json").read_text())
    native = inp["fork_fca_output"]
    rows = native["context_rows"]
    states = list(rows)
    menus = inp["existing_action_outputs"]["fork_menus"]
    host_x = {g: "HostX" in rows[g] for g in states}
    host_y = {g: "HostY" in rows[g] for g in states}
    has_host = inp["existing_has_host_scale"]
    p = inp["existing_relational_output"]["exists_witnessedStep_HostY"]
    literal_host_ids = {"x": "GX", "y": "GY", "z": "GZ"}

    # The rule/host dictionary is already fixed. This decodes only native steps.
    def decode_fork_action(action):
        rule, method, before_host, after_host = action
        assert native["rules"][rule]["L_edges"] == [[method, "host", before_host]]
        assert native["rules"][rule]["R_edges"] == [[method, "host", after_host]]
        source, target = literal_host_ids[before_host], literal_host_ids[after_host]
        assert action in menus[source]
        assert [source, target] in inp["existing_relational_output"]["witnessedStep"]
        return {"from": source, "action": action, "to": target,
                "modeled_target_row": rows[target]}

    constructions = {}

    # FCA-01: use the actual returned extent, then receive the action separately.
    repair = inp["repair_fca_output"]
    domain = repair["move_a_from_X_admitted_states"]
    repair_menus = inp["existing_action_outputs"]["repair_domain_common"]["menus"]
    action_result = common(domain, repair_menus)
    assert action_result["common"] == inp["existing_action_outputs"]["repair_domain_common"]["common"]
    post_receipts = [x for x in inp["existing_action_outputs"]["repair_selected_action_receiving"]
                    if x["from"] in domain and x["action"] in action_result["common"]]
    postimage = sorted({x["to"] for x in post_receipts})
    repair_rows = {r["id"]: r["attributes"] for r in repair["G1_rows"]}
    post_intent = sorted(set.intersection(*(set(repair_rows[g]) for g in postimage)))
    closed_extent = [g for g in repair_rows if set(post_intent) <= set(repair_rows[g])]
    constructions["FCA-CMP02-V4-01"] = {
        "name": "Closed host extent into a common formal move; returned move into a derived successor concept",
        "source_extent": domain,
        "forward": action_result,
        "reverse": {"received_source_action_set": action_result["common"],
                    "independently_supplied_transition_receipts": post_receipts,
                    "modeled_successor_extent": postimage,
                    "rows": {g: repair_rows[g] for g in postimage},
                    "common_intent": post_intent, "intent_extent_in_supplied_context": closed_extent,
                    "is_closed_extent": sorted(closed_extent) == postimage},
        "consequence": "Host_a_X selects a domain with common move(a,X,Y). The separately received action and native transition table produce the modeled postimage {YX,YY}, closed under the existing Host_a_Y intent; score deltas +1/-3 and domain exit remain explicit.",
        "limits": ["The action is a formal legal step, not a physical safety or authority claim.",
                   "Returned action alone supplies neither the transition relation nor the incidence dictionary.",
                   "Modeled successor rows are derived conditional results, not new observations or uniform goal improvement."]
    }

    # FCA-02: validate the exact already named candidate/counterexample branch.
    question = inp["existing_checked_implication_question"]
    witness = question["named_counterexample"]
    def refutes(g):
        return set(question["premise"]) <= set(rows[g]) and not set(question["conclusion"]) <= set(rows[g])
    checked_witness = {"id": witness, "attributes": rows[witness], "refutes_existing_candidate": refutes(witness)}
    assert checked_witness["refutes_existing_candidate"]
    counterexample_action = common([witness], menus)
    positive_action = common([native["fork"]["source"]], menus)
    decoded = [decode_fork_action(a) for a in positive_action["common"]]
    constructions["FCA-CMP02-V4-02"] = {
        "name": "Existing checked implication counterexample into the formal-action denominator; returned actions into modeled counterexample rows",
        "existing_candidate": question,
        "checked_native_counterexample": checked_witness,
        "forward": counterexample_action,
        "comparison_with_existing_GX_domain": positive_action,
        "existing_GX_GY_envelope_control": common(native["partial_input"]["admitted_completions"], menus),
        "reverse": {"received_source_action_set": positive_action["common"],
                    "decoded_existing_steps": decoded,
                    "candidate_evaluation_on_modeled_successors": [
                        {"state": x["to"], "attributes": rows[x["to"]], "refutes_candidate": refutes(x["to"])} for x in decoded]},
        "consequence": "The already checked GY counterexample has a known-empty formal menu. Receiving it, rather than a GX-only modeled denominator, changes the common-step result. Conversely the returned rY/rZ choices and native step dictionary expose existing modeled counterexample rows to the already stated empty-premise=>HostX candidate.",
        "limits": ["The receiving task is explicitly legal steps on the returned modeled counterexample population; it does not identify the real current host.",
                   "No new a/b/c/d exploration transcript, empirical oracle answer, attribute meaning or published algorithm output is claimed.",
                   "A source counterexample does not supply every compatible graph or a complete action catalogue; this example's catalogue is separately supplied."]
    }

    # FCA-03: universal action result enters a genuine necessity calculation.
    partial_h = native["partial_input"]["admitted_completions"]
    partial_action = common(partial_h, menus)
    ground_actions = menus[native["fork"]["source"]]
    by_action = []
    for action in ground_actions:
        enabled = {g: action in menus[g] for g in states}
        assert enabled == host_x  # Native rY/rZ preconditions, not invented attributes.
        by_action.append({"action": action, "enabled_iff_existing_predicate": "HostX",
                          "enabled_values": {g: enabled[g] for g in partial_h},
                          "necessary_from_common_membership": action in partial_action["common"],
                          "possible_from_independent_native_menu_witness": any(enabled[g] for g in partial_h),
                          "counter_completions_to_necessity": [g for g in partial_h if not enabled[g]],
                          "possible_witnesses": [g for g in partial_h if enabled[g]]})
    constructions["FCA-CMP02-V4-03"] = {
        "name": "Actual compatible graph completions into robust action; negative necessity received without filling unknown cells",
        "native_partial_input": native["partial_input"],
        "forward": partial_action,
        "unwarranted_singleton_control": positive_action,
        "reverse": {"received_common_action_set": partial_action["common"],
                    "exact_quantifier": "a in Common(H) iff forall g in H: a in Legal(g); for rY/rZ this is forall g in H: HostX(g)",
                    "per_action_receiving": by_action,
                    "HostX_necessary": all(host_x[g] for g in partial_h),
                    "HostX_possible_with_independent_GX_witness": any(host_x[g] for g in partial_h),
                    "original_unknown_HostX_HostY_cells": {"HostX": native["partial_input"]["HostX"], "HostY": native["partial_input"]["HostY"]}},
        "consequence": "The real completion envelope gives a complete empty robust-action set; GX alone would give two actions. Returning the negative necessity result through the existing enabling=HostX meaning proves HostX is not necessary over the envelope. Possible HostX additionally needs the independently supplied GX witness. Neither inference resolves the actual host.",
        "limits": ["Empty common action is not an observation, a selected completion, or an update setting unknown HostX/HostY to false.",
                   "The result concerns one fixed ground step robust over H; it excludes neither measurement/adaptation nor another action class."]
    }

    # FCA-04 and FCA-05: exact existing scale/columns, with native menu meanings.
    views = {"HasHost": has_host, "HostX": host_x, "HostY": host_y}
    view_outputs = {}
    state_menu_answers = {g: common([g], menus)["common"] for g in states}
    for name, values in views.items():
        groups = fibers(states, values)
        for group in groups:
            group["common_action_result"] = common(group["extent"], menus)
        lost = [[g, h] for g, h in combinations(states, 2)
                if values[g] == values[h] and state_menu_answers[g] != state_menu_answers[h]]
        view_outputs[name] = {"values": values, "fibers": groups,
                              "exact_menu_question_preserved": not lost, "lost_menu_pairs": lost}
    constructions["FCA-CMP02-V4-04"] = {
        "name": "Existing scale fibers into common actions; actual action distinction into scale adequacy",
        "forward": {"existing_HasHost_scale": view_outputs["HasHost"],
                    "existing_HostX_refinement": view_outputs["HostX"]},
        "reverse": {"received_common_action_answers_on_singleton_domains": state_menu_answers,
                    "lost_pairs_under_existing_HasHost": view_outputs["HasHost"]["lost_menu_pairs"],
                    "native_enabling_identity": "rY and rZ enabled iff HostX on this exact carrier",
                    "refinement_with_existing_HostX": view_outputs["HostX"]},
        "consequence": "The existing HasHost view gives the full three-state fiber and no common step. The existing HostX distinction separates the action-bearing modeled domain {GX} from {GY,GZ}. The returned native menu answers supply a concrete scale-loss witness and its already interpreted refinement.",
        "limits": ["Refining a representation does not establish which fiber contains an unknown actual state or authorize discarding GY.",
                   "No new action attribute is invented: the enabling predicate is the supplied HostX meaning.",
                   "No graded scale theorem or universal action abstraction is claimed."]
    }
    constructions["FCA-CMP02-V4-05"] = {
        "name": "Existing selected columns into action-bearing fibers; common-action outputs into protected-view selection",
        "forward": {"existing_selected_HostX": view_outputs["HostX"],
                    "existing_endpoint_HostY_control": view_outputs["HostY"]},
        "reverse": {"received_required_answer_values": state_menu_answers,
                    "protected_question": "exact FORMAL_LEGAL_STEP menu on the fixed modeled carrier",
                    "HostX_preserves_this_question": view_outputs["HostX"]["exact_menu_question_preserved"],
                    "HostY_preserves_this_question": view_outputs["HostY"]["exact_menu_question_preserved"],
                    "HostY_omitted_distinction": view_outputs["HostY"]["lost_menu_pairs"],
                    "adequate_cheap_alternative": "Use the already supplied three-row state/menu table; no lattice or cost superiority is claimed."},
        "consequence": "The already selected HostX column protects this action question; HostY's false fiber merges GX/GZ and loses it. The existing endpoint-selection column may remain adequate for its original different question. The action receipt therefore gives a real protected-distinction and omission constraint for view selection.",
        "limits": ["The HostX positive extent is a conditional modeled denominator, not permission to omit a still-live GY completion.",
                   "Original A/B pause-domain partial receiving remains valid separately.",
                   "Question preservation does not establish setup/query/update costs or minimum feature cost."]
    }

    # FCA-06: receive the already evaluated relational attribute; reverse uses actions.
    positive = [g for g in states if p[g]]
    negative = [g for g in states if not p[g]]
    positive_result = common(positive, menus)
    returned_steps = [decode_fork_action(a) for a in positive_result["common"]]
    returned_relation = [[x["from"], x["to"]] for x in returned_steps]
    received_attribute = {g: any(source == g and host_y[target] for source, target in returned_relation) for g in states}
    constructions["FCA-CMP02-V4-06"] = {
        "name": "Existing finite relational extent into common actions; returned ground choices into the finite witnessed relation",
        "native_attribute": p,
        "forward": {"positive_extent": positive_result, "negative_extent": common(negative, menus),
                    "full_carrier_control": common(states, menus)},
        "reverse": {"received_source_action_set": positive_result["common"],
                    "independently_decoded_existing_steps": returned_steps,
                    "relation_value_received_by_FCA06": returned_relation,
                    "equals_existing_witnessedStep": returned_relation == inp["existing_relational_output"]["witnessedStep"],
                    "existing_HostY_values": host_y,
                    "exists_relation_HostY": received_attribute,
                    "equals_existing_relational_attribute": received_attribute == p},
        "consequence": "The actual relational attribute selects {GX}, where both ground steps are common; its negative extent and the full carrier yield empty. In reverse, the returned choices and separately given native transition dictionary supply exactly the fixed finite relation used by the existing existential-incidence operation.",
        "limits": ["Returning actions does not execute them or supply their transition semantics; that dictionary is independent.",
                   "No RCA iteration, convergence, learned relation, or full rewrite reachability is inferred.",
                   "An empty common-action set over a larger population does not imply the original witnessedStep relation is empty."]
    }

    # Optional elementary useful bound; retain the actual missing weak menu.
    known = inp["known_diagnostic_safe_menus"]
    weak = common(["A_failed", "B_failed", "both_failed"], known)
    optional = {"formula": "Intersection over all H is a subset of the intersection over the known-menu subset K of H.",
                "weak_receipt": weak,
                "non_pause_common_action_impossible_from_known_menus": weak["known_menu_upper_bound"] == ["pause"],
                "scope": "Optional elementary upper bound only. Exact weak intersection remains unknown; no value of Safe(both_failed) is supplied."}

    checks = {
        "three_demonstrated_forward_denominators_received": action_result["common"] == [["moveMethod", "a", "X", "Y"]] and partial_action["common"] == [] and positive_result["common"] == [["rY", "m", "x", "y"], ["rZ", "m", "x", "z"]],
        "repair_reverse_changes_actual_intent": postimage == ["YX", "YY"] and post_intent == ["Host_a_Y"] and sorted(closed_extent) == postimage,
        "repair_score_and_domain_boundaries_preserved": [x["delta"] for x in post_receipts] == [1, -3] and all(x["leaves_selected_D"] for x in post_receipts),
        "existing_counterexample_received_both_directions": counterexample_action["common"] == [] and all(x["refutes_candidate"] for x in constructions["FCA-CMP02-V4-02"]["reverse"]["candidate_evaluation_on_modeled_successors"]),
        "negative_necessity_not_cell_resolution": all(not x["necessary_from_common_membership"] and x["possible_from_independent_native_menu_witness"] for x in by_action) and native["partial_input"]["HostX"] is None and native["partial_input"]["HostY"] is None,
        "existing_scale_and_selected_columns_have_consequences": not view_outputs["HasHost"]["exact_menu_question_preserved"] and view_outputs["HostX"]["exact_menu_question_preserved"] and not view_outputs["HostY"]["exact_menu_question_preserved"],
        "relational_reverse_uses_actual_returned_actions": returned_relation == inp["existing_relational_output"]["witnessedStep"] and received_attribute == p,
        "weak_missing_menu_preserved_with_only_upper_bound": weak["status"] == "INCOMPLETE_MISSING_MENU" and weak["common"] is None and weak["known_menu_upper_bound"] == ["pause"] and "both_failed" not in known,
        "empty_H_not_vacuous_success": common([], menus)["status"] == "EMPTY_DOMAIN_UNKNOWN",
    }
    assert all(checks.values()), checks
    out = {"schema": "IMKE.A2.v4.FCA-action-receiving-results.v1",
           "role": "Author scientific receiving; no independent qualification",
           "predecessor_subject": inp["predecessor_subject"],
           "predecessor_core_manifest_sha256": inp["predecessor_core_manifest_sha256"],
           "input_sha256": hashlib.sha256((HERE / "inputs.json").read_bytes()).hexdigest(),
           "instrument_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           "action_profile": inp["formal_action_profile"],
           "constructions": constructions, "optional_known_menu_bound": optional,
           "checks": checks, "all_checks_pass": all(checks.values()),
           "not_performed": ["No old nine-suite or v3 118-direction reproduction", "No graph/FCA/RCA source algorithm or broad benchmark", "No physical action, publication, empirical observation or native implementation"]}
    (HERE / "results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"receiving_constructions": len(constructions), "focused_checks": len(checks), "all_pass": all(checks.values())}))


if __name__ == "__main__":
    main()
