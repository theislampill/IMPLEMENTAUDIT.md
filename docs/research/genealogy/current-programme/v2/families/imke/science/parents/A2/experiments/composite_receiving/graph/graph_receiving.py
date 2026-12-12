"""Focused author receiving of unchanged v2 graph outputs into composite inputs.

Standard library only. The nine accepted instruments are not invoked. Run a
temporary copy to preserve frozen expected results. All runtime inputs are local.
"""
from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def fiber_test(carrier, representation, question):
    """CMP-01 on explicit nonempty H and total, already interpreted maps."""
    assert carrier and len(carrier) == len(set(carrier))
    assert set(carrier) <= set(representation) and set(carrier) <= set(question)
    pairs = [
        {"left": a, "right": b, "representation": representation[a],
         "left_answer": question[a], "right_answer": question[b]}
        for a, b in itertools.combinations(sorted(carrier), 2)
        if representation[a] == representation[b] and question[a] != question[b]
    ]
    return {"H": sorted(carrier), "pi": {h: representation[h] for h in sorted(carrier)},
            "q": {h: question[h] for h in sorted(carrier)},
            "factors": not pairs, "lost_pairs": pairs}


def common_actions(carrier, menus):
    """Known empty menus and missing menus have different meanings."""
    if not carrier:
        return {"status": "INAPPLICABLE_EMPTY_CARRIER", "H": [], "common": None}
    missing = sorted(set(carrier) - set(menus))
    if missing:
        return {"status": "INCOMPLETE_MISSING_MENU", "H": sorted(carrier),
                "missing_menus": missing, "common": None}
    common = set.intersection(*(set(map(tuple, menus[h])) for h in carrier))
    return {"status": "COMPLETE_FORMAL_LEGAL_STEP_INTERSECTION", "H": sorted(carrier),
            "menus": {h: sorted(menus[h]) for h in sorted(carrier)},
            "common": [list(a) for a in sorted(common)]}


def receive(data):
    fork = data["fork"]
    states = {"G" + h.upper(): g for h, g in fork["complete_hosts"].items()}
    rules = fork["rules"]
    edges = lambda g: set(map(tuple, g["edges"]))
    host = lambda g: next(e[2] for e in g["edges"] if e[:2] == ["m", "host"])
    has_host = {h: any(e[:2] == ["m", "host"] for e in g["edges"]) for h, g in states.items()}
    host_answer = {h: host(g) for h, g in states.items()}
    selected_D = fork["intent_to_host_guard"]["finite_admitted_domain"]
    in_D = {h: h in selected_D for h in states}

    def enabled(rule, state):
        g, r = states[state], rules[rule]
        return all(n in g["nodes"] for n in r["L_nodes"]) and set(map(tuple, r["L_edges"])) <= edges(g)

    def application(rule, state):
        assert enabled(rule, state)
        r = rules[rule]
        out_edges = (edges(states[state]) - set(map(tuple, r["L_edges"]))) | set(map(tuple, r["R_edges"]))
        return next(h for h, g in states.items() if g["nodes"] == states[state]["nodes"] and edges(g) == out_edges)

    source_result = [fork["fork"]["source"], fork["fork"]["left"]]
    fork_ends = [fork["fork"]["left"], fork["fork"]["right"]]
    assert application("rY", "GX") == "GY" and application("rZ", "GX") == "GZ"
    residual = {h: enabled("rZ", h) for h in states}
    graph_cases = {
        "GR-CMP-V3-01": {"source": "GTS-01", "operation": "Receive actual GX→GY application as H; ask the already supplied D-membership question under HasHost.",
                         "factorization": fiber_test(source_result, has_host, in_D)},
        "GR-CMP-V3-02": {"source": "GTS-02", "operation": "Receive the existing two matches and inspect rZ after rY: GX enables rZ, GY does not.",
                         "native_residual_check": {"rY_at_GX": "GY", "rZ_at_GX_enabled": residual["GX"], "rZ_at_GY_enabled": residual["GY"]},
                         "factorization": fiber_test(source_result, has_host, residual)},
        "GR-CMP-V3-03": {"source": "GTS-03", "operation": "Receive the distinct irreducible endpoints GY/GZ; test exact endpoint-host answer under HasHost.",
                         "factorization": fiber_test(fork_ends, has_host, host_answer)},
        "GR-CMP-V3-04": {"source": "GTS-04", "operation": "Receive closure-failure witness GX→GY for D={GX}; test domain membership under HasHost.",
                         "selected_domain": selected_D, "closure_failure": {"source": "GX", "target": "GY", "source_in_D": in_D["GX"], "target_in_D": in_D["GY"]},
                         "factorization": fiber_test(source_result, has_host, in_D)},
    }
    for key in ["GR-CMP-V3-01", "GR-CMP-V3-02", "GR-CMP-V3-03", "GR-CMP-V3-04"]:
        assert graph_cases[key]["factorization"]["factors"] is False
    graph_cases["GR-CMP-V3-03"]["retained_endpoint_refinement"] = fiber_test(fork_ends, {h: host_answer[h] == "y" for h in states}, host_answer)
    graph_cases["GR-CMP-V3-04"]["retained_domain_refinement"] = fiber_test(source_result, in_D, in_D)

    repair = data["repair"]
    table = {r["state"]: r for r in repair["complete_assignment_table"]}
    H = sorted(table)
    scores = {h: table[h]["score"] for h in H}
    hard_valid = {h: set(table[h]["host"]) == {"a", "b", "c"} and set(table[h]["host"].values()) <= {"X", "Y"} and table[h]["host"]["c"] == "Y" for h in H}
    goal = {h: scores[h] == 0 for h in H}
    endpoint = {h: [table[h]["host"]["a"], table[h]["host"]["b"]] for h in H}
    assert all(hard_valid.values())
    assert [scores[h] for h in H] == [2, 3, 3, 0]
    graph_cases["GR-CMP-V3-05"] = {
        "source": "GTS-05", "operation": "Receive the hard-admissible state carrier/flag; test the existing ScoreZero goal.",
        "factorization": fiber_test(H, hard_valid, goal),
        "boundary": "The hard-validity abstraction does not preserve the soft goal. It remains a correct hard-validity answer."
    }
    graph_cases["GR-CMP-V3-06"] = {
        "source": "GTS-06", "operation": "Receive actual violation values as q on the hard-valid carrier; separately assess score representation for exact endpoint and ScoreZero questions.",
        "factorization": fiber_test(H, hard_valid, scores),
        "score_for_exact_endpoint": fiber_test(H, scores, endpoint),
        "score_for_zero_goal": fiber_test(H, scores, goal),
        "boundary": "Equal scores preserve ScoreZero but not endpoint identity. Neither test supplies a legal move or proves general strategy optimality."
    }
    assert not graph_cases["GR-CMP-V3-05"]["factorization"]["factors"]
    assert not graph_cases["GR-CMP-V3-06"]["score_for_exact_endpoint"]["factors"]
    assert graph_cases["GR-CMP-V3-06"]["score_for_zero_goal"]["factors"]

    # Positional maps on the received typed-triple structure are a genuine
    # analytical operation. No finite TGG population or verdict is fabricated.
    graph_cases["GR-CMP-V3-07"] = {
        "source": "GTS-07", "evidence_mode": "ANALYTICAL_PARTIAL_RECEIVING_NOT_FINITE_TGG_EXECUTION",
        "source_type": data["tgg_profile"]["bearer"],
        "carrier": "Any supplied nonempty admitted language L of typed triples (S,C,T), with the exact identity/equality convention fixed.",
        "pi": "piS(S,C,T)=S", "q": "qT(S,C,T)=T",
        "derived_condition": "For every z,z' in L, piS(z)=piS(z') implies qT(z)=qT(z'). Equivalently, the S-to-T projection of L is functional.",
        "necessity": "A reduced target decoder applied to equal source components must return equal targets.",
        "sufficiency": "If every source fiber has one target, define the reduced target decoder on piS(L) by that target; the condition makes the choice independent of the representative.",
        "actual_consequence": "The typed-triple framework supplies exact positional maps and turns source-only target reconstruction into a precise functionality obligation. Correspondence variation alone is harmless to this q when T is unchanged.",
        "particular_language_functionality": "UNKNOWN_NO_PARTICULAR_LANGUAGE_VERDICT_COMPUTED",
        "remaining": ["A supplied admitted L and its nonempty scope for a particular test", "Chosen equality/task semantics and data availability", "Any actual functionality proof or lost triple pair", "Original generated-rule determinism, purity, tightness, policy and proof-access limits remain separate"],
        "reverse": "The same criterion is an information-retention/policy obligation for source-only reconstruction, not a generated synchronization or inverse-law certificate.",
    }

    # CMP-02 receives the existing legal rewrite relation on its own carrier.
    # The scientific task is one formal legal step, not a physical intervention.
    fork_menus = {h: [[r, "m", "x", "y" if r == "rY" else "z"] for r in sorted(rules) if enabled(r, h)] for h in sorted(states)}
    repair_menus = {h: [] for h in H}
    transitions = {}
    for step in repair["all_one_step_predictions"]:
        assert step["hard_valid"]
        method, target_class = step["move"]
        old_class = table[step["from"]]["host"][method]
        action = ["moveMethod", method, old_class, target_class]
        repair_menus[step["from"]].append(action)
        transitions[(step["from"], tuple(action))] = step["to"]
    one_step_zero_moves = {h: [a for a in sorted(repair_menus[h]) if scores[transitions[(h, tuple(a))]] == 0] for h in H}
    graph_cases["GR-CMP-V3-06"]["score_for_one_step_zero_move"] = fiber_test(H, scores, one_step_zero_moves)
    assert not graph_cases["GR-CMP-V3-06"]["score_for_one_step_zero_move"]["factors"]
    D = data["existing_repair_predicates"]["move_a_from_X_admitted_states"]
    assert D == ["XX", "XY"]
    repair_common = common_actions(D, repair_menus)
    assert repair_common["common"] == [["moveMethod", "a", "X", "Y"]]
    equal_score_common = common_actions(["XY", "YX"], repair_menus)
    assert equal_score_common["common"] == []
    selected_action = tuple(repair_common["common"][0])
    selected_receiving = [{"from": h, "action": list(selected_action), "to": transitions[(h, selected_action)],
                           "hard_valid_before": hard_valid[h], "hard_valid_after": hard_valid[transitions[(h, selected_action)]],
                           "delta": scores[transitions[(h, selected_action)]] - scores[h],
                           "leaves_selected_D": transitions[(h, selected_action)] not in D} for h in D]
    b_move = ("moveMethod", "b", "X", "Y")
    left = transitions[(transitions[("XX", selected_action)], b_move)]
    right = transitions[(transitions[("XX", b_move)], selected_action)]
    assert left == right == "YY"
    left_join = {"from": "XY", "action": list(selected_action), "to": transitions[("XY", selected_action)]}
    right_join = {"from": "YX", "action": list(b_move), "to": transitions[("YX", b_move)]}
    common_result = {
        "profile": "FORMAL_LEGAL_STEP: acceptable means a supplied ground rule/match preserves the declared hard conditions and is an allowed one-step application on this exact modeled state.",
        "action_identity": "rule ID, persistent method ID, old host ID, target host ID; no merging by scalar score or by action label alone",
        "fork_menus": fork_menus,
        "fork_endpoint_common": common_actions(fork_ends, fork_menus),
        "fork_source_result_common": common_actions(source_result, fork_menus),
        "repair_domain_common": repair_common,
        "repair_equal_score_common": equal_score_common,
        "selected_action_receiving": selected_receiving,
        "separate_reverse_independence_check": {"first_action": list(selected_action), "independently_supplied_second_action": list(b_move), "a_then_b": left, "b_then_a": right},
        "separate_reverse_join_check": {"left_leg_from_common_action": left_join, "independently_supplied_right_leg": right_join, "same_target": left_join["to"] == right_join["to"], "persistent_nodes": sorted(repair["graph"]["nodes"])},
        "known_empty_vs_absent": {"known_empty_GY": fork_menus["GY"], "missing_menu_control": common_actions(["GX", "GY"], {"GX": fork_menus["GX"]})},
        "limits": ["No diagnosis Safe menu is imported or invented; weak AB remains outside this graph calculation", "No external safety, authorization or universal improvement inference", "No common immediate ground action does not imply no separate paths to a common endpoint", "No TGG common-action identity/menu was supplied by the positional projection argument"],
    }
    assert all(s["leaves_selected_D"] for s in selected_receiving)
    assert common_result["known_empty_vs_absent"]["missing_menu_control"]["status"] == "INCOMPLETE_MISSING_MENU"
    return {"schema": "IMKE-A2-GRAPH-COMPOSITE-RECEIVING-RESULTS-1", "status": "PASS", "author_role": "Focused author scientific receiving, not independent terminal review",
            "source_subject": data["source_subject"], "source_core_manifest_sha256": data["source_core_manifest_sha256"],
            "source_receipts": data["source_receipts"], "CMP01_receiving": graph_cases, "CMP02_dependency": common_result,
            "evidence_ceiling": "Exact new receiving of supplied finite outputs plus a separately labeled analytical typed-triple derivation. No prior suite rerun, benchmark, source-algorithm reproduction, native implementation or publication."}


def main():
    data = json.loads((HERE / "inputs.json").read_text())
    result = receive(data)
    result["instrument_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    result["input_sha256"] = hashlib.sha256((HERE / "inputs.json").read_bytes()).hexdigest()
    (HERE / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"status": result["status"], "CMP01_cases": len(result["CMP01_receiving"]), "CMP02_profile": "FORMAL_LEGAL_STEP", "prior_suites_rerun": 0}, indent=2))


if __name__ == "__main__":
    main()
