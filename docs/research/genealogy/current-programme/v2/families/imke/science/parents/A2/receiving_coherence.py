#!/usr/bin/env python3
"""Read-only author checks of v4 receiving, propagation and preservation.

Reads JSON and hashes files. Never imports, executes or rewrites a scientific
instrument. Prints its receipt to stdout. Private record preservation uses the
agreed canonical JSON digest; public preservation uses stable semantic fields
and agreement with local audit/contract records after provenance sanitization.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys

M = "MATERIAL_RELATION"
U = "UNRESOLVED_AFTER_EXAMINATION"
N = "NO_MATERIAL_RELATION_WITHIN_DECLARED_SCOPE"
FCA = [f"FCA-{i:02d}" for i in range(1, 7)]
TWELVE = {f"{a}=>{b}" for f in FCA for a, b in [(f, "CMP-02"), ("CMP-02", f)]}
PRECISION = "CMP-02=>GTS-03"
CASE = "CASE-FCA-CMP02-V4-01"
AUDIT = "data/fca-action-receiving-audit.json"
RESULTS = "experiments/fca_actions/results.json"
INPUTS = "experiments/fca_actions/inputs.json"
INSTRUMENT = "experiments/fca_actions/fca_action_receiving.py"
CORE_V3 = "ae47dc821450da36516f8d1ca5d249e3666cfaccdfa1c1000906c62ff46d2e9a"
MOVE = [["moveMethod", "a", "X", "Y"]]
FORK_ACTIONS = [["rY", "m", "x", "y"], ["rZ", "m", "x", "z"]]
FORK_MENUS = {"GX": FORK_ACTIONS, "GY": [], "GZ": []}
NATIVE_RELATION = [["GX", "GY"], ["GX", "GZ"]]
NATIVE_ATTRIBUTE = {"GX": True, "GY": False, "GZ": False}


def digest_bytes(data):
    return hashlib.sha256(data).hexdigest()


def semantic_digest(value):
    return digest_bytes(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                   separators=(",", ":")).encode("utf-8"))


def by_id(rows, key="id"):
    result = {row[key]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"duplicate {key} in supplied records")
    return result


def occurrences(value, wanted):
    if isinstance(value, dict):
        for key, child in value.items():
            if key == wanted:
                yield child
            yield from occurrences(child, wanted)
    elif isinstance(value, list):
        for child in value:
            yield from occurrences(child, wanted)


class Check:
    def __init__(self, root, edition):
        self.root = root.resolve()
        self.edition = edition
        self.cache = {}
        self.count = 0
        self.failures = []
        self.sections = []

    def expect(self, condition, location, issue):
        self.count += 1
        if not condition:
            self.failures.append({"location": location, "issue": issue})

    def equal(self, actual, expected, location):
        self.expect(actual == expected, location, "Saved values or linked scientific fields disagree.")

    def path(self, relative):
        rel = PurePosixPath(relative)
        if rel.is_absolute() or ".." in rel.parts:
            raise ValueError(f"nonlocal subject path: {relative}")
        path = (self.root / relative).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError(f"path leaves subject: {relative}")
        return path

    def read(self, relative):
        if relative not in self.cache:
            self.cache[relative] = json.loads(self.path(relative).read_text(encoding="utf-8"))
        return self.cache[relative]

    def sha(self, relative):
        return digest_bytes(self.path(relative).read_bytes())

    def section(self, name, function):
        before = len(self.failures)
        try:
            function()
        except (KeyError, ValueError, TypeError, IndexError, OSError) as exc:
            self.failures.append({"location": name, "issue": f"Missing or invalid required receipt: {exc}"})
        self.sections.append({"name": name, "status": "PASS" if len(self.failures) == before else "FAIL"})

    def directional_payload(self, direction, proposal, contract, where):
        self.equal(direction["status"], proposal["proposed_status"], where + "/status")
        self.equal(contract["status"], direction["status"], where + "/contract/status")
        fields = {
            "source_operation": "source_operation", "actual_source_output": "actual_source_output",
            "interpretation_map": "interpretation_map", "target_arguments": "target_arguments",
            "independent_supplied_arguments": "independent_supplied_arguments",
            "receiving_calculation": "receiving_calculation", "material_consequence": "consequence",
            "remaining_independent_premises": "independent_premises", "stronger_unresolved": "stronger_unresolved",
        }
        for field, source in fields.items():
            self.equal(contract[field], proposal[source], where + "/contract/" + field)
        binding = direction["port_binding"]
        fields = {
            "source_value": "actual_source_output", "target_argument": "target_arguments",
            "interpretation_map": "interpretation_map", "producer_operation": "source_operation",
            "operation": "receiving_calculation", "independent_supplied_arguments": "independent_supplied_arguments",
            "material_consequence": "consequence", "remaining_independent_premises": "independent_premises",
        }
        for field, source in fields.items():
            self.equal(binding[field], proposal[source], where + "/port_binding/" + field)

    def check_directions(self):
        relations, audit = self.read("data/relations.json"), self.read(AUDIT)
        directions, proposals = by_id(relations["directions"]), by_id(audit["directions"])
        contracts = by_id(self.read("data/receiving-contracts.json")["contracts"])
        receiving = self.read("data/receiving-audit.json")
        receiving_rows, receiving_contracts = by_id(receiving["directions"]), by_id(receiving["contracts"])
        blocks = by_id(relations["blocks"])
        results = self.read(RESULTS)["constructions"]
        self.equal(set(proposals), TWELVE, AUDIT + "/directions")
        self.equal(set(audit["scope"]), TWELVE, AUDIT + "/scope")
        receipts = by_id(audit["constructions"])
        self.equal(set(receipts), set(results), AUDIT + "/constructions")
        for cid, receipt in receipts.items():
            self.equal(receipt["results"], results[cid], AUDIT + "/constructions/" + cid)
        for did in sorted(TWELVE):
            d, p = directions[did], proposals[did]
            source, target = did.split("=>")
            reverse = target + "=>" + source
            fca = target if source == "CMP-02" else source
            cid = "FCA-CMP02-V4-" + fca[-2:]
            contract_id = "REL-V4-" + did.replace("=>", "-TO-")
            contract = contracts[contract_id]
            self.equal([d["source_id"], d["target_id"]], [source, target], did + "/endpoints")
            self.equal(d["reverse_id"], reverse, did + "/reverse_id")
            self.equal(d["contract_ids"], [contract_id], did + "/contracts")
            self.equal(p["construction_ids"], [cid], did + "/construction_ids")
            self.expect(p["proposed_status"] in {M, U, N}, did, "Unknown disposition.")
            self.directional_payload(d, p, contract, did)
            self.equal(receiving_contracts[contract_id], contract, did + "/receiving-audit/contract")
            self.equal(receiving_rows[did]["actual_receiving"], p, did + "/receiving-audit/actual_receiving")
            self.equal(receiving_rows[did]["proposed_status"], d["status"], did + "/receiving-audit/status")
            self.equal(receiving_rows[did]["contract_ids"], d["contract_ids"], did + "/receiving-audit/contracts")
            self.equal(blocks[d["block_id"]]["common_scientific_contracts"], [contract], did + "/block/contract")
            self.equal(blocks[d["block_id"]]["covered_direction_ids"], [did], did + "/block/coverage")
            for record, label in [(p, "audit"), (d, "canonical"), (contract, "contract")]:
                self.equal(record["reverse_judgment"]["id"], reverse, did + "/" + label + "/reverse_id")
                self.equal(record["reverse_judgment"]["status"], proposals[reverse]["proposed_status"], did + "/" + label + "/reverse_status")
            branch = "reverse" if source == "CMP-02" else "forward"
            calculation = p["receiving_calculation"]
            self.equal(calculation["construction_id"], cid, did + "/calculation/id")
            self.equal(calculation["result_pointer"], RESULTS + "#/constructions/" + cid, did + "/calculation/result_pointer")
            self.equal(calculation["actual_branch_calculation"], results[cid][branch], did + "/actual_saved_branch")
            self.expect(bool(p["independent_supplied_arguments"]) and bool(p["independent_premises"]), did, "Independent receiver arguments were omitted.")
            self.expect(bool(p["stronger_unresolved"]), did, "Stronger unresolved scope was dropped.")
            self.equal(d["assessment_history"][-1]["status"], p["old_status"], did + "/prior_status")
            self.equal(d["assessment_history"][-1]["subject_id"], "IMKE-A2-AUTHOR-20261206-v3", did + "/prior_subject")
        for did in ["FCA-01=>CMP-02", "FCA-03=>CMP-02", "FCA-06=>CMP-02"]:
            self.equal(directions[did]["status"], M, did + "/demonstrated_native_receiving")

    def check_native_results(self):
        inp, saved = self.read(INPUTS), self.read(RESULTS)
        self.equal(saved["input_sha256"], self.sha(INPUTS), RESULTS + "/input_sha256")
        self.equal(saved["instrument_sha256"], self.sha(INSTRUMENT), RESULTS + "/instrument_sha256")
        self.equal(saved["predecessor_core_manifest_sha256"], CORE_V3, RESULTS + "/predecessor_core")
        self.equal(saved["action_profile"], inp["formal_action_profile"], RESULTS + "/action_profile")
        self.equal(inp["existing_action_outputs"]["fork_menus"], FORK_MENUS, INPUTS + "/fork_menus")
        constructions = saved["constructions"]
        self.equal(set(constructions), {"FCA-CMP02-V4-" + f[-2:] for f in FCA}, RESULTS + "/construction_scope")
        c = {i: constructions[f"FCA-CMP02-V4-{i:02d}"] for i in range(1, 7)}
        def common(record, domain, actions, where):
            self.equal(record["H"], domain, where + "/H")
            self.equal(record["status"], "COMPLETE_FORMAL_LEGAL_STEP_INTERSECTION", where + "/status")
            self.equal(record["common"], actions, where + "/common")
        common(c[1]["forward"], ["XX", "XY"], MOVE, "FCA01/forward")
        r = c[1]["reverse"]
        for key, expected in {
            "received_source_action_set": MOVE, "modeled_successor_extent": ["YX", "YY"],
            "common_intent": ["Host_a_Y"], "intent_extent_in_supplied_context": ["YX", "YY"], "is_closed_extent": True,
        }.items():
            self.equal(r[key], expected, "FCA01/reverse/" + key)
        self.equal(r["independently_supplied_transition_receipts"], inp["existing_action_outputs"]["repair_selected_action_receiving"], "FCA01/native_transition_receipts")
        self.equal([x["delta"] for x in r["independently_supplied_transition_receipts"]], [1, -3], "FCA01/deltas")
        self.expect(all(x["leaves_selected_D"] for x in r["independently_supplied_transition_receipts"]), "FCA01/domain", "Selected move incorrectly preserves its input domain.")
        repair_rows = {x["id"]: x["attributes"] for x in inp["repair_fca_output"]["G1_rows"]}
        self.equal(r["rows"], {g: repair_rows[g] for g in ["YX", "YY"]}, "FCA01/derived_model_rows")
        question = c[2]["existing_candidate"]
        self.equal(question, inp["existing_checked_implication_question"], "FCA02/existing_candidate")
        self.equal([question["premise"], question["conclusion"], question["named_counterexample"]], [[], ["HostX"], "GY"], "FCA02/named_modeled_candidate")
        self.equal(c[2]["checked_native_counterexample"], {"id": "GY", "attributes": ["HostY"], "refutes_existing_candidate": True}, "FCA02/checked_modeled_counterexample")
        common(c[2]["forward"], ["GY"], [], "FCA02/forward")
        common(c[2]["comparison_with_existing_GX_domain"], ["GX"], FORK_ACTIONS, "FCA02/GX_control")
        self.equal(c[2]["reverse"]["candidate_evaluation_on_modeled_successors"], [
            {"state": "GY", "attributes": ["HostY"], "refutes_candidate": True},
            {"state": "GZ", "attributes": ["HostZ"], "refutes_candidate": True}], "FCA02/modeled_rows_not_new_oracle")
        native = inp["fork_fca_output"]["partial_input"]
        self.equal([native["HostX"], native["HostY"], native["HostZ"]], [None, None, False], "FCA03/native_unknown_cells")
        self.equal(c[3]["native_partial_input"], native, "FCA03/unchanged_partial_input")
        common(c[3]["forward"], ["GX", "GY"], [], "FCA03/forward")
        r = c[3]["reverse"]
        self.equal(r["received_common_action_set"], [], "FCA03/reverse/common")
        self.equal(r["original_unknown_HostX_HostY_cells"], {"HostX": None, "HostY": None}, "FCA03/no_actual_host_resolution")
        self.equal([r["HostX_necessary"], r["HostX_possible_with_independent_GX_witness"]], [False, True], "FCA03/quantifier_distinction")
        self.equal([x["action"] for x in r["per_action_receiving"]], FORK_ACTIONS, "FCA03/ground_identity")
        for action in r["per_action_receiving"]:
            for key, expected in {
                "enabled_values": {"GX": True, "GY": False}, "necessary_from_common_membership": False,
                "possible_from_independent_native_menu_witness": True,
                "counter_completions_to_necessity": ["GY"], "possible_witnesses": ["GX"],
            }.items():
                self.equal(action[key], expected, "FCA03/" + key)
        def view(view, values, expected_fibers, preserved, lost, where):
            self.equal(view["values"], values, where + "/values")
            self.equal(view["exact_menu_question_preserved"], preserved, where + "/exact_question")
            self.equal(view["lost_menu_pairs"], lost, where + "/lost_pairs")
            actual = by_id(view["fibers"], "view_value")
            self.equal(set(actual), set(expected_fibers), where + "/fiber_values")
            for value, (domain, actions) in expected_fibers.items():
                self.equal(actual[value]["extent"], domain, where + "/full_fiber")
                common(actual[value]["common_action_result"], domain, actions, where + "/fiber_receiving")
        hostx = c[4]["forward"]["existing_HostX_refinement"]
        view(c[4]["forward"]["existing_HasHost_scale"], {"GX": True, "GY": True, "GZ": True},
             {True: (["GX", "GY", "GZ"], [])}, False, [["GX", "GY"], ["GX", "GZ"]], "FCA04/HasHost")
        view(hostx, NATIVE_ATTRIBUTE, {False: (["GY", "GZ"], []), True: (["GX"], FORK_ACTIONS)}, True, [], "FCA04/HostX")
        self.equal(c[4]["reverse"]["received_common_action_answers_on_singleton_domains"], FORK_MENUS, "FCA04/actual_singleton_answers")
        self.equal(c[4]["reverse"]["refinement_with_existing_HostX"], hostx, "FCA04/reverse/refinement")
        self.equal(c[5]["forward"]["existing_selected_HostX"], hostx, "FCA05/selected_view")
        view(c[5]["forward"]["existing_endpoint_HostY_control"], {"GX": False, "GY": True, "GZ": False},
             {False: (["GX", "GZ"], []), True: (["GY"], [])}, False, [["GX", "GZ"]], "FCA05/HostY_control")
        self.equal(c[5]["reverse"]["received_required_answer_values"], FORK_MENUS, "FCA05/protected_answer_values")
        self.equal([c[5]["reverse"]["HostX_preserves_this_question"], c[5]["reverse"]["HostY_preserves_this_question"]], [True, False], "FCA05/question_specific_choice")
        self.equal(c[6]["native_attribute"], NATIVE_ATTRIBUTE, "FCA06/native_attribute")
        common(c[6]["forward"]["positive_extent"], ["GX"], FORK_ACTIONS, "FCA06/positive")
        common(c[6]["forward"]["negative_extent"], ["GY", "GZ"], [], "FCA06/negative")
        common(c[6]["forward"]["full_carrier_control"], ["GX", "GY", "GZ"], [], "FCA06/full_carrier")
        r = c[6]["reverse"]
        self.equal(r["received_source_action_set"], FORK_ACTIONS, "FCA06/returned_action_identity")
        self.equal(r["relation_value_received_by_FCA06"], NATIVE_RELATION, "FCA06/finite_relation_only")
        self.equal(r["relation_value_received_by_FCA06"], inp["existing_relational_output"]["witnessedStep"], "FCA06/existing_relation")
        self.equal(r["exists_relation_HostY"], NATIVE_ATTRIBUTE, "FCA06/finite_attribute_not_iteration")
        self.equal([r["equals_existing_witnessedStep"], r["equals_existing_relational_attribute"]], [True, True], "FCA06/native_identity_checks")
        self.equal(c[2]["reverse"]["decoded_existing_steps"], r["independently_decoded_existing_steps"], "FCA02_FCA06/same_native_step_meaning")
        weak = saved["optional_known_menu_bound"]["weak_receipt"]
        for key, expected in {
            "H": ["A_failed", "B_failed", "both_failed"], "status": "INCOMPLETE_MISSING_MENU",
            "common": None, "missing_menus": ["both_failed"], "known_menu_upper_bound": ["pause"],
        }.items():
            self.equal(weak[key], expected, "weak/" + key)
        self.expect("both_failed" not in inp["known_diagnostic_safe_menus"], "weak/SafeAB", "A missing fault menu was invented.")
        prop = by_id(self.read("data/registry.json")["properties"])["CMP-02"]
        current = prop["receiving_development"]["weak_diagnosis"]
        self.equal(current["H"], weak["H"], "CMP02/weak_denominator")
        self.equal(current["common_actions"], None, "CMP02/weak_common_actions")
        self.equal(current["status"], "INCOMPLETE", "CMP02/weak_status")

    def check_screens(self):
        audit = by_id(self.read(AUDIT)["directions"])
        primary = self.read("data/composite-dependency-screen.json")["additional_same_carrier_screen"]["cmp02_affected_carrier_screen"]
        secondary = self.read("data/composite-receiving-other_ports.json")["affected_dependency_screen"]
        first, second = by_id(primary), by_id(secondary)
        for fca in FCA:
            sid = "SCREEN-" + fca + "-CMP02"
            row = first[sid]
            pair = {fca + "=>CMP-02", "CMP-02=>" + fca}
            self.equal(second[sid], row, sid + "/both_current_screen_copies")
            self.equal(set(row["screened_direction_ids"]), pair, sid + "/pair")
            self.equal(row["screen_type"], "EXPLICIT_BOUNDED_V4_NATIVE_GRAPH_RECEIVING", sid + "/native_profile")
            self.equal(row["evidence"], AUDIT, sid + "/evidence")
            self.equal(set(row["current_direction_statuses"]), pair, sid + "/current_scope")
            self.equal(row["historical_v3_screen"]["id"], sid, sid + "/preserved_history")
            for did in pair:
                p = audit[did]
                self.equal(row["current_direction_statuses"][did], p["proposed_status"], sid + "/" + did + "/status")
                self.equal(row["reason_and_stop_boundary"][did], {"receiving": p["receiving_calculation"], "consequence": p["consequence"], "remaining": p["stronger_unresolved"]}, sid + "/" + did + "/actual_operation")

    def check_precision(self):
        relations = self.read("data/relations.json")
        directions, blocks = by_id(relations["directions"]), by_id(relations["blocks"])
        d = directions[PRECISION]
        cid = d["contract_ids"][0]
        rc = by_id(self.read("data/receiving-contracts.json")["contracts"])
        ra = self.read("data/receiving-audit.json")
        targets = [
            d["port_binding"]["target_argument"],
            by_id(blocks[d["block_id"]]["common_scientific_contracts"])[cid]["target_arguments"],
            rc[cid]["target_arguments"], by_id(ra["contracts"])[cid]["target_arguments"],
            by_id(ra["directions"])[PRECISION]["actual_receiving"]["target_arguments"],
            by_id(self.read("data/composite-receiving-audit.json")["directions"])[PRECISION]["target_arguments"],
            by_id(self.read("data/composite-receiving-graph.json")["directions"])[PRECISION]["target_arguments"],
            by_id(self.read("data/composition-model.json")["interfaces"], "relation_id")[PRECISION]["target_port"]["argument"],
        ]
        for number, target in enumerate(targets, 1):
            self.equal(target["independent_move_fork"], "XX→XY and XX→YX", f"precision/current_copy/{number}")
            self.expect("critical_fork" not in target, f"precision/current_copy/{number}", "Old critical-pair label remains current.")
        files = ["data/relations.json", "data/receiving-contracts.json", "data/receiving-audit.json",
                 "data/composite-receiving-audit.json", "data/composite-receiving-graph.json", "data/composition-model.json"]
        self.equal(sum(len(list(occurrences(self.read(name), "independent_move_fork"))) for name in files), 8, "precision/current_key_count")
        for name in files:
            self.equal(list(occurrences(self.read(name), "critical_fork")), [], name + "/no_current_critical_fork_key")
        self.equal(directions["CMP-01=>GTS-03"]["port_binding"]["target_argument"]["critical_fork_endpoints"], ["GY", "GZ"], "precision/unaffected_conflicting_fork")
        join = self.read("experiments/composite_receiving/graph/results.json")["CMP02_dependency"]["separate_reverse_join_check"]
        self.equal(join["left_leg_from_common_action"], {"from": "XY", "action": ["moveMethod", "a", "X", "Y"], "to": "YY"}, "precision/preserved_left_join_leg")
        self.equal(join["independently_supplied_right_leg"], {"from": "YX", "action": ["moveMethod", "b", "X", "Y"], "to": "YY"}, "precision/preserved_right_join_leg")
        self.equal(join["same_target"], True, "precision/preserved_join")

    def check_propagation(self):
        registry, relations, audit = self.read("data/registry.json"), self.read("data/relations.json"), self.read(AUDIT)
        proposals, directions = by_id(audit["directions"]), by_id(relations["directions"])
        props = by_id(registry["properties"])
        model = self.read("data/composition-model.json")
        interfaces, configs = by_id(model["interfaces"], "relation_id"), by_id(model["configurations"])
        self.expect(CASE in by_id(registry["cases"]), "registry/new_case", "New native-value receiving case is absent.")
        for pid in FCA + ["CMP-02"]:
            expected = {d for d in TWELVE if pid in d.split("=>")}
            receipt = props[pid]["bounded_fca_action_receiving"]
            self.equal(set(receipt["direction_ids"]), expected, pid + "/registry/incident_receiving")
            self.equal(receipt["audit"], AUDIT, pid + "/registry/audit")
            rows = by_id(receipt["operation_receipts"], "direction_id")
            self.equal(set(rows), expected, pid + "/registry/operations")
            for did, row in rows.items():
                self.equal(row["receiving_calculation"], proposals[did]["receiving_calculation"], pid + "/registry/" + did)
        for did in TWELVE:
            i, p, d = interfaces[did], proposals[did], directions[did]
            for key, expected in {
                "relation_status": d["status"], "reverse_status": directions[d["reverse_id"]]["status"],
                "contract_ids": d["contract_ids"], "receiving_operation": p["receiving_calculation"],
                "stronger_unresolved": p["stronger_unresolved"],
            }.items():
                self.equal(i[key], expected, did + "/interface/" + key)
            self.equal(i["source_port"]["value"], p["actual_source_output"], did + "/interface/source")
            self.equal(i["target_port"]["argument"], p["target_arguments"], did + "/interface/target")
        selected = {
            "CFG-A2-01": {d for d in TWELVE if any(f in d.split("=>") for f in ["FCA-03", "FCA-04", "FCA-05"])},
            "CFG-A2-02": {d for d in TWELVE if any(f in d.split("=>") for f in ["FCA-01", "FCA-02", "FCA-03", "FCA-06"])},
            "CFG-A2-03": TWELVE,
        }
        for cid, expected in selected.items():
            cfg = configs[cid]
            receipt = cfg["bounded_fca_action_receiving"]
            self.equal(set(receipt["direction_ids"]), expected, cid + "/directions")
            self.equal(receipt["evidence"], AUDIT, cid + "/evidence")
            operations = by_id(receipt["operations"], "direction_id")
            statuses = by_id(cfg["receiving_statuses"], "direction_id")
            self.equal(set(operations), expected, cid + "/operations")
            for did in expected:
                self.equal(operations[did]["calculation"], proposals[did]["receiving_calculation"], cid + "/" + did + "/calculation")
                self.equal(statuses[did]["status"], directions[did]["status"], cid + "/" + did + "/status")
                self.expect(interfaces[did]["id"] in cfg["interface_ids"], cid + "/" + did, "Actual receiving interface omitted from configuration.")
            self.expect(CASE in cfg["case_ids"], cid, "Configuration omits its receiving case.")
        for key, status in [("negative_boundaries", N), ("unresolved_bridges", U)]:
            for row in model[key]:
                if row.get("relation_id") in TWELVE:
                    self.equal(directions[row["relation_id"]]["status"], status, key + "/" + row["relation_id"])
        docs = by_id(self.read("data/documentation-dispositions.json")["dispositions"])
        intake = by_id(self.read("data/engineering-intake.json")["opportunities"])
        self.equal(len(docs), 10, "documentation/retained_records")
        self.equal(len(intake), 9, "operative/retained_records")
        for did in ["DOC-A2-02", "DOC-A2-03", "DOC-A2-06", "DOC-A2-09"]:
            evidence = docs[did]["bounded_v4_receiving"]["evidence"]
            self.expect(AUDIT in evidence, did, "Affected documentation lacks the current scientific receipt.")
            for relative in evidence:
                self.expect(self.path(relative).is_file(), did + "/" + relative, "Documentation evidence target is absent.")
        for iid in ["INT-A2-03", "INT-A2-04", "INT-A2-08"]:
            receipt = intake[iid]["bounded_v4_receiving"]
            self.equal(receipt["evidence"], AUDIT, iid + "/evidence")
            self.expect(CASE in receipt["case_ids"] and CASE in intake[iid]["existing_case_ids"], iid, "Affected operative intake omits its actual case.")

    def check_preservation(self):
        index = self.read("data/v4-preservation-index.json")
        files = index["experiment_files"]
        self.equal(len(files), 36, "preservation/original_experiment_files")
        for relative, receipt in by_id(files, "path").items():
            self.expect(relative.startswith("experiments/") and not relative.startswith("experiments/fca_actions/"), relative, "Preservation index contains a non-predecessor experiment path.")
            self.equal(self.path(relative).stat().st_size, receipt["bytes"], relative + "/preserved_size")
            self.equal(self.sha(relative), receipt["sha256"], relative + "/preserved_sha256")
        records = index["accepted_v3_directions"]
        self.equal(len(records), 118, "preservation/accepted_v3_direction_count")
        expected = by_id(records)
        accepted = by_id(self.read("data/composite-receiving-audit.json")["directions"])
        self.equal(set(expected), set(accepted), "preservation/accepted_v3_scope")
        self.expect(not set(expected).intersection(TWELVE), "preservation/disjoint_scopes", "A new direction replaced an accepted v3 direction.")
        self.equal(Counter(r["comparison"] for r in records), Counter({"exact": 117, "precision_normalized": 1}), "preservation/comparison_modes")
        self.equal([r["id"] for r in records if r["comparison"] == "precision_normalized"], [PRECISION], "preservation/only_precision_record")
        current = by_id(self.read("data/relations.json")["directions"])
        contracts = by_id(self.read("data/receiving-contracts.json")["contracts"])
        for did, receipt in expected.items():
            direction = current[did]
            self.equal(direction["status"], receipt["status"], did + "/preserved_status")
            if self.edition == "private":
                self.equal(semantic_digest(direction), receipt["sha256"], did + "/preserved_private_semantic_digest")
            else:
                self.expect(bool(receipt.get("semantic_fields")), did, "Public preservation index lacks stable semantic fields.")
            for key, value in receipt.get("semantic_fields", {}).items():
                self.equal(direction[key], value, did + "/preserved_semantic_field/" + key)
            # Public provenance can change, while native operations must agree.
            proposal = accepted[did]
            self.equal(direction["status"], proposal["proposed_status"], did + "/preserved_audit/status")
            matching = [contracts[cid] for cid in direction["contract_ids"] if cid in contracts]
            self.equal(len(matching), 1, did + "/preserved_single_contract")
            if len(matching) == 1:
                self.directional_payload(direction, proposal, matching[0], did + "/accepted_v3")

    def run(self):
        for name, function in [
            ("twelve canonical directions, contracts, reverses and saved branches", self.check_directions),
            ("exact native results and modeled/unknown/menu boundaries", self.check_native_results),
            ("six corrected stopping screens in both current copies", self.check_screens),
            ("eight independent-move metadata copies and preserved join", self.check_precision),
            ("registry, configuration and intake propagation", self.check_propagation),
            ("36 original files and 118 accepted direction records", self.check_preservation),
        ]:
            self.section(name, function)
        return {
            "schema": "IMKE-A2-V4-RECEIVING-COHERENCE-1",
            "role": "Read-only author consistency check; not independent scientific qualification",
            "edition_mode": self.edition, "root": str(self.root),
            "status": "PASS" if not self.failures else "FAIL", "checks": self.count,
            "sections": self.sections, "failures": self.failures,
            "scientific_instruments_executed": 0, "subject_files_written": 0,
            "limits": "Checks saved native-value receipts, cross-record propagation and byte/record preservation. It does not reproduce science, establish empirical adequacy, or independently qualify unstructured scientific prose.",
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent,
                        help="Private author root or public edition root; read-only.")
    parser.add_argument("--edition", choices=["auto", "private", "public"], default="auto")
    parser.add_argument("--public", action="store_true", help="Alias for --edition public.")
    args = parser.parse_args()
    edition = "public" if args.public else args.edition
    if edition == "auto":
        edition = "public" if (args.root / "EDITION-STATUS.json").is_file() and not (args.root / "CORE-MANIFEST.json").is_file() else "private"
    result = Check(args.root, edition).run()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
